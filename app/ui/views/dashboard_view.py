# app/ui/views/dashboard_view.py
import sqlite3
import os
from datetime import datetime
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, 
    QFrame, QGridLayout, QComboBox, QScrollArea, QSizePolicy
)
from PySide6.QtCore import Qt, Signal, QTimer
from app.core.i18n import i18n
from app.ui.theme import Theme
from app.ui.dialogs.session_dialog import SessionDialog


class KPICard(QFrame):
    """Carte KPI interactive et cliquable avec effet de survol dynamique."""
    
    clicked = Signal()

    def __init__(self, accent_color: str, parent=None):
        super().__init__(parent)
        self.accent_color = accent_color
        self.setCursor(Qt.PointingHandCursor)
        self.update_style(is_hover=False)

    def update_style(self, is_hover: bool):
        bg_color = "#1E293B" if is_hover else Theme.SURFACE
        border_color = Theme.PRIMARY if is_hover else Theme.BORDER
        self.setStyleSheet(f"""
            QFrame {{
                background-color: {bg_color}; 
                border-radius: 12px; 
                border: 1px solid {border_color}; 
                border-top: 4px solid {self.accent_color};
                padding: 16px;
            }}
        """)

    def enterEvent(self, event):
        self.update_style(is_hover=True)
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.update_style(is_hover=False)
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)


class ActivityTimelineItem(QFrame):
    """Carte moderne pour un événement du journal d'activité (Timeline)."""

    def __init__(self, event_type, description, timestamp_str, status="Info", parent=None):
        super().__init__(parent)
        self.setStyleSheet(f"""
            QFrame {{
                background-color: {Theme.SURFACE};
                border: 1px solid {Theme.BORDER};
                border-radius: 8px;
            }}
            QFrame:hover {{
                background-color: {Theme.BACKGROUND};
                border-color: #CBD5E1;
            }}
        """)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(12)

        status_colors = {
            "Info": Theme.PRIMARY,
            "Exécutée": Theme.SUCCESS,
            "Terminée": Theme.SUCCESS,
            "Completed": Theme.SUCCESS,
            "Non Exécutée": Theme.DANGER,
            "Cancelled": Theme.DANGER,
            "Planifiée": Theme.WARNING,
            "Scheduled": Theme.WARNING
        }
        color = status_colors.get(status, Theme.PRIMARY)

        dot = QLabel("●")
        dot.setStyleSheet(f"color: {color}; font-size: 14px; border: none; background: transparent;")
        layout.addWidget(dot)

        info_layout = QVBoxLayout()
        info_layout.setSpacing(2)

        lbl_desc = QLabel(description)
        lbl_desc.setStyleSheet(f"font-weight: 600; color: {Theme.SECONDARY}; font-size: 13px; border: none; background: transparent;")

        formatted_date = timestamp_str
        try:
            if " " in timestamp_str:
                dt = datetime.strptime(timestamp_str, "%Y-%m-%d %H:%M:%S")
            else:
                dt = datetime.strptime(timestamp_str, "%Y-%m-%d")
            
            jours = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
            mois = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
            
            jour_nom = jours[dt.weekday()]
            mois_nom = mois[dt.month - 1]
            
            if " " in timestamp_str:
                formatted_date = f"{jour_nom} {dt.day} {mois_nom} {dt.year} à {dt.strftime('%H:%M')}"
            else:
                formatted_date = f"{jour_nom} {dt.day} {mois_nom} {dt.year}"
        except Exception:
            pass

        lbl_time = QLabel(f"{event_type} • {formatted_date}")
        lbl_time.setStyleSheet(f"color: {Theme.TEXT_MUTED}; font-size: 11px; border: none; background: transparent;")

        info_layout.addWidget(lbl_desc)
        info_layout.addWidget(lbl_time)
        layout.addLayout(info_layout, stretch=1)

        badge = QLabel(status.upper())
        badge.setStyleSheet(f"""
            QLabel {{
                background-color: {Theme.BACKGROUND};
                color: {color};
                font-weight: 700;
                font-size: 11px;
                padding: 4px 10px;
                border-radius: 6px;
                border: 1px solid {Theme.BORDER};
            }}
        """)
        layout.addWidget(badge)


class DashboardView(QWidget):
    """Vue principale Dashboard centralisé (Admin & Coach) avec KPIs dynamiques, interactifs & Journal d'Audit."""

    navigate_requested = Signal(str)
    athlete_selected = Signal(int)

    def __init__(self, db_path: str = None, parent=None):
        super().__init__(parent)

        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.MinimumExpanding)

        if db_path and os.path.exists(db_path):
            self.db_path = db_path
        else:
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
            self.db_path = os.path.join(base_dir, "database", "yo_athlets.db")

        self.selected_athlete_id = None
        self.next_session_datetime = None

        self.setup_ui()
        self.load_athletes_filter()
        self.load_dashboard_data()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_countdown)
        self.timer.start(1000)

        i18n.language_changed.connect(self.retranslate_ui)
        self.retranslate_ui()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(16)

        # 1. HEADER DU DASHBOARD
        header_card = QFrame()
        header_card.setStyleSheet(f"background-color: {Theme.SURFACE}; border-radius: 12px; border: 1px solid {Theme.BORDER};")
        header_lyt = QHBoxLayout(header_card)
        header_lyt.setContentsMargins(20, 16, 20, 16)

        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        self.lbl_title = QLabel()
        self.lbl_title.setStyleSheet(f"font-size: 20px; font-weight: 800; color: {Theme.SECONDARY}; border: none; background: transparent;")
        self.lbl_subtitle = QLabel()
        self.lbl_subtitle.setStyleSheet(f"font-size: 13px; color: {Theme.TEXT_MUTED}; border: none; background: transparent;")
        title_box.addWidget(self.lbl_title)
        title_box.addWidget(self.lbl_subtitle)

        header_lyt.addLayout(title_box)
        header_lyt.addStretch()

        self.combo_filter_athlete = QComboBox()
        self.combo_filter_athlete.setStyleSheet(f"""
            QComboBox {{
                background-color: {Theme.BACKGROUND}; border: 1px solid {Theme.BORDER};
                border-radius: 8px; padding: 8px 12px; font-size: 13px; color: {Theme.SECONDARY}; font-weight: 600;
                min-width: 180px;
            }}
            QComboBox:focus {{ border: 1px solid {Theme.PRIMARY}; background-color: {Theme.SURFACE}; }}
        """)
        self.combo_filter_athlete.currentIndexChanged.connect(self.on_athlete_filter_changed)
        header_lyt.addWidget(self.combo_filter_athlete)

        self.btn_quick_session = QPushButton()
        self.btn_quick_session.setCursor(Qt.PointingHandCursor)
        self.btn_quick_session.setStyleSheet(f"""
            QPushButton {{
                background-color: {Theme.PRIMARY};
                color: {Theme.BACKGROUND};
                font-weight: 800;
                border-radius: 8px;
                padding: 8px 16px;
                border: none;
            }}
            QPushButton:hover {{
                background-color: {Theme.PRIMARY_HOVER};
            }}
        """)
        self.btn_quick_session.clicked.connect(self.open_add_session_dialog)
        header_lyt.addWidget(self.btn_quick_session)

        main_layout.addWidget(header_card)

        # 2. CARTES KPI INTERACTIVES ET DYNAMIQUES
        kpi_grid = QGridLayout()
        kpi_grid.setSpacing(12)

        # KPI 1 : SÉANCES EXÉCUTÉES (Cliquable -> Redirige vers sessions)
        self.card_kpi1 = KPICard(Theme.SUCCESS)
        self.card_kpi1.clicked.connect(lambda: self.navigate_requested.emit("sessions"))
        lyt1 = QVBoxLayout(self.card_kpi1)
        lyt1.setContentsMargins(0, 0, 0, 0)
        lyt1.setSpacing(4)
        self.lbl_kpi1_val = QLabel("0")
        self.lbl_kpi1_val.setStyleSheet(f"font-size: 26px; font-weight: 800; color: {Theme.SUCCESS}; background: transparent; border: none;")
        self.lbl_kpi1_title = QLabel()
        self.lbl_kpi1_title.setStyleSheet(f"color: {Theme.TEXT_MUTED}; font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.5px; background: transparent; border: none;")
        lyt1.addWidget(self.lbl_kpi1_val)
        lyt1.addWidget(self.lbl_kpi1_title)
        kpi_grid.addWidget(self.card_kpi1, 0, 0)

        # KPI 2 : SÉANCES NON EXÉCUTÉES (Cliquable -> Redirige vers sessions)
        self.card_kpi2 = KPICard(Theme.DANGER)
        self.card_kpi2.clicked.connect(lambda: self.navigate_requested.emit("sessions"))
        lyt2 = QVBoxLayout(self.card_kpi2)
        lyt2.setContentsMargins(0, 0, 0, 0)
        lyt2.setSpacing(4)
        self.lbl_kpi2_val = QLabel("0")
        self.lbl_kpi2_val.setStyleSheet(f"font-size: 26px; font-weight: 800; color: {Theme.DANGER}; background: transparent; border: none;")
        self.lbl_kpi2_title = QLabel()
        self.lbl_kpi2_title.setStyleSheet(f"color: {Theme.TEXT_MUTED}; font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.5px; background: transparent; border: none;")
        lyt2.addWidget(self.lbl_kpi2_val)
        lyt2.addWidget(self.lbl_kpi2_title)
        kpi_grid.addWidget(self.card_kpi2, 0, 1)

        # KPI 3 : PROCHAINE SÉANCE (Cliquable -> Redirige vers sessions)
        self.card_kpi3 = KPICard(Theme.PRIMARY)
        self.card_kpi3.clicked.connect(lambda: self.navigate_requested.emit("sessions"))
        lyt3 = QVBoxLayout(self.card_kpi3)
        lyt3.setContentsMargins(0, 0, 0, 0)
        lyt3.setSpacing(4)
        self.lbl_kpi3_val = QLabel("00:00:00")
        self.lbl_kpi3_val.setStyleSheet(f"font-size: 24px; font-weight: 800; color: {Theme.PRIMARY}; background: transparent; border: none;")
        self.lbl_kpi3_title = QLabel()
        self.lbl_kpi3_title.setStyleSheet(f"color: {Theme.TEXT_MUTED}; font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.5px; background: transparent; border: none;")
        lyt3.addWidget(self.lbl_kpi3_val)
        lyt3.addWidget(self.lbl_kpi3_title)
        kpi_grid.addWidget(self.card_kpi3, 0, 2)

        # KPI 4 : ATHLÈTES ACTIFS (Cliquable -> Redirige vers athlètes)
        self.card_kpi4 = KPICard("#9333EA")
        self.card_kpi4.clicked.connect(lambda: self.navigate_requested.emit("athletes"))
        lyt4 = QVBoxLayout(self.card_kpi4)
        lyt4.setContentsMargins(0, 0, 0, 0)
        lyt4.setSpacing(4)
        self.lbl_kpi4_val = QLabel("0")
        self.lbl_kpi4_val.setStyleSheet(f"font-size: 26px; font-weight: 800; color: {Theme.SECONDARY}; background: transparent; border: none;")
        self.lbl_kpi4_title = QLabel()
        self.lbl_kpi4_title.setStyleSheet(f"color: {Theme.TEXT_MUTED}; font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.5px; background: transparent; border: none;")
        lyt4.addWidget(self.lbl_kpi4_val)
        lyt4.addWidget(self.lbl_kpi4_title)
        kpi_grid.addWidget(self.card_kpi4, 0, 3)

        main_layout.addLayout(kpi_grid)

        # 3. SECTION SÉANCE DU JOUR & EN COURS
        self.current_session_card = QFrame()
        self.current_session_card.setStyleSheet(f"background-color: {Theme.SURFACE}; border-radius: 12px; border: 1px solid {Theme.BORDER}; padding: 16px;")
        curr_session_lyt = QVBoxLayout(self.current_session_card)
        curr_session_lyt.setSpacing(10)

        cs_header = QHBoxLayout()
        self.lbl_cs_title = QLabel("Planning & Séance du Jour")
        self.lbl_cs_title.setStyleSheet(f"font-size: 16px; font-weight: 800; color: {Theme.SECONDARY}; border: none; background: transparent;")
        
        self.lbl_cs_status_badge = QLabel("SÉANCE EN COURS")
        self.lbl_cs_status_badge.setStyleSheet(f"""
            background-color: #EFF6FF; color: {Theme.PRIMARY}; font-weight: 800; 
            font-size: 11px; padding: 6px 12px; border-radius: 20px; border: 1px solid #BFDBFE;
        """)
        cs_header.addWidget(self.lbl_cs_title)
        cs_header.addStretch()
        cs_header.addWidget(self.lbl_cs_status_badge)
        curr_session_lyt.addLayout(cs_header)

        cs_body = QHBoxLayout()
        cs_body.setContentsMargins(4, 4, 4, 4)

        cs_info_box = QVBoxLayout()
        cs_info_box.setSpacing(4)

        self.lbl_cs_athlete = QLabel("Pratiquant : Non planifié")
        self.lbl_cs_athlete.setStyleSheet(f"font-size: 14px; font-weight: 700; color: {Theme.TEXT_MAIN}; border: none; background: transparent;")

        self.lbl_cs_session_name = QLabel("Séance : Aucune séance planifiée")
        self.lbl_cs_session_name.setStyleSheet("font-size: 13px; color: #475569; border: none; background: transparent;")

        self.lbl_cs_time_info = QLabel("Horaire : --:--")
        self.lbl_cs_time_info.setStyleSheet(f"font-size: 12px; color: {Theme.TEXT_MUTED}; border: none; background: transparent;")

        cs_info_box.addWidget(self.lbl_cs_athlete)
        cs_info_box.addWidget(self.lbl_cs_session_name)
        cs_info_box.addWidget(self.lbl_cs_time_info)

        cs_body.addLayout(cs_info_box, stretch=1)

        self.btn_start_or_view = QPushButton("Gérer la séance →")
        self.btn_start_or_view.setStyleSheet(f"""
            QPushButton {{
                background-color: {Theme.BACKGROUND}; border: 1px solid {Theme.BORDER}; color: #334155;
                font-weight: 700; padding: 8px 16px; border-radius: 8px; font-size: 12px;
            }}
            QPushButton:hover {{ background-color: #E2E8F0; }}
        """)
        self.btn_start_or_view.setCursor(Qt.PointingHandCursor)
        self.btn_start_or_view.clicked.connect(lambda: self.navigate_requested.emit("sessions"))
        cs_body.addWidget(self.btn_start_or_view, alignment=Qt.AlignVCenter)

        curr_session_lyt.addLayout(cs_body)
        main_layout.addWidget(self.current_session_card)

        # 4. JOURNAL D'AUDITING & ACTIVITÉS RÉCENTES
        audit_card = QFrame()
        audit_card.setStyleSheet(f"background-color: {Theme.SURFACE}; border-radius: 12px; border: 1px solid {Theme.BORDER};")
        audit_lyt = QVBoxLayout(audit_card)
        audit_lyt.setContentsMargins(20, 16, 20, 16)

        audit_header_lyt = QHBoxLayout()
        self.lbl_recent_sessions = QLabel()
        self.lbl_recent_sessions.setStyleSheet(f"font-size: 15px; font-weight: 700; color: {Theme.SECONDARY}; border: none; background: transparent;")
        self.btn_view_all_sessions = QPushButton()
        self.btn_view_all_sessions.setStyleSheet(f"background-color: transparent; color: {Theme.PRIMARY}; font-weight: 600; border: none; font-size: 13px;")
        self.btn_view_all_sessions.setCursor(Qt.PointingHandCursor)
        self.btn_view_all_sessions.clicked.connect(lambda: self.navigate_requested.emit("sessions"))

        audit_header_lyt.addWidget(self.lbl_recent_sessions)
        audit_header_lyt.addStretch()
        audit_header_lyt.addWidget(self.btn_view_all_sessions)
        audit_lyt.addLayout(audit_header_lyt)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setStyleSheet("QScrollArea { border: none; background: transparent; }")

        self.timeline_container = QWidget()
        self.timeline_container.setStyleSheet("background: transparent;")
        self.timeline_layout = QVBoxLayout(self.timeline_container)
        self.timeline_layout.setContentsMargins(0, 8, 0, 0)
        self.timeline_layout.setSpacing(8)

        scroll_area.setWidget(self.timeline_container)
        audit_lyt.addWidget(scroll_area)

        main_layout.addWidget(audit_card, stretch=1)

    def open_add_session_dialog(self):
        """Ouvre dynamiquement le dialogue de planification de séance et actualise le dashboard à la fermeture."""
        dialog = SessionDialog(db_path=self.db_path, parent=self)
        if dialog.exec():
            self.load_dashboard_data()

    def update_countdown(self):
        if not self.next_session_datetime:
            self.lbl_kpi3_val.setText("Aucune")
            return
        
        now = datetime.now()
        diff = self.next_session_datetime - now
        
        if diff.total_seconds() <= 0:
            self.lbl_kpi3_val.setText("En cours")
        else:
            hours, remainder = divmod(int(diff.total_seconds()), 3600)
            minutes, seconds = divmod(remainder, 60)
            self.lbl_kpi3_val.setText(f"{hours:02d}:{minutes:02d}:{seconds:02d}")

    def load_athletes_filter(self):
        if not os.path.exists(self.db_path):
            return
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT id, first_name, last_name FROM athletes ORDER BY last_name ASC;")
            athletes = cursor.fetchall()
            conn.close()

            self.combo_filter_athlete.blockSignals(True)
            self.combo_filter_athlete.clear()
            is_fr = getattr(i18n, "current_lang", "FR") == "FR"
            self.combo_filter_athlete.addItem("Tous les athlètes" if is_fr else "All Athletes", None)

            for ath_id, first_name, last_name in athletes:
                self.combo_filter_athlete.addItem(f"{first_name} {last_name}", ath_id)
            self.combo_filter_athlete.blockSignals(False)

        except Exception as e:
            print(f"[DashboardView] Erreur chargement filtre athlètes : {e}")

    def on_athlete_filter_changed(self):
        self.selected_athlete_id = self.combo_filter_athlete.currentData()
        if self.selected_athlete_id:
            self.athlete_selected.emit(self.selected_athlete_id)
        self.load_dashboard_data()

    def retranslate_ui(self):
        is_fr = getattr(i18n, "current_lang", "FR") == "FR"

        self.lbl_title.setText("Tableau de Bord" if is_fr else "Dashboard")
        self.lbl_subtitle.setText("Indicateurs visuels et traçabilité globale d'auditing" if is_fr else "Visual KPIs and audit tracking")
        self.btn_quick_session.setText("+ Planifier une séance" if is_fr else "+ Schedule Session")

        self.lbl_kpi1_title.setText("Séances Exécutées" if is_fr else "Executed Sessions")
        self.lbl_kpi2_title.setText("Séances Non Exécutées" if is_fr else "Missed Sessions")
        self.lbl_kpi3_title.setText("Prochaine Séance (HH:MM:SS)" if is_fr else "Next Session (HH:MM:SS)")
        self.lbl_kpi4_title.setText("Athlètes Actifs" if is_fr else "Active Athletes")

        self.lbl_recent_sessions.setText("Journal d'Auditing & Activités Récentes" if is_fr else "Audit Log & Recent Activity")
        self.btn_view_all_sessions.setText("Voir tout →" if is_fr else "View All →")
        self.lbl_cs_title.setText("Planning & Séance du Jour" if is_fr else "Today's Schedule & Session")

        self.load_athletes_filter()
        self.load_dashboard_data()

    def load_dashboard_data(self):
        if not os.path.exists(self.db_path):
            return

        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS audit_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_type TEXT,
                    description TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );
            """)

            if self.selected_athlete_id:
                cursor.execute("SELECT COUNT(*) FROM sessions WHERE athlete_id = ? AND status IN ('Exécutée', 'Terminée', 'Completed');", (self.selected_athlete_id,))
            else:
                cursor.execute("SELECT COUNT(*) FROM sessions WHERE status IN ('Exécutée', 'Terminée', 'Completed');")
            done_count = cursor.fetchone()[0] or 0
            self.lbl_kpi1_val.setText(str(done_count))

            if self.selected_athlete_id:
                cursor.execute("SELECT COUNT(*) FROM sessions WHERE athlete_id = ? AND status IN ('Non Exécutée', 'Annulée', 'Cancelled');", (self.selected_athlete_id,))
            else:
                cursor.execute("SELECT COUNT(*) FROM sessions WHERE status IN ('Non Exécutée', 'Annulée', 'Cancelled');")
            missed_count = cursor.fetchone()[0] or 0
            self.lbl_kpi2_val.setText(str(missed_count))

            now_dt = datetime.now()
            today_str = now_dt.strftime("%Y-%m-%d")

            query_session = """
                SELECT s.title, COALESCE(s.athlete_name, a.first_name || ' ' || a.last_name, 'Inconnu'), 
                       s.session_date, s.duration, s.status 
                FROM sessions s 
                LEFT JOIN athletes a ON s.athlete_id = a.id
            """
            params = []
            if self.selected_athlete_id:
                query_session += " WHERE s.athlete_id = ? AND s.session_date >= ?"
                params.extend([self.selected_athlete_id, today_str])
            else:
                query_session += " WHERE s.session_date >= ?"
                params.append(today_str)

            query_session += " ORDER BY s.session_date ASC LIMIT 1;"
            cursor.execute(query_session, tuple(params))
            next_session = cursor.fetchone()

            is_fr = getattr(i18n, "current_lang", "FR") == "FR"

            if next_session:
                title, athlete_name, s_date_str, duration, status = next_session
                
                try:
                    full_date_str = str(s_date_str)
                    if len(full_date_str) == 10:
                        full_date_str += " 09:00:00"
                    self.next_session_datetime = datetime.strptime(full_date_str, "%Y-%m-%d %H:%M:%S")
                except Exception:
                    self.next_session_datetime = None

                formatted_s_date = str(s_date_str)
                try:
                    dt_s = datetime.strptime(full_date_str, "%Y-%m-%d %H:%M:%S")
                    jours = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
                    mois = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
                    formatted_s_date = f"{jours[dt_s.weekday()]} {dt_s.day} {mois[dt_s.month - 1]} à {dt_s.strftime('%H:%M')}"
                except Exception:
                    pass

                self.lbl_cs_athlete.setText(f"Pratiquant : {athlete_name}")
                self.lbl_cs_session_name.setText(f"Séance : {title}")
                self.lbl_cs_time_info.setText(f"Date & Horaire : {formatted_s_date}  •  Durée : {duration or 'N/A'}")

                if str(s_date_str).startswith(today_str):
                    self.lbl_cs_status_badge.setText("🔴 EN COURS / DU JOUR" if is_fr else "🔴 TODAY'S SESSION")
                    self.lbl_cs_status_badge.setStyleSheet(f"background-color: {Theme.DANGER_BG}; color: {Theme.DANGER}; font-weight: 800; font-size: 11px; padding: 6px 12px; border-radius: 20px; border: 1px solid #FCA5A5;")
                else:
                    self.lbl_cs_status_badge.setText("⏳ PROCHAINE SÉANCE" if is_fr else "⏳ UPCOMING SESSION")
                    self.lbl_cs_status_badge.setStyleSheet(f"background-color: #EFF6FF; color: {Theme.PRIMARY}; font-weight: 800; font-size: 11px; padding: 6px 12px; border-radius: 20px; border: 1px solid #BFDBFE;")
            else:
                self.next_session_datetime = None
                self.lbl_cs_athlete.setText("Pratiquant : Aucun entraînement prévu" if is_fr else "Athlete: No upcoming workout")
                self.lbl_cs_session_name.setText("Séance : Planning vide" if is_fr else "Session: Empty schedule")
                self.lbl_cs_time_info.setText("Horaire : --" if is_fr else "Time: --")
                self.lbl_cs_status_badge.setText("AUCUNE SÉANCE" if is_fr else "NO SESSION")
                self.lbl_cs_status_badge.setStyleSheet(f"background-color: {Theme.BACKGROUND}; color: {Theme.TEXT_MUTED}; font-weight: 700; font-size: 11px; padding: 6px 12px; border-radius: 20px; border: 1px solid #CBD5E1;")

            self.update_countdown()

            if self.selected_athlete_id:
                self.lbl_kpi4_val.setText("1")
            else:
                cursor.execute("SELECT COUNT(*) FROM athletes;")
                self.lbl_kpi4_val.setText(str(cursor.fetchone()[0] or 0))

            while self.timeline_layout.count():
                child = self.timeline_layout.takeAt(0)
                if child.widget():
                    child.widget().deleteLater()

            cursor.execute("SELECT event_type, description, created_at FROM audit_logs ORDER BY id DESC LIMIT 8;")
            audit_records = cursor.fetchall()

            if audit_records:
                for e_type, desc, created_at in audit_records:
                    item = ActivityTimelineItem(str(e_type or "EVENT"), str(desc or "-"), str(created_at or ""), "Info")
                    self.timeline_layout.addWidget(item)
            else:
                cursor.execute("""
                    SELECT s.title, COALESCE(s.athlete_name, a.first_name || ' ' || a.last_name, 'Inconnu'), s.session_date, s.status 
                    FROM sessions s 
                    LEFT JOIN athletes a ON s.athlete_id = a.id
                    ORDER BY s.id DESC LIMIT 8;
                """)
                sessions = cursor.fetchall()
                for title, ath, s_date, status in sessions:
                    item = ActivityTimelineItem("SÉANCE", f"{title} ({ath})", str(s_date or ""), str(status or "Planifiée"))
                    self.timeline_layout.addWidget(item)

            conn.close()

        except Exception as e:
            print(f"[DashboardView] Erreur SQLite : {e}")