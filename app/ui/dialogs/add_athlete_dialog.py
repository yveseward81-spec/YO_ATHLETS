# app/ui/dialogs/add_athlete_dialog.py
import os
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox, QDialog, QFrame, QLabel, 
    QLineEdit, QMessageBox, QPushButton, QVBoxLayout
)
from app.core.database import add_athlete
from app.core.i18n import i18n
from app.ui.theme import Theme


class AddAthleteDialog(QDialog):
    """Fenêtre modale Cyber-Fitness conforme pour ajouter un nouveau pratiquant."""

    def __init__(self, db_path: str = None, parent=None):
        super().__init__(parent)

        if db_path:
            self.db_path = db_path
        else:
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
            self.db_path = os.path.join(base_dir, "database", "yo_athlets.db")

        self.setWindowTitle("Ajouter un athlète — YO ATHLETS")
        self.setFixedSize(420, 480)
        self.setStyleSheet(f"background-color: {Theme.BACKGROUND};")

        self.setup_ui()
        i18n.language_changed.connect(self.retranslate_ui)
        self.retranslate_ui()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(24, 24, 24, 24)
        main_layout.setSpacing(16)

        form_card = QFrame()
        form_card.setStyleSheet(f"""
            QFrame {{
                background-color: {Theme.SURFACE}; 
                border-radius: 12px; 
                border: 1px solid {Theme.BORDER};
            }}
        """)
        form_lyt = QVBoxLayout(form_card)
        form_lyt.setContentsMargins(20, 20, 20, 20)
        form_lyt.setSpacing(10)

        self.lbl_title = QLabel()
        self.lbl_title.setStyleSheet(f"""
            font-size: 18px; 
            font-weight: 800; 
            color: {Theme.SECONDARY}; 
            border: none;
        """)
        form_lyt.addWidget(self.lbl_title)

        field_style = f"""
            background-color: {Theme.BACKGROUND}; 
            color: {Theme.TEXT_MAIN}; 
            border: 1px solid {Theme.BORDER}; 
            border-radius: 8px; 
            padding: 8px 12px;
            font-size: 13px;
        """

        self.lbl_fn = QLabel()
        self.lbl_fn.setStyleSheet(f"color: {Theme.TEXT_MUTED}; font-weight: 600; font-size: 12px; border: none;")
        self.input_first_name = QLineEdit()
        self.input_first_name.setStyleSheet(field_style)

        self.lbl_ln = QLabel()
        self.lbl_ln.setStyleSheet(f"color: {Theme.TEXT_MUTED}; font-weight: 600; font-size: 12px; border: none;")
        self.input_last_name = QLineEdit()
        self.input_last_name.setStyleSheet(field_style)

        self.lbl_sport = QLabel()
        self.lbl_sport.setStyleSheet(f"color: {Theme.TEXT_MUTED}; font-weight: 600; font-size: 12px; border: none;")
        self.input_sport = QLineEdit()
        self.input_sport.setStyleSheet(field_style)

        self.lbl_level = QLabel()
        self.lbl_level.setStyleSheet(f"color: {Theme.TEXT_MUTED}; font-weight: 600; font-size: 12px; border: none;")
        self.combo_level = QComboBox()
        self.combo_level.setStyleSheet(field_style)
        self.combo_level.addItems(["Bronze", "Silver", "Gold", "Platinum", "Elite"])

        form_lyt.addWidget(self.lbl_fn)
        form_lyt.addWidget(self.input_first_name)
        form_lyt.addWidget(self.lbl_ln)
        form_lyt.addWidget(self.input_last_name)
        form_lyt.addWidget(self.lbl_sport)
        form_lyt.addWidget(self.input_sport)
        form_lyt.addWidget(self.lbl_level)
        form_lyt.addWidget(self.combo_level)

        self.btn_save = QPushButton()
        self.btn_save.setStyleSheet(f"""
            QPushButton {{
                background-color: {Theme.PRIMARY}; 
                color: #0A0F1D; 
                font-weight: 800;
                padding: 12px 18px; 
                border-radius: 8px; 
                border: none; 
                font-size: 13px;
            }}
            QPushButton:hover {{ 
                background-color: {Theme.PRIMARY_HOVER}; 
            }}
        """)
        self.btn_save.setCursor(Qt.PointingHandCursor)
        self.btn_save.clicked.connect(self.save_athlete)

        form_lyt.addSpacing(10)
        form_lyt.addWidget(self.btn_save)

        main_layout.addWidget(form_card)

    def retranslate_ui(self):
        is_fr = i18n.current_lang == "FR"

        self.lbl_title.setText("⚡ Nouveau Pratiquant" if is_fr else "⚡ New Athlete")
        self.lbl_fn.setText("Prénom" if is_fr else "First Name")
        self.lbl_ln.setText("Nom" if is_fr else "Last Name")
        self.lbl_sport.setText("Discipline / Sport" if is_fr else "Sport")
        self.lbl_level.setText("Niveau initial / Grade" if is_fr else "Initial Level / Grade")
        self.btn_save.setText("Enregistrer l'Athlète" if is_fr else "Save Athlete")

        self.input_first_name.setPlaceholderText("Ex: Alex" if is_fr else "E.g., Alex")
        self.input_last_name.setPlaceholderText("Ex: Vance" if is_fr else "E.g., Vance")
        self.input_sport.setPlaceholderText("Ex: Street Workout" if is_fr else "E.g., Calisthenics")

    def save_athlete(self):
        first_name = self.input_first_name.text().strip()
        last_name = self.input_last_name.text().strip()
        sport = self.input_sport.text().strip()
        level = self.combo_level.currentText().strip()

        is_fr = i18n.current_lang == "FR"
        if not first_name or not last_name:
            QMessageBox.warning(
                self, 
                "Attention" if is_fr else "Warning", 
                "Veuillez renseigner au moins le prénom et le nom." if is_fr else "Please provide at least first and last name."
            )
            return

        success = add_athlete(
            first_name=first_name,
            last_name=last_name,
            sport=sport,
            level=level,
            db_path=self.db_path
        )

        if success:
            QMessageBox.information(
                self, 
                "Succès" if is_fr else "Success", 
                "Athlète enregistré avec succès !" if is_fr else "Athlete registered successfully!"
            )
            self.accept()
        else:
            QMessageBox.critical(
                self, 
                "Erreur" if is_fr else "Error", 
                "Impossible d'enregistrer l'athlète." if is_fr else "Failed to register athlete."
            )