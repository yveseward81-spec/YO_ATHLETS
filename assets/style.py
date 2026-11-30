# assets/style.py
import os
from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import QApplication

ASSETS_DIR = os.path.dirname(os.path.abspath(__file__))
LOGO_PNG_PATH = os.path.join(ASSETS_DIR, "logo.png")
LOGO_ICO_PATH = os.path.join(ASSETS_DIR, "logo.ico")

COLORS = {
    "bg": "#0B1220",
    "bg_card": "#161F33",
    "bg_card_hover": "#1E2942",
    "primary": "#00E5FF",
    "primary_hover": "#38BDF8",
    "text": "#F8FAFC",
    "text_muted": "#94A3B8",
    "border": "#2A3854",
    "success": "#10B981",
    "error": "#EF4444",
}


def _resolve_logo_file() -> str:
    if os.path.exists(LOGO_PNG_PATH):
        return LOGO_PNG_PATH
    if os.path.exists(LOGO_ICO_PATH):
        return LOGO_ICO_PATH
    return ""


def get_logo_pixmap(size: int = 38) -> QPixmap:
    path = _resolve_logo_file()
    if not path:
        return QPixmap()
    pixmap = QPixmap(path)
    if pixmap.isNull():
        return QPixmap()
    return pixmap.scaled(
        size,
        size,
        Qt.KeepAspectRatio,
        Qt.SmoothTransformation,
    )


def get_app_icon() -> QIcon:
    path = _resolve_logo_file()
    if path:
        return QIcon(path)
    return QIcon()


def apply_global_style(app: QApplication):
    icon = get_app_icon()
    if not icon.isNull():
        app.setWindowIcon(icon)

    app.setStyleSheet(f"""
        QWidget {{
            background-color: {COLORS['bg']};
            color: {COLORS['text']};
            font-family: 'Inter', 'Segoe UI', sans-serif;
        }}
        QListWidget {{
            background: {COLORS['bg_card']};
            border-radius: 8px;
            border: 1px solid {COLORS['border']};
        }}
    """)