# app/ui/dialogs/athlete_dialog.py
import sqlite3
import os
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
    QComboBox, QDateEdit, QTextEdit, QPushButton, QFormLayout, QMessageBox
)
from PySide6.QtCore import Qt, QDate
from app.core.i18n import i18n


class AthleteDialog(QDialog):
    """Dialogue modal pour la création et l'édition d'un athlète."""

    def __init__(self, db_path: str, athlete_id: int = None, parent=None):
        super().__init__(parent)
        self.db_path = db_path
        self.athlete_id = athlete_id

        self.setFixedWidth(450)
        self.setup_ui()

        if self.athlete_id:
            self.load_athlete_data()

        i18n.language_changed.connect(self.retranslate_ui)
        self.retranslate_ui()

    def setup_ui(self):
        self.setStyleSheet("""
            QDialog { background-color: #FFFFFF; font-family: 'Segoe UI', Inter, sans-serif; }
            QLabel { color: #0F172A; font-weight: 600; font-size: 13px; }
            QLineEdit, QComboBox, QDateEdit, QTextEdit {
                background-color: #F8FAFC; border: 1px solid #CBD5E1;
                border-radius: 8px; padding: 8px; font-size: 13px; color: #0F172A;
            }
            QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QTextEdit:focus {
                border: 1px solid #2563EB; background-color: #FFFFFF;
            }
            QPushButton#btn_save {
                background-color: #2563EB; color: white; font-weight: 700;
                padding: 10px; border-radius: 8px; border: none;
            }
            QPushButton#btn_save:hover { background-color: #1D4ED8; }
            QPushButton#btn_cancel {
                background-color: #F1F5F9; color: #475569; font-weight: 600;
                padding: 10px; border-radius: 8px; border: 1px solid #CBD5E1;
            }
            QPushButton#btn_cancel:hover { background-color: #E2E8F0; }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)

        # En-tête
        self.lbl_modal_title = QLabel()
        self.lbl_modal_title.setStyleSheet("font-size: 18px; font-weight: 800; color: #1E3A8A;")
        layout.addWidget(self.lbl_modal_title)

        # Formulaire
        form = QFormLayout()
        form.setSpacing(12)

        self.lbl_first_name = QLabel()
        self.txt_first_name = QLineEdit()

        self.lbl_last_name = QLabel()
        self.txt_last_name = QLineEdit()

        self.lbl_sport = QLabel()
        self.combo_sport = QComboBox()
        self.combo_sport.addItems(["Football", "Basketball", "Tennis", "Athlétisme", "Natation", "Crossfit", "Autre"])

        self.lbl_level = QLabel()
        self.combo_level = QComboBox()
        self.combo_level.addItems(["Bronze", "Silver", "Gold", "Elite"])

        self.lbl_dob = QLabel()
        self.date_dob = QDateEdit(QDate.currentDate().addYears(-20))
        self.date_dob.setCalendarPopup(True)

        self.lbl_notes = QLabel()
        self.txt_notes = QTextEdit()
        self.txt_notes.setFixedHeight(70)

        form.addRow(self.lbl_first_name, self.txt_first_name)
        form.addRow(self.lbl_last_name, self.txt_last_name)
        form.addRow(self.lbl_sport, self.combo_sport)
        form.addRow(self.lbl_level, self.combo_level)
        form.addRow(self.lbl_dob, self.date_dob)
        form.addRow(self.lbl_notes, self.txt_notes)

        layout.addLayout(form)

        # Boutons d'action
        btn_box = QHBoxLayout()
        self.btn_cancel = QPushButton()
        self.btn_cancel.setObjectName("btn_cancel")
        self.btn_cancel.setCursor(Qt.PointingHandCursor)
        self.btn_cancel.clicked.connect(self.reject)

        self.btn_save = QPushButton()
        self.btn_save.setObjectName("btn_save")
        self.btn_save.setCursor(Qt.PointingHandCursor)
        self.btn_save.clicked.connect(self.save_athlete)

        btn_box.addWidget(self.btn_cancel)
        btn_box.addWidget(self.btn_save)
        layout.addLayout(btn_box)

    def retranslate_ui(self):
        is_fr = i18n.current_lang == "FR"

        if self.athlete_id:
            self.lbl_modal_title.setText("✏️ Modifier l'Athlète" if is_fr else "✏️ Edit Athlete")
        else:
            self.lbl_modal_title.setText("👤 Ajouter un Athlète" if is_fr else "👤 Add New Athlete")

        self.lbl_first_name.setText("Prénom :" if is_fr else "First Name:")
        self.lbl_last_name.setText("Nom :" if is_fr else "Last Name:")
        self.lbl_sport.setText("Sport / Discipline :" if is_fr else "Sport / Discipline:")
        self.lbl_level.setText("Niveau :" if is_fr else "Level:")
        self.lbl_dob.setText("Date de naissance :" if is_fr else "Date of Birth:")
        self.lbl_notes.setText("Notes :" if is_fr else "Notes:")

        self.btn_cancel.setText("Annuler" if is_fr else "Cancel")
        self.btn_save.setText("Enregistrer" if is_fr else "Save")

    def load_athlete_data(self):
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("""
                SELECT first_name, last_name, sport, level, birth_date, notes 
                FROM athletes WHERE id = ?;
            """, (self.athlete_id,))
            row = cursor.fetchone()
            conn.close()

            if row:
                self.txt_first_name.setText(row[0] or "")
                self.txt_last_name.setText(row[1] or "")
                
                if row[2]:
                    idx = self.combo_sport.findText(row[2])
                    if idx >= 0: self.combo_sport.setCurrentIndex(idx)
                if row[3]:
                    idx = self.combo_level.findText(row[3])
                    if idx >= 0: self.combo_level.setCurrentIndex(idx)
                
                if row[4]:
                    self.date_dob.setDate(QDate.fromString(row[4], "yyyy-MM-dd"))
                if row[5]:
                    self.txt_notes.setText(row[5])
        except Exception as e:
            print(f"[AthleteDialog] Erreur chargement : {e}")

    def save_athlete(self):
        first_name = self.txt_first_name.text().strip()
        last_name = self.txt_last_name.text().strip()

        if not first_name or not last_name:
            is_fr = i18n.current_lang == "FR"
            QMessageBox.warning(
                self, 
                "Erreur de validation" if is_fr else "Validation Error",
                "Le prénom et le nom sont obligatoires." if is_fr else "First name and last name are required."
            )
            return

        sport = self.combo_sport.currentText()
        level = self.combo_level.currentText()
        dob_str = self.date_dob.date().toString("yyyy-MM-dd")
        notes = self.txt_notes.toPlainText().strip()

        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            if self.athlete_id:
                cursor.execute("""
                    UPDATE athletes 
                    SET first_name = ?, last_name = ?, sport = ?, level = ?, birth_date = ?, notes = ?
                    WHERE id = ?;
                """, (first_name, last_name, sport, level, dob_str, notes, self.athlete_id))
            else:
                cursor.execute("""
                    INSERT INTO athletes (first_name, last_name, sport, level, birth_date, notes, xp_points)
                    VALUES (?, ?, ?, ?, ?, ?, 0);
                """, (first_name, last_name, sport, level, dob_str, notes))

            conn.commit()
            conn.close()
            self.accept()
        except Exception as e:
            print(f"[AthleteDialog] Erreur sauvegarde : {e}")