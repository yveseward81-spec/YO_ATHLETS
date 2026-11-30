import os
import requests

BREVO_API_KEY = os.getenv("BREVO_API_KEY", "")
SENDER_EMAIL = os.getenv("BREVO_SENDER_EMAIL", "yveseward81@gmail.com")
SENDER_NAME = os.getenv("BREVO_SENDER_NAME", "YO ATHLETS")
APP_BASE_URL = os.getenv("APP_BASE_URL", "https://yo-athlets.com")


def send_invitation_email(recipient_email: str, recipient_name: str, token: str) -> tuple[bool, str]:
    """Envoie un e-mail d'invitation d'activation de compte via l'API REST Brevo."""
    if not BREVO_API_KEY:
        return False, "Clé API Brevo manquante : configurez la variable d'environnement BREVO_API_KEY."

    url = "https://api.brevo.com/v3/smtp/email"

    headers = {
        "accept": "application/json",
        "api-key": BREVO_API_KEY,
        "content-type": "application/json",
    }

    activation_link = f"{APP_BASE_URL.rstrip('/')}/activate?token={token}"

    payload = {
        "sender": {"name": SENDER_NAME, "email": SENDER_EMAIL},
        "to": [{"email": recipient_email, "name": recipient_name}],
        "subject": "YO ATHLETS — Activation de votre compte",
        "htmlContent": f"""
        <div style="font-family: Arial, sans-serif; background-color: #1E1E2E; color: #CDD6F4; padding: 25px; border-radius: 8px;">
            <h2 style="color: #89B4FA; margin-top: 0;">Bonjour {recipient_name},</h2>
            <p>Vous avez été invité à rejoindre la plateforme <strong>YO ATHLETS</strong>.</p>
            <p>Pour définir votre mot de passe et accéder à votre espace, cliquez sur le bouton ci-dessous :</p>
            <p style="margin: 25px 0;">
                <a href="{activation_link}" style="background-color: #89B4FA; color: #11111B; padding: 12px 24px; text-decoration: none; border-radius: 6px; font-weight: bold; display: inline-block;">Activer mon compte</a>
            </p>
            <p style="font-size: 12px; color: #A6ADC8;">Lien direct : {activation_link}</p>
        </div>
        """,
    }

    try:
        response = requests.post(url, json=payload, headers=headers, timeout=10)
        if response.status_code in [200, 201, 202]:
            return True, "E-mail envoyé avec succès !"
        return False, f"Erreur Brevo ({response.status_code}) : {response.text}"
    except Exception as e:
        return False, f"Erreur de connexion : {str(e)}"