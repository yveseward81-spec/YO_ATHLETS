import sqlite3
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QComboBox, QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox, QFileDialog
)
from PySide6.QtCore import Qt


class WorkoutDialog(QDialog):
    """Dialogue de création et de configuration d'une séance d'entraînement."""

    def __init__(self, db_path: str, parent=None):
        super().__init__(parent)
        self.db_path = db_path
        self.setWindowTitle("Créer une nouvelle séance")
        self.resize(550, 450)
        self.setStyleSheet("""
            QDialog { background-color: #1E1E2E; color: #CDD6F4; }
            QLabel { color: #CDD6F4; font-weight: bold; }
            QLineEdit, QComboBox {
                background-color: #181825; color: #CDD6F4;
                border: 1px solid #45475A; border-radius: 6px; padding: 6px;
            }
            QComboBox QAbstractItemView {
                background-color: #1E1E2E; color: #CDD6F4;
                selection-background-color: #313244;
            }
            QTableWidget {
                background-color: #181825; color: #CDD6F4;
                gridline-color: #313244; border: 1px solid #45475A;
            }
            QHeaderView::section {
                background-color: #11111B; color: #89B4FA; font-weight: bold;
            }
        """)

        self.init_ui()
        self.load_athletes()
        self.load_exercises()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        # Sélection du pratiquant et titre de la séance
        top_layout = QHBoxLayout()
        lbl_athlete = QLabel("Pratiquant :")
        self.combo_athlete = QComboBox()
        top_layout.addWidget(lbl_athlete)
        top_layout.addWidget(self.combo_athlete, stretch=1)
        layout.addLayout(top_layout)

        title_layout = QHBoxLayout()
        lbl_title = QLabel("Titre séance :")
        self.input_title = QLineEdit()
        self.input_title.setPlaceholderText("Ex: Séance Push / Haut du corps")
        title_layout.addWidget(lbl_title)
        title_layout.addWidget(self.input_title, stretch=1)
        layout.addLayout(title_layout)

        # Ajout d'exercice
        ex_layout = QHBoxLayout()
        lbl_ex = QLabel("Exercice :")
        self.combo_exercises = QComboBox()
        btn_add_ex = QPushButton("➕ Ajouter l'exercice")
        btn_add_ex.setStyleSheet("""
            QPushButton {
                background-color: #89B4FA; color: #11111B; font-weight: bold;
                border-radius: 4px; padding: 6px 12px;
            }
            QPushButton:hover { background-color: #B4BEFE; }
        """)
        btn_add_ex.clicked.connect(self.add_exercise_to_table)

        ex_layout.addWidget(lbl_ex)
        ex_layout.addWidget(self.combo_exercises, stretch=1)
        ex_layout.addWidget(btn_add_ex)
        layout.addLayout(ex_layout)

        # Tableau des exercices
        self.table_exercises = QTableWidget(0, 3)
        self.table_exercises.setHorizontalHeaderLabels(["Exercice", "Séries prévues", "Action"])
        self.table_exercises.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.table_exercises.setColumnWidth(1, 120)
        self.table_exercises.setColumnWidth(2, 80)
        layout.addWidget(self.table_exercises)

        # Boutons d'action
        btn_box = QHBoxLayout()
        btn_save = QPushButton("💾 Enregistrer la séance")
        btn_save.setStyleSheet("""
            QPushButton {
                background-color: #A6E3A1; color: #11111B; font-weight: bold;
                border-radius: 6px; padding: 8px 16px;
            }
            QPushButton:hover { background-color: #94E2D5; }
        """)
        btn_cancel = QPushButton("Annuler")
        btn_cancel.setStyleSheet("""
            QPushButton {
                background-color: #45475A; color: #CDD6F4; font-weight: bold;
                border-radius: 6px; padding: 8px 16px;
            }
        """)

        btn_box.addStretch()
        btn_box.addWidget(btn_cancel)
        btn_box.addWidget(btn_save)

        btn_cancel.clicked.connect(self.reject)
        btn_save.clicked.connect(self.save_workout)
        layout.addLayout(btn_box)

    def load_athletes(self):
        self.combo_athlete.clear()
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT id, prenom || ' ' || nom FROM athletes ORDER BY nom, prenom;")
                for a_id, nom in cursor.fetchall():
                    self.combo_athlete.addItem(nom, a_id)
        except Exception as e:
            print(f"Erreur chargement athlètes : {e}")

    def load_exercises(self):
        self.combo_exercises.clear()
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT DISTINCT nom FROM exercices ORDER BY nom ASC;")
                for row in cursor.fetchall():
                    self.combo_exercises.addItem(row[0])
        except Exception as e:
            print(f"Erreur chargement exercices : {e}")

    def add_exercise_to_table(self):
        selected_ex = self.combo_exercises.currentText()
        if not selected_ex:
            return

        row = self.table_exercises.rowCount()
        self.table_exercises.insertRow(row)

        item_ex = QTableWidgetItem(selected_ex)
        item_sets = QTableWidgetItem("3")
        item_ex.setFlags(item_ex.flags() ^ Qt.ItemIsEditable)

        btn_del = QPushButton("🗑️")
        btn_del.setStyleSheet("background: transparent; color: #F38BA8; border: none;")
        btn_del.clicked.connect(lambda: self.table_exercises.removeRow(self.table_exercises.currentRow()))

        self.table_exercises.setItem(row, 0, item_ex)
        self.table_exercises.setItem(row, 1, item_sets)
        self.table_exercises.setCellWidget(row, 2, btn_del)

    def save_workout(self):
        athlete_id = self.combo_athlete.currentData()
        title = self.input_title.text().strip() or "Nouvelle Séance"

        if not athlete_id:
            QMessageBox.warning(self, "Attention", "Veuillez sélectionner un pratiquant.")
            return

        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO seances (athlete_id, titre, statut) VALUES (?, ?, ?);",
                    (athlete_id, title, "En attente")
                )
                conn.commit()
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Erreur BDD", f"Impossible de sauvegarder la séance : {e}")


class AuthDialog(QDialog):
    """Dialogue de connexion utilisateur."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Authentification")
        self.resize(320, 200)
        self.setStyleSheet("""
            QDialog { background-color: #1E1E2E; color: #CDD6F4; }
            QLabel { color: #CDD6F4; font-weight: bold; }
            QLineEdit {
                background-color: #181825; color: #CDD6F4;
                border: 1px solid #45475A; border-radius: 6px; padding: 6px;
            }
            QPushButton {
                background-color: #89B4FA; color: #11111B; font-weight: bold;
                border-radius: 6px; padding: 8px 16px;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        layout.addWidget(QLabel("Nom d'utilisateur :"))
        self.input_username = QLineEdit()
        layout.addWidget(self.input_username)

        layout.addWidget(QLabel("Mot de passe :"))
        self.input_password = QLineEdit()
        self.input_password.setEchoMode(QLineEdit.Password)
        layout.addWidget(self.input_password)

        btn_connect = QPushButton("Connexion")
        btn_connect.clicked.connect(self.accept)
        layout.addWidget(btn_connect)


class MediaUploadDialog(QDialog):
    """Dialogue d'importation de médias."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Ajouter un média")
        self.resize(380, 160)
        self.setStyleSheet("""
            QDialog { background-color: #1E1E2E; color: #CDD6F4; }
            QLabel { color: #CDD6F4; font-weight: bold; }
            QLineEdit {
                background-color: #181825; color: #CDD6F4;
                border: 1px solid #45475A; border-radius: 6px; padding: 6px;
            }
            QPushButton {
                background-color: #89B4FA; color: #11111B; font-weight: bold;
                border-radius: 6px; padding: 6px 12px;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        layout.addWidget(QLabel("Fichier média :"))
        file_layout = QHBoxLayout()
        self.input_path = QLineEdit()
        btn_browse = QPushButton("Parcourir...")
        btn_browse.clicked.connect(self.browse_file)
        file_layout.addWidget(self.input_path)
        file_layout.addWidget(btn_browse)
        layout.addLayout(file_layout)

        btn_box = QHBoxLayout()
        btn_save = QPushButton("Importer")
        btn_save.setStyleSheet("background-color: #A6E3A1;")
        btn_save.clicked.connect(self.accept)
        btn_cancel = QPushButton("Annuler")
        btn_cancel.setStyleSheet("background-color: #45475A; color: #CDD6F4;")
        btn_cancel.clicked.connect(self.reject)

        btn_box.addStretch()
        btn_box.addWidget(btn_cancel)
        btn_box.addWidget(btn_save)
        layout.addLayout(btn_box)

    def browse_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Choisir un média", "", "Images/Vidéos (*.png *.jpg *.jpeg *.mp4 *.mov)"
        )
        if path:
            self.input_path.setText(path)


class SettingsDialog(QDialog):
    """Dialogue de gestion des paramètres."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Paramètres")
        self.resize(350, 180)
        self.setStyleSheet("""
            QDialog { background-color: #1E1E2E; color: #CDD6F4; }
            QLabel { color: #CDD6F4; font-weight: bold; }
            QComboBox {
                background-color: #181825; color: #CDD6F4;
                border: 1px solid #45475A; border-radius: 6px; padding: 6px;
            }
            QPushButton {
                background-color: #89B4FA; color: #11111B; font-weight: bold;
                border-radius: 6px; padding: 8px 16px;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        layout.addWidget(QLabel("Thème de l'application :"))
        self.combo_theme = QComboBox()
        self.combo_theme.addItems(["Sombre (Catppuccin)", "Clair"])
        layout.addWidget(self.combo_theme)

        btn_box = QHBoxLayout()
        btn_save = QPushButton("Enregistrer")
        btn_save.setStyleSheet("background-color: #A6E3A1;")
        btn_save.clicked.connect(self.accept)
        btn_cancel = QPushButton("Annuler")
        btn_cancel.setStyleSheet("background-color: #45475A; color: #CDD6F4;")
        btn_cancel.clicked.connect(self.reject)

        btn_box.addStretch()
        btn_box.addWidget(btn_cancel)
        btn_box.addWidget(btn_save)
        layout.addLayout(btn_box)