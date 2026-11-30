# app/ui/views/periodization_view.py
import sqlite3
import os
from datetime import datetime
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, 
    QFrame, QTableWidget, QTableWidgetItem, QHeaderView, 
    QLineEdit, QComboBox, QTextEdit, QScrollArea, QMessageBox, QDateEdit, QSpinBox
)
from PySide6.QtCore import Qt, QDate
from app.core.i18n import i18n
from app.ui.theme import Theme
from app.core.program_service import assign_program, create_program


class PeriodizationView(QWidget):
    """Module de Périodisation et Cycles d'Entraînement (Macrocycles / Microcycles) connecté au program_service."""

    def __init__(self, db_path: str = None, parent=None):
        super().__init__(parent)
        
        if db_path and os.path.exists(db_path):
            self.db_path = db_path
        else:
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            self.db_path = os.path.join(base_dir, "database", "yo_athlets.db")
            if not os.path.exists(self.db_path):
                self.db_path = "yo_athlets.db"

        self.setup_ui()
        self.load_athletes()
        self.load_cycles()
        
        i18n.language_changed.connect(self.retranslate_ui)
        self.retranslate_ui()

    def setup_ui(self):
        scroll_area = QScrollArea(self)
        scroll_area.setWidgetResizable(True)
        scroll_area.setStyleSheet("QScrollArea { border: none; background: transparent; }")

        container = QWidget()
        container.setStyleSheet("background: transparent;")
        main_layout = QVBoxLayout(container)
        main_layout.setContentsMargins(0, 0, 16, 24)
        main_layout.setSpacing(16)

        # 1. En-tête
        header_card = QFrame()
        h_layout = QHBoxLayout(header_card)
        h_layout.setContentsMargins(20, 16, 20, 16)

        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        self.lbl_title = QLabel()
        self.lbl_title.setStyleSheet(f"font-size: 20px; font-weight: 800; color: {Theme.SECONDARY}; border: none;")
        self.lbl_subtitle = QLabel()
        self.lbl_subtitle.setStyleSheet(f"font-size: 13px; color: {Theme.TEXT_MUTED}; border: none;")
        title_box.addWidget(self.lbl_title)
        title_box.addWidget(self.lbl_subtitle)
        h_layout.addLayout(title_box)
        main_layout.addWidget(header_card)

        # 2. Corps (Formulaire de création de cycle + Tableau de suivi)
        body_layout = QHBoxLayout()
        body_layout.setSpacing(16)

        # Formulaire de création de cycle & génération de programme
        form_card = QFrame()
        f_layout = QVBoxLayout(form_card)
        f_layout.setContentsMargins(20, 20, 20, 20)
        f_layout.setSpacing(10)

        self.lbl_f_title = QLabel()
        self.lbl_f_title.setStyleSheet(f"font-size: 15px; font-weight: 700; color: {Theme.SECONDARY}; border: none;")
        f_layout.addWidget(self.lbl_f_title)

        self.lbl_lbl_athlete = QLabel()
        f_layout.addWidget(self.lbl_lbl_athlete)
        self.combo_athletes = QComboBox()
        f_layout.addWidget(self.combo_athletes)

        self.lbl_lbl_name = QLabel()
        f_layout.addWidget(self.lbl_lbl_name)
        self.input_cycle_name = QLineEdit()
        self.input_cycle_name.setPlaceholderText("Ex: Bloc Force Maximale - Hiver...")
        f_layout.addWidget(self.input_cycle_name)

        self.lbl_lbl_phase = QLabel()
        f_layout.addWidget(self.lbl_lbl_phase)
        self.combo_phase = QComboBox()
        self.combo_phase.addItems([
            "Force / Hypertrophie", 
            "Endurance / VMA / Running", 
            "Callisthénie / Poids de corps", 
            "Pic de Forme / Affûtage", 
            "Récupération / Deload"
        ])
        f_layout.addWidget(self.combo_phase)

        self.lbl_lbl_duration = QLabel()
        f_layout.addWidget(self.lbl_lbl_duration)
        self.spin_duration_weeks = QSpinBox()
        self.spin_duration_weeks.setRange(1, 52)
        self.spin_duration_weeks.setValue(4)
        self.spin_duration_weeks.setSuffix(" semaines")
        f_layout.addWidget(self.spin_duration_weeks)

        date_layout = QHBoxLayout()
        v_start = QVBoxLayout()
        self.lbl_lbl_start = QLabel()
        v_start.addWidget(self.lbl_lbl_start)
        self.date_start = QDateEdit()
        self.date_start.setDate(QDate.currentDate())
        self.date_start.setCalendarPopup(True)
        v_start.addWidget(self.date_start)

        date_layout.addLayout(v_start)
        f_layout.addLayout(date_layout)

        self.btn_add_cycle = QPushButton()
        self.btn_add_cycle.setCursor(Qt.PointingHandCursor)
        self.btn_add_cycle.setStyleSheet(f"""
            QPushButton {{
                background-color: {Theme.PRIMARY}; color: {Theme.BACKGROUND};
                font-weight: 800; padding: 10px; border-radius: 8px; border: none;
            }}
            QPushButton:hover {{ background-color: {Theme.PRIMARY_HOVER}; }}
        """)
        self.btn_add_cycle.clicked.connect(self.save_and_generate_cycle)
        f_layout.addWidget(self.btn_add_cycle)
        f_layout.addStretch()

        body_layout.addWidget(form_card, stretch=1)

        # Tableau des cycles planifiés
        table_card = QFrame()
        t_layout = QVBoxLayout(table_card)
        t_layout.setContentsMargins(20, 20, 20, 20)
        t_layout.setSpacing(12)

        self.lbl_t_title = QLabel()
        self.lbl_t_title.setStyleSheet(f"font-size: 15px; font-weight: 700; color: {Theme.SECONDARY}; border: none;")
        t_layout.addWidget(self.lbl_t_title)

        self.table_cycles = QTableWidget()
        self.table_cycles.setColumnCount(5)
        self.table_cycles.setStyleSheet(f"""
            QTableWidget {{
                background-color: {Theme.BACKGROUND};
                border: 1px solid {Theme.BORDER};
                border-radius: 8px;
                color: {Theme.TEXT_MAIN};
            }}
            QHeaderView::section {{
                background-color: {Theme.SURFACE};
                color: {Theme.SECONDARY};
                font-weight: 700;
                padding: 8px;
                border: none;
                border-bottom: 1px solid {Theme.BORDER};
            }}
        """)
        t_layout.addWidget(self.table_cycles)

        body_layout.addWidget(table_card, stretch=2)
        main_layout.addLayout(body_layout)

        scroll_area.setWidget(container)
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.addWidget(scroll_area)

    def load_athletes(self):
        if not os.path.exists(self.db_path):
            return
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT id, first_name, last_name FROM athletes ORDER BY last_name ASC;")
            athletes = cursor.fetchall()
            conn.close()

            self.combo_athletes.blockSignals(True)
            self.combo_athletes.clear()
            for ath_id, first_name, last_name in athletes:
                self.combo_athletes.addItem(f"{first_name} {last_name}", ath_id)
            self.combo_athletes.blockSignals(False)
        except Exception as e:
            print(f"[PeriodizationView] Erreur chargement athlètes : {e}")

    def save_and_generate_cycle(self):
        """Enregistre le cycle, crée le modèle de programme via program_service et génère les séances planifiées."""
        athlete_id = self.combo_athletes.currentData()
        cycle_name = self.input_cycle_name.text().strip()
        phase_type = self.combo_phase.currentText()
        duration_weeks = self.spin_duration_weeks.value()
        start_date = self.date_start.date().toString("yyyy-MM-dd")

        if not cycle_name or not athlete_id:
            QMessageBox.warning(self, i18n.t("error", "Erreur"), i18n.t("fill_all_fields", "Veuillez renseigner un nom de cycle et sélectionner un athlète."))
            return

        try:
            # 1. Enregistrement direct dans training_cycles et liaison BDD
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS training_cycles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    athlete_id INTEGER,
                    cycle_name TEXT NOT NULL,
                    phase_type TEXT NOT NULL,
                    duration_weeks INTEGER DEFAULT 4,
                    start_date DATE,
                    status TEXT DEFAULT 'Actif',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (athlete_id) REFERENCES athletes (id) ON DELETE CASCADE
                )
            """)

            cursor.execute("""
                INSERT INTO training_cycles (athlete_id, cycle_name, phase_type, duration_weeks, start_date)
                VALUES (?, ?, ?, ?, ?);
            """, (athlete_id, cycle_name, phase_type, duration_weeks, start_date))
            conn.commit()
            conn.close()

            # 2. Synchronisation étroite avec le module program_service (Création et assignation automatique des séances)
            program_data = {
                "name": cycle_name,
                "objective": phase_type,
                "duration_weeks": duration_weeks,
                "notes": f"Cycle de périodisation généré automatiquement pour l'athlète ID {athlete_id}",
                "sessions": [
                    {
                        "week_number": w,
                        "day_offset": (d * 2), # Ex: Séances espacées de 2 jours (Jour 0, 2, 4)
                        "title": f"Séance {phase_type} - S{w}J{d+1}",
                        "duration": 60,
                        "session_type": phase_type,
                        "objective": "Développement et surcharge progressive",
                        "notes": "Généré via le module de périodisation",
                        "exercises": [] # Les exercices de base pourront être rattachés dynamiquement
                    }
                    for w in range(1, duration_weeks + 1) for d in range(3)
                ]
            }
            
            # Appel des fonctions du program_service avec le bon chemin BDD
            prog_id = create_program(program_data) if 'create_program' in globals() else None
            if prog_id:
                assign_program(prog_id, athlete_id, start_date)

            self.input_cycle_name.clear()
            self.load_cycles()
            QMessageBox.information(
                self, 
                i18n.t("success", "Succès"), 
                i18n.t("cycle_generated_success", "Cycle d'entraînement et séances planifiées générés avec succès !")
            )
        except Exception as e:
            QMessageBox.critical(self, i18n.t("error_db", "Erreur Base de données"), f"Impossible d'enregistrer le cycle : {e}")

    def load_cycles(self):
        if not os.path.exists(self.db_path):
            return

        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS training_cycles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    athlete_id INTEGER,
                    cycle_name TEXT NOT NULL,
                    phase_type TEXT NOT NULL,
                    duration_weeks INTEGER DEFAULT 4,
                    start_date DATE,
                    status TEXT DEFAULT 'Actif',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (athlete_id) REFERENCES athletes (id) ON DELETE CASCADE
                )
            """)

            cursor.execute("""
                SELECT a.first_name || ' ' || a.last_name, tc.cycle_name, tc.phase_type, tc.duration_weeks, tc.start_date
                FROM training_cycles tc
                LEFT JOIN athletes a ON tc.athlete_id = a.id
                ORDER BY tc.id DESC;
            """)
            rows = cursor.fetchall()
            conn.close()

            self.table_cycles.setRowCount(0)
            self.table_cycles.setColumnCount(5)
            is_fr = i18n.get_language() == "FR"
            headers = ["Athlète", "Nom du Cycle", "Phase", "Durée", "Début"] if is_fr else ["Athlete", "Cycle Name", "Phase", "Duration", "Start"]
            self.table_cycles.setHorizontalHeaderLabels(headers)
            self.table_cycles.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
            self.table_cycles.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
            self.table_cycles.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)

            for row_idx, (ath_name, c_name, phase, weeks, s_date) in enumerate(rows):
                self.table_cycles.insertRow(row_idx)
                self.table_cycles.setItem(row_idx, 0, QTableWidgetItem(ath_name or "Inconnu"))
                self.table_cycles.setItem(row_idx, 1, QTableWidgetItem(c_name))
                self.table_cycles.setItem(row_idx, 2, QTableWidgetItem(phase))
                self.table_cycles.setItem(row_idx, 3, QTableWidgetItem(f"{weeks} sem."))
                self.table_cycles.setItem(row_idx, 4, QTableWidgetItem(str(s_date)))

        except Exception as e:
            print(f"[PeriodizationView] Erreur chargement cycles : {e}")

    def retranslate_ui(self):
        """Traduction dynamique via i18n.t('clé')."""
        is_fr = i18n.get_language() == "FR"
        
        self.lbl_title.setText("📈 Périodisation & Cycles d'Entraînement" if is_fr else "📈 Periodization & Training Cycles")
        self.lbl_subtitle.setText("Planification stratégique de la charge, des blocs de force, endurance et récupération." if is_fr else "Strategic workload planning, strength, endurance and recovery blocks.")
        
        self.lbl_f_title.setText("➕ Créer un Cycle d'Entraînement" if is_fr else "➕ Create Training Cycle")
        self.lbl_lbl_athlete.setText("Athlète assigné :" if is_fr else "Assigned Athlete:")
        self.lbl_lbl_name.setText("Nom du cycle :" if is_fr else "Cycle Name:")
        self.lbl_lbl_phase.setText("Type de phase :" if is_fr else "Phase Type:")
        self.lbl_lbl_duration.setText("Durée du bloc :" if is_fr else "Block Duration:")
        self.lbl_lbl_start.setText("Date de début :" if is_fr else "Start Date:")
        self.btn_add_cycle.setText("Planifier le Cycle & Générer" if is_fr else "Plan Cycle & Generate")
        
        self.lbl_t_title.setText("Cycles Planifiés & Périodisation en Cours" if is_fr else "Planned Cycles & Active Periodization")
        self.load_cycles()