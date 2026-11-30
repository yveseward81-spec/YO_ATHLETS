# app/ui/components/sidebar.py
import os
from PySide6.QtWidgets import QFrame, QVBoxLayout, QHBoxLayout, QPushButton, QLabel
from PySide6.QtGui import QPixmap
from PySide6.QtCore import Qt
from app.core.i18n import i18n
from app.ui.theme import Theme


class SidebarWidget(QFrame):
    """Barre latérale de navigation pour YO ATHLETS avec logo optimisé."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(240)  # Légèrement élargi pour aérer
        
        self.setStyleSheet(f"""
            QFrame {{ 
                background-color: {Theme.SURFACE}; 
                border-right: 1px solid {Theme.BORDER}; 
            }}
            QPushButton {{
                text-align: left; 
                padding: 12px 16px; 
                font-weight: 600; 
                font-size: 13px;
                color: {Theme.TEXT_MUTED}; 
                border: none; 
                border-radius: 8px; 
                background-color: transparent;
            }}
            QPushButton:hover {{ 
                background-color: {Theme.BACKGROUND}; 
                color: {Theme.PRIMARY_HOVER}; 
            }}
            QPushButton:focus, QPushButton:checked {{ 
                background-color: {Theme.BACKGROUND}; 
                color: {Theme.PRIMARY}; 
                font-weight: 700; 
                border-left: 3px solid {Theme.PRIMARY};
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 24, 16, 20)
        layout.setSpacing(8)

        # --- BLOC EN-TÊTE : LOGO + TITRE (CORRIGÉ 64x64 + TRANSPARENT) ---
        brand_layout = QHBoxLayout()
        brand_layout.setContentsMargins(0, 0, 0, 0)
        brand_layout.setSpacing(12)

        # Résolution du chemin vers ATHLEXIA/assets/logo.png
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
        logo_path = os.path.join(base_dir, "assets", "logo.png")

        if os.path.exists(logo_path):
            self.lbl_logo_img = QLabel()
            # Dimensions passées à 64x64 px pour un vrai impact visuel
            pixmap = QPixmap(logo_path).scaled(64, 64, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self.lbl_logo_img.setPixmap(pixmap)
            # Force la transparence du composant
            self.lbl_logo_img.setStyleSheet("background-color: transparent; border: none;")
            brand_layout.addWidget(self.lbl_logo_img)

        self.lbl_brand = QLabel("YO ATHLETS")
        self.lbl_brand.setStyleSheet(f"""
            font-size: 20px; 
            font-weight: 900; 
            color: {Theme.TEXT_MAIN}; 
            background-color: transparent;
            border: none; 
            letter-spacing: 1px;
        """)
        brand_layout.addWidget(self.lbl_brand)
        brand_layout.addStretch()

        layout.addLayout(brand_layout)
        layout.addSpacing(20)

        # --- BOUTONS DE NAVIGATION ---
        self.btn_dashboard = QPushButton("📊  Tableau de bord")
        self.btn_athletes = QPushButton("👥  Athlètes")
        self.btn_sessions = QPushButton("📅  Séances")
        self.btn_analytics = QPushButton("📈  Analyses")
        self.btn_gamification = QPushButton("🏆  Gamification")
        self.btn_library = QPushButton("📚  Bibliothèque")
        self.btn_settings = QPushButton("⚙️  Paramètres")

        for btn in (
            self.btn_dashboard, self.btn_athletes, self.btn_sessions,
            self.btn_analytics, self.btn_gamification, self.btn_library, self.btn_settings
        ):
            btn.setCursor(Qt.PointingHandCursor)
            layout.addWidget(btn)

        layout.addStretch()

        i18n.language_changed.connect(self.retranslate_ui)
        self.retranslate_ui()

    def retranslate_ui(self):
        is_fr = getattr(i18n, "current_lang", "FR") == "FR"
        self.btn_dashboard.setText("📊  " + ("Tableau de bord" if is_fr else "Dashboard"))
        self.btn_athletes.setText("👥  " + ("Athlètes" if is_fr else "Athletes"))
        self.btn_sessions.setText("📅  " + ("Séances" if is_fr else "Sessions"))
        self.btn_analytics.setText("📈  " + ("Analyses" if is_fr else "Analytics"))
        self.btn_gamification.setText("🏆  " + ("Gamification" if is_fr else "Gamification"))
        self.btn_library.setText("📚  " + ("Bibliothèque" if is_fr else "Library"))
        self.btn_settings.setText("⚙️  " + ("Paramètres" if is_fr else "Settings"))