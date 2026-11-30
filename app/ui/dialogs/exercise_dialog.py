# app/ui/dialogs/exercise_dialog.py
import sqlite3
import os
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
    QComboBox, QTextEdit, QPushButton, QFormLayout, QMessageBox
)
from PySide6.QtCore import Qt
from app.core.i18n import i18n


class ExerciseDialog(QDialog):
    """Dialogue modal pour l'ajout d'un exercice dans la bibliothèque."""

    def __init__(self, db_path: str, parent=None):
        super().__init__(parent)
        self.db_path = db_path

        self.setFixedWidth(420)
        self.setup_ui()

        i18n.language_changed.connect(self.retranslate_ui)
        self.retranslate_ui()

    def setup_ui(self):
        self.setStyleSheet("""
            QDialog { background-color: #FFFFFF; font-family: 'Segoe UI', Inter, sans-serif; }
            QLabel { color: #0F172A; font-weight: 600; font-size: 13px; }
            QLineEdit, QComboBox, QTextEdit {
                background-color: #F8FAFC; border: 1px solid #CBD5E1;
                border-radius: 8px; padding: 8px; font-size: 13px; color: #0F172A;
            }
            QLineEdit:focus, QComboBox:focus, QTextEdit:focus {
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

        self.lbl_name = QLabel()
        self.txt_name = QLineEdit()

        self.lbl_category = QLabel()
        self.combo_category = QComboBox()

        self.lbl_muscle = QLabel()
        self.txt_muscle = QLineEdit()

        self.lbl_description = QLabel()
        self.txt_description = QTextEdit()
        self.txt_description.setMaximumHeight(80)

        form.addRow(self.lbl_name, self.txt_name)
        form.addRow(self.lbl_category, self.combo_category)
        form.addRow(self.lbl_muscle, self.txt_muscle)
        form.addRow(self.lbl_description, self.txt_description)

        layout.addLayout(form)

        # Boutons
        btn_box = QHBoxLayout()
        self.btn_cancel = QPushButton()
        self.btn_cancel.setObjectName("btn_cancel")
        self.btn_cancel.setCursor(Qt.PointingHandCursor)
        self.btn_cancel.clicked.connect(self.reject)

        self.btn_save = QPushButton()
        self.btn_save.setObjectName("btn_save")
        self.btn_save.setCursor(Qt.PointingHandCursor)
        self.btn_save.clicked.connect(self.save_exercise)

        btn_box.addWidget(self.btn_cancel)
        btn_box.addWidget(self.btn_save)
        layout.addLayout(btn_box)

    def retranslate_ui(self):
        is_fr = i18n.current_lang == "FR"

        self.lbl_modal_title.setText("💪 Nouvel Exercice" if is_fr else "💪 New Exercise")
        self.lbl_name.setText("Nom de l'exercice :" if is_fr else "Exercise Name:")
        self.lbl_category.setText("Catégorie :" if is_fr else "Category:")
        self.lbl_muscle.setText("Groupe musculaire :" if is_fr else "Muscle Group:")
        self.lbl_description.setText("Description :" if is_fr else "Description:")

        self.btn_cancel.setText("Annuler" if is_fr else "Cancel")
        self.btn_save.setText("Enregistrer" if is_fr else "Save")

        self.combo_category.clear()
        if is_fr:
            self.combo_category.addItems(["Musculation", "Cardio", "Mobilité", "Haltérophilie", "Autre"])
        else:
            self.combo_category.addItems(["Strength", "Cardio", "Mobility", "Weightlifting", "Other"])

    def save_exercise(self):
        name = self.txt_name.text().strip()
        category = self.combo_category.currentText()
        muscle_group = self.txt_muscle.text().strip()
        description = self.txt_description.toPlainText().strip()

        if not name:
            is_fr = i18n.current_lang == "FR"
            QMessageBox.warning(
                self,
                "Champ requis" if is_fr else "Required Field",
                "Le nom de l'exercice est obligatoire." if is_fr else "Exercise name is required."
            )
            return

        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO library_exercises (name, category, muscle_group, description)
                VALUES (?, ?, ?, ?);
            """, (name, category, muscle_group, description))

            conn.commit()
            conn.close()
            self.accept()
        except Exception as e:
            print(f"[ExerciseDialog] Erreur sauvegarde : {e}")