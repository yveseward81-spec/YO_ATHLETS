import os
import sqlite3
import secrets
import hashlib
from datetime import datetime
from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

app = FastAPI(title="YO ATHLETS - Activation Service")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(os.path.dirname(BASE_DIR))

TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")
DB_PATH = os.path.join(PROJECT_ROOT, "database", "YO ATHLETS.db")

templates = Jinja2Templates(directory=TEMPLATES_DIR)


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def hash_password(password: str, salt_hex: str) -> str:
    """Hache le mot de passe avec le salt en utilisant SHA-256 (PBKDF2)."""
    salt = bytes.fromhex(salt_hex)
    pwd_hash = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100000)
    return pwd_hash.hex()


@app.get("/activate", response_class=HTMLResponse)
async def show_activation_page(request: Request, token: str):
    try:
        conn = get_db()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM pending_invitations WHERE token = ?", (token,))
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

        expires_at = datetime.strptime(invitation["expires_at"], "%Y-%m-%d %H:%M:%S")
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
                "name": invitation["name"],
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

        cursor.execute("SELECT * FROM pending_invitations WHERE token = ?", (token,))
        invitation = cursor.fetchone()

        if not invitation or invitation["status"] == "activated":
            conn.close()
            return templates.TemplateResponse(
                request=request,
                name="activate.html",
                context={"error": "Lien invalide ou compte déjà activé.", "token": None},
            )

        # Génération du salt et hachage du mot de passe
        salt_hex = secrets.token_hex(16)
        password_hashed = hash_password(password, salt_hex)

        # 1. Mise à jour du statut d'invitation
        cursor.execute(
            "UPDATE pending_invitations SET status = 'activated' WHERE token = ?",
            (token,),
        )

        # 2. Inspection des colonnes de 'users'
        cursor.execute("PRAGMA table_info(users)")
        columns_info = cursor.fetchall()

        user_data = {}
        for col in columns_info:
            col_name = col["name"]
            is_not_null = col["notnull"]
            default_val = col["dflt_value"]

            if col["pk"] and col_name == "id":
                continue

            if col_name == "email":
                user_data["email"] = invitation["email"]
            elif col_name in ["name", "nom_complet", "nom"]:
                user_data[col_name] = invitation["name"]
            elif col_name in ["password_hash", "password", "mot_de_passe"]:
                user_data[col_name] = password_hashed
            elif col_name == "salt":
                user_data["salt"] = salt_hex
            elif col_name in ["role", "statut"]:
                user_data[col_name] = "athlete"
            elif is_not_null and default_val is None:
                user_data[col_name] = ""

        # 3. Insertion du compte sécurisé
        cols_str = ", ".join(user_data.keys())
        placeholders = ", ".join(["?"] * len(user_data))
        values = tuple(user_data.values())

        sql_query = f"INSERT OR REPLACE INTO users ({cols_str}) VALUES ({placeholders})"
        cursor.execute(sql_query, values)

        conn.commit()
        conn.close()

        return templates.TemplateResponse(
            request=request, name="success.html", context={"name": invitation["name"]}
        )
    except Exception as e:
        return HTMLResponse(
            content=f"<h3>Erreur lors de la validation :</h3><p>{str(e)}</p>",
            status_code=500,
        )