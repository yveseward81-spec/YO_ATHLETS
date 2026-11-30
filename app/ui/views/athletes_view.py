# app/ui/views/athletes_view.py
import os
import sqlite3
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
    QPushButton, QFrame, QTableWidget, QTableWidgetItem, 
    QHeaderView, QSizePolicy, QDialog, QLineEdit, QComboBox, QMessageBox
)
from app.core.i18n import i18n
from app.ui.theme import Theme
from app.core.database import add_athlete, get_all_athletes


class AddAthleteDialog(QDialog):
    """Boîte de dialogue modale pour créer et enregistrer un nouveau pratiquant."""

    def __init__(self, db_path: str = None, parent=None):
        super().__init__(parent)
        self.db_path = db_path
        self.setWindowTitle("Ajouter un athlète" if i18n.current_lang == "FR" else "Add Athlete")
        self.resize(400, 450)
        
        self.setup_ui()
        i18n.language_changed.connect(self.retranslate_ui)
        self.retranslate_ui()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(16)

        form_card = QFrame()
        form_card.setStyleSheet(f"background-color: {Theme.SURFACE}; border-radius: 12px; border: 1px solid {Theme.BORDER};")
        form_lyt = QVBoxLayout(form_card)
        form_lyt.setContentsMargins(20, 20, 20, 20)
        form_lyt.setSpacing(12)

        self.lbl_title = QLabel()
        self.lbl_title.setStyleSheet(f"font-size: 18px; font-weight: 800; color: {Theme.SECONDARY}; border: none;")
        form_lyt.addWidget(self.lbl_title)

        self.input_first_name = QLineEdit()
        self.input_last_name = QLineEdit()
        self.input_email = QLineEdit()
        self.input_sport = QLineEdit()
        
        self.combo_level = QComboBox()
        self.combo_level.addItems(["Bronze", "Silver", "Gold", "Platinum", "Elite"])

        for widget in (self.input_first_name, self.input_last_name, self.input_email, self.input_sport, self.combo_level):
            widget.setStyleSheet(f"""
                background-color: {Theme.BACKGROUND}; 
                color: {Theme.TEXT_MAIN}; 
                border: 1px solid {Theme.BORDER}; 
                border-radius: 8px; 
                padding: 8px 12px;
                font-size: 13px;
            """)

        self.lbl_fn = QLabel()
        form_lyt.addWidget(self.lbl_fn)
        form_lyt.addWidget(self.input_first_name)

        self.lbl_ln = QLabel()
        form_lyt.addWidget(self.lbl_ln)
        form_lyt.addWidget(self.input_last_name)

        self.lbl_email = QLabel()
        form_lyt.addWidget(self.lbl_email)
        form_lyt.addWidget(self.input_email)

        self.lbl_sport = QLabel()
        form_lyt.addWidget(self.lbl_sport)
        form_lyt.addWidget(self.input_sport)

        self.lbl_level = QLabel()
        form_lyt.addWidget(self.lbl_level)
        form_lyt.addWidget(self.combo_level)

        self.btn_save = QPushButton()
        self.btn_save.setStyleSheet(f"""
            QPushButton {{
                background-color: {Theme.PRIMARY}; color: {Theme.BACKGROUND}; font-weight: 700;
                padding: 10px 18px; border-radius: 8px; border: none; font-size: 13px;
            }}
            QPushButton:hover {{ background-color: {Theme.PRIMARY_HOVER}; }}
        """)
        self.btn_save.setCursor(Qt.PointingHandCursor)
        self.btn_save.clicked.connect(self.save_athlete)
        
        form_lyt.addSpacing(8)
        form_lyt.addWidget(self.btn_save)

        main_layout.addWidget(form_card)

    def retranslate_ui(self):
        is_fr = i18n.current_lang == "FR"
        self.lbl_title.setText("Créer un compte pratiquant" if is_fr else "Create Athlete Account")
        self.lbl_fn.setText("Prénom" if is_fr else "First Name")
        self.lbl_ln.setText("Nom" if is_fr else "Last Name")
        self.lbl_email.setText("Adresse e-mail" if is_fr else "Email Address")
        self.lbl_sport.setText("Discipline / Sport" if is_fr else "Sport")
        self.lbl_level.setText("Niveau initial / Grade" if is_fr else "Initial Level / Grade")
        self.btn_save.setText("Enregistrer" if is_fr else "Save")

        self.input_first_name.setPlaceholderText("Ex: Jean" if is_fr else "E.g., John")
        self.input_last_name.setPlaceholderText("Ex: Dupont" if is_fr else "E.g., Doe")
        self.input_email.setPlaceholderText("Ex: jean.dupont@mail.com" if is_fr else "E.g., john.doe@mail.com")
        self.input_sport.setPlaceholderText("Ex: Judo / Fitness" if is_fr else "E.g., Judo / Fitness")

    def save_athlete(self):
        first_name = self.input_first_name.text().strip()
        last_name = self.input_last_name.text().strip()
        email = self.input_email.text().strip()
        sport = self.input_sport.text().strip()
        level = self.combo_level.currentText().strip()
        is_fr = i18n.current_lang == "FR"

        if not first_name or not last_name:
            QMessageBox.warning(self, "Attention" if is_fr else "Warning", "Veuillez renseigner au moins le prénom et le nom." if is_fr else "Please fill in at least first and last name.")
            return

        success = add_athlete(
            first_name=first_name,
            last_name=last_name,
            email=email,
            sport=sport if sport else "N/A",
            level=level,
            db_path=self.db_path
        )

        if success:
            QMessageBox.information(self, "Succès" if is_fr else "Success", "Athlète enregistré avec succès !" if is_fr else "Athlete successfully registered!")
            self.accept()
        else:
            QMessageBox.critical(self, "Erreur" if is_fr else "Error", "Impossible d'enregistrer l'athlète dans la base de données." if is_fr else "Unable to save athlete to database.")


class AthletesView(QWidget):
    """Vue de gestion des athlètes avec affichage du niveau et des points XP."""

    def __init__(self, db_path: str = None, parent=None):
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.MinimumExpanding)

        if db_path and os.path.exists(db_path):
            self.db_path = db_path
        else:
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
            self.db_path = os.path.join(base_dir, "database", "yo_athlets.db")

        self.setup_ui()
        self.load_athletes()

        i18n.language_changed.connect(self.retranslate_ui)
        self.retranslate_ui()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(16)

        header_card = QFrame()
        header_card.setStyleSheet(f"background-color: {Theme.SURFACE}; border-radius: 12px; border: 1px solid {Theme.BORDER};")
        header_lyt = QHBoxLayout(header_card)
        header_lyt.setContentsMargins(20, 16, 20, 16)

        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        self.lbl_title = QLabel()
        self.lbl_title.setStyleSheet(f"font-size: 20px; font-weight: 800; color: {Theme.SECONDARY}; border: none;")
        self.lbl_subtitle = QLabel()
        self.lbl_subtitle.setStyleSheet(f"font-size: 13px; color: {Theme.TEXT_MUTED}; border: none;")
        title_box.addWidget(self.lbl_title)
        title_box.addWidget(self.lbl_subtitle)

        header_lyt.addLayout(title_box)
        header_lyt.addStretch()

        self.btn_add_athlete = QPushButton()
        self.btn_add_athlete.setCursor(Qt.PointingHandCursor)
        self.btn_add_athlete.setStyleSheet(f"""
            QPushButton {{
                background-color: {Theme.PRIMARY};
                color: {Theme.BACKGROUND};
                font-weight: 800;
                font-size: 13px;
                padding: 10px 20px;
                border-radius: 8px;
                border: none;
            }}
            QPushButton:hover {{
                background-color: {Theme.PRIMARY_HOVER};
            }}
        """)
        self.btn_add_athlete.clicked.connect(self.open_add_athlete_dialog)
        header_lyt.addWidget(self.btn_add_athlete)

        main_layout.addWidget(header_card)

        table_card = QFrame()
        table_card.setStyleSheet(f"background-color: {Theme.SURFACE}; border-radius: 12px; border: 1px solid {Theme.BORDER};")
        table_lyt = QVBoxLayout(table_card)
        table_lyt.setContentsMargins(16, 16, 16, 16)

        self.table_athletes = QTableWidget()
        self.table_athletes.setColumnCount(6)
        
        header = self.table_athletes.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Stretch)

        self.table_athletes.verticalHeader().setDefaultSectionSize(50)
        self.table_athletes.verticalHeader().setVisible(False)
        self.table_athletes.setStyleSheet(f"""
            QTableWidget {{ 
                background-color: transparent; border: none; gridline-color: {Theme.BORDER}; 
                font-size: 13px; color: {Theme.TEXT_MAIN}; 
            }}
            QHeaderView::section {{ 
                background-color: {Theme.BACKGROUND}; color: {Theme.TEXT_MUTED}; 
                font-weight: 700; border: none; padding: 10px; 
            }}
            QTableWidget::item {{ 
                padding: 8px 12px; color: {Theme.TEXT_MAIN}; border-bottom: 1px solid {Theme.BORDER};
            }}
        """)

        table_lyt.addWidget(self.table_athletes)
        main_layout.addWidget(table_card, stretch=1)

    def open_add_athlete_dialog(self):
        dialog = AddAthleteDialog(db_path=self.db_path, parent=self)
        if dialog.exec():
            self.load_athletes()

    def load_athletes(self):
        if not os.path.exists(self.db_path):
            return
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT id, first_name, last_name, email, sport, level, xp_points FROM athletes ORDER BY last_name ASC;")
            rows = cursor.fetchall()
            conn.close()

            self.table_athletes.setRowCount(0)
            for row_idx, r in enumerate(rows):
                self.table_athletes.insertRow(row_idx)
                
                self.table_athletes.setItem(row_idx, 0, QTableWidgetItem(f"#{r['id']}"))
                self.table_athletes.setItem(row_idx, 1, QTableWidgetItem(f"{r['first_name']} {r['last_name']}"))
                self.table_athletes.setItem(row_idx, 2, QTableWidgetItem(str(r['email'] or "-")))
                self.table_athletes.setItem(row_idx, 3, QTableWidgetItem(str(r['sport'] or "-")))
                self.table_athletes.setItem(row_idx, 4, QTableWidgetItem(str(r['level'] or "Bronze")))
                self.table_athletes.setItem(row_idx, 5, QTableWidgetItem(f"{r['xp_points'] or 0} XP"))

        except Exception as e:
            print(f"[AthletesView] Erreur chargement : {e}")

    def retranslate_ui(self):
        is_fr = i18n.current_lang == "FR"

        self.lbl_title.setText("Gestion des Athlètes" if is_fr else "Athletes Management")
        self.lbl_subtitle.setText("Suivi et administration de vos pratiquants, niveaux et grades" if is_fr else "Tracking and administration of your athletes, levels and grades")
        self.btn_add_athlete.setText("Ajouter des athlètes" if is_fr else "Add Athletes")

        headers = ["ID", "Nom complet", "Email", "Sport", "Niveau", "Points XP"] if is_fr else ["ID", "Full Name", "Email", "Sport", "Level", "XP Points"]
        self.table_athletes.setHorizontalHeaderLabels(headers)
        self.load_athletes()