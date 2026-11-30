from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QDialog, QVBoxLayout, QPushButton
from PySide6.QtCore import Qt, QTimer

# --- 1. BANDEAU DE NOTIFICATION DÉFILANT / ANNONCE ---

class NotificationBanner(QFrame):
    """Bandeau dynamique supérieur pour annonces, conseils du jour ou alertes IA."""
    def __init__(self, messages=None, parent=None):
        super().__init__(parent)
        self.messages = messages or [
            "🏃 YO ATHLETS : Préparez vos séances sur l'écran, vivez-les sur le terrain !",
            "💡 Conseil Parent : Variez les activités ludiques pour développer la motricité de vos enfants.",
            "🤖 Assistant IA disponible pour analyser vos charges d'entraînement."
        ]
        self.current_index = 0
        self.init_ui()

    def init_ui(self):
        self.setFixedHeight(36)
        self.setStyleSheet("""
            QFrame {
                background-color: #5c8dff;
                border-bottom: 1px solid #1f2333;
            }
            QLabel {
                color: #ffffff;
                font-size: 12px;
                font-weight: bold;
                font-family: 'Segoe UI', Arial, sans-serif;
            }
        """)

    def show_message(self, text, level="info"):
        """Affiche la bannière avec le message et le niveau spécifiés."""
        if hasattr(self, 'setText'):
            self.setText(text)
        elif hasattr(self, 'label'):
            self.label.setText(text)
        self.show()

    def clear(self):
        """Efface et masque la bannière."""
        self.hide()

    
        layout = QHBoxLayout(self)
        layout.setContentsMargins(15, 0, 15, 0)

        self.label_msg = QLabel(self.messages[0])
        self.label_msg.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.label_msg)

        # Défilement automatique du message toutes les 6 secondes
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.rotate_message)
        self.timer.start(6000)

    def rotate_message(self):
        self.current_index = (self.current_index + 1) % len(self.messages)
        self.label_msg.setText(self.messages[self.current_index])
    
# --- 2. DIALOG MODAL DU CONSENTEMENT ET PRÉFÉRENCES (RGPD/CONFIDENTIALITÉ) ---

class ConsentDialog(QDialog):
    """Modal de gestion des préférences et du consentement utilisateur."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("YO ATHLETS - Protection des données & Confidentialité")
        self.setFixedSize(520, 360)
        self.setModal(True)
        self.init_ui()

    def init_ui(self):
        self.setStyleSheet("""
            QDialog {
                background-color: #161923;
                border: 1px solid #1f2333;
                border-radius: 12px;
            }
            QLabel#title {
                font-size: 18px;
                font-weight: bold;
                color: #ffffff;
            }
            QLabel#body {
                font-size: 13px;
                color: #a0a3b2;
                line-height: 1.4;
            }
            QPushButton#btn_accept {
                background-color: #5c8dff;
                color: #ffffff;
                font-weight: bold;
                border-radius: 8px;
                padding: 10px 20px;
                border: none;
            }
            QPushButton#btn_accept:hover {
                background-color: #4a7be8;
            }
            QPushButton#btn_custom {
                background-color: #0b0d14;
                color: #ffffff;
                border: 1px solid #2b3147;
                border-radius: 8px;
                padding: 10px 20px;
                font-weight: 600;
            }
            QPushButton#btn_custom:hover {
                border-color: #5c8dff;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(20)

        lbl_title = QLabel("Respect de votre vie privée")
        lbl_title.setObjectName("title")
        layout.addWidget(lbl_title)

        lbl_body = QLabel(
            "YO ATHLETS utilise des données locales pour suivre la progression sportive, "
            "adapter les conseils de l'Assistant IA et personnaliser le carnet de bord "
            "de vos activités.\n\n"
            "Aucune donnée personnelle n'est retransmise sans votre accord explicite."
        )
        lbl_body.setObjectName("body")
        lbl_body.setWordWrap(True)
        layout.addWidget(lbl_body)

        layout.addStretch()

        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(12)

        btn_custom = QPushButton("Personnaliser")
        btn_custom.setObjectName("btn_custom")
        btn_custom.setCursor(Qt.PointingHandCursor)
        btn_custom.clicked.connect(self.reject)

        btn_accept = QPushButton("Autoriser et continuer")
        btn_accept.setObjectName("btn_accept")
        btn_accept.setCursor(Qt.PointingHandCursor)
        btn_accept.clicked.connect(self.accept)

        btn_layout.addWidget(btn_custom)
        btn_layout.addWidget(btn_accept)

        layout.addLayout(btn_layout)