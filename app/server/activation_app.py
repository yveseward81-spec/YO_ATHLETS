import os
import sqlite3
import secrets
import hashlib
from datetime import datetime
from dotenv import load_dotenv
from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

load_dotenv()

app = FastAPI(title="YO ATHLETS - Activation & Portail")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(os.path.dirname(BASE_DIR))

TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")
DB_PATH = os.path.join(PROJECT_ROOT, "database", "yo_athlets.db")

templates = Jinja2Templates(directory=TEMPLATES_DIR)


def get_download_url() -> str:
    """Retourne l'URL de téléchargement configurée dans .env (vide tant qu'elle n'est pas publiée)."""
    return os.getenv("APP_DOWNLOAD_URL", "").strip()


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def hash_password(password: str, salt_hex: str) -> str:
    """Hache le mot de passe avec le salt en utilisant SHA-256 (PBKDF2)."""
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
        conn = get_db()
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
        conn = get_db()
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

        # 1. Mise à jour du statut d'invitation
        cursor.execute(
            "UPDATE athlete_invitations SET status = 'activated' WHERE token = ?",
            (token,),
        )

        # 2. Création ou mise à jour du compte dans users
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