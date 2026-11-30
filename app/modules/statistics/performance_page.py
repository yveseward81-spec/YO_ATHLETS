from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
    QHeaderView,
)

from app.core.database import get_connection
from app.core.performance_service import (
    get_session_performances,
    save_session_performances,
)


class SessionPerformanceDialog(QDialog):
    """Saisie des valeurs réellement réalisées pour les exercices d'une séance."""

    def __init__(self, session_id, parent=None):
        super().__init__(parent)
        self.session_id = session_id
        self.inputs = []
        self.setWindowTitle("Performances réelles de la séance")
        self.setMinimumWidth(760)

        connection = get_connection()
        try:
            self.session = connection.execute(
                """
                SELECT s.id, s.athlete_id, s.title, s.session_date,
                       a.first_name, a.last_name
                FROM sessions s
                LEFT JOIN athletes a ON a.id = s.athlete_id
                WHERE s.id=?
                """,
                (session_id,),
            ).fetchone()
        finally:
            connection.close()

        layout = QVBoxLayout(self)
        athlete = " ".join(filter(None, [
            self.session["last_name"], self.session["first_name"],
        ]))
        layout.addWidget(QLabel(
            f"<b>{self.session['title']}</b> — {athlete or 'Pratiquant non renseigné'}"
        ))

        date_row = QFormLayout()
        self.recorded_at = QDateEdit()
        self.recorded_at.setCalendarPopup(True)
        session_date = QDate.fromString(self.session["session_date"] or "", "yyyy-MM-dd")
        self.recorded_at.setDate(session_date if session_date.isValid() else QDate.currentDate())
        date_row.addRow("Date de réalisation", self.recorded_at)
        layout.addLayout(date_row)

        layout.addWidget(QLabel("Saisissez ce qui a été réellement effectué. Les valeurs prévues restent inchangées."))
        grid = QGridLayout()
        headers = ["Exercice", "Séries", "Répétitions", "Charge", "RPE", "Notes"]
        for column, header in enumerate(headers):
            grid.addWidget(QLabel(f"<b>{header}</b>"), 0, column)

        for index, row in enumerate(get_session_performances(session_id), start=1):
            exercise = QLabel(row["exercise_name"])
            planned = []
            if row["planned_sets"]:
                planned.append(f"{row['planned_sets']} séries")
            if row["planned_repetitions"]:
                planned.append(f"{row['planned_repetitions']} reps")
            exercise.setToolTip("Prévu : " + (", ".join(planned) or "non renseigné"))

            sets = QSpinBox(); sets.setRange(0, 99)
            sets.setValue(row["sets"] if row["sets"] is not None else (row["planned_sets"] or 0))
            repetitions = QSpinBox(); repetitions.setRange(0, 999)
            repetitions.setValue(row["repetitions"] if row["repetitions"] is not None else (row["planned_repetitions"] or 0))
            load = QDoubleSpinBox(); load.setRange(0, 5000); load.setDecimals(2); load.setSuffix(" kg")
            load.setValue(row["load"] or 0)
            rpe = QDoubleSpinBox(); rpe.setRange(0, 10); rpe.setSingleStep(0.5); rpe.setDecimals(1)
            rpe.setValue(row["rpe"] or 0)
            notes = QTextEdit(); notes.setFixedHeight(52); notes.setPlainText(row["notes"] or "")

            for column, widget in enumerate([exercise, sets, repetitions, load, rpe, notes]):
                grid.addWidget(widget, index, column)
            self.inputs.append({
                "performance_id": row["performance_id"],
                "exercise_id": row["exercise_id"],
                "exercise_name": row["exercise_name"],
                "sets": sets,
                "repetitions": repetitions,
                "load": load,
                "rpe": rpe,
                "notes": notes,
            })
        layout.addLayout(grid)

        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _save(self):
        if not self.session["athlete_id"]:
            QMessageBox.warning(self, "Pratiquant requis", "Cette séance doit être rattachée à un pratiquant.")
            return
        if not self.inputs:
            QMessageBox.warning(self, "Aucun exercice", "Cette séance ne contient aucun exercice à enregistrer.")
            return
        rows = [
            {
                "performance_id": item["performance_id"],
                "exercise_id": item["exercise_id"],
                "exercise_name": item["exercise_name"],
                "sets": item["sets"].value(),
                "repetitions": item["repetitions"].value(),
                "load": item["load"].value(),
                "load_unit": "kg",
                "rpe": item["rpe"].value() or None,
                "notes": item["notes"].toPlainText().strip(),
            }
            for item in self.inputs
        ]
        try:
            save_session_performances(
                self.session_id,
                self.session["athlete_id"],
                rows,
                self.recorded_at.date().toString("yyyy-MM-dd"),
            )
        except Exception as error:
            QMessageBox.critical(self, "Erreur", f"Impossible d'enregistrer les performances.\n\n{error}")
            return
        self.accept()


class PerformancePage(QWidget):
    """Historique des performances par pratiquant et exercice."""

    def __init__(self):
        super().__init__()
        self._create_ui()
        self._load_athletes()

    def _create_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(14)

        title = QLabel("Suivi de progression")
        title.setStyleSheet("font-size: 26px; font-weight: 700;")
        layout.addWidget(title)
        layout.addWidget(QLabel("Comparez les résultats réellement effectués, sans modifier le programme prévu."))

        filters = QHBoxLayout()
        self.athlete_combo = QComboBox()
        self.athlete_combo.currentIndexChanged.connect(self._athlete_changed)
        self.exercise_combo = QComboBox()
        self.exercise_combo.currentIndexChanged.connect(self.load_history)
        self.session_combo = QComboBox()
        self.record_button = QPushButton("Saisir les performances")
        self.record_button.clicked.connect(self.record_selected_session)
        filters.addWidget(QLabel("Pratiquant")); filters.addWidget(self.athlete_combo, 2)
        filters.addWidget(QLabel("Exercice")); filters.addWidget(self.exercise_combo, 2)
        filters.addWidget(QLabel("Séance")); filters.addWidget(self.session_combo, 2)
        filters.addWidget(self.record_button)
        layout.addLayout(filters)

        self.summary = QLabel("Sélectionnez un pratiquant.")
        self.summary.setStyleSheet("padding: 10px; background: #f3f5f7; border-radius: 6px;")
        layout.addWidget(self.summary)

        self.table = QTableWidget()
        self.table.setColumnCount(9)
        self.table.setHorizontalHeaderLabels(["Date", "Séance", "Exercice", "Séries", "Répétitions", "Charge", "RPE", "Volume", "Notes"])
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.table, 1)

    def _load_athletes(self):
        connection = get_connection()
        try:
            rows = connection.execute(
                """SELECT id, first_name, last_name FROM athletes
                   ORDER BY last_name COLLATE NOCASE, first_name COLLATE NOCASE"""
            ).fetchall()
        finally:
            connection.close()
        self.athlete_combo.blockSignals(True)
        self.athlete_combo.clear()
        self.athlete_combo.addItem("Sélectionner un pratiquant", None)
        for row in rows:
            self.athlete_combo.addItem(f"{row['last_name'] or ''} {row['first_name'] or ''}".strip(), row["id"])
        self.athlete_combo.blockSignals(False)

    def _athlete_changed(self):
        athlete_id = self.athlete_combo.currentData()
        self._load_exercises(athlete_id)
        self._load_sessions(athlete_id)
        self.load_history()

    def _load_exercises(self, athlete_id):
        self.exercise_combo.blockSignals(True)
        self.exercise_combo.clear(); self.exercise_combo.addItem("Tous les exercices", None)
        if athlete_id:
            connection = get_connection()
            try:
                rows = connection.execute(
                    """SELECT DISTINCT e.id, e.name FROM performance_stats ps
                       JOIN exercises e ON e.id=ps.exercise_id
                       WHERE ps.athlete_id=? AND ps.stat_type='exercise'
                       ORDER BY e.name COLLATE NOCASE""", (athlete_id,)).fetchall()
            finally:
                connection.close()
            for row in rows:
                self.exercise_combo.addItem(row["name"], row["id"])
        self.exercise_combo.blockSignals(False)

    def _load_sessions(self, athlete_id):
        self.session_combo.clear(); self.session_combo.addItem("Choisir une séance", None)
        if not athlete_id:
            return
        connection = get_connection()
        try:
            rows = connection.execute(
                """SELECT id, title, session_date FROM sessions WHERE athlete_id=?
                   ORDER BY session_date DESC, id DESC""", (athlete_id,)).fetchall()
        finally:
            connection.close()
        for row in rows:
            self.session_combo.addItem(f"{row['session_date']} — {row['title']}", row["id"])

    def record_selected_session(self):
        session_id = self.session_combo.currentData()
        if not session_id:
            QMessageBox.information(self, "Séance à sélectionner", "Sélectionnez une séance du pratiquant avant de saisir ses résultats.")
            return
        if SessionPerformanceDialog(session_id, self).exec() == QDialog.Accepted:
            self._load_exercises(self.athlete_combo.currentData())
            self.load_history()

    def load_history(self):
        athlete_id = self.athlete_combo.currentData()
        self.table.setRowCount(0)
        if not athlete_id:
            self.summary.setText("Sélectionnez un pratiquant.")
            return
        exercise_id = self.exercise_combo.currentData()
        connection = get_connection()
        try:
            sql = """SELECT ps.*, e.name AS exercise_name, s.title AS session_title
                     FROM performance_stats ps
                     LEFT JOIN exercises e ON e.id=ps.exercise_id
                     LEFT JOIN sessions s ON s.id=ps.session_id
                     WHERE ps.athlete_id=? AND ps.stat_type='exercise'"""
            parameters = [athlete_id]
            if exercise_id:
                sql += " AND ps.exercise_id=?"; parameters.append(exercise_id)
            sql += " ORDER BY ps.recorded_at DESC, ps.id DESC"
            rows = connection.execute(sql, parameters).fetchall()
        finally:
            connection.close()
        total_volume = 0
        for row_data in rows:
            volume = (row_data["sets"] or 0) * (row_data["repetitions"] or 0) * (row_data["load"] or 0)
            total_volume += volume
            row = self.table.rowCount(); self.table.insertRow(row)
            values = [row_data["recorded_at"], row_data["session_title"], row_data["exercise_name"], row_data["sets"], row_data["repetitions"], f"{row_data['load'] or 0:g} {row_data['load_unit'] or 'kg'}", row_data["rpe"] or "", f"{volume:g} kg", row_data["notes"]]
            for column, value in enumerate(values):
                self.table.setItem(row, column, QTableWidgetItem(str(value or "")))
        self.summary.setText(f"{len(rows)} résultat(s) enregistré(s) — volume cumulé : {total_volume:g} kg")
