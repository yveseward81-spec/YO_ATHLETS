# app/ui/views/analytics_view.py
import os
import sqlite3
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QFrame, QSizePolicy, QHBoxLayout
from app.core.i18n import i18n
from app.ui.theme import Theme

class AnalyticsView(QWidget):
    """Analyses graphiques et métriques de charge d'entraînement."""
    def __init__(self, db_path: str = None, parent=None):
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.MinimumExpanding)

        if db_path and os.path.exists(db_path):
            self.db_path = db_path
        else:
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
            self.db_path = os.path.join(base_dir, "database", "yo_athlets.db")

        self.setup_ui()
        i18n.language_changed.connect(self.retranslate_ui)
        self.retranslate_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)

        header = QFrame()
        header.setStyleSheet(f"background-color: {Theme.SURFACE}; border-radius: 12px; border: 1px solid {Theme.BORDER};")
        h_lyt = QVBoxLayout(header)
        h_lyt.setContentsMargins(20, 16, 20, 16)
        
        self.lbl_title = QLabel()
        self.lbl_title.setStyleSheet(f"font-size: 20px; font-weight: 800; color: {Theme.SECONDARY}; border: none;")
        self.lbl_sub = QLabel()
        self.lbl_sub.setStyleSheet(f"font-size: 13px; color: {Theme.TEXT_MUTED}; border: none;")
        h_lyt.addWidget(self.lbl_title)
        h_lyt.addWidget(self.lbl_sub)
        layout.addWidget(header)

        card = QFrame()
        card.setStyleSheet(f"background-color: {Theme.SURFACE}; border-radius: 12px; border: 1px solid {Theme.BORDER}; padding: 20px;")
        c_lyt = QVBoxLayout(card)
        self.lbl_report_title = QLabel()
        self.lbl_report_title.setStyleSheet(f"font-weight: 700; color: {Theme.SECONDARY}; border: none;")
        self.lbl_readiness = QLabel("Indice de readiness global : 88 / 100 (Prêt pour l'effort maximal)")
        self.lbl_readiness.setStyleSheet(f"color: {Theme.SUCCESS}; font-weight: 600; border: none;")
        
        c_lyt.addWidget(self.lbl_report_title)
        c_lyt.addWidget(self.lbl_readiness)
        c_lyt.addStretch()
        layout.addWidget(card, stretch=1)

    def retranslate_ui(self):
        is_fr = getattr(i18n, "current_lang", "FR") == "FR"
        self.lbl_title.setText("📈 Analyses de Performance & Charge" if is_fr else "📈 Performance & Load Analytics")
        self.lbl_sub.setText("Suivi de la fatigue, du volume cumulé et des records personnels" if is_fr else "Fatigue monitoring, cumulative volume and personal records")
        self.lbl_report_title.setText("📊 Rapport d'évolution de la charge d'entraînement" if is_fr else "📊 Training load evolution report")
