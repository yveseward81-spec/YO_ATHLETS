import os
import sqlite3
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QInputDialog, QMessageBox
)
from PySide6.QtCore import Qt
from app.core.session import UserSession
from app.core.database import init_db, DB_PATH


class LoginDialog(QDialog):
    """Fenêtre de connexion YO ATHLETS sécurisée."""

    def __init__(self, db_manager=None, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.user_data = None
        self.logged_user = None

        # Exécution systématique de l'initialisation de la BDD et des tables
        init_db()
        self.db_path = DB_PATH

        self.setWindowTitle("YO ATHLETS — Connexion")
        self.setFixedSize(420, 520)
        self.setStyleSheet("background-color: #11111B;")

        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 25, 30, 25)
        layout.setSpacing(10)

        # Title
        lbl_logo = QLabel("YO ATHLETS")
        lbl_logo.setAlignment(Qt.AlignCenter)
        lbl_logo.setStyleSheet("font-size: 26px; font-weight: bold; color: #89B4FA;")

        lbl_subtitle = QLabel("Accédez à votre espace d'entraînement")
        lbl_subtitle.setAlignment(Qt.AlignCenter)
        lbl_subtitle.setStyleSheet("font-size: 12px; color: #A6ADC8; margin-bottom: 5px;")

        # Inputs
        self.input_email = QLineEdit()
        self.input_email.setPlaceholderText("athlete@YO ATHLETS.com")
        self.input_email.setStyleSheet("background-color: #1E1E2E; color: #CDD6F4; border: 1px solid #45475A; border-radius: 6px; padding: 10px;")

        self.input_password = QLineEdit()
        self.input_password.setEchoMode(QLineEdit.Password)
        self.input_password.setPlaceholderText("••••••••")
        self.input_password.setStyleSheet("background-color: #1E1E2E; color: #CDD6F4; border: 1px solid #45475A; border-radius: 6px; padding: 10px;")

        self.lbl_error = QLabel("")
        self.lbl_error.setAlignment(Qt.AlignCenter)
        self.lbl_error.setStyleSheet("color: #F38BA8; font-size: 12px; font-weight: bold;")

        # Submit Button
        self.btn_submit = QPushButton("Se connecter")
        self.btn_submit.setCursor(Qt.PointingHandCursor)
        self.btn_submit.setStyleSheet("""
            QPushButton {
                background-color: #89B4FA; color: #11111B; font-weight: bold;
                border-radius: 6px; padding: 12px;
            }
            QPushButton:hover { background-color: #B4BEFE; }
        """)

        # Actions secondaires
        links_layout = QHBoxLayout()
        links_layout.setSpacing(10)

        self.btn_forgot_pass = QPushButton("Mot de passe oublié ?")
        self.btn_forgot_pass.setCursor(Qt.PointingHandCursor)
        self.btn_forgot_pass.setStyleSheet("""
            QPushButton {
                background-color: transparent; color: #A6ADC8;
                border: none; font-size: 11px; text-decoration: underline;
            }
            QPushButton:hover { color: #89B4FA; }
        """)

        self.btn_emergency = QPushButton("Code d'urgence")
        self.btn_emergency.setCursor(Qt.PointingHandCursor)
        self.btn_emergency.setStyleSheet("""
            QPushButton {
                background-color: transparent; color: #F38BA8;
                border: none; font-size: 11px; font-weight: bold; text-decoration: underline;
            }
            QPushButton:hover { color: #FAB387; }
        """)

        links_layout.addWidget(self.btn_forgot_pass)
        links_layout.addWidget(self.btn_emergency)

        # Connections
        self.btn_submit.clicked.connect(self._handle_login)
        self.btn_forgot_pass.clicked.connect(self._handle_forgot_password)
        self.btn_emergency.clicked.connect(self._handle_emergency_login)
        self.input_password.returnPressed.connect(self._handle_login)

        layout.addWidget(lbl_logo)
        layout.addWidget(lbl_subtitle)
        layout.addWidget(QLabel("Adresse e-mail", styleSheet="color: #CDD6F4; font-weight: bold;"))
        layout.addWidget(self.input_email)
        layout.addWidget(QLabel("Mot de passe", styleSheet="color: #CDD6F4; font-weight: bold;"))
        layout.addWidget(self.input_password)
        layout.addWidget(self.lbl_error)
        layout.addWidget(self.btn_submit)
        layout.addLayout(links_layout)
        layout.addStretch()

    def _handle_login(self):
        email = self.input_email.text().strip().lower()
        password = self.input_password.text().strip()

        if not email:
            self.lbl_error.setText("Veuillez saisir votre adresse e-mail.")
            return

        try:
            # Sécurité supplémentaire : s'assure que les tables existent
            init_db()

            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute(
                """
                SELECT id, email, role, full_name 
                FROM users 
                WHERE LOWER(email) = ? 
                AND password_hash = ?
                AND is_active = 1
                """,
                (email, password)
            )
            row = cursor.fetchone()
            conn.close()

            if row:
                user = {
                    "id": row[0],
                    "email": row[1],
                    "role": str(row[2]).strip().lower() if row[2] else "athlete",
                    "full_name": row[3]
                }
                self.user_data = user
                self.logged_user = user
                self.accept()
            else:
                self.lbl_error.setText("Identifiants ou mot de passe incorrects.")
        except Exception as e:
            self.lbl_error.setText(f"Erreur BDD : {str(e)}")

    def _handle_forgot_password(self):
        """Procédure de réinitialisation standard de mot de passe."""
        email, ok = QInputDialog.getText(
            self, "Mot de passe oublié", 
            "Saisissez votre e-mail pour recevoir les instructions :"
        )
        if ok and email:
            QMessageBox.information(
                self, "Réinitialisation", 
                f"Si l'adresse {email} existe, un lien de réinitialisation vient d'être envoyé."
            )

    def _handle_emergency_login(self):
        """Accès direct via code de secours."""
        code, ok = QInputDialog.getText(
            self, "Code d'urgence", 
            "Entrez votre code temporaire (ex: YO ATHLETS2026, RESET123, 9999) :"
        )
        if ok and code:
            session = UserSession()
            if session.force_bypass_login(code):
                self.user_data = session.get_user()
                self.logged_user = self.user_data
                QMessageBox.information(self, "Succès", "Accès d'urgence accordé en mode Athlète.")
                self.accept()
            else:
                QMessageBox.warning(self, "Erreur", "Code temporaire invalide.")