import sys
import hashlib
from PySide6.QtWidgets import (
    QApplication, QDialog, QVBoxLayout, QLabel, 
    QLineEdit, QPushButton, QMessageBox
)
from PySide6.QtCore import Qt
from app.core.database import validate_token, activate_athlete_account


class ActivationDialog(QDialog):
    def __init__(self, token: str, parent=None):
        super().__init__(parent)
        self.token = token
        self.athlete_info = validate_token(self.token)

        self.setWindowTitle("YO ATHLETS - Activation du compte")
        self.setFixedSize(400, 300)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()
        layout.setSpacing(15)

        if not self.athlete_info["valid"]:
            # Affichage en cas de jeton invalide ou expiré
            err_label = QLabel(f"⚠️ {self.athlete_info['reason']}")
            err_label.setStyleSheet("color: #d9534f; font-size: 14px; font-weight: bold;")
            err_label.setWordWrap(True)
            err_label.setAlignment(Qt.AlignCenter)
            layout.addWidget(err_label)
            self.setLayout(layout)
            return

        # En-tête d'accueil
        welcome_label = QLabel(f"Bienvenue, {self.athlete_info['name']} !")
        welcome_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #2c3e50;")
        welcome_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(welcome_label)

        sub_label = QLabel(f"Créez votre mot de passe pour activer votre compte ({self.athlete_info['email']}).")
        sub_label.setWordWrap(True)
        sub_label.setStyleSheet("color: #7f8c8d; font-size: 12px;")
        layout.addWidget(sub_label)

        # Saisie du mot de passe
        self.pwd_input = QLineEdit()
        self.pwd_input.setPlaceholderText("Mot de passe")
        self.pwd_input.setEchoMode(QLineEdit.Password)
        layout.addWidget(self.pwd_input)

        self.pwd_confirm = QLineEdit()
        self.pwd_confirm.setPlaceholderText("Confirmer le mot de passe")
        self.pwd_confirm.setEchoMode(QLineEdit.Password)
        layout.addWidget(self.pwd_confirm)

        # Bouton d'activation
        self.btn_activate = QPushButton("Activer mon compte")
        self.btn_activate.setStyleSheet("""
            QPushButton {
                background-color: #27ae60;
                color: white;
                font-weight: bold;
                padding: 10px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #219150;
            }
        """)
        self.btn_activate.clicked.connect(self.handle_activation)
        layout.addWidget(self.btn_activate)

        self.setLayout(layout)

    def handle_activation(self):
        pwd = self.pwd_input.text()
        confirm = self.pwd_confirm.text()

        if not pwd or len(pwd) < 6:
            QMessageBox.warning(self, "Erreur", "Le mot de passe doit contenir au moins 6 caractères.")
            return

        if pwd != confirm:
            QMessageBox.warning(self, "Erreur", "Les mots de passe ne correspondent pas.")
            return

        # Hachage simple du mot de passe (SHA-256)
        pwd_hash = hashlib.sha256(pwd.encode('utf-8')).hexdigest()

        # Validation en BDD
        success = activate_athlete_account(self.token, pwd_hash)

        if success:
            QMessageBox.information(self, "Succès", "Votre compte YO ATHLETS a été activé avec succès !")
            self.accept()
        else:
            QMessageBox.critical(self, "Erreur", "Une erreur est survenue lors de l'activation.")


if __name__ == "__main__":
    from app.core.database import init_db, save_invitation
    init_db()
    
    # Création d'une invitation de test
    test_token = "TOKEN-PYSIDE-TEST"
    save_invitation("Thomas Martin", "thomas@example.com", test_token)

    app = QApplication(sys.argv)
    window = ActivationDialog(token=test_token)
    window.show()
    sys.exit(app.exec())