import uuid
from PySide6.QtWidgets import QDialog, QVBoxLayout, QLineEdit, QPushButton, QLabel, QMessageBox
from app.core.database import init_db, save_invitation
from app.services.db_sync import push_db
from app.services.email_service import send_invitation_email


class InviteAthleteDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("YO ATHLETS — Inviter un membre")
        self.resize(400, 250)
        self.setStyleSheet("background-color: #1E1E2E; color: #CDD6F4;")
        init_db()
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        title = QLabel("Inviter un membre")
        title.setStyleSheet("font-size: 18px; font-weight: bold; color: #89B4FA;")
        layout.addWidget(title)

        self.input_nom = QLineEdit()
        self.input_nom.setPlaceholderText("Nom complet de l'athlète")
        self.input_nom.setStyleSheet("QLineEdit { padding: 8px; border-radius: 5px; background-color: #181825; color: #CDD6F4; border: 1px solid #313244; }")
        layout.addWidget(self.input_nom)

        self.input_email = QLineEdit()
        self.input_email.setPlaceholderText("Adresse e-mail")
        self.input_email.setStyleSheet("QLineEdit { padding: 8px; border-radius: 5px; background-color: #181825; color: #CDD6F4; border: 1px solid #313244; }")
        layout.addWidget(self.input_email)

        self.btn_send = QPushButton("Envoyer l'invitation")
        self.btn_send.setStyleSheet("QPushButton { background-color: #89B4FA; color: #11111B; font-weight: bold; padding: 10px; border-radius: 6px; } QPushButton:hover { background-color: #B4BEFE; }")
        self.btn_send.clicked.connect(self.handle_send)
        layout.addWidget(self.btn_send)

    def handle_send(self):
        nom = self.input_nom.text().strip()
        email = self.input_email.text().strip()
        if not nom or not email:
            QMessageBox.warning(self, "Attention", "Veuillez remplir le nom et l'e-mail.")
            return

        token = str(uuid.uuid4())
        if not save_invitation(nom, email, token=token):
            QMessageBox.critical(self, "Erreur", "Impossible d'enregistrer l'invitation en base.")
            return

        ok_sync, msg_sync = push_db()
        success, message = send_invitation_email(email, nom, token)
        if success and ok_sync:
            QMessageBox.information(self, "Succès", f"Invitation envoyée et synchronisée pour {email} !")
            self.accept()
        elif success:
            QMessageBox.warning(self, "Envoi partiel", f"E-mail envoyé, mais synchro HF : {msg_sync}")
            self.accept()
        else:
            QMessageBox.critical(self, "Échec de l'envoi", f"Impossible d'envoyer l'e-mail : {message}")
