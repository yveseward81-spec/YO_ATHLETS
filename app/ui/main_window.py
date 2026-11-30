# app/ui/main_window.py
import os
from PySide6.QtCore import Qt, QElapsedTimer
from PySide6.QtGui import QIcon, QImage, QPixmap, QColor
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, 
    QPushButton, QStackedWidget, QLabel, QFrame
)
from app.core.i18n import i18n
from app.core.session_scheduler import SessionScheduler
from app.ui.theme import Theme
from app.ui.views.dashboard_view import DashboardView
from app.ui.views.athletes_view import AthletesView
from app.ui.views.sessions_view import SessionsView
from app.ui.views.library_view import LibraryView
from app.ui.views.ai_media_view import AiMediaView
from app.ui.views.media_import_view import MediaImportView
from app.ui.views.avatar_view import AvatarView
from app.ui.views.analytics_view import AnalyticsView
from app.ui.views.gamification_view import GamificationView
from app.ui.views.practitioner_view import PractitionerSpaceView
from app.ui.views.admin_view import AdminView
from app.ui.views.periodization_view import PeriodizationView
from app.ui.views.settings_view import SettingsView


class MainWindow(QMainWindow):
    """Fenêtre principale de YO ATHLETES : Routeur centralisé avec menu rétractable, planificateur, import média et paramètres."""

    def __init__(self, db_path: str = None):
        super().__init__()
        self.setWindowTitle("YO ATHLETES — Console Professionnelle de Coaching")
        self.resize(1280, 768)

        # Racine du projet (C:\Projets\YO_ATHLETS)
        self.project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.assets_dir = os.path.join(self.project_root, "assets")
        self.db_path = db_path or os.path.join(self.project_root, "database", "yo_athlets.db")

        self._apply_window_icon()

        self.scroll_throttle_timer = QElapsedTimer()
        self.scroll_throttle_timer.start()

        self.setup_ui()

        self.scheduler = SessionScheduler(db_path=self.db_path, parent=self)
        self.scheduler.notification_triggered.connect(self.handle_scheduler_notification)

        i18n.language_changed.connect(self.retranslate_ui)
        self.retranslate_ui()

    def _find_logo_path(self) -> str:
        """Recherche assets/logo.png (avec tolérance sur logo .png ou logo.ico)."""
        for filename in ("logo.png", "logo .png", "logo.ico"):
            candidate = os.path.join(self.assets_dir, filename)
            if os.path.exists(candidate):
                return candidate
        return ""

    def _load_brand_pixmap(self, size: int = 56) -> QPixmap:
        """Génère le logo néon cyan/blanc épais (ou repli sur le fichier PNG/ICO)."""
        try:
            from assets.brand_logo import build_neon_logo_pixmap
            neon_pix = build_neon_logo_pixmap(display_size=size, render_size=256)
            if not neon_pix.isNull():
                return neon_pix
        except Exception:
            pass

        logo_path = self._find_logo_path()
        if not logo_path:
            return QPixmap()

        img = QImage(logo_path)
        if img.isNull():
            return QPixmap()

        img = img.convertToFormat(QImage.Format_ARGB32)
        bg_sample = img.pixelColor(0, 0)

        # Conversion automatique du logo noir sur fond blanc en traits blancs nets sur fond transparent
        if bg_sample.alpha() > 200 and bg_sample.red() > 220 and bg_sample.green() > 220 and bg_sample.blue() > 220:
            clean_img = QImage(img.size(), QImage.Format_ARGB32)
            for y in range(img.height()):
                for x in range(img.width()):
                    c = img.pixelColor(x, y)
                    luminance = (c.red() + c.green() + c.blue()) / 3.0
                    alpha = max(0, min(255, int(255 - luminance)))
                    clean_img.setPixelColor(x, y, QColor(248, 250, 252, alpha))
            pixmap = QPixmap.fromImage(clean_img)
        else:
            pixmap = QPixmap.fromImage(img)

        return pixmap.scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)

    def _apply_window_icon(self):
        """Applique l'icône de fenêtre (barre de titre + barre des tâches Windows)."""
        try:
            from assets.brand_logo import build_neon_app_icon
            neon_icon = build_neon_app_icon()
            if not neon_icon.isNull():
                self.setWindowIcon(neon_icon)
                return
        except Exception:
            pass

        logo_path = self._find_logo_path()
        if logo_path:
            self.setWindowIcon(QIcon(logo_path))

    def setup_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # --- MENU LATÉRAL DE NAVIGATION ---
        sidebar_frame = QFrame()
        sidebar_frame.setFixedWidth(260)
        sidebar_frame.setStyleSheet(f"background-color: {Theme.SURFACE}; border-right: 1px solid {Theme.BORDER};")
        
        sidebar_layout = QVBoxLayout(sidebar_frame)
        sidebar_layout.setContentsMargins(16, 20, 16, 20)
        sidebar_layout.setSpacing(8)

        # Bloc Marque Supérieur Gauche avec Logo Officiel
        brand_layout = QHBoxLayout()
        brand_layout.setContentsMargins(0, 0, 0, 12)
        brand_layout.setSpacing(10)

        self.lbl_logo = QLabel()
        self.lbl_logo.setFixedSize(56, 56)
        self.lbl_logo.setAlignment(Qt.AlignCenter)
        self.lbl_logo.setStyleSheet("border: none; background: transparent;")

        logo_pixmap = self._load_brand_pixmap(56)
        if not logo_pixmap.isNull():
            self.lbl_logo.setPixmap(logo_pixmap)
        else:
            self.lbl_logo.setText("⚡")
            self.lbl_logo.setStyleSheet(f"font-size: 20px; color: {Theme.ACCENT_RED}; border: none; background: transparent;")
        
        self.lbl_brand_title = QLabel("YO ATHLETES")
        self.lbl_brand_title.setStyleSheet(f"font-size: 18px; font-weight: 900; color: {Theme.PRIMARY}; letter-spacing: 1px; border: none; background: transparent;")

        brand_layout.addWidget(self.lbl_logo)
        brand_layout.addWidget(self.lbl_brand_title)
        brand_layout.addStretch()

        sidebar_layout.addLayout(brand_layout)

        # --- BOUTON "≡" ---
        self.btn_toggle_menu = QPushButton("≡  Menu Principal")
        self.btn_toggle_menu.setFixedHeight(40)
        self.btn_toggle_menu.setCursor(Qt.PointingHandCursor)
        self.btn_toggle_menu.setStyleSheet(f"""
            QPushButton {{
                background-color: {Theme.PRIMARY};
                color: {Theme.BACKGROUND};
                text-align: left;
                padding-left: 12px;
                font-size: 13px;
                font-weight: 800;
                border-radius: 8px;
                border: none;
            }}
            QPushButton:hover {{
                background-color: {Theme.PRIMARY_HOVER};
            }}
        """)
        self.btn_toggle_menu.clicked.connect(self.show_navigation_menu)
        sidebar_layout.addWidget(self.btn_toggle_menu)

        # --- CONTENEUR DES MODULES ---
        self.nav_container = QWidget()
        self.nav_container.setStyleSheet("background: transparent; border: none;")
        self.nav_container_layout = QVBoxLayout(self.nav_container)
        self.nav_container_layout.setContentsMargins(0, 0, 0, 0)
        self.nav_container_layout.setSpacing(6)

        container_header_layout = QHBoxLayout()
        container_header_layout.setContentsMargins(4, 0, 4, 4)
        
        self.lbl_menu_header = QLabel("Menu Principal")
        self.lbl_menu_header.setStyleSheet(f"font-size: 12px; font-weight: 800; color: {Theme.SECONDARY}; border: none; background: transparent;")
        
        self.btn_close_menu = QPushButton("×")
        self.btn_close_menu.setFixedSize(30, 30)
        self.btn_close_menu.setCursor(Qt.PointingHandCursor)
        self.btn_close_menu.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                color: {Theme.SECONDARY};
                font-size: 22px;
                font-weight: 900;
                border: none;
                border-radius: 6px;
            }}
            QPushButton:hover {{
                background-color: {Theme.BORDER};
                color: {Theme.PRIMARY};
            }}
        """)
        self.btn_close_menu.clicked.connect(self.hide_navigation_menu)

        container_header_layout.addWidget(self.lbl_menu_header)
        container_header_layout.addStretch()
        container_header_layout.addWidget(self.btn_close_menu)

        self.nav_container_layout.addLayout(container_header_layout)

        # Boutons de Navigation (incluant Settings à l'index 12)
        self.nav_buttons = []
        nav_items = [
            ("dashboard", "nav_dashboard"),
            ("athletes", "nav_athletes"),
            ("sessions", "nav_sessions"),
            ("periodization", "nav_periodization"),
            ("library", "nav_library"),
            ("ai_media", "nav_ai_media"),
            ("media_import", "nav_media_import"),
            ("avatar", "nav_avatar"),
            ("analytics", "nav_analytics"),
            ("gamification", "nav_gamification"),
            ("practitioner", "nav_practitioner"),
            ("admin", "nav_admin"),
            ("settings", "nav_settings")
        ]

        for index, (view_key, translation_key) in enumerate(nav_items):
            btn = QPushButton()
            btn.setFixedHeight(40)
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(lambda checked=False, idx=index: self.switch_view(idx))
            self.nav_container_layout.addWidget(btn)
            self.nav_buttons.append((btn, translation_key))

        sidebar_layout.addWidget(self.nav_container)

        self.btn_toggle_menu.setVisible(True)
        self.nav_container.setVisible(False)

        sidebar_layout.addStretch()
        main_layout.addWidget(sidebar_frame)

        # --- ZONE CENTRALE (QStackedWidget) ---
        content_frame = QFrame()
        content_frame.setStyleSheet(f"background-color: {Theme.BACKGROUND}; border: none;")
        content_layout = QVBoxLayout(content_frame)
        content_layout.setContentsMargins(20, 20, 20, 20)

        self.stacked_widget = QStackedWidget()
        
        # Instanciation de toutes les vues, y compris SettingsView
        self.dashboard_view = DashboardView(db_path=self.db_path)
        self.athletes_view = AthletesView(db_path=self.db_path)
        self.sessions_view = SessionsView(db_path=self.db_path)
        self.periodization_view = PeriodizationView(db_path=self.db_path)
        self.library_view = LibraryView(db_path=self.db_path)
        self.ai_media_view = AiMediaView(db_path=self.db_path)
        self.media_import_view = MediaImportView(db_path=self.db_path)
        self.avatar_view = AvatarView(db_path=self.db_path)
        self.analytics_view = AnalyticsView(db_path=self.db_path)
        self.gamification_view = GamificationView(db_path=self.db_path)
        self.practitioner_view = PractitionerSpaceView(db_path=self.db_path)
        self.admin_view = AdminView(db_path=self.db_path)
        self.settings_view = SettingsView(db_path=self.db_path)

        # Ajout ordonné dans le StackedWidget
        self.stacked_widget.addWidget(self.dashboard_view)     # 0
        self.stacked_widget.addWidget(self.athletes_view)      # 1
        self.stacked_widget.addWidget(self.sessions_view)      # 2
        self.stacked_widget.addWidget(self.periodization_view) # 3
        self.stacked_widget.addWidget(self.library_view)       # 4
        self.stacked_widget.addWidget(self.ai_media_view)      # 5
        self.stacked_widget.addWidget(self.media_import_view)  # 6
        self.stacked_widget.addWidget(self.avatar_view)        # 7
        self.stacked_widget.addWidget(self.analytics_view)     # 8
        self.stacked_widget.addWidget(self.gamification_view)  # 9
        self.stacked_widget.addWidget(self.practitioner_view)  # 10
        self.stacked_widget.addWidget(self.admin_view)         # 11
        self.stacked_widget.addWidget(self.settings_view)      # 12

        content_layout.addWidget(self.stacked_widget)
        main_layout.addWidget(content_frame, stretch=1)

        self.dashboard_view.navigate_requested.connect(self.handle_navigation_request)
        self.switch_view(0)

    def wheelEvent(self, event):
        delta = event.angleDelta().y()
        if delta == 0:
            return

        if self.scroll_throttle_timer.elapsed() < 350:
            event.accept()
            return
        
        self.scroll_throttle_timer.restart()

        current_idx = self.stacked_widget.currentIndex()
        total_views = self.stacked_widget.count()

        if delta < 0:
            next_idx = (current_idx + 1) % total_views
        else:
            next_idx = (current_idx - 1) % total_views

        self.switch_view(next_idx)
        event.accept()

    def show_navigation_menu(self):
        self.nav_container.setVisible(True)
        self.btn_toggle_menu.setVisible(False)

    def hide_navigation_menu(self):
        self.nav_container.setVisible(False)
        self.btn_toggle_menu.setVisible(True)

    def switch_view(self, index: int):
        if index < self.stacked_widget.count():
            self.stacked_widget.setCurrentIndex(index)
            for i, (btn, _) in enumerate(self.nav_buttons):
                if i == index:
                    btn.setStyleSheet(f"""
                        QPushButton {{
                            background-color: {Theme.PRIMARY};
                            color: {Theme.BACKGROUND};
                            text-align: left;
                            padding-left: 12px;
                            font-size: 13px;
                            font-weight: 700;
                            border-radius: 8px;
                            border: none;
                        }}
                    """)
                else:
                    btn.setStyleSheet(f"""
                        QPushButton {{
                            background-color: transparent;
                            color: {Theme.TEXT_MAIN};
                            text-align: left;
                            padding-left: 12px;
                            font-size: 13px;
                            font-weight: 600;
                            border-radius: 8px;
                            border: none;
                        }}
                        QPushButton:hover {{
                            background-color: {Theme.SURFACE};
                            color: {Theme.PRIMARY};
                        }}
                    """)

    def handle_navigation_request(self, target: str):
        mapping = {
            "sessions": 2,
            "athletes": 1,
            "periodization": 3,
            "media_import": 6,
            "admin": 11,
            "settings": 12
        }
        if target in mapping:
            self.switch_view(mapping[target])

    def handle_scheduler_notification(self, role: str, message: str):
        print(f"[{role} NOTIFICATION] {message}")
        if hasattr(self, "dashboard_view") and self.dashboard_view:
            self.dashboard_view.load_dashboard_data()

    def retranslate_ui(self):
        menu_text = i18n.t("menu_principal")
        if hasattr(self, "btn_toggle_menu"):
            self.btn_toggle_menu.setText(f"≡  {menu_text}")
        if hasattr(self, "lbl_menu_header"):
            self.lbl_menu_header.setText(menu_text)

        for btn, t_key in self.nav_buttons:
            btn.setText(i18n.t(t_key))