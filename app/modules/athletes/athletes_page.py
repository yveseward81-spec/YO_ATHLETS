# -*- coding: utf-8 -*-

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
    QHeaderView,
)

from app.core.database import get_connection


class AthleteDialog(QDialog):
    def __init__(self, athlete=None, parent=None):
        super().__init__(parent)

        self.athlete = athlete

        if athlete:
            self.setWindowTitle("Modifier le pratiquant")
        else:
            self.setWindowTitle("Nouveau pratiquant")

        self.setMinimumWidth(550)

        layout = QFormLayout(self)

        self.first_name = QLineEdit()
        self.last_name = QLineEdit()
        self.birth_date = QLineEdit()

        self.gender = QComboBox()
        self.email = QLineEdit()
        self.phone = QLineEdit()

        self.level = QComboBox()

        self.level.addItems(
            [
                "",
                "Débutant",
                "Intermédiaire",
                "Avancé",
                "Expert",
            ]
        )

        self.notes = QTextEdit()

        self.notes.setMinimumHeight(100)
        self.notes.setPlaceholderText(
            "Ajouter une remarque concernant le pratiquant..."
        )

        self.birth_date.setPlaceholderText(
            "JJ/MM/AAAA"
        )

        self.email.setPlaceholderText(
            "exemple@email.com"
        )

        self.phone.setPlaceholderText(
            "06 00 00 00 00"
        )

        self.gender.addItems(
            [
                "",
                "Femme",
                "Homme",
                "Autre",
            ]
        )

        layout.addRow(
            "Prénom :",
            self.first_name,
        )

        layout.addRow(
            "Nom :",
            self.last_name,
        )

        layout.addRow(
            "Date de naissance :",
            self.birth_date,
        )

        layout.addRow(
            "Genre :",
            self.gender,
        )

        layout.addRow(
            "Email :",
            self.email,
        )

        layout.addRow(
            "Téléphone :",
            self.phone,
        )

        layout.addRow(
            "Niveau :",
            self.level,
        )

        layout.addRow(
            "Notes :",
            self.notes,
        )

        if athlete is not None:
            self._load_athlete()

        buttons = QDialogButtonBox(
            QDialogButtonBox.Save
            | QDialogButtonBox.Cancel
        )

        buttons.accepted.connect(
            self._validate
        )

        buttons.rejected.connect(
            self.reject
        )

        layout.addRow(buttons)

    def _load_athlete(self):
        self.first_name.setText(
            self.athlete["first_name"] or ""
        )

        self.last_name.setText(
            self.athlete["last_name"] or ""
        )

        self.birth_date.setText(
            self.athlete["birth_date"] or ""
        )

        gender = self.athlete["gender"] or ""

        index = self.gender.findText(
            gender
        )

        if index >= 0:
            self.gender.setCurrentIndex(index)
        else:
            self.gender.setCurrentIndex(0)

        self.email.setText(
            self.athlete["email"] or ""
        )

        self.phone.setText(
            self.athlete["phone"] or ""
        )

        level = self.athlete["level"] or ""

        index = self.level.findText(
            level
        )

        if index >= 0:
            self.level.setCurrentIndex(index)
        else:
            self.level.setCurrentIndex(0)

        self.notes.setPlainText(
            self.athlete["notes"] or ""
        )

    def _validate(self):
        first_name = (
            self.first_name.text().strip()
        )

        last_name = (
            self.last_name.text().strip()
        )

        if not first_name:
            QMessageBox.warning(
                self,
                "Champ obligatoire",
                "Le prénom est obligatoire.",
            )

            self.first_name.setFocus()

            return

        if not last_name:
            QMessageBox.warning(
                self,
                "Champ obligatoire",
                "Le nom est obligatoire.",
            )

            self.last_name.setFocus()

            return

        self.accept()

    def get_data(self):
        return {
            "first_name": (
                self.first_name.text().strip()
            ),
            "last_name": (
                self.last_name.text().strip()
            ),
            "birth_date": (
                self.birth_date.text().strip()
            ),
            "gender": (
                self.gender.currentText().strip()
            ),
            "email": (
                self.email.text().strip()
            ),
            "phone": (
                self.phone.text().strip()
            ),
            "level": (
                self.level.currentText().strip()
            ),
            "notes": (
                self.notes.toPlainText().strip()
            ),
        }


class AthletesPage(QWidget):
    def __init__(self):
        super().__init__()

        self.selected_athlete_id = None

        self._build_ui()
        self.load_athletes()

    def showEvent(self, event):
        super().showEvent(event)

        self.load_athletes()

    def _build_ui(self):
        layout = QVBoxLayout(self)

        layout.setContentsMargins(
            30,
            30,
            30,
            30,
        )

        layout.setSpacing(20)

        header = QHBoxLayout()

        title = QLabel(
            "Pratiquants"
        )

        title.setStyleSheet(
            "font-size: 30px; font-weight: 700;"
        )

        header.addWidget(title)
        header.addStretch()

        self.search_input = QLineEdit()

        self.search_input.setPlaceholderText(
            "Rechercher un pratiquant..."
        )

        self.search_input.setFixedWidth(
            280
        )

        self.search_input.setFixedHeight(
            40
        )

        self.search_input.setToolTip(
            "Rechercher un pratiquant"
        )

        self.search_input.textChanged.connect(
            self.filter_athletes
        )

        header.addWidget(
            self.search_input
        )

        self.add_button = QPushButton(
            "+ Nouveau pratiquant"
        )

        self.add_button.setMinimumHeight(
            40
        )

        self.add_button.setCursor(
            Qt.PointingHandCursor
        )

        self.add_button.setToolTip(
            "Ajouter un nouveau pratiquant"
        )

        self.add_button.clicked.connect(
            self.add_athlete
        )

        header.addWidget(
            self.add_button
        )

        layout.addLayout(header)

        actions = QHBoxLayout()

        self.edit_button = QPushButton(
            "Modifier"
        )

        self.delete_button = QPushButton(
            "Supprimer"
        )

        self.edit_button.setEnabled(
            False
        )

        self.delete_button.setEnabled(
            False
        )

        self.edit_button.setCursor(
            Qt.PointingHandCursor
        )

        self.delete_button.setCursor(
            Qt.PointingHandCursor
        )

        self.edit_button.clicked.connect(
            self.edit_athlete
        )

        self.delete_button.clicked.connect(
            self.delete_athlete
        )

        actions.addWidget(
            self.edit_button
        )

        actions.addWidget(
            self.delete_button
        )

        actions.addStretch()

        layout.addLayout(actions)

        self.table = QTableWidget()

        self.table.setColumnCount(8)

        self.table.setHorizontalHeaderLabels(
            [
                "ID",
                "Prénom",
                "Nom",
                "Date de naissance",
                "Genre",
                "Niveau",
                "Email",
                "Téléphone",
            ]
        )

        self.table.setSelectionBehavior(
            QTableWidget.SelectRows
        )

        self.table.setSelectionMode(
            QTableWidget.SingleSelection
        )

        self.table.setEditTriggers(
            QTableWidget.NoEditTriggers
        )

        self.table.setAlternatingRowColors(
            True
        )

        self.table.setSortingEnabled(
            True
        )

        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )

        self.table.setColumnWidth(
            0,
            60,
        )

        self.table.itemSelectionChanged.connect(
            self._selection_changed
        )

        self.table.doubleClicked.connect(
            self.edit_athlete
        )

        layout.addWidget(
            self.table
        )

        self.status_label = QLabel()

        self.status_label.setStyleSheet(
            "color: #666;"
        )

        layout.addWidget(
            self.status_label
        )

    def load_athletes(self):
        connection = get_connection()

        try:
            rows = connection.execute(
                """
                SELECT
                    id,
                    first_name,
                    last_name,
                    birth_date,
                    gender,
                    level,
                    email,
                    phone
                FROM athletes
                ORDER BY
                    last_name COLLATE NOCASE ASC,
                    first_name COLLATE NOCASE ASC
                """
            ).fetchall()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Erreur SQLite",
                (
                    "Impossible de charger "
                    "les pratiquants.\n\n"
                    f"{error}"
                ),
            )

            rows = []

        finally:
            connection.close()

        self._display_rows(
            rows
        )

    def _display_rows(self, rows):
        self.table.setSortingEnabled(
            False
        )

        self.table.setRowCount(0)

        self.selected_athlete_id = None

        self.edit_button.setEnabled(
            False
        )

        self.delete_button.setEnabled(
            False
        )

        for row_data in rows:
            row = self.table.rowCount()

            self.table.insertRow(
                row
            )

            values = [
                row_data["id"],
                row_data["first_name"],
                row_data["last_name"],
                row_data["birth_date"],
                row_data["gender"],
                row_data["level"],
                row_data["email"],
                row_data["phone"],
            ]

            for column, value in enumerate(
                values
            ):
                item = QTableWidgetItem(
                    str(value or "")
                )

                self.table.setItem(
                    row,
                    column,
                    item,
                )

        self.table.setSortingEnabled(
            True
        )

        self.status_label.setText(
            f"{len(rows)} pratiquant(s)"
        )

    def filter_athletes(self, text):
        search = text.strip()

        connection = get_connection()

        try:
            rows = connection.execute(
                """
                SELECT
                    id,
                    first_name,
                    last_name,
                    birth_date,
                    gender,
                    level,
                    email,
                    phone
                FROM athletes
                WHERE
                    first_name LIKE ?
                    OR last_name LIKE ?
                    OR email LIKE ?
                    OR phone LIKE ?
                    OR level LIKE ?
                ORDER BY
                    last_name COLLATE NOCASE ASC,
                    first_name COLLATE NOCASE ASC
                """,
                (
                    f"%{search}%",
                    f"%{search}%",
                    f"%{search}%",
                    f"%{search}%",
                    f"%{search}%",
                ),
            ).fetchall()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Erreur SQLite",
                (
                    "Impossible d'effectuer "
                    "la recherche.\n\n"
                    f"{error}"
                ),
            )

            rows = []

        finally:
            connection.close()

        self._display_rows(
            rows
        )

    def _selection_changed(self):
        selected_rows = (
            self.table
            .selectionModel()
            .selectedRows()
        )

        if not selected_rows:
            self.selected_athlete_id = None

            self.edit_button.setEnabled(
                False
            )

            self.delete_button.setEnabled(
                False
            )

            return

        row = selected_rows[0].row()

        item = self.table.item(
            row,
            0,
        )

        if item is None:
            return

        try:
            self.selected_athlete_id = int(
                item.text()
            )

        except ValueError:
            self.selected_athlete_id = None

            self.edit_button.setEnabled(
                False
            )

            self.delete_button.setEnabled(
                False
            )

            return

        self.edit_button.setEnabled(
            True
        )

        self.delete_button.setEnabled(
            True
        )

    def add_athlete(self):
        dialog = AthleteDialog(
            parent=self
        )

        if dialog.exec() != QDialog.Accepted:
            return

        data = dialog.get_data()

        connection = get_connection()

        try:
            connection.execute(
                """
                INSERT INTO athletes (
                    first_name,
                    last_name,
                    birth_date,
                    gender,
                    email,
                    phone,
                    level,
                    notes
                )
                VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?
                )
                """,
                (
                    data["first_name"],
                    data["last_name"],
                    data["birth_date"],
                    data["gender"],
                    data["email"],
                    data["phone"],
                    data["level"],
                    data["notes"],
                ),
            )

            connection.commit()

        except Exception as error:
            connection.rollback()

            QMessageBox.critical(
                self,
                "Erreur",
                (
                    "Impossible d'enregistrer "
                    "le pratiquant.\n\n"
                    f"{error}"
                ),
            )

            return

        finally:
            connection.close()

        self.load_athletes()

        QMessageBox.information(
            self,
            "Pratiquant enregistré",
            (
                f"{data['first_name']} "
                f"{data['last_name']} "
                "a été enregistré avec succès."
            ),
        )

    def edit_athlete(self):
        if self.selected_athlete_id is None:
            return

        connection = get_connection()

        try:
            athlete = connection.execute(
                """
                SELECT *
                FROM athletes
                WHERE id = ?
                """,
                (
                    self.selected_athlete_id,
                ),
            ).fetchone()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Erreur SQLite",
                (
                    "Impossible de charger "
                    "le pratiquant.\n\n"
                    f"{error}"
                ),
            )

            return

        finally:
            connection.close()

        if athlete is None:
            QMessageBox.warning(
                self,
                "Pratiquant introuvable",
                (
                    "Le pratiquant sélectionné "
                    "n'existe plus dans la base."
                ),
            )

            self.load_athletes()

            return

        dialog = AthleteDialog(
            athlete=athlete,
            parent=self,
        )

        if dialog.exec() != QDialog.Accepted:
            return

        data = dialog.get_data()

        connection = get_connection()

        try:
            connection.execute(
                """
                UPDATE athletes
                SET
                    first_name = ?,
                    last_name = ?,
                    birth_date = ?,
                    gender = ?,
                    email = ?,
                    phone = ?,
                    level = ?,
                    notes = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (
                    data["first_name"],
                    data["last_name"],
                    data["birth_date"],
                    data["gender"],
                    data["email"],
                    data["phone"],
                    data["level"],
                    data["notes"],
                    self.selected_athlete_id,
                ),
            )

            connection.commit()

        except Exception as error:
            connection.rollback()

            QMessageBox.critical(
                self,
                "Erreur",
                (
                    "Impossible de modifier "
                    "le pratiquant.\n\n"
                    f"{error}"
                ),
            )

            return

        finally:
            connection.close()

        self.load_athletes()

    def delete_athlete(self):
        if self.selected_athlete_id is None:
            return

        row = self.table.currentRow()

        if row < 0:
            return

        first_name_item = self.table.item(
            row,
            1,
        )

        last_name_item = self.table.item(
            row,
            2,
        )

        if (
            first_name_item is None
            or last_name_item is None
        ):
            return

        first_name = first_name_item.text()
        last_name = last_name_item.text()

        confirmation = QMessageBox.question(
            self,
            "Supprimer le pratiquant",
            (
                "Voulez-vous vraiment supprimer\n\n"
                f"{first_name} {last_name} ?\n\n"
                "Cette action est irréversible."
            ),
            QMessageBox.Yes
            | QMessageBox.No,
            QMessageBox.No,
        )

        if confirmation != QMessageBox.Yes:
            return

        connection = get_connection()

        try:
            connection.execute(
                """
                DELETE FROM athletes
                WHERE id = ?
                """,
                (
                    self.selected_athlete_id,
                ),
            )

            connection.commit()

        except Exception as error:
            connection.rollback()

            QMessageBox.critical(
                self,
                "Erreur",
                (
                    "Impossible de supprimer "
                    "le pratiquant.\n\n"
                    f"{error}"
                ),
            )

            return

        finally:
            connection.close()

        self.selected_athlete_id = None

        self.load_athletes()

        QMessageBox.information(
            self,
            "Pratiquant supprimé",
            (
                f"{first_name} {last_name} "
                "a été supprimé."
            ),
        )