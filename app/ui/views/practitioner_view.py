# app/ui/views/practitioner_view.py
import os
import sqlite3
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, 
    QTableWidget, QTableWidgetItem, QHeaderView, QPushButton, QMessageBox, QSizePolicy
)
from app.core.i18n import i18n
from app.ui.theme import Theme
from app.models.athlete_model import get_active_cycle, get_or_create_athlete, complete_session as model_complete, assign_cycle_to_athlete, init_db_v1

class PractitionerSpaceView(QWidget):
    """Espace Pratiquant / VIP unifié : Suivi personnel, performances, gamification (XP) et validation de séances."""

    def __init__(self, db_path: str = None, athlete_id: int = 1, user_email: str = "eleve@test.com", parent=None):
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.MinimumExpanding)

        self.athlete_id = athlete_id
        self.user_email = user_email

        if db_path and os.path.exists(db_path):
            self.db_path = db_path
        else:
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
            self.db_path = os.path.join(base_dir, "database", "yo_athlets.db")

        # Initialisation sécurisée de l'environnement de données élève si besoin
        try:
            init_db_v1()
            get_or_create_athlete(self.user_email)
        except Exception:
            pass

        self.setup_ui()
        self.load_data()

        i18n.language_changed.connect(self.retranslate_ui)
        self.retranslate_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)

        # 1. En-tête de l'espace VIP / Pratiquant
        header = QFrame()
        header.setStyleSheet(f"background-color: {Theme.SURFACE}; border-radius: 12px; border: 1px solid {Theme.BORDER};")
        h_lyt = QHBoxLayout(header)
        h_lyt.setContentsMargins(20, 16, 20, 16)
        
        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        self.lbl_title = QLabel()
        self.lbl_title.setStyleSheet(f"font-size: 20px; font-weight: 800; color: {Theme.SECONDARY}; border: none;")
        self.lbl_sub = QLabel()
        self.lbl_sub.setStyleSheet(f"font-size: 13px; color: {Theme.TEXT_MUTED}; border: none;")
        title_box.addWidget(self.lbl_title)
        title_box.addWidget(self.lbl_sub)
        h_lyt.addLayout(title_box)
        h_lyt.addStretch()

        # Badge XP et Niveau interactif
        self.badge_xp = QLabel("⚡ XP: 0 | Niveau: 1")
        self.badge_xp.setStyleSheet(f"""
            background-color: rgba(0, 240, 255, 0.1); 
            color: {Theme.PRIMARY}; 
            font-weight: 800; 
            font-size: 14px; 
            padding: 8px 16px; 
            border-radius: 8px; 
            border: 1px solid {Theme.PRIMARY};
        """)
        h_lyt.addWidget(self.badge_xp)
        layout.addWidget(header)

        # 2. Carte de gamification / Validation de la séance active (fusion EleveView)
        action_card = QFrame()
        action_card.setStyleSheet(f"background-color: {Theme.SURFACE}; border-radius: 12px; border: 1px solid {Theme.BORDER};")
        act_lyt = QVBoxLayout(action_card)
        act_lyt.setContentsMargins(20, 16, 20, 16)
        act_lyt.setSpacing(10)

        self.label_cycle = QLabel("Chargement du cycle...")
        self.label_cycle.setStyleSheet(f"font-size: 15px; font-weight: 700; color: {Theme.SECONDARY}; border: none;")
        act_lyt.addWidget(self.label_cycle)

        self.btn_complete = QPushButton()
        self.btn_complete.setCursor(Qt.PointingHandCursor)
        self.btn_complete.setStyleSheet(f"""
            QPushButton {{
                background-color: {Theme.SUCCESS};
                color: {Theme.SECONDARY};
                font-weight: 800;
                font-size: 14px;
                padding: 12px;
                border-radius: 8px;
                border: none;
            }}
            QPushButton:hover {{
                background-color: #059669;
            }}
        """)
        self.btn_complete.clicked.connect(self.complete_session)
        act_lyt.addWidget(self.btn_complete)

        layout.addWidget(action_card)

        # 3. Tableau de suivi des séances assignées
        table_card = QFrame()
        table_card.setStyleSheet(f"background-color: {Theme.SURFACE}; border-radius: 12px; border: 1px solid {Theme.BORDER};")
        t_lyt = QVBoxLayout(table_card)
        t_lyt.setContentsMargins(16, 16, 16, 16)

        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setStyleSheet(f"""
            QTableWidget {{ 
                background-color: transparent; 
                border: none; 
                gridline-color: {Theme.BORDER}; 
                color: {Theme.TEXT_MAIN}; 
            }}
            QHeaderView::section {{ 
                background-color: {Theme.BACKGROUND}; 
                color: {Theme.TEXT_MUTED}; 
                font-weight: 700; 
                border: none; 
                padding: 10px; 
            }}
            QTableWidget::item {{ 
                padding: 8px; 
                border-bottom: 1px solid {Theme.BORDER}; 
            }}
        """)
        t_lyt.addWidget(self.table)
        layout.addWidget(table_card, stretch=1)

    def load_data(self):
        if not os.path.exists(self.db_path):
            return
        try:
            # Synchronisation des données d'entraînement et de gamification
            try:
                a = get_active_cycle(self.user_email)
                if a:
                    is_fr = getattr(i18n, "current_lang", "FR") == "FR"
                    cycle_text = f"Ton Cycle : {a.get('cycle_name','Cycle Premium')} actif" if is_fr else f"Your Cycle: {a.get('cycle_name','Cycle Premium')} active"
                    self.label_cycle.setText(cycle_text)
                else:
                    assign_cycle_to_athlete(self.user_email, "premium_01", "Cycle Premium")
                    self.label_cycle.setText("Ton Cycle : Cycle Premium actif (auto-assigné)")
            except Exception:
                self.label_cycle.setText("Cycle d'entraînement actif")

            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            # Récupération XP / Niveau depuis la table athletes ou users
            cursor.execute("SELECT xp_points FROM athletes WHERE id = ?;", (self.athlete_id,))
            ath = cursor.fetchone()
            xp_val = ath['xp_points'] if ath and 'xp_points' in ath.keys() else 0
            
            # Tente de récupérer l'XP spécifique de la table legacy si besoin
            try:
                cursor.execute("SELECT xp, level FROM athletes WHERE email = ?;", (self.user_email,))
                r_eleve = cursor.fetchone()
                if r_eleve:
                    xp_val = r_eleve['xp'] if 'xp' in r_eleve.keys() else xp_val
                    lvl_val = r_eleve['level'] if 'level' in r_eleve.keys() else 1
                    self.badge_xp.setText(f"⚡ XP: {xp_val} | Niveau: {lvl_val}")
                else:
                    self.badge_xp.setText(f"⚡ {xp_val} XP")
            except Exception:
                self.badge_xp.setText(f"⚡ {xp_val} XP")

            # Chargement des séances associées
            cursor.execute("SELECT title, session_date, duration, status FROM sessions WHERE athlete_id = ?;", (self.athlete_id,))
            rows = cursor.fetchall()
            conn.close()

            self.table.setRowCount(0)
            for r_idx, r in enumerate(rows):
                self.table.insertRow(r_idx)
                self.table.setItem(r_idx, 0, QTableWidgetItem(str(r['title'])))
                self.table.setItem(r_idx, 1, QTableWidgetItem(str(r['session_date'] or "-")))
                self.table.setItem(r_idx, 2, QTableWidgetItem(f"{r['duration'] or 0} min"))
                self.table.setItem(r_idx, 3, QTableWidgetItem(str(r['status'] or "Planifiée")))
            
            is_fr = getattr(i18n, "current_lang", "FR") == "FR"
            headers = ["Titre de la Séance", "Date", "Durée", "Statut"] if is_fr else ["Session Title", "Date", "Duration", "Status"]
            self.table.setHorizontalHeaderLabels(headers)
        except Exception as e:
            print(f"[PractitionerSpaceView] Erreur de chargement : {e}")

    def complete_session(self):
        """Action de validation de fin de séance rapportant des points d'XP (hérité d'EleveView)."""
        try:
            init_db_v1()
            get_or_create_athlete(self.user_email)
            a = get_active_cycle(self.user_email)
            cid = a['cycle_id'] if a else "premium_01"
            if not a:
                assign_cycle_to_athlete(self.user_email, cid, "Cycle Premium")
            
            r = model_complete(self.user_email, cid)
            if r.get("success"):
                QMessageBox.information(
                    self, 
                    "Bravo !" if getattr(i18n, "current_lang", "FR") == "FR" else "Well done!",
                    f"Séance validée +50 XP ! Total {r.get('xp', 0)} XP - Niveau {r.get('level', 1)}"
                )
                self.load_data()
            else:
                QMessageBox.critical(self, "Erreur DB", str(r.get('error')))
        except Exception as e:
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self, "Erreur", str(e))

    def retranslate_ui(self):
        is_fr = getattr(i18n, "current_lang", "FR") == "FR"
        self.lbl_title.setText("🚀 Espace Pratiquant / VIP" if is_fr else "🚀 Practitioner / VIP Space")
        self.lbl_sub.setText("Suivi de vos performances, cycles et séances personnelles" if is_fr else "Tracking your performances, cycles and personal sessions")
        self.btn_complete.setText("VALIDER & TERMINER LA SÉANCE (+50 XP)" if is_fr else "VALIDATE & COMPLETE SESSION (+50 XP)")
        self.load_data()