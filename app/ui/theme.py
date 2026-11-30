# app/ui/theme.py
from PySide6.QtWidgets import QApplication

class Theme:
    """Charte graphique centralisée YO ATHLETS (Style Sombre Néon / Urban Street Workout)."""

    BACKGROUND = "#0A0F1D"
    SURFACE = "#161F33"
    BORDER = "#2A3854"

    PRIMARY = "#00F0FF"
    PRIMARY_HOVER = "#38BDF8"
    SECONDARY = "#F8FAFC"
    ACCENT_RED = "#FF0055"

    SUCCESS = "#10B981"
    SUCCESS_BG = "#064E3B"
    WARNING = "#F59E0B"
    DANGER = "#EF4444"
    DANGER_BG = "#451A03"

    TEXT_MAIN = "#F8FAFC"
    TEXT_MUTED = "#94A3B8"

    @classmethod
    def apply(cls, app: QApplication):
        qss = f"""
            QWidget {{
                background-color: {cls.BACKGROUND};
                color: {cls.TEXT_MAIN};
                font-family: 'Segoe UI', 'SF Pro Display', -apple-system, sans-serif;
            }}
            
            QFrame {{
                background-color: {cls.SURFACE};
                border-radius: 10px;
                border: 1px solid {cls.BORDER};
            }}
            
            QLabel {{
                background: transparent;
                color: {cls.TEXT_MAIN};
            }}
            
            /* BOUTONS PRINCIPAUX ET SECONDAIRES LISIBLES EN PERMANENCE */
            QPushButton {{
                background-color: {cls.PRIMARY};
                color: #0A0F1D;
                font-weight: 800;
                border-radius: 8px;
                padding: 8px 16px;
                border: none;
            }}
            QPushButton:hover {{
                background-color: {cls.PRIMARY_HOVER};
            }}
            
            /* Styles explicites pour boutons discrets/secondaires pour supprimer l'effet sombre/illisible */
            QPushButton#btn_quick_session, QPushButton#btn_start_or_view, QPushButton#btn_view_all_sessions {{
                background-color: {cls.SURFACE};
                color: {cls.PRIMARY};
                border: 1px solid {cls.PRIMARY};
                font-weight: 700;
            }}
            QPushButton#btn_quick_session:hover, QPushButton#btn_start_or_view:hover {{
                background-color: {cls.PRIMARY};
                color: #0A0F1D;
            }}
            
            QLineEdit, QComboBox, QTextEdit {{
                background-color: {cls.SURFACE};
                border: 1px solid {cls.BORDER};
                border-radius: 8px;
                padding: 8px 12px;
                color: {cls.TEXT_MAIN};
            }}
            QLineEdit:focus, QComboBox:focus, QTextEdit:focus {{
                border: 1px solid {cls.PRIMARY};
            }}
            
            QScrollBar:vertical {{
                border: none;
                background: {cls.BACKGROUND};
                width: 8px;
                border-radius: 4px;
            }}
            QScrollBar::handle:vertical {{
                background: {cls.BORDER};
                border-radius: 4px;
            }}
            QScrollBar::handle:vertical:hover {{
                background: {cls.PRIMARY};
            }}
        """
        app.setStyleSheet(qss)
