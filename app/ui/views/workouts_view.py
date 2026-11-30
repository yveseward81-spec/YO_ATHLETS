# app/ui/views/workouts_view.py
import os
import sqlite3
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, 
    QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox, QCheckBox,
    QDialog, QFormLayout, QLineEdit, QComboBox, QDateEdit, QSpinBox, QDialogButtonBox, QListView
)
from PySide6.QtCore import Qt, QDate
from app.ui.theme import Theme
from app.core.i18n import i18n


class NewWorkoutDialog(QDialog):
    """Dialogue de création d'une nouvelle séance conforme à la stack et au thème Theme."""

    def __init__(self, db_path: str, parent=None):
        super().__init__(parent)
        self.db_path = db_path
        self.setWindowTitle("Créer une nouvelle séance" if getattr(i18n, "current_lang", "FR") == "FR" else "Create New Workout")
        self.setFixedWidth(420)
        self.setStyleSheet(f"""
            QDialog {{
                background-color: {Theme.SURFACE};
                color: {Theme.TEXT_MAIN};
                border: 1px solid {Theme.BORDER};
                border-radius: 12px;
            }}
            QLabel {{
                color: {Theme.PRIMARY};
                font-weight: 700;
            }}
            QLineEdit, QDateEdit, QSpinBox, QComboBox {{
                background-color: {Theme.BACKGROUND};
                color: {Theme.TEXT_MAIN};
                border: 1px solid {Theme.BORDER};
                border-radius: 8px;
                padding: 8px 12px;
            }}
            QLineEdit:focus, QDateEdit:focus, QSpinBox:focus, QComboBox:focus {{
                border: 1px solid {Theme.PRIMARY};
            }}
            QComboBox QAbstractItemView {{
                background-color: {Theme.SURFACE};
                color: {Theme.TEXT_MAIN};
                selection-background-color: {Theme.BORDER};
                selection-color: {Theme.PRIMARY};
            }}
            QPushButton {{
                background-color: {Theme.PRIMARY};
                color: {Theme.BACKGROUND};
                font-weight: 800;
                border-radius: 8px;
                padding: 10px 18px;
                border: none;
            }}
            QPushButton:hover {{
                background-color: {Theme.PRIMARY_HOVER};
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        form = QFormLayout()
        form.setSpacing(12)

        # Choix de l'athlète
        self.combo_athlete = QComboBox()
        self.combo_athlete.setView(QListView())
        self._load_athletes_combo()

        # Titre
        self.input_titre = QLineEdit()
        self.input_titre.setPlaceholderText("Ex: Séance Force Maximale")

        # Date
        self.input_date = QDateEdit()
        self.input_date.setCalendarPopup(True)
        self.input_date.setDate(QDate.currentDate())

        # Durée (minutes)
        self.spin_duration = QSpinBox()
        self.spin_duration.setRange(10, 300)
        self.spin_duration.setValue(60)
        self.spin_duration.setSuffix(" min")

        # Statut
        self.combo_statut = QComboBox()
        self.combo_statut.setView(QListView())
        self.combo_statut.addItems(["Planifiée", "Exécutée", "Annulée"])

        form.addRow("Pratiquant :", self.combo_athlete)
        form.addRow("Titre :", self.input_titre)
        form.addRow("Date :", self.input_date)
        form.addRow("Durée :", self.spin_duration)
        form.addRow("Statut :", self.combo_statut)

        layout.addLayout(form)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.validate_and_accept)
        buttons.rejected.connect(self.reject)
        
        for btn in buttons.buttons():
            btn.setCursor(Qt.PointingHandCursor)

        layout.addWidget(buttons)

    def _load_athletes_combo(self):
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT id, first_name, last_name FROM athletes ORDER BY last_name, first_name;")
                rows = cursor.fetchall()
                for ath_id, first_name, last_name in rows:
                    self.combo_athlete.addItem(f"{first_name} {last_name}", ath_id)
        except Exception as e:
            print(f"[NewWorkoutDialog] Erreur chargement athlètes : {e}")

    def validate_and_accept(self):
        if not self.input_titre.text().strip():
            QMessageBox.warning(self, "Champ manquant", "Veuillez saisir un titre pour la séance.")
            return
        if self.combo_athlete.currentData() is None:
            QMessageBox.warning(self, "Champ manquant", "Veuillez sélectionner un pratiquant.")
            return
        self.accept()

    def get_data(self):
        return {
            "athlete_id": self.combo_athlete.currentData(),
            "athlete_name": self.combo_athlete.currentText(),
            "title": self.input_titre.text().strip(),
            "session_date": self.input_date.date().toString("yyyy-MM-dd"),
            "duration": self.spin_duration.value(),
            "status": self.combo_statut.currentText()
        }


class WorkoutsWidget(QWidget):
    """Vue principale Planning & Séances connectée à la BDD et stylisée via Theme."""

    def __init__(self, db_path: str = None, parent=None):
        super().__init__(parent)
        
        if db_path and os.path.exists(db_path):
            self.db_path = db_path
        else:
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
            self.db_path = os.path.join(base_dir, "database", "yo_athlets.db")

        self.init_ui()
        self.load_workouts()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)

        # En-tête
        header_card = QFrame()
        header_card.setStyleSheet(f"background-color: {Theme.SURFACE}; border-radius: 12px; border: 1px solid {Theme.BORDER};")
        header_layout = QHBoxLayout(header_card)
        header_layout.setContentsMargins(20, 16, 20, 16)

        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        lbl_title = QLabel("Planning & Séances d'Entraînement")
        lbl_title.setStyleSheet(f"font-size: 20px; font-weight: 800; color: {Theme.SECONDARY}; border: none;")
        lbl_sub = QLabel("Gestion et suivi des entraînements programmés et réalisés")
        lbl_sub.setStyleSheet(f"font-size: 13px; color: {Theme.TEXT_MUTED}; border: none;")
        title_box.addWidget(lbl_title)
        title_box.addWidget(lbl_sub)

        btn_new_workout = QPushButton("➕ Nouvelle Séance")
        btn_new_workout.setCursor(Qt.PointingHandCursor)
        btn_new_workout.setStyleSheet(f"""
            QPushButton {{
                background-color: {Theme.PRIMARY};
                color: {Theme.BACKGROUND};
                font-weight: 800;
                border-radius: 8px;
                padding: 10px 16px;
                border: none;
            }}
            QPushButton:hover {{
                background-color: {Theme.PRIMARY_HOVER};
            }}
        """)
        btn_new_workout.clicked.connect(self.open_new_workout_dialog)

        header_layout.addLayout(title_box)
        header_layout.addStretch()
        header_layout.addWidget(btn_new_workout)
        layout.addWidget(header_card)

        # Barre d'actions en lot
        batch_layout = QHBoxLayout()
        
        self.btn_select_all = QPushButton("☑️ Tout sélectionner")
        self.btn_select_all.setCursor(Qt.PointingHandCursor)
        self.btn_select_all.setStyleSheet(f"""
            QPushButton {{
                background-color: {Theme.SURFACE};
                color: {Theme.TEXT_MAIN};
                border: 1px solid {Theme.BORDER};
                border-radius: 8px;
                padding: 6px 12px;
                font-weight: 600;
            }}
            QPushButton:hover {{
                background-color: {Theme.BACKGROUND};
                border-color: {Theme.PRIMARY};
            }}
        """)
        self.btn_select_all.clicked.connect(self.toggle_select_all)

        btn_delete_selected = QPushButton("🗑️ Supprimer la sélection")
        btn_delete_selected.setCursor(Qt.PointingHandCursor)
        btn_delete_selected.setStyleSheet(f"""
            QPushButton {{
                background-color: {Theme.DANGER_BG};
                color: {Theme.DANGER};
                border: 1px solid {Theme.DANGER};
                border-radius: 8px;
                padding: 6px 12px;
                font-weight: 600;
            }}
            QPushButton:hover {{
                background-color: {Theme.DANGER};
                color: {Theme.TEXT_MAIN};
            }}
        """)
        btn_delete_selected.clicked.connect(self.delete_selected_workouts)

        batch_layout.addWidget(self.btn_select_all)
        batch_layout.addWidget(btn_delete_selected)
        batch_layout.addStretch()
        layout.addLayout(batch_layout)

        # Tableau des séances
        table_card = QFrame()
        table_card.setStyleSheet(f"background-color: {Theme.SURFACE}; border-radius: 12px; border: 1px solid {Theme.BORDER};")
        t_card_layout = QVBoxLayout(table_card)
        t_card_layout.setContentsMargins(16, 16, 16, 16)

        self.table = QTableWidget(0, 8)
        self.table.setHorizontalHeaderLabels(["Sél.", "ID", "Pratiquant", "Titre de la séance", "Date", "Durée", "Statut", "Actions"])
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.Stretch)
        self.table.setColumnWidth(0, 50)
        self.table.setColumnHidden(1, True)
        self.table.verticalHeader().setVisible(False)
        self.table.setStyleSheet(f"""
            QTableWidget {{
                background-color: transparent;
                color: {Theme.TEXT_MAIN};
                gridline-color: {Theme.BORDER};
                border: none;
                font-size: 13px;
            }}
            QTableWidget::item {{
                padding: 8px;
                border-bottom: 1px solid {Theme.BORDER};
            }}
            QHeaderView::section {{
                background-color: {Theme.BACKGROUND};
                color: {Theme.TEXT_MUTED};
                font-weight: 700;
                padding: 10px;
                border: none;
            }}
        """)
        t_card_layout.addWidget(self.table)
        layout.addWidget(table_card, stretch=1)

        self.all_selected = False

    def load_workouts(self):
        """Récupère les séances en base de données et actualise le tableau."""
        self.table.setRowCount(0)
        self.all_selected = False
        self.btn_select_all.setText("☑️ Tout sélectionner")

        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                cursor.execute("""
                    SELECT s.id, s.title, s.session_date, s.duration, s.status, s.athlete_name,
                           COALESCE(s.athlete_name, a.first_name || ' ' || a.last_name, 'Non attribué') AS pratiquant_nom
                    FROM sessions s
                    LEFT JOIN athletes a ON s.athlete_id = a.id
                    ORDER BY s.session_date DESC;
                """)
                rows = cursor.fetchall()

                self.table.setRowCount(len(rows))
                for row_idx, row in enumerate(rows):
                    chk_widget = QWidget()
                    chk_layout = QHBoxLayout(chk_widget)
                    chk_layout.setContentsMargins(0, 0, 0, 0)
                    chk_layout.setAlignment(Qt.AlignCenter)
                    chk = QCheckBox()
                    chk.setStyleSheet(f"background: transparent; color: {Theme.PRIMARY};")
                    chk_layout.addWidget(chk)
                    self.table.setCellWidget(row_idx, 0, chk_widget)

                    s_id = row["id"]
                    pratiquant = row["pratiquant_nom"]
                    titre = row["title"] or "Sans titre"
                    date_s = str(row["session_date"]) or "-"
                    duration_s = f"{row['duration'] or 0} min"
                    statut = row["status"] or "Planifiée"

                    self.table.setItem(row_idx, 1, QTableWidgetItem(str(s_id)))
                    self.table.setItem(row_idx, 2, QTableWidgetItem(pratiquant))
                    self.table.setItem(row_idx, 3, QTableWidgetItem(titre))
                    self.table.setItem(row_idx, 4, QTableWidgetItem(date_s))
                    self.table.setItem(row_idx, 5, QTableWidgetItem(duration_s))
                    self.table.setItem(row_idx, 6, QTableWidgetItem(statut))

                    actions_widget = QWidget()
                    actions_layout = QHBoxLayout(actions_widget)
                    actions_layout.setContentsMargins(0, 0, 0, 0)
                    actions_layout.setAlignment(Qt.AlignCenter)
                    
                    btn_delete = QPushButton("🗑️")
                    btn_delete.setCursor(Qt.PointingHandCursor)
                    btn_delete.setStyleSheet(f"background: transparent; color: {Theme.DANGER}; border: none; font-size: 14px;")
                    btn_delete.clicked.connect(lambda _, sid=s_id: self.delete_single_workout(sid))
                    actions_layout.addWidget(btn_delete)
                    
                    self.table.setCellWidget(row_idx, 7, actions_widget)

        except Exception as e:
            print(f"[WorkoutsWidget] Erreur lors du chargement des séances : {e}")

    def open_new_workout_dialog(self):
        """Ouvre le formulaire et enregistre la séance en BDD."""
        dialog = NewWorkoutDialog(self.db_path, self)
        if dialog.exec() == QDialog.Accepted:
            data = dialog.get_data()
            try:
                with sqlite3.connect(self.db_path) as conn:
                    cursor = conn.cursor()
                    cursor.execute("""
                        INSERT INTO sessions (athlete_id, title, athlete_name, session_date, duration, status)
                        VALUES (?, ?, ?, ?, ?, ?);
                    """, (
                        data["athlete_id"], 
                        data["title"], 
                        data["athlete_name"], 
                        data["session_date"], 
                        data["duration"], 
                        data["status"]
                    ))
                    conn.commit()

                self.load_workouts()
                QMessageBox.information(self, "Succès", "La séance a été enregistrée avec succès.")
            except Exception as e:
                QMessageBox.critical(self, "Erreur BDD", f"Impossible de créer la séance : {e}")

    def toggle_select_all(self):
        self.all_selected = not self.all_selected
        for row in range(self.table.rowCount()):
            widget = self.table.cellWidget(row, 0)
            if widget:
                chk = widget.findChild(QCheckBox)
                if chk:
                    chk.setChecked(self.all_selected)
        self.btn_select_all.setText("⬛ Tout désélectionner" if self.all_selected else "☑️ Tout sélectionner")

    def delete_single_workout(self, workout_id: int):
        reply = QMessageBox.question(self, "Confirmation", "Voulez-vous vraiment supprimer cette séance ?", QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            try:
                with sqlite3.connect(self.db_path) as conn:
                    cursor = conn.cursor()
                    cursor.execute("DELETE FROM sessions WHERE id = ?;", (workout_id,))
                    conn.commit()
                self.load_workouts()
            except Exception as e:
                QMessageBox.critical(self, "Erreur", f"Erreur de suppression : {e}")

    def delete_selected_workouts(self):
        selected_ids = []
        for row in range(self.table.rowCount()):
            widget = self.table.cellWidget(row, 0)
            if widget:
                chk = widget.findChild(QCheckBox)
                if chk and chk.isChecked():
                    selected_ids.append(int(self.table.item(row, 1).text()))

        if not selected_ids:
            QMessageBox.warning(self, "Attention", "Aucune séance sélectionnée.")
            return

        reply = QMessageBox.question(self, "Confirmation", f"Supprimer {len(selected_ids)} séance(s) ?", QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            try:
                with sqlite3.connect(self.db_path) as conn:
                    cursor = conn.cursor()
                    cursor.executemany("DELETE FROM sessions WHERE id = ?;", [(x,) for x in selected_ids])
                    conn.commit()
                self.load_workouts()
            except Exception as e:
                QMessageBox.critical(self, "Erreur", f"Erreur de suppression : {e}")