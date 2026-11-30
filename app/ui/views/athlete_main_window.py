import sqlite3
import os
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QLabel, QPushButton, QFrame, QGridLayout, QStackedWidget,
    QScrollArea, QDialog, QFormLayout, QLineEdit, QComboBox, QTextEdit,
    QMessageBox
)
from PySide6.QtCore import Qt, QTimer


class CustomMessageBox(QDialog):
    """Boîte de dialogue de confirmation personnalisée et stylisée."""
    def __init__(self, title, message, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(400, 180)
        self.setStyleSheet("""
            QDialog {
                background-color: #12151e;
                color: #e0e0e0;
                font-family: 'Segoe UI', Arial, sans-serif;
                border: 1px solid #1f2333;
                border-radius: 12px;
            }
            QLabel {
                color: #e0e0e0;
                font-size: 14px;
            }
            QPushButton {
                border-radius: 8px;
                padding: 10px 20px;
                font-weight: bold;
                font-size: 13px;
            }
            QPushButton#btn_yes {
                background-color: #ff5c5c;
                color: #ffffff;
                border: none;
            }
            QPushButton#btn_yes:hover {
                background-color: #ff4040;
            }
            QPushButton#btn_no {
                background-color: #1c202d;
                color: #a0a3b2;
                border: 1px solid #2b3147;
            }
            QPushButton#btn_no:hover {
                background-color: #272c3d;
                color: #ffffff;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(25, 25, 25, 25)
        layout.setSpacing(20)

        lbl_msg = QLabel(message)
        lbl_msg.setWordWrap(True)
        layout.addWidget(lbl_msg)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        btn_no = QPushButton("Annuler")
        btn_no.setObjectName("btn_no")
        btn_no.setCursor(Qt.PointingHandCursor)
        btn_no.clicked.connect(self.reject)

        btn_yes = QPushButton("Supprimer")
        btn_yes.setObjectName("btn_yes")
        btn_yes.setCursor(Qt.PointingHandCursor)
        btn_yes.clicked.connect(self.accept)

        btn_layout.addWidget(btn_no)
        btn_layout.addWidget(btn_yes)
        layout.addLayout(btn_layout)


class WorkoutLiveDialog(QDialog):
    """Fenêtre modale d'entraînement en direct avec suivi des séries (Poids / Reps)."""
    def __init__(self, session_data, parent=None):
        super().__init__(parent)
        self.session_data = session_data
        self.session_id = session_data.get("id")
        self.seconds_elapsed = 0
        
        self.setWindowTitle(f"En direct : {session_data.get('titre', 'Séance')}")
        self.resize(650, 650)
        self.setStyleSheet("""
            QDialog {
                background-color: #0b0d14;
                color: #e0e0e0;
                font-family: 'Segoe UI', Arial, sans-serif;
            }
            QLabel {
                color: #e0e0e0;
            }
            QPushButton {
                border-radius: 8px;
                padding: 10px 18px;
                font-weight: bold;
                font-size: 13px;
            }
            QPushButton#btn_finish {
                background-color: #4cd137;
                color: #ffffff;
                border: none;
            }
            QPushButton#btn_finish:hover {
                background-color: #44bd32;
            }
            QPushButton#btn_abort {
                background-color: #161923;
                color: #ff5c5c;
                border: 1px solid #ff5c5c44;
            }
            QPushButton#btn_abort:hover {
                background-color: #241418;
            }
            QLineEdit {
                background-color: #161923;
                border: 1px solid #2b3147;
                border-radius: 6px;
                padding: 6px;
                color: #ffffff;
                font-size: 13px;
            }
            QLineEdit:focus {
                border: 1px solid #5c8dff;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(25, 25, 25, 25)
        layout.setSpacing(18)

        # En-tête (Titre + Chrono)
        top_layout = QHBoxLayout()
        
        info_l = QVBoxLayout()
        self.lbl_title = QLabel(session_data.get('titre', 'Séance'))
        self.lbl_title.setStyleSheet("font-size: 20px; font-weight: bold; color: #ffffff;")
        self.lbl_type = QLabel(f"Type : {session_data.get('type_seance', 'Général')}")
        self.lbl_type.setStyleSheet("font-size: 12px; color: #5c8dff; font-weight: 600;")
        info_l.addWidget(self.lbl_title)
        info_l.addWidget(self.lbl_type)
        top_layout.addLayout(info_l)

        top_layout.addStretch()

        # Chronomètre compact
        chrono_frame = QFrame()
        chrono_frame.setStyleSheet("background-color: #161923; border-radius: 10px; border: 1px solid #1f2333;")
        cf_layout = QVBoxLayout(chrono_frame)
        cf_layout.setContentsMargins(15, 8, 15, 8)
        cf_layout.setAlignment(Qt.AlignCenter)
        self.lbl_timer = QLabel("00:00")
        self.lbl_timer.setStyleSheet("font-size: 22px; font-weight: bold; color: #4cd137;")
        cf_layout.addWidget(self.lbl_timer, alignment=Qt.AlignCenter)
        top_layout.addWidget(chrono_frame)

        layout.addLayout(top_layout)

        # Zone de défilement pour les exercices et séries
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")
        
        self.container = QWidget()
        self.container.setStyleSheet("background: transparent;")
        self.container_layout = QVBoxLayout(self.container)
        self.container_layout.setSpacing(14)
        self.container_layout.setContentsMargins(0, 0, 5, 0)

        # Chargement ou génération initiale des séries en base
        self.init_or_load_series_from_db()
        self.build_exercises_ui()

        scroll.setWidget(self.container)
        layout.addWidget(scroll)

        # Boutons du bas
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(15)

        btn_abort = QPushButton("Abandonner")
        btn_abort.setObjectName("btn_abort")
        btn_abort.setCursor(Qt.PointingHandCursor)
        btn_abort.clicked.connect(self.reject)

        btn_finish = QPushButton("✓ Enregistrer et Terminer")
        btn_finish.setObjectName("btn_finish")
        btn_finish.setCursor(Qt.PointingHandCursor)
        btn_finish.clicked.connect(self.save_and_accept)

        btn_layout.addWidget(btn_abort)
        btn_layout.addStretch()
        btn_layout.addWidget(btn_finish)
        layout.addLayout(btn_layout)

        # Timer
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_timer)
        self.timer.start(1000)

    def update_timer(self):
        self.seconds_elapsed += 1
        mins = self.seconds_elapsed // 60
        secs = self.seconds_elapsed % 60
        self.lbl_timer.setText(f"{mins:02d}:{secs:02d}")

    def find_parent_db_path(self):
        if hasattr(self.parent(), "find_database"):
            return self.parent().find_database()
        return "YO ATHLETS.db"

    def init_or_load_series_from_db(self):
        """Vérifie si des séries existent déjà pour cette séance, sinon les crée à partir des details."""
        db_path = self.find_parent_db_path()
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM seance_series WHERE seance_id = ?", (self.session_id,))
            count = cursor.fetchone()[0]

            if count == 0:
                details_text = self.session_data.get("details", "Exercice principal")
                exercises = [ex.strip() for ex in details_text.replace("\n", ",").split(",") if ex.strip()]
                if not exercises:
                    exercises = ["Exercice Libre"]

                for ex_name in exercises:
                    for serie_num in range(1, 4):
                        cursor.execute("""
                            INSERT INTO seance_series (seance_id, exercice_nom, numero_serie, poids, repetitions, valide)
                            VALUES (?, ?, ?, ?, ?, 0)
                        """, (self.session_id, ex_name, serie_num, 0.0, 10))
                conn.commit()
            conn.close()
        except Exception as e:
            print(f"Erreur chargement séries live : {e}")

    def build_exercises_ui(self):
        """Construit dynamiquement les blocs d'exercices et leurs lignes de séries modifiables."""
        db_path = self.find_parent_db_path()
        try:
            conn = sqlite3.connect(db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT DISTINCT exercice_nom FROM seance_series WHERE seance_id = ?", (self.session_id,))
            rows = cursor.fetchall()
            conn.close()

            self.series_inputs = []

            for row in rows:
                ex_name = row["exercice_nom"]
                
                card = QFrame()
                card.setStyleSheet("background-color: #161923; border-radius: 10px; border: 1px solid #1f2333;")
                cl = QVBoxLayout(card)
                cl.setContentsMargins(15, 15, 15, 15)
                cl.setSpacing(10)

                lbl_ex = QLabel(f"🏋️ {ex_name}")
                lbl_ex.setStyleSheet("font-size: 14px; font-weight: bold; color: #5c8dff;")
                cl.addWidget(lbl_ex)

                conn = sqlite3.connect(db_path)
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM seance_series WHERE seance_id = ? AND exercice_nom = ? ORDER BY numero_serie", (self.session_id, ex_name))
                series = cursor.fetchall()
                conn.close()

                grid = QGridLayout()
                grid.setSpacing(8)
                grid.addWidget(QLabel("<b style='color:#8a8d9b;'>Série</b>"), 0, 0)
                grid.addWidget(QLabel("<b style='color:#8a8d9b;'>Poids (kg)</b>"), 0, 1)
                grid.addWidget(QLabel("<b style='color:#8a8d9b;'>Répétitions</b>"), 0, 2)

                for idx, serie in enumerate(series):
                    s_id = serie["id"]
                    s_num = serie["numero_serie"]
                    
                    lbl_s_num = QLabel(f"Série {s_num}")
                    lbl_s_num.setStyleSheet("color: #e0e0e0; font-weight: 500;")

                    input_weight = QLineEdit(str(serie["poids"]))
                    input_weight.setFixedWidth(80)

                    input_reps = QLineEdit(str(serie["repetitions"]))
                    input_reps.setFixedWidth(80)

                    grid.addWidget(lbl_s_num, idx + 1, 0)
                    grid.addWidget(input_weight, idx + 1, 1)
                    grid.addWidget(input_reps, idx + 1, 2)

                    self.series_inputs.append({
                        "id": s_id,
                        "weight_widget": input_weight,
                        "reps_widget": input_reps
                    })

                cl.addLayout(grid)
                self.container_layout.addWidget(card)

        except Exception as e:
            print(f"Erreur construction interface séries : {e}")

    def save_and_accept(self):
        """Enregistre toutes les modifications de poids et de reps en base avant de fermer."""
        db_path = self.find_parent_db_path()
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            for item in self.series_inputs:
                try:
                    w = float(item["weight_widget"].text().strip() or 0.0)
                    r = int(item["reps_widget"].text().strip() or 0)
                except ValueError:
                    w = 0.0
                    r = 0

                cursor.execute("""
                    UPDATE seance_series 
                    SET poids = ?, repetitions = ?, valide = 1
                    WHERE id = ?
                """, (w, r, item["id"]))

            cursor.execute("""
                UPDATE seances 
                SET statut = 'Terminé', duree_secondes = ?
                WHERE id = ?
            """, (self.seconds_elapsed, self.session_id))

            conn.commit()
            conn.close()
            self.accept()
        except Exception as e:
            print(f"Erreur sauvegarde live : {e}")
            self.accept()


class SessionSummaryDialog(QDialog):
    """Fenêtre modale de consultation du bilan d'une séance terminée avec détail des séries."""
    def __init__(self, session_data, parent=None):
        super().__init__(parent)
        self.session_data = session_data
        self.session_id = session_data.get("id")
        self.setWindowTitle(f"Bilan de séance : {session_data.get('titre', '')}")
        self.resize(550, 560)
        self.setStyleSheet("""
            QDialog {
                background-color: #0b0d14;
                color: #e0e0e0;
                font-family: 'Segoe UI', Arial, sans-serif;
            }
            QLabel {
                color: #e0e0e0;
            }
            QPushButton {
                background-color: #5c8dff;
                color: #ffffff;
                border-radius: 10px;
                padding: 10px 22px;
                font-weight: bold;
                font-size: 13px;
                border: none;
            }
            QPushButton:hover {
                background-color: #4a7be8;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(18)

        title_lbl = QLabel("🏆 Rapport & Bilan de Performance")
        title_lbl.setStyleSheet("font-size: 20px; font-weight: bold; color: #4cd137;")
        layout.addWidget(title_lbl)

        card = QFrame()
        card.setStyleSheet("background-color: #161923; border-radius: 14px; border: 1px solid #1f2333;")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(20, 20, 20, 20)
        cl.setSpacing(12)

        lbl_t = QLabel(f"<b>Séance :</b> {session_data.get('titre', '')}")
        lbl_tp = QLabel(f"<b>Type :</b> {session_data.get('type_seance', '')}")
        lbl_d = QLabel(f"<b>Date :</b> {session_data.get('date_heure', '')}")
        
        duration = session_data.get('duree_secondes', 0)
        mins = duration // 60
        secs = duration % 60
        lbl_dur = QLabel(f"<b>Durée totale :</b> {mins:02d}m {secs:02d}s")
        
        lbl_stat = QLabel(f"<b>Statut :</b> <span style='color: #4cd137;'>{session_data.get('statut', '')}</span>")
        
        sep = QFrame()
        sep.setFrameShape(QFrame.HLine)
        sep.setStyleSheet("background-color: #1f2333; border: none; height: 1px;")

        cl.addWidget(lbl_t)
        cl.addWidget(lbl_tp)
        cl.addWidget(lbl_d)
        cl.addWidget(lbl_dur)
        cl.addWidget(lbl_stat)
        cl.addWidget(sep)

        # Zone pour afficher les séries enregistrées
        lbl_det_title = QLabel("<b>Détails des séries réalisées :</b>")
        cl.addWidget(lbl_det_title)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")
        
        series_container = QWidget()
        series_container.setStyleSheet("background: transparent;")
        sc_layout = QVBoxLayout(series_container)
        sc_layout.setContentsMargins(0, 0, 0, 0)
        sc_layout.setSpacing(8)

        # Récupération des séries depuis la base
        db_path = "YO ATHLETS.db"
        if hasattr(parent, "find_database"):
            db_path = parent.find_database()

        try:
            conn = sqlite3.connect(db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT DISTINCT exercice_nom FROM seance_series WHERE seance_id = ?", (self.session_id,))
            exercises = cursor.fetchall()

            if exercises:
                for ex in exercises:
                    ex_name = ex["exercice_nom"]
                    lbl_ex = QLabel(f"📌 {ex_name}")
                    lbl_ex.setStyleSheet("color: #5c8dff; font-weight: bold; font-size: 13px; margin-top: 4px;")
                    sc_layout.addWidget(lbl_ex)

                    cursor.execute("SELECT * FROM seance_series WHERE seance_id = ? AND exercice_nom = ? ORDER BY numero_serie", (self.session_id, ex_name))
                    sets = cursor.fetchall()
                    for s in sets:
                        lbl_set = QLabel(f"   • Série {s['numero_serie']} : {s['poids']} kg × {s['repetitions']} reps")
                        lbl_set.setStyleSheet("color: #b0b3c1; font-size: 12px;")
                        sc_layout.addWidget(lbl_set)
            else:
                lbl_none = QLabel("Aucun détail de série enregistré pour cette séance.")
                lbl_none.setStyleSheet("color: #8a8d9b; font-size: 12px;")
                sc_layout.addWidget(lbl_none)
            conn.close()
        except Exception as e:
            print(f"Erreur lecture bilan séries : {e}")

        scroll.setWidget(series_container)
        cl.addWidget(scroll)

        layout.addWidget(card)

        btn_close = QPushButton("Fermer le bilan")
        btn_close.setCursor(Qt.PointingHandCursor)
        btn_close.clicked.connect(self.accept)
        layout.addWidget(btn_close, alignment=Qt.AlignRight)


class AddSessionDialog(QDialog):
    """Modale moderne de planification et de modification d'une séance."""
    def __init__(self, session_data=None, parent=None):
        super().__init__(parent)
        self.session_data = session_data
        is_edit = session_data is not None
        
        self.setWindowTitle("Modifier la séance" if is_edit else "Planifier une nouvelle séance")
        self.resize(500, 560)
        self.setStyleSheet("""
            QDialog {
                background-color: #0b0d14;
                color: #e0e0e0;
                font-family: 'Segoe UI', Arial, sans-serif;
            }
            QLabel {
                color: #a0a3b2;
                font-size: 13px;
                font-weight: 600;
            }
            QComboBox, QLineEdit, QTextEdit {
                background-color: #161923;
                border: 1px solid #2b3147;
                border-radius: 10px;
                padding: 10px 14px;
                color: #ffffff;
                font-size: 13px;
            }
            QComboBox:focus, QLineEdit:focus, QTextEdit:focus {
                border: 1px solid #5c8dff;
                background-color: #1a1e2b;
            }
            QComboBox::drop-down {
                subcontrol-origin: padding;
                subcontrol-position: top right;
                width: 35px;
                border-left-width: 1px;
                border-left-color: #2b3147;
                border-left-style: solid;
                border-top-right-radius: 10px;
                border-bottom-right-radius: 10px;
                background-color: #1c202d;
            }
            QComboBox::down-arrow {
                image: none;
                border-left: 5px solid transparent;
                border-right: 5px solid transparent;
                border-top: 6px solid #5c8dff;
                margin-right: 2px;
            }
            QComboBox QAbstractItemView {
                background-color: #161923;
                color: #ffffff;
                selection-background-color: #5c8dff;
                selection-color: #ffffff;
                border: 1px solid #2b3147;
                outline: none;
                padding: 5px;
            }
            QPushButton {
                border-radius: 10px;
                padding: 10px 22px;
                font-weight: bold;
                font-size: 13px;
            }
            QPushButton#btn_save {
                background-color: #5c8dff;
                color: #ffffff;
                border: none;
            }
            QPushButton#btn_save:hover {
                background-color: #4a7be8;
            }
            QPushButton#btn_cancel {
                background-color: #161923;
                color: #8a8d9b;
                border: 1px solid #1f2333;
            }
            QPushButton#btn_cancel:hover {
                background-color: #1f2333;
                color: #ffffff;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(35, 35, 35, 35)
        layout.setSpacing(20)

        title_lbl = QLabel("✏️ Modifier la séance" if is_edit else "📅 Planifier un entraînement")
        title_lbl.setStyleSheet("font-size: 20px; font-weight: bold; color: #ffffff; margin-bottom: 5px;")
        layout.addWidget(title_lbl)

        form_layout = QFormLayout()
        form_layout.setSpacing(16)
        form_layout.setLabelAlignment(Qt.AlignLeft)

        self.combo_titre = QComboBox()
        self.combo_titre.setEditable(True)
        self.combo_titre.addItems([
            "Haut du corps - Force Maximale",
            "Bas du corps - Jambes & Puissance",
            "Full Body - Hypertrophie",
            "Cardio & Core (Abdos)",
            "Séance Personnalisée Libre"
        ])

        self.combo_type = QComboBox()
        self.combo_type.addItems(["Force", "Volume", "Jambes", "Endurance", "Technique", "Full Body", "Mobilité"])

        self.input_date = QLineEdit()
        self.input_date.setPlaceholderText("Ex: Lundi 18:00, Demain 10:00, ou 25/09/2026")

        self.combo_statut = QComboBox()
        self.combo_statut.addItems(["Planifié", "À venir", "Terminé", "Annulé"])

        self.input_details = QTextEdit()
        self.input_details.setPlaceholderText("Ex: Développé couché, Tractions, Overhead Press...")
        self.input_details.setFixedHeight(90)

        if is_edit:
            self.combo_titre.setEditText(session_data.get("titre", ""))
            self.combo_type.setCurrentText(session_data.get("type_seance", "Force"))
            self.input_date.setText(session_data.get("date_heure", ""))
            self.combo_statut.setCurrentText(session_data.get("statut", "Planifié"))
            self.input_details.setPlainText(session_data.get("details", ""))
        else:
            self.input_date.setText("Aujourd'hui à 18:00")

        form_layout.addRow("Titre :", self.combo_titre)
        form_layout.addRow("Type :", self.combo_type)
        form_layout.addRow("Date / Heure :", self.input_date)
        form_layout.addRow("Statut :", self.combo_statut)
        form_layout.addRow("Exercices :", self.input_details)

        layout.addLayout(form_layout)
        layout.addSpacing(5)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        btn_cancel = QPushButton("Annuler")
        btn_cancel.setObjectName("btn_cancel")
        btn_cancel.setCursor(Qt.PointingHandCursor)
        btn_cancel.clicked.connect(self.reject)

        btn_save = QPushButton("Enregistrer")
        btn_save.setObjectName("btn_save")
        btn_save.setCursor(Qt.PointingHandCursor)
        btn_save.clicked.connect(self.accept)

        btn_layout.addWidget(btn_cancel)
        btn_layout.addWidget(btn_save)

        layout.addLayout(btn_layout)

    def get_session_data(self):
        return {
            "titre": self.combo_titre.currentText().strip() or "Séance Personnalisée",
            "type_seance": self.combo_type.currentText(),
            "date_heure": self.input_date.text().strip() or "Prochainement",
            "statut": self.combo_statut.currentText(),
            "details": self.input_details.toPlainText().strip() or "Programme libre"
        }


class AthleteMainWindow(QMainWindow):
    def __init__(self, user_data):
        super().__init__()
        self.user_data = user_data
        self.init_database_sessions()
        self.init_ui()

    def find_database(self):
        paths = ["YO ATHLETS.db", "database/YO ATHLETS.db", "app/database/YO ATHLETS.db", "../YO ATHLETS.db"]
        for p in paths:
            if os.path.exists(p):
                return p
        return "YO ATHLETS.db"

    def init_database_sessions(self):
        db_path = self.find_database()
        user_id = self.user_data.get("id", 1)
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS utilisateurs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nom_complet TEXT,
                    email TEXT,
                    role TEXT
                )
            """)
            
            cursor.execute("SELECT COUNT(*) FROM utilisateurs WHERE id = ?", (user_id,))
            if cursor.fetchone()[0] == 0:
                cursor.execute("""
                    INSERT INTO utilisateurs (id, nom_complet, email, role)
                    VALUES (?, ?, ?, ?)
                """, (user_id, self.user_data.get("nom_complet", "Yves Seward"), self.user_data.get("email", "yves@YO ATHLETS.com"), "athlete"))
                conn.commit()

            cursor.execute("PRAGMA table_info(seances)")
            columns = [info[1] for info in cursor.fetchall()]
            
            if not columns or "type_seance" not in columns:
                cursor.execute("DROP TABLE IF EXISTS seances")
                cursor.execute("""
                    CREATE TABLE seances (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        athlete_id INTEGER,
                        titre TEXT,
                        type_seance TEXT,
                        date_heure TEXT,
                        statut TEXT,
                        details TEXT,
                        duree_secondes INTEGER DEFAULT 0
                    )
                """)
                conn.commit()
            else:
                if "duree_secondes" not in columns:
                    cursor.execute("ALTER TABLE seances ADD COLUMN duree_secondes INTEGER DEFAULT 0")
                    conn.commit()

            # Table pour stocker le détail des séries réalisées (Set par Set)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS seance_series (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    seance_id INTEGER,
                    exercice_nom TEXT,
                    numero_serie INTEGER,
                    poids REAL,
                    repetitions INTEGER,
                    valide INTEGER DEFAULT 0,
                    FOREIGN KEY (seance_id) REFERENCES seances(id) ON DELETE CASCADE
                )
            """)
            conn.commit()

            cursor.execute("SELECT COUNT(*) FROM seances")
            if cursor.fetchone()[0] == 0:
                default_sessions = [
                    (user_id, "Haut du corps - Force Maximale", "Force", "Aujourd'hui à 18:00", "Planifié", "Développé couché, Tractions lourdes, Overhead Press", 0),
                    (user_id, "Bas du corps - Jambes & Puissance", "Jambes", "Mercredi à 17:30", "Planifié", "Squat, Soulevé de terre roumain, Presse à cuisse", 0),
                    (user_id, "Full Body - Hypertrophie", "Volume", "Vendredi à 18:00", "Planifié", "Dips, Rowing barre, Extensions triceps, Curl biceps", 0),
                    (user_id, "Cardio & Core (Abdos)", "Endurance", "Samedi à 10:00", "Terminé", "Course fractionnée, Gainage dynamique, Planche", 1800)
                ]
                cursor.executemany("""
                    INSERT INTO seances (athlete_id, titre, type_seance, date_heure, statut, details, duree_secondes)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, default_sessions)
                conn.commit()
                
            conn.close()
        except Exception as e:
            print(f"Erreur init base de données : {e}")

    def get_athlete_sessions(self):
        db_path = self.find_database()
        user_id = self.user_data.get("id", 1)
        sessions = []
        try:
            conn = sqlite3.connect(db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute("SELECT * FROM seances WHERE athlete_id = ? ORDER BY id DESC", (user_id,))
            sessions = cursor.fetchall()
            
            if not sessions:
                cursor.execute("SELECT * FROM seances ORDER BY id DESC")
                sessions = cursor.fetchall()
                
            conn.close()
        except Exception as e:
            print(f"Erreur lecture séances : {e}")
        return sessions

    def open_add_session_dialog(self):
        dialog = AddSessionDialog(None, self)
        if dialog.exec() == QDialog.Accepted:
            data = dialog.get_session_data()
            self.save_session_to_db(data)

    def open_edit_session_dialog(self, session_dict):
        dialog = AddSessionDialog(session_dict, self)
        if dialog.exec() == QDialog.Accepted:
            data = dialog.get_session_data()
            self.update_session_in_db(session_dict.get("id"), data)

    def save_session_to_db(self, data):
        db_path = self.find_database()
        user_id = self.user_data.get("id", 1)
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO seances (athlete_id, titre, type_seance, date_heure, statut, details, duree_secondes)
                VALUES (?, ?, ?, ?, ?, ?, 0)
            """, (user_id, data["titre"], data["type_seance"], data["date_heure"], data["statut"], data["details"]))
            conn.commit()
            conn.close()
            self.refresh_sessions_view()
        except Exception as e:
            print(f"Erreur ajout séance : {e}")

    def update_session_in_db(self, session_id, data):
        db_path = self.find_database()
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE seances 
                SET titre = ?, type_seance = ?, date_heure = ?, statut = ?, details = ?
                WHERE id = ?
            """, (data["titre"], data["type_seance"], data["date_heure"], data["statut"], data["details"], session_id))
            conn.commit()
            conn.close()
            self.refresh_sessions_view()
        except Exception as e:
            print(f"Erreur modification séance : {e}")

    def update_session_status_in_db(self, session_id, new_status):
        db_path = self.find_database()
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute("UPDATE seances SET statut = ? WHERE id = ?", (new_status, session_id))
            conn.commit()
            conn.close()
            self.refresh_sessions_view()
        except Exception as e:
            print(f"Erreur mise à jour statut : {e}")

    def delete_session_from_db(self, session_id):
        dialog = CustomMessageBox(
            "Confirmation de suppression", 
            "Êtes-vous sûr de vouloir supprimer définitivement cette séance ?",
            self
        )
        if dialog.exec() == QDialog.Accepted:
            db_path = self.find_database()
            try:
                conn = sqlite3.connect(db_path)
                cursor = conn.cursor()
                cursor.execute("DELETE FROM seances WHERE id = ?", (session_id,))
                cursor.execute("DELETE FROM seance_series WHERE seance_id = ?", (session_id,))
                conn.commit()
                conn.close()
                self.refresh_sessions_view()
            except Exception as e:
                print(f"Erreur suppression séance : {e}")

    def handle_session_action(self, session_dict):
        statut = session_dict.get("statut")
        session_id = session_dict.get("id")

        if statut == "Terminé":
            dialog = SessionSummaryDialog(session_dict, self)
            dialog.exec()
        else:
            dialog = WorkoutLiveDialog(session_dict, self)
            if dialog.exec() == QDialog.Accepted:
                if session_id is not None:
                    self.update_session_status_in_db(int(session_id), "Terminé")

    def refresh_sessions_view(self):
        new_page = self.create_sessions_page()
        self.stacked_widget.removeWidget(self.stacked_widget.widget(1))
        self.stacked_widget.insertWidget(1, new_page)
        self.stacked_widget.setCurrentIndex(1)

    def get_refreshed_user_data(self):
        user_id = self.user_data.get("id")
        email = self.user_data.get("email")
        db_path = self.find_database()
        try:
            conn = sqlite3.connect(db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            if user_id:
                cursor.execute("SELECT * FROM utilisateurs WHERE id = ?", (user_id,))
            else:
                cursor.execute("SELECT * FROM utilisateurs WHERE LOWER(email) = ?", (email.lower(),))
            user = cursor.fetchone()
            conn.close()
            if user:
                return {
                    "id": user["id"],
                    "nom_complet": user["nom_complet"] if "nom_complet" in user.keys() else self.user_data.get("nom_complet"),
                    "email": user["email"],
                    "role": user["role"] if "role" in user.keys() else "athlete"
                }
        except Exception as e:
            print(f"Erreur lecture DB : {e}")
        return self.user_data

    def init_ui(self):
        fresh_data = self.get_refreshed_user_data()
        name = fresh_data.get("nom_complet") or "Athlète"
        email = fresh_data.get("email", "N/A")
        role = fresh_data.get("role", "athlète")

        self.setWindowTitle(f"YO ATHLETS - Espace Athlète ({name})")
        self.resize(1100, 720)
        self.setStyleSheet("""
            QMainWindow {
                background-color: #0b0d14;
            }
            QWidget {
                color: #e0e0e0;
                font-family: 'Segoe UI', Arial, sans-serif;
            }
            QFrame#sidebar {
                background-color: #12151e;
                border-right: 1px solid #1f2333;
            }
            QFrame#card {
                background-color: #161923;
                border-radius: 14px;
                border: 1px solid #1f2333;
            }
            QFrame#session_card {
                background-color: #161923;
                border-radius: 12px;
                border: 1px solid #1f2333;
            }
            QFrame#session_card:hover {
                border: 1px solid #5c8dff55;
                background-color: #191d29;
            }
            QLabel#header_title {
                font-size: 24px;
                font-weight: bold;
                color: #ffffff;
            }
            QLabel#header_subtitle {
                font-size: 13px;
                color: #8a8d9b;
            }
            QPushButton#menu_btn {
                background-color: transparent;
                color: #9a9db1;
                text-align: left;
                padding: 12px 16px;
                border-radius: 10px;
                font-size: 14px;
                font-weight: 500;
                border: none;
            }
            QPushButton#menu_btn:hover {
                background-color: #1c202d;
                color: #5c8dff;
            }
            QPushButton#logout_btn {
                background-color: #241418;
                color: #ff5c5c;
                text-align: left;
                padding: 12px 16px;
                border-radius: 10px;
                font-size: 14px;
                border: none;
            }
            QPushButton#logout_btn:hover {
                background-color: #331a20;
            }
            QPushButton#action_btn {
                background-color: #5c8dff;
                color: #ffffff;
                font-weight: bold;
                border: none;
                border-radius: 10px;
                padding: 8px 16px;
            }
            QPushButton#action_btn:hover {
                background-color: #4a7be8;
            }
            QPushButton#secondary_action_btn {
                background-color: #1e2230;
                color: #a0a3b2;
                font-weight: 600;
                border: 1px solid #2a2e3d;
                border-radius: 10px;
                padding: 8px 16px;
            }
            QPushButton#secondary_action_btn:hover {
                background-color: #272c3d;
                color: #ffffff;
                border: 1px solid #5c8dff55;
            }
            QPushButton#edit_btn {
                background-color: #1e2230;
                color: #5c8dff;
                border: 1px solid #5c8dff33;
                border-radius: 8px;
                padding: 6px 12px;
                font-size: 12px;
                font-weight: 600;
            }
            QPushButton#edit_btn:hover {
                background-color: #5c8dff;
                color: #ffffff;
            }
            QPushButton#delete_btn {
                background-color: #241418;
                color: #ff5c5c;
                border: 1px solid #ff5c5c33;
                border-radius: 8px;
                padding: 6px 12px;
                font-size: 12px;
                font-weight: 600;
            }
            QPushButton#delete_btn:hover {
                background-color: #ff5c5c;
                color: #ffffff;
            }
            QPushButton#add_btn {
                background-color: #1e2230;
                color: #5c8dff;
                border: 1px solid #5c8dff44;
                font-weight: bold;
                border-radius: 10px;
                padding: 10px 20px;
            }
            QPushButton#add_btn:hover {
                background-color: #5c8dff;
                color: #ffffff;
            }
            QLabel#card_title {
                font-size: 15px;
                font-weight: bold;
                color: #5c8dff;
            }
            QLabel#card_value {
                font-size: 24px;
                font-weight: bold;
                color: #ffffff;
            }
        """)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(240)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(20, 30, 20, 30)
        sidebar_layout.setSpacing(10)

        logo_label = QLabel("YO ATHLETS")
        logo_label.setStyleSheet("font-size: 20px; font-weight: bold; color: #5c8dff; margin-bottom: 25px; letter-spacing: 1.5px;")
        sidebar_layout.addWidget(logo_label)

        self.btn_dashboard = QPushButton("📊  Tableau de bord")
        self.btn_dashboard.setObjectName("menu_btn")
        self.btn_dashboard.clicked.connect(lambda: self.switch_page(0))

        self.btn_sessions = QPushButton("🏋️  Mes Séances")
        self.btn_sessions.setObjectName("menu_btn")
        self.btn_sessions.clicked.connect(lambda: self.switch_page(1))

        self.btn_stats = QPushButton("📈  Statistiques")
        self.btn_stats.setObjectName("menu_btn")
        self.btn_stats.clicked.connect(lambda: self.switch_page(2))

        self.btn_profile = QPushButton("⚙️  Mon Profil")
        self.btn_profile.setObjectName("menu_btn")
        self.btn_profile.clicked.connect(lambda: self.switch_page(3))

        sidebar_layout.addWidget(self.btn_dashboard)
        sidebar_layout.addWidget(self.btn_sessions)
        sidebar_layout.addWidget(self.btn_stats)
        sidebar_layout.addWidget(self.btn_profile)
        sidebar_layout.addStretch()

        btn_logout = QPushButton("🚪  Déconnexion")
        btn_logout.setObjectName("logout_btn")
        btn_logout.clicked.connect(self.close)
        sidebar_layout.addWidget(btn_logout)

        main_layout.addWidget(sidebar)

        self.stacked_widget = QStackedWidget()
        self.stacked_widget.addWidget(self.create_dashboard_page(name))
        self.stacked_widget.addWidget(self.create_sessions_page())
        self.stacked_widget.addWidget(self.create_stats_page())
        self.stacked_widget.addWidget(self.create_profile_page(name, email, role))

        main_layout.addWidget(self.stacked_widget)

    def switch_page(self, index):
        self.stacked_widget.setCurrentIndex(index)

    def create_dashboard_page(self, name):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(35, 35, 35, 35)
        layout.setSpacing(25)

        header_layout = QVBoxLayout()
        header_layout.setSpacing(6)
        title_label = QLabel(f"Bonjour, {name} 👋")
        title_label.setObjectName("header_title")
        subtitle_label = QLabel("Voici un aperçu enrichi de vos performances et de votre condition physique actuelle.")
        subtitle_label.setObjectName("header_subtitle")
        header_layout.addWidget(title_label)
        header_layout.addWidget(subtitle_label)
        layout.addLayout(header_layout)

        grid_layout = QGridLayout()
        grid_layout.setSpacing(20)

        card1 = QFrame()
        card1.setObjectName("card")
        c1_layout = QVBoxLayout(card1)
        c1_layout.setContentsMargins(24, 24, 24, 24)
        c1_layout.setSpacing(8)
        t1 = QLabel("Prochaine Séance")
        t1.setObjectName("card_title")
        v1 = QLabel("Force & Hypertrophie")
        v1.setObjectName("card_value")
        d1 = QLabel("📅 Aujourd'hui à 18:00 • Prêt à démarrer")
        d1.setStyleSheet("color: #4cd137; font-size: 12px; font-weight: 500;")
        c1_layout.addWidget(t1)
        c1_layout.addWidget(v1)
        c1_layout.addWidget(d1)
        grid_layout.addWidget(card1, 0, 0)

        card2 = QFrame()
        card2.setObjectName("card")
        c2_layout = QVBoxLayout(card2)
        c2_layout.setContentsMargins(24, 24, 24, 24)
        c2_layout.setSpacing(8)
        t2 = QLabel("Séance ce Mois")
        t2.setObjectName("card_title")
        v2 = QLabel("12 / 16 Validées")
        v2.setObjectName("card_value")
        d2 = QLabel("📈 75% d'assiduité (Objectif atteint)")
        d2.setStyleSheet("color: #4cd137; font-size: 12px; font-weight: 500;")
        c2_layout.addWidget(t2)
        c2_layout.addWidget(v2)
        c2_layout.addWidget(d2)
        grid_layout.addWidget(card2, 0, 1)

        card3 = QFrame()
        card3.setObjectName("card")
        c3_layout = QVBoxLayout(card3)
        c3_layout.setContentsMargins(24, 24, 24, 24)
        c3_layout.setSpacing(8)
        t3 = QLabel("Charge Totale Soulevée")
        t3.setObjectName("card_title")
        v3 = QLabel("8,450 kg")
        v3.setObjectName("card_value")
        d3 = QLabel("💪 +4.2% par rapport à la semaine dernière")
        d3.setStyleSheet("color: #5c8dff; font-size: 12px; font-weight: 500;")
        c3_layout.addWidget(t3)
        c3_layout.addWidget(v3)
        c3_layout.addWidget(d3)
        grid_layout.addWidget(card3, 1, 0)

        card4 = QFrame()
        card4.setObjectName("card")
        c4_layout = QVBoxLayout(card4)
        c4_layout.setContentsMargins(24, 24, 24, 24)
        c4_layout.setSpacing(8)
        t4 = QLabel("Récupération & Score Sommeil")
        t4.setObjectName("card_title")
        v4 = QLabel("Optimal (88%)")
        v4.setObjectName("card_value")
        d4 = QLabel("⚡ Capacité neuromusculaire maximale")
        d4.setStyleSheet("color: #fbc531; font-size: 12px; font-weight: 500;")
        c4_layout.addWidget(t4)
        c4_layout.addWidget(v4)
        c4_layout.addWidget(d4)
        grid_layout.addWidget(card4, 1, 1)

        layout.addLayout(grid_layout)
        layout.addStretch()
        return widget

    def create_sessions_page(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(35, 35, 35, 35)
        layout.setSpacing(22)

        top_header_layout = QHBoxLayout()
        header_layout = QVBoxLayout()
        header_layout.setSpacing(5)
        title = QLabel("Mes Séances d'Entraînement 🏋️")
        title.setObjectName("header_title")
        subtitle = QLabel("Gérez, planifiez, modifiez et supprimez vos sessions synchronisées avec la base SQLite.")
        subtitle.setObjectName("header_subtitle")
        header_layout.addWidget(title)
        header_layout.addWidget(subtitle)
        
        top_header_layout.addLayout(header_layout)
        top_header_layout.addStretch()

        btn_add = QPushButton("➕ Planifier une séance")
        btn_add.setObjectName("add_btn")
        btn_add.setCursor(Qt.PointingHandCursor)
        btn_add.clicked.connect(self.open_add_session_dialog)
        top_header_layout.addWidget(btn_add, alignment=Qt.AlignRight | Qt.AlignVCenter)

        layout.addLayout(top_header_layout)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")
        
        container = QWidget()
        container.setStyleSheet("background: transparent;")
        container_layout = QVBoxLayout(container)
        container_layout.setSpacing(16)
        container_layout.setContentsMargins(0, 0, 10, 0)

        sessions = self.get_athlete_sessions()

        if not sessions:
            lbl_empty = QLabel("Aucune séance trouvée dans la base de données.")
            lbl_empty.setStyleSheet("color: #8a8d9b; font-size: 14px;")
            container_layout.addWidget(lbl_empty)
        else:
            for s in sessions:
                card = QFrame()
                card.setObjectName("session_card")
                card_layout = QHBoxLayout(card)
                card_layout.setContentsMargins(24, 20, 24, 20)
                
                info_layout = QVBoxLayout()
                info_layout.setSpacing(6)
                
                t_label = QLabel(s["titre"])
                t_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #ffffff;")
                
                det_label = QLabel(f"<span style='color: #5c8dff; font-weight: 600;'>[{s['type_seance']}]</span> Exercices : {s['details']}")
                det_label.setStyleSheet("font-size: 13px; color: #b0b3c1;")
                
                time_label = QLabel(f"📅 {s['date_heure']}")
                time_label.setStyleSheet("font-size: 12px; color: #8a8d9b;")
                
                info_layout.addWidget(t_label)
                info_layout.addWidget(det_label)
                info_layout.addWidget(time_label)
                
                tools_layout = QHBoxLayout()
                tools_layout.setSpacing(10)
                tools_layout.setContentsMargins(0, 6, 0, 0)

                s_dict = dict(s)
                
                btn_edit = QPushButton("✏️ Modifier")
                btn_edit.setObjectName("edit_btn")
                btn_edit.setCursor(Qt.PointingHandCursor)
                btn_edit.clicked.connect(lambda checked=False, data=s_dict: self.open_edit_session_dialog(data))

                btn_delete = QPushButton("🗑️ Supprimer")
                btn_delete.setObjectName("delete_btn")
                btn_delete.setCursor(Qt.PointingHandCursor)
                btn_delete.clicked.connect(lambda checked=False, sid=s["id"]: self.delete_session_from_db(sid))

                tools_layout.addWidget(btn_edit)
                tools_layout.addWidget(btn_delete)
                tools_layout.addStretch()

                info_layout.addLayout(tools_layout)
                card_layout.addLayout(info_layout, stretch=4)

                right_layout = QVBoxLayout()
                right_layout.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
                right_layout.setSpacing(10)

                statut = s["statut"]
                if statut == "Terminé":
                    color = "#4cd137"
                elif statut in ["À venir", "Planifié"]:
                    color = "#5c8dff"
                else:
                    color = "#ff5c5c"

                badge = QLabel(f" {statut} ")
                badge.setStyleSheet(f"background-color: {color}18; color: {color}; border: 1px solid {color}44; border-radius: 6px; padding: 4px 12px; font-size: 11px; font-weight: bold;")
                badge.setAlignment(Qt.AlignCenter)
                
                if statut == "Terminé":
                    btn_action = QPushButton("Voir le bilan")
                    btn_action.setObjectName("secondary_action_btn")
                else:
                    btn_action = QPushButton("Démarrer")
                    btn_action.setObjectName("action_btn")
                    
                btn_action.setCursor(Qt.PointingHandCursor)
                btn_action.clicked.connect(lambda checked=False, data=s_dict: self.handle_session_action(data))

                right_layout.addWidget(badge)
                right_layout.addWidget(btn_action)
                
                card_layout.addLayout(right_layout, stretch=1)
                container_layout.addWidget(card)

        container_layout.addStretch()
        scroll.setWidget(container)
        layout.addWidget(scroll)
        return widget

    def create_stats_page(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(35, 35, 35, 35)
        layout.setSpacing(22)

        title = QLabel("Statistiques & Analyses Avancées 📈")
        title.setObjectName("header_title")
        subtitle = QLabel("Visualisez l'évolution détaillée de vos charges, de votre volume et de votre régularité.")
        subtitle.setObjectName("header_subtitle")

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(10)

        grid_layout = QGridLayout()
        grid_layout.setSpacing(20)

        card1 = QFrame()
        card1.setObjectName("card")
        c1_l = QVBoxLayout(card1)
        c1_l.setContentsMargins(24, 24, 24, 24)
        c1_l.setSpacing(12)
        l1_t = QLabel("Progression des Charges (Records)")
        l1_t.setObjectName("card_title")
        l1_1 = QLabel("• Développé Couché : 95 kg (+5 kg ce mois)")
        l1_2 = QLabel("• Squat : 120 kg (+10 kg ce mois)")
        l1_3 = QLabel("• Soulevé de Terre : 145 kg (Record stable)")
        for l in [l1_1, l1_2, l1_3]:
            l.setStyleSheet("color: #e0e0e0; font-size: 13px;")
        c1_l.addWidget(l1_t)
        c1_l.addWidget(l1_1)
        c1_l.addWidget(l1_2)
        c1_l.addWidget(l1_3)
        grid_layout.addWidget(card1, 0, 0)

        card2 = QFrame()
        card2.setObjectName("card")
        c2_l = QVBoxLayout(card2)
        c2_l.setContentsMargins(24, 24, 24, 24)
        c2_l.setSpacing(12)
        l2_t = QLabel("Répartition des Séances")
        l2_t.setObjectName("card_title")
        l2_1 = QLabel("• Force & Puissance : 40%")
        l2_2 = QLabel("• Hypertrophie / Volume : 35%")
        l2_3 = QLabel("• Endurance & Cardio : 25%")
        for l in [l2_1, l2_2, l2_3]:
            l.setStyleSheet("color: #e0e0e0; font-size: 13px;")
        c2_l.addWidget(l2_t)
        c2_l.addWidget(l2_1)
        c2_l.addWidget(l2_2)
        c2_l.addWidget(l2_3)
        grid_layout.addWidget(card2, 0, 1)

        layout.addLayout(grid_layout)
        layout.addStretch()
        return widget

    def create_profile_page(self, name, email, role):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(35, 35, 35, 35)
        layout.setSpacing(22)

        title = QLabel("Mon Profil Athlète ⚙️")
        title.setObjectName("header_title")
        subtitle = QLabel("Informations personnelles et synchronisation active avec la base de données SQLite.")
        subtitle.setObjectName("header_subtitle")

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(10)

        card = QFrame()
        card.setObjectName("card")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(25, 25, 25, 25)
        cl.setSpacing(14)

        lbl_title = QLabel("Paramètres du compte connectée")
        lbl_title.setObjectName("card_title")

        p1 = QLabel(f"• Nom complet : {name}")
        p2 = QLabel(f"• Adresse e-mail : {email}")
        p3 = QLabel(f"• Rôle utilisateur : {role.capitalize()}")
        p4 = QLabel("• État de la base de données : Synchronisée en temps réel (YO ATHLETS.db)")

        for lbl in [p1, p2, p3, p4]:
            lbl.setStyleSheet("color: #e0e0e0; font-size: 13px;")

        cl.addWidget(lbl_title)
        cl.addWidget(p1)
        cl.addWidget(p2)
        cl.addWidget(p3)
        cl.addWidget(p4)

        layout.addWidget(card)
        layout.addStretch()
        return widget