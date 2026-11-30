# app/ui/views/gamification_view.py
import os
import sqlite3
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QFrame, QTableWidget, QTableWidgetItem, QHeaderView, QSizePolicy
from app.core.i18n import i18n
from app.ui.theme import Theme

class GamificationView(QWidget):
    """Classement XP, Badges et Gamification des Athlètes."""
    def __init__(self, db_path: str = None, parent=None):
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.MinimumExpanding)
        self.db_path = db_path or "yo_athlets.db"
        self.setup_ui()
        self.load_leaderboard()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)

        header = QFrame()
        header.setStyleSheet(f"background-color: {Theme.SURFACE}; border-radius: 12px; border: 1px solid {Theme.BORDER};")
        h_lyt = QVBoxLayout(header)
        h_lyt.setContentsMargins(20, 16, 20, 16)
        
        lbl_title = QLabel("🏆 Gamification & Classement XP")
        lbl_title.setStyleSheet(f"font-size: 20px; font-weight: 800; color: {Theme.SECONDARY}; border: none;")
        lbl_sub = QLabel("Motivation des athlètes par points d'expérience et badges exclusifs")
        lbl_sub.setStyleSheet(f"font-size: 13px; color: {Theme.TEXT_MUTED}; border: none;")
        h_lyt.addWidget(lbl_title)
        h_lyt.addWidget(lbl_sub)
        layout.addWidget(header)

        table_card = QFrame()
        table_card.setStyleSheet(f"background-color: {Theme.SURFACE}; border-radius: 12px; border: 1px solid {Theme.BORDER};")
        t_lyt = QVBoxLayout(table_card)
        t_lyt.setContentsMargins(16, 16, 16, 16)

        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setStyleSheet(f"""
            QTableWidget {{ background-color: transparent; border: none; gridline-color: {Theme.BORDER}; color: {Theme.TEXT_MAIN}; }}
            QHeaderView::section {{ background-color: {Theme.BACKGROUND}; color: {Theme.TEXT_MUTED}; font-weight: 700; border: none; padding: 10px; }}
            QTableWidget::item {{ padding: 8px; border-bottom: 1px solid {Theme.BORDER}; }}
        """)
        t_lyt.addWidget(self.table)
        layout.addWidget(table_card, stretch=1)

    def load_leaderboard(self):
        if not os.path.exists(self.db_path):
            return
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT first_name, last_name, sport, xp_points FROM athletes ORDER BY xp_points DESC;")
            rows = cursor.fetchall()
            conn.close()

            self.table.setRowCount(0)
            for r_idx, r in enumerate(rows):
                self.table.insertRow(r_idx)
                self.table.setItem(r_idx, 0, QTableWidgetItem(f"#{r_idx + 1}"))
                self.table.setItem(r_idx, 1, QTableWidgetItem(f"{r[0]} {r[1]}"))
                self.table.setItem(r_idx, 2, QTableWidgetItem(str(r[2] or "-")))
                self.table.setItem(r_idx, 3, QTableWidgetItem(f"⚡ {r[3] or 0} XP"))
            self.table.setHorizontalHeaderLabels(["Rang", "Athlète", "Discipline", "Points XP"])
        except Exception as e:
            print(f"[GamificationView] Erreur : {e}")
