# app/ui/views/login_view.py
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QLineEdit, QPushButton, QFrame, QMessageBox
from PySide6.QtCore import Signal, Qt
from app.ui.theme import Theme
from app.core.i18n import i18n
from app.core.database import get_connection

class LoginView(QWidget):
    login_successful = Signal(str, str) # Émet (role, email)

    def __init__(self, db_path: str = None, parent=None):
        super().__init__(parent)
        self.db_path = db_path
        self.setup_ui()

    def setup_ui(self):
        self.setStyleSheet(f"background-color: {Theme.BACKGROUND};")
        main_layout = QVBoxLayout(self)
        main_layout.setAlignment(Qt.AlignCenter)

        card = QFrame()
        card.setFixedWidth(400)
        card.setStyleSheet(f"""
            QFrame {{
                background-color: {Theme.SURFACE};
                border: 1px solid {Theme.BORDER};
                border-radius: 16px;
                padding: 30px;
            }}
        """)
        card_layout = QVBoxLayout(card)
        card_layout.setSpacing(16)

        lbl_title = QLabel("⚡ YO ATHLETS")
        lbl_title.setAlignment(Qt.AlignCenter)
        lbl_title.setStyleSheet(f"font-size: 24px; font-weight: 800; color: {Theme.PRIMARY}; border: none;")
        card_layout.addWidget(lbl_title)

        self.lbl_subtitle = QLabel()
        self.lbl_subtitle.setAlignment(Qt.AlignCenter)
        self.lbl_subtitle.setStyleSheet(f"font-size: 13px; color: {Theme.TEXT_MUTED}; border: none;")
        card_layout.addWidget(self.lbl_subtitle)

        self.input_email = QLineEdit()
        self.input_email.setPlaceholderText("Email...")
        self.input_email.setStyleSheet(f"background-color: {Theme.BACKGROUND}; color: {Theme.TEXT_PRIMARY}; border: 1px solid {Theme.BORDER}; border-radius: 8px; padding: 10px;")
        card_layout.addWidget(self.input_email)

        self.input_code = QLineEdit()
        self.input_code.setEchoMode(QLineEdit.Password)
        self.input_code.setPlaceholderText("Code / Password...")
        self.input_code.setStyleSheet(f"background-color: {Theme.BACKGROUND}; color: {Theme.TEXT_PRIMARY}; border: 1px solid {Theme.BORDER}; border-radius: 8px; padding: 10px;")
        card_layout.addWidget(self.input_code)

        self.btn_login = QPushButton()
        self.btn_login.setCursor(Qt.PointingHandCursor)
        self.btn_login.setStyleSheet(f"""
            QPushButton {{
                background-color: {Theme.PRIMARY};
                color: {Theme.BACKGROUND};
                font-weight: 800;
                font-size: 14px;
                border-radius: 8px;
                padding: 12px;
                border: none;
            }}
            QPushButton:hover {{
                background-color: {Theme.PRIMARY_HOVER};
            }}
            QPushButton:pressed {{
                background-color: #0284C7;
            }}
        """)
        self.btn_login.clicked.connect(self.handle_login)
        card_layout.addWidget(self.btn_login)

        main_layout.addWidget(card)
        self.retranslate_ui()
        i18n.language_changed.connect(self.retranslate_ui)

    def retranslate_ui(self):
        subtitle = i18n("login_subtitle")
        self.lbl_subtitle.setText(subtitle if subtitle and subtitle != "login_subtitle" else "Accès sécurisé coaching haute performance")
        
        btn_text = i18n("login_btn")
        self.btn_login.setText(btn_text if btn_text and btn_text != "login_btn" else "SE CONNECTER")

    def handle_login(self):
        email = self.input_email.text().strip()
        code = self.input_code.text().strip()

        if not email or not code:
            QMessageBox.warning(self, "Erreur", "Veuillez remplir tous les champs.")
            return

        conn = get_connection(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE email = ? AND password_hash = ?", (email, code))
        user = cursor.fetchone()
        conn.close()

        if user:
            try:
                role = user["role"]
                user_email = user["email"]
            except (TypeError, IndexError):
                role = user[4]
                user_email = user[1]

            self.login_successful.emit(role, user_email)
        else:
            QMessageBox.critical(self, "Accès refusé", "Identifiants invalides.")