import os
import sqlite3
import secrets
import hashlib
from datetime import datetime
from dotenv import load_dotenv
from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from huggingface_hub import hf_hub_download
from app.services.db_sync import pull_db, push_db

load_dotenv()

app = FastAPI(title="YO ATHLETS - Activation & Portail")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(os.path.dirname(BASE_DIR))

TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")
DB_PATH = os.path.join(PROJECT_ROOT, "database", "yo_athlets.db")

try:
    pull_db()
except Exception as exc:
    print(f"Avertissement pull_db au démarrage : {exc}")

templates = Jinja2Templates(directory=TEMPLATES_DIR)


def get_download_url() -> str:
    return os.getenv("APP_DOWNLOAD_URL", "").strip()


def ensure_tables(conn: sqlite3.Connection) -> None:
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS athlete_invitations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT NOT NULL,
            athlete_name TEXT,
            token TEXT UNIQUE NOT NULL,
            expires_at TEXT NOT NULL,
            status TEXT DEFAULT 'pending'
        )
        """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            full_name TEXT,
            password_hash TEXT NOT NULL,
            role TEXT DEFAULT 'athlete',
            is_active INTEGER DEFAULT 1
        )
        """
    )
    conn.commit()


def sync_and_ensure_db(force_refresh: bool = False) -> None:
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    if force_refresh or not os.path.exists(DB_PATH):
        try:
            pull_db()
        except Exception as exc:
            print(f"Avertissement pull_db dans sync_and_ensure_db : {exc}")

        repo_id = os.getenv("HF_DB_REPO_ID", "").strip()
        hf_token = os.getenv("HF_TOKEN", "").strip() or None
        if repo_id:
            try:
                hf_hub_download(
                    repo_id=repo_id,
                    filename="yo_athlets.db",
                    repo_type="dataset",
                    token=hf_token,
                    local_dir=os.path.dirname(DB_PATH),
                    local_dir_use_symlinks=False,
                    force_download=True,
                )
            except Exception as exc:
                print(f"Avertissement hf_hub_download dans sync_and_ensure_db : {exc}")

    conn = sqlite3.connect(DB_PATH)
    ensure_tables(conn)
    conn.close()


def get_db(force_refresh: bool = False):
    sync_and_ensure_db(force_refresh=force_refresh)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def hash_password(password: str, salt_hex: str) -> str:
    salt = bytes.fromhex(salt_hex)
    pwd_hash = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100000)
    return f"{salt_hex}${pwd_hash.hex()}"


def parse_expires_at(raw_value) -> datetime:
    if isinstance(raw_value, datetime):
        return raw_value
    text = str(raw_value).strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    return datetime.fromisoformat(text)


@app.get("/", response_class=HTMLResponse)
async def show_landing_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"download_url": get_download_url()},
    )


@app.get("/activate", response_class=HTMLResponse)
async def show_activation_page(request: Request, token: str):
    try:
        conn = get_db(force_refresh=False)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM athlete_invitations WHERE token = ?", (token,))
        invitation = cursor.fetchone()
        conn.close()

        if not invitation:
            conn = get_db(force_refresh=True)
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM athlete_invitations WHERE token = ?", (token,))
            invitation = cursor.fetchone()
            conn.close()

        if not invitation:
            return templates.TemplateResponse(
                request=request,
                name="activate.html",
                context={"error": "Lien d'activation invalide ou introuvable.", "token": None},
            )

        if invitation["status"] == "activated":
            return templates.TemplateResponse(
                request=request,
                name="activate.html",
                context={
                    "error": "Ce compte a déjà été activé. Vous pouvez vous connecter sur l'application.",
                    "token": None,
                },
            )

        expires_at = parse_expires_at(invitation["expires_at"])
        if datetime.now() > expires_at:
            return templates.TemplateResponse(
                request=request,
                name="activate.html",
                context={
                    "error": "Ce lien d'activation a expiré. Veuillez demander une nouvelle invitation.",
                    "token": None,
                },
            )

        return templates.TemplateResponse(
            request=request,
            name="activate.html",
            context={
                "email": invitation["email"],
                "name": invitation["athlete_name"],
                "token": token,
                "error": None,
            },
        )
    except Exception as e:
        return HTMLResponse(content=f"<h3>Erreur Serveur :</h3><p>{str(e)}</p>", status_code=500)


@app.post("/activate", response_class=HTMLResponse)
async def process_activation(
    request: Request,
    token: str = Form(...),
    password: str = Form(...),
    confirm_password: str = Form(...),
):
    if password != confirm_password:
        return templates.TemplateResponse(
            request=request,
            name="activate.html",
            context={"token": token, "error": "Les mots de passe ne correspondent pas."},
        )

    if len(password) < 6:
        return templates.TemplateResponse(
            request=request,
            name="activate.html",
            context={
                "token": token,
                "error": "Le mot de passe doit contenir au moins 6 caractères.",
            },
        )

    try:
        conn = get_db(force_refresh=False)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM athlete_invitations WHERE token = ?", (token,))
        invitation = cursor.fetchone()

        if not invitation:
            conn.close()
            conn = get_db(force_refresh=True)
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM athlete_invitations WHERE token = ?", (token,))
            invitation = cursor.fetchone()

        if not invitation or invitation["status"] == "activated":
            conn.close()
            return templates.TemplateResponse(
                request=request,
                name="activate.html",
                context={"error": "Lien invalide ou compte déjà activé.", "token": None},
            )

        salt_hex = secrets.token_hex(16)
        password_hashed = hash_password(password, salt_hex)

        cursor.execute(
            "UPDATE athlete_invitations SET status = 'activated' WHERE token = ?",
            (token,),
        )

        existing_user = cursor.execute(
            "SELECT id FROM users WHERE email = ?",
            (invitation["email"],),
        ).fetchone()

        if existing_user:
            cursor.execute(
                """
                UPDATE users
                SET full_name = ?, password_hash = ?, role = ?, is_active = 1
                WHERE email = ?
                """,
                (invitation["athlete_name"], password_hashed, "athlete", invitation["email"]),
            )
        else:
            cursor.execute(
                """
                INSERT INTO users (email, full_name, password_hash, role, is_active)
                VALUES (?, ?, ?, ?, 1)
                """,
                (invitation["email"], invitation["athlete_name"], password_hashed, "athlete"),
            )

        conn.commit()
        conn.close()
        ok_push, msg_push = push_db()
        print(f"POST /activate push_db -> ok={ok_push}, msg={msg_push}")

        return templates.TemplateResponse(
            request=request,
            name="success.html",
            context={
                "name": invitation["athlete_name"],
                "download_url": get_download_url(),
            },
        )
    except Exception as e:
        return HTMLResponse(
            content=f"<h3>Erreur lors de la validation :</h3><p>{str(e)}</p>",
            status_code=500,
        )

