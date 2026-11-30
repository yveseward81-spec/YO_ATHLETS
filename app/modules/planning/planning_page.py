# -*- coding: utf-8 -*-

from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.core.database import get_connection
from app.core.program_service import assign_program, create_program, update_session_status


DAY_NAMES = [
    "Lundi",
    "Mardi",
    "Mercredi",
    "Jeudi",
    "Vendredi",
    "Samedi",
    "Dimanche",
]

SESSION_TYPES = [
    "",
    "Préparation physique",
    "Renforcement musculaire",
    "Endurance",
    "Cardio",
    "Vitesse",
    "Puissance",
    "Mobilité",
    "Souplesse",
    "Coordination",
    "Technique",
    "Récupération",
    "Circuit training",
]

PROGRAM_OBJECTIVES = [
    "",
    "Développer la condition physique générale",
    "Développer la force",
    "Développer la puissance",
    "Développer l'endurance",
    "Développer la vitesse",
    "Améliorer la mobilité",
    "Améliorer la souplesse",
    "Améliorer la coordination",
    "Préparer une compétition",
    "Reprise progressive",
    "Prévention des blessures",
    "Récupération",
]

SESSION_OBJECTIVES = [
    "",
    "Développer la force",
    "Développer la puissance",
    "Développer l'endurance",
    "Développer la vitesse",
    "Améliorer la mobilité",
    "Améliorer la souplesse",
    "Améliorer la coordination",
    "Travail technique",
    "Préparation spécifique",
    "Récupération",
    "Reprise progressive",
]

DURATION_OPTIONS = [
    "15",
    "20",
    "30",
    "40",
    "45",
    "60",
    "75",
    "90",
    "120",
]

PROGRAM_DURATION_OPTIONS = [
    "1",
    "2",
    "3",
    "4",
    "6",
    "8",
    "10",
    "12",
    "16",
    "20",
    "24",
    "52",
]

PROGRAM_NOTES = [
    "",
    "Progression progressive de la charge",
    "Privilégier la qualité d'exécution",
    "Adapter l'intensité au niveau du pratiquant",
    "Prévoir une récupération suffisante",
    "Surveiller la fatigue",
    "Réduire l'intensité en cas de fatigue importante",
    "Accentuer le travail technique",
    "Prévoir une récupération en fin de cycle",
]

SESSION_NOTES = [
    "",
    "Bonne implication",
    "Bonne intensité",
    "Bonne technique",
    "Fatigue à surveiller",
    "Intensité à augmenter progressivement",
    "Intensité à diminuer",
    "Récupération à surveiller",
    "Exercices à revoir",
]


class EditableComboBox(QComboBox):
    def __init__(self, items=None, parent=None):
        super().__init__(parent)
        self.setEditable(True)
        self.setInsertPolicy(QComboBox.NoInsert)
        self.setMaxVisibleItems(12)
        if items:
            self.addItems(items)


class ProgramSessionDialog(QDialog):
    def __init__(self, exercises, parent=None):
        super().__init__(parent)
        self.exercises = exercises
        self.exercise_rows = []

        self.setWindowTitle("Séance type du cycle")
        self.setMinimumSize(720, 650)

        main_layout = QVBoxLayout(self)
        form = QFormLayout()
        form.setSpacing(10)

        self.week = QSpinBox()
        self.week.setRange(1, 52)

        self.day = QComboBox()
        self.day.addItems(DAY_NAMES)

        self.title = EditableComboBox(
            [
                "",
                "Séance préparation physique",
                "Séance renforcement musculaire",
                "Séance cardio",
                "Séance endurance",
                "Séance vitesse",
                "Séance puissance",
                "Séance mobilité",
                "Séance récupération",
                "Séance technique",
            ]
        )

        self.session_type = EditableComboBox(SESSION_TYPES)
        self.duration = EditableComboBox(DURATION_OPTIONS)
        self.duration.setCurrentText("60")
        self.objective = EditableComboBox(SESSION_OBJECTIVES)

        self.exercise = QComboBox()
        self.exercise.setMaxVisibleItems(15)

        for exercise in exercises:
            name = exercise["name"] or f"Exercice #{exercise['id']}"
            self.exercise.addItem(name, exercise["id"])

        self.sets = QSpinBox()
        self.sets.setRange(0, 99)

        self.repetitions = QSpinBox()
        self.repetitions.setRange(0, 999)

        self.notes = EditableComboBox(SESSION_NOTES)

        form.addRow("Semaine :", self.week)
        form.addRow("Jour :", self.day)
        form.addRow("Nom de la séance :", self.title)
        form.addRow("Type :", self.session_type)
        form.addRow("Objectif :", self.objective)
        form.addRow("Durée (min) :", self.duration)
        form.addRow("Exercice :", self.exercise)
        form.addRow("Séries :", self.sets)
        form.addRow("Répétitions :", self.repetitions)
        form.addRow("Note :", self.notes)

        main_layout.addLayout(form)

        add_exercise = QPushButton("+ Ajouter cet exercice à la séance")
        add_exercise.clicked.connect(self._add_exercise)
        main_layout.addWidget(add_exercise)

        self.exercise_table = QTableWidget()
        self.exercise_table.setColumnCount(4)
        self.exercise_table.setHorizontalHeaderLabels(["Exercice", "Séries", "Répétitions", "Note"])
        self.exercise_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.exercise_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)

        main_layout.addWidget(self.exercise_table, 1)

        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self._validate)
        buttons.rejected.connect(self.reject)

        main_layout.addWidget(buttons)

    def _duration_value(self):
        value = self.duration.currentText().strip()
        try:
            return int(value)
        except ValueError:
            return 0

    def _add_exercise(self):
        exercise_id = self.exercise.currentData()
        if exercise_id is None:
            QMessageBox.warning(self, "Exercice requis", "Sélectionnez un exercice.")
            return

        row_data = {
            "exercise_id": int(exercise_id),
            "sets": self.sets.value(),
            "repetitions": self.repetitions.value(),
            "duration": 0,
            "rest_time": 0,
            "notes": self.notes.currentText().strip(),
        }

        self.exercise_rows.append(row_data)

        row = self.exercise_table.rowCount()
        self.exercise_table.insertRow(row)

        values = [
            self.exercise.currentText().strip(),
            row_data["sets"],
            row_data["repetitions"],
            row_data["notes"],
        ]

        for column, value in enumerate(values):
            self.exercise_table.setItem(row, column, QTableWidgetItem(str(value)))

    def _validate(self):
        title = self.title.currentText().strip()
        if not title:
            QMessageBox.warning(self, "Nom obligatoire", "Le nom de la séance est obligatoire.")
            self.title.setFocus()
            return

        duration = self._duration_value()
        if duration < 0 or duration > 600:
            QMessageBox.warning(self, "Durée invalide", "La durée doit être comprise entre 0 et 600 minutes.")
            return

        if not self.exercise_rows:
            QMessageBox.warning(self, "Exercices requis", "Ajoutez au moins un exercice à cette séance.")
            return

        self.accept()

    def data(self):
        return {
            "week_number": self.week.value(),
            "day_offset": self.day.currentIndex(),
            "title": self.title.currentText().strip(),
            "duration": self._duration_value(),
            "session_type": self.session_type.currentText().strip(),
            "objective": self.objective.currentText().strip(),
            "notes": self.notes.currentText().strip(),
            "exercises": list(self.exercise_rows),
        }


class ProgramDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.sessions = []

        self.setWindowTitle("Nouveau programme / cycle")
        self.setMinimumSize(850, 720)

        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(12)

        form = QFormLayout()
        form.setSpacing(10)

        self.name = EditableComboBox(
            [
                "",
                "Préparation physique générale",
                "Préparation physique spécifique",
                "Développement de la force",
                "Développement de l'endurance",
                "Développement de la vitesse",
                "Développement de la puissance",
                "Reprise progressive",
            ]
        )

        self.objective = EditableComboBox(PROGRAM_OBJECTIVES)
        self.duration_weeks = EditableComboBox(PROGRAM_DURATION_OPTIONS)
        self.duration_weeks.setCurrentText("4")
        self.notes = EditableComboBox(PROGRAM_NOTES)

        form.addRow("Nom du programme / cycle :", self.name)
        form.addRow("Objectif principal :", self.objective)
        form.addRow("Durée du cycle (semaines) :", self.duration_weeks)
        form.addRow("Note générale :", self.notes)

        main_layout.addLayout(form)

        actions = QHBoxLayout()
        add = QPushButton("+ Ajouter une séance type")
        add.clicked.connect(self.add_session)
        actions.addWidget(add)
        actions.addStretch()

        main_layout.addLayout(actions)

        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(["Semaine", "Jour", "Séance", "Type", "Objectif", "Exercices"])
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)

        main_layout.addWidget(self.table, 1)

        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self._validate)
        buttons.rejected.connect(self.reject)

        main_layout.addWidget(buttons)

    def _duration_weeks_value(self):
        try:
            return int(self.duration_weeks.currentText().strip())
        except ValueError:
            return 0

    def add_session(self):
        connection = get_connection()
        try:
            exercises = connection.execute(
                """
                SELECT id, name, category
                FROM exercises
                WHERE name IS NOT NULL AND TRIM(name) != ''
                ORDER BY name COLLATE NOCASE ASC, id ASC
                """
            ).fetchall()
        finally:
            connection.close()

        if not exercises:
            QMessageBox.warning(self, "Exercices requis", "Créez au moins un exercice avant de définir un cycle.")
            return

        duration_weeks = self._duration_weeks_value()
        if duration_weeks < 1 or duration_weeks > 52:
            QMessageBox.warning(self, "Durée invalide", "La durée du cycle doit être comprise entre 1 et 52 semaines.")
            return

        dialog = ProgramSessionDialog(exercises, self)
        dialog.week.setMaximum(duration_weeks)

        if dialog.exec() != QDialog.Accepted:
            return

        data = dialog.data()
        if data["week_number"] > duration_weeks:
            QMessageBox.warning(self, "Semaine invalide", "La semaine sélectionnée dépasse la durée du cycle.")
            return

        self.sessions.append(data)

        row = self.table.rowCount()
        self.table.insertRow(row)

        values = [
            data["week_number"],
            DAY_NAMES[data["day_offset"]],
            data["title"],
            data["session_type"],
            data["objective"],
            len(data["exercises"]),
        ]

        for column, value in enumerate(values):
            self.table.setItem(row, column, QTableWidgetItem(str(value or "")))

    def _validate(self):
        name = self.name.currentText().strip()
        duration_weeks = self._duration_weeks_value()

        if not name:
            QMessageBox.warning(self, "Programme incomplet", "Le nom du programme / cycle est obligatoire.")
            self.name.setFocus()
            return

        if duration_weeks < 1 or duration_weeks > 52:
            QMessageBox.warning(self, "Durée invalide", "La durée du cycle doit être comprise entre 1 et 52 semaines.")
            return

        if not self.sessions:
            QMessageBox.warning(self, "Programme incomplet", "Ajoutez au moins une séance type.")
            return

        self.accept()

    def data(self):
        return {
            "name": self.name.currentText().strip(),
            "objective": self.objective.currentText().strip(),
            "duration_weeks": self._duration_weeks_value(),
            "notes": self.notes.currentText().strip(),
            "sessions": list(self.sessions),
        }


class AssignmentDialog(QDialog):
    def __init__(self, program_id, parent=None):
        super().__init__(parent)
        self.program_id = program_id

        self.setWindowTitle("Affecter le programme")
        self.setMinimumWidth(500)

        layout = QFormLayout(self)

        self.athlete = QComboBox()
        self.athlete.setMaxVisibleItems(15)

        self.start_date = QDateEdit(QDate.currentDate())
        self.start_date.setCalendarPopup(True)
        self.start_date.setDisplayFormat("dd/MM/yyyy")

        connection = get_connection()
        try:
            athletes = connection.execute(
                """
                SELECT id, first_name, last_name
                FROM athletes
                ORDER BY last_name COLLATE NOCASE ASC, first_name COLLATE NOCASE ASC
                """
            ).fetchall()
        finally:
            connection.close()

        self.athlete.addItem("Sélectionner un pratiquant", None)

        for athlete in athletes:
            display = f"{athlete['last_name'] or ''} {athlete['first_name'] or ''}".strip()
            self.athlete.addItem(display, athlete["id"])

        layout.addRow("Pratiquant :", self.athlete)
        layout.addRow("Début du cycle :", self.start_date)

        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self._validate)
        buttons.rejected.connect(self.reject)

        layout.addRow(buttons)

    def _validate(self):
        if self.athlete.currentData() is None:
            QMessageBox.warning(self, "Pratiquant requis", "Sélectionnez un pratiquant.")
            return
        self.accept()


class PlanningPage(QWidget):
    """Vue principale intégrant modèles et suivi opérationnel du cycle de vie des séances."""
    def __init__(self):
        super().__init__()
        self.selected_program_id = None
        self.selected_assignment_id = None
        self.selected_session_id = None

        self._build_ui()
        self.load_programs()
        self.load_assignments()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(15)

        title = QLabel("Programmes & cycles de pratique")
        title.setStyleSheet("font-size:26px;font-weight:700;")
        layout.addWidget(title)

        subtitle = QLabel(
            "Gérez vos modèles de programmes, assignez-les à vos pratiquants "
            "et pilotez le cycle de vie opérationnel de chaque séance."
        )
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        actions = QHBoxLayout()
        new = QPushButton("+ Nouveau programme")
        assign = QPushButton("Affecter au pratiquant")
        refresh = QPushButton("Actualiser")

        new.clicked.connect(self.new_program)
        assign.clicked.connect(self.assign_selected)
        refresh.clicked.connect(self.refresh_all)

        actions.addWidget(new)
        actions.addWidget(assign)
        actions.addWidget(refresh)
        actions.addStretch()
        layout.addLayout(actions)

        # Splitter principal : Modèles (Haut) / Suivi opérationnel (Bas)
        main_splitter = QSplitter(Qt.Vertical)

        # Table des Modèles
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["ID", "Programme", "Objectif", "Durée", "Séances type"])
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.SingleSelection)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.setColumnHidden(0, True)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.itemSelectionChanged.connect(self._selection_changed)
        self.table.doubleClicked.connect(self.assign_selected)
        main_splitter.addWidget(self.table)

        # Zone Suivi Opérationnel (Splitter Horizontal : Cycles / Séances)
        ops_splitter = QSplitter(Qt.Horizontal)

        # Bloc Gauche : Cycles actifs
        left_box = QGroupBox("Cycles en cours d'exécution")
        left_layout = QVBoxLayout(left_box)
        self.assignments_table = QTableWidget()
        self.assignments_table.setColumnCount(4)
        self.assignments_table.setHorizontalHeaderLabels(["ID", "Pratiquant", "Programme", "Début"])
        self.assignments_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.assignments_table.setSelectionMode(QTableWidget.SingleSelection)
        self.assignments_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.assignments_table.setColumnHidden(0, True)
        self.assignments_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.assignments_table.itemSelectionChanged.connect(self._assignment_selection_changed)
        left_layout.addWidget(self.assignments_table)
        ops_splitter.addWidget(left_box)

        # Bloc Droit : Cycle de vie des Séances
        right_box = QGroupBox("Séances opérationnelles & Cycle de vie")
        right_layout = QVBoxLayout(right_box)

        btn_bar = QHBoxLayout()
        btn_plan = QPushButton("Planifiée")
        btn_start = QPushButton("▶ En cours")
        btn_done = QPushButton("✔ Réalisée")
        btn_cancel = QPushButton("✖ Annulée")

        btn_plan.clicked.connect(lambda: self._set_session_status("Planifiée"))
        btn_start.clicked.connect(lambda: self._set_session_status("En cours"))
        btn_done.clicked.connect(lambda: self._set_session_status("Réalisée"))
        btn_cancel.clicked.connect(lambda: self._set_session_status("Annulée"))

        btn_bar.addWidget(btn_plan)
        btn_bar.addWidget(btn_start)
        btn_bar.addWidget(btn_done)
        btn_bar.addWidget(btn_cancel)
        btn_bar.addStretch()
        right_layout.addLayout(btn_bar)

        self.sessions_table = QTableWidget()
        self.sessions_table.setColumnCount(5)
        self.sessions_table.setHorizontalHeaderLabels(["ID", "Date", "Titre", "Durée", "Statut"])
        self.sessions_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.sessions_table.setSelectionMode(QTableWidget.SingleSelection)
        self.sessions_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.sessions_table.setColumnHidden(0, True)
        self.sessions_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.sessions_table.itemSelectionChanged.connect(self._session_selection_changed)
        right_layout.addWidget(self.sessions_table)

        ops_splitter.addWidget(right_box)
        ops_splitter.setSizes([350, 650])

        main_splitter.addWidget(ops_splitter)
        main_splitter.setSizes([300, 500])

        layout.addWidget(main_splitter, 1)

        self.status = QLabel()
        self.status.setStyleSheet("color:#666;")
        layout.addWidget(self.status)

    def refresh_all(self):
        self.load_programs()
        self.load_assignments()

    def load_programs(self):
        connection = get_connection()
        try:
            rows = connection.execute(
                """
                SELECT p.id, p.name, p.objective, p.duration_weeks, COUNT(ps.id) AS session_count
                FROM training_programs AS p
                LEFT JOIN program_sessions AS ps ON ps.program_id = p.id
                GROUP BY p.id, p.name, p.objective, p.duration_weeks
                ORDER BY p.created_at DESC, p.id DESC
                """
            ).fetchall()
        finally:
            connection.close()

        self.table.setRowCount(0)
        self.selected_program_id = None

        for item in rows:
            row = self.table.rowCount()
            self.table.insertRow(row)
            values = [
                item["id"],
                item["name"],
                item["objective"],
                f"{item['duration_weeks']} semaine(s)",
                item["session_count"],
            ]
            for column, value in enumerate(values):
                self.table.setItem(row, column, QTableWidgetItem(str(value or "")))

        self.status.setText(f"{len(rows)} programme(s) disponible(s)")

    def load_assignments(self):
        connection = get_connection()
        try:
            rows = connection.execute(
                """
                SELECT pa.id, pa.start_date, a.first_name, a.last_name, tp.name as program_name
                FROM program_assignments pa
                JOIN athletes a ON a.id = pa.athlete_id
                JOIN training_programs tp ON tp.id = pa.program_id
                ORDER BY pa.id DESC
                """
            ).fetchall()
        finally:
            connection.close()

        self.assignments_table.setRowCount(0)
        self.selected_assignment_id = None
        self.sessions_table.setRowCount(0)

        for item in rows:
            row = self.assignments_table.rowCount()
            self.assignments_table.insertRow(row)
            athlete_str = f"{item['last_name'] or ''} {item['first_name'] or ''}".strip()
            self.assignments_table.setItem(row, 0, QTableWidgetItem(str(item["id"])))
            self.assignments_table.setItem(row, 1, QTableWidgetItem(athlete_str))
            self.assignments_table.setItem(row, 2, QTableWidgetItem(item["program_name"] or ""))
            self.assignments_table.setItem(row, 3, QTableWidgetItem(item["start_date"] or ""))

    def _selection_changed(self):
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            self.selected_program_id = None
            return
        item = self.table.item(rows[0].row(), 0)
        self.selected_program_id = int(item.text()) if item else None

    def _assignment_selection_changed(self):
        rows = self.assignments_table.selectionModel().selectedRows()
        if not rows:
            self.selected_assignment_id = None
            self.sessions_table.setRowCount(0)
            return

        item = self.assignments_table.item(rows[0].row(), 0)
        if item:
            self.selected_assignment_id = int(item.text())
            self.load_assignment_sessions()

    def load_assignment_sessions(self):
        if not self.selected_assignment_id:
            return

        connection = get_connection()
        try:
            rows = connection.execute(
                """
                SELECT id, session_date, title, duration, status
                FROM sessions
                WHERE program_assignment_id = ?
                ORDER BY session_date ASC, id ASC
                """,
                (self.selected_assignment_id,)
            ).fetchall()
        finally:
            connection.close()

        self.sessions_table.setRowCount(0)
        self.selected_session_id = None

        for item in rows:
            row = self.sessions_table.rowCount()
            self.sessions_table.insertRow(row)
            self.sessions_table.setItem(row, 0, QTableWidgetItem(str(item["id"])))
            self.sessions_table.setItem(row, 1, QTableWidgetItem(item["session_date"] or ""))
            self.sessions_table.setItem(row, 2, QTableWidgetItem(item["title"] or ""))
            self.sessions_table.setItem(row, 3, QTableWidgetItem(f"{item['duration'] or 0} min"))
            
            status_item = QTableWidgetItem(item["status"] or "Planifiée")
            self.sessions_table.setItem(row, 4, status_item)

    def _session_selection_changed(self):
        rows = self.sessions_table.selectionModel().selectedRows()
        if not rows:
            self.selected_session_id = None
            return
        item = self.sessions_table.item(rows[0].row(), 0)
        self.selected_session_id = int(item.text()) if item else None

    def _set_session_status(self, status):
        if not self.selected_session_id:
            QMessageBox.information(self, "Sélection requise", "Sélectionnez d'abord une séance dans le tableau.")
            return

        try:
            update_session_status(self.selected_session_id, status)
            self.load_assignment_sessions()
        except Exception as error:
            QMessageBox.critical(
                self, "Erreur", f"Impossible de modifier le statut de la séance :\n{error}"
            )

    def new_program(self):
        dialog = ProgramDialog(self)
        if dialog.exec() != QDialog.Accepted:
            return

        try:
            program_id = create_program(dialog.data())
        except Exception as error:
            QMessageBox.critical(
                self, "Erreur de création", f"Impossible d'enregistrer le programme.\n\n{error}"
            )
            return

        self.load_programs()
        self._select_program(program_id)
        QMessageBox.information(self, "Succès", "Programme enregistré avec succès.")

    def _select_program(self, program_id):
        for row in range(self.table.rowCount()):
            item = self.table.item(row, 0)
            if item and int(item.text()) == int(program_id):
                self.table.selectRow(row)
                return

    def assign_selected(self):
        if self.selected_program_id is None:
            QMessageBox.information(self, "Sélection requise", "Sélectionnez d'abord un programme.")
            return

        dialog = AssignmentDialog(self.selected_program_id, self)
        if dialog.exec() != QDialog.Accepted:
            return

        athlete_id = dialog.athlete.currentData()
        start_date = dialog.start_date.date().toString("yyyy-MM-dd")

        try:
            assignment_id, count = assign_program(
                self.selected_program_id, athlete_id, start_date
            )
        except Exception as error:
            QMessageBox.critical(self, "Erreur d'affectation", f"Impossible de générer le cycle.\n\n{error}")
            return

        self.load_assignments()
        QMessageBox.information(
            self,
            "Cycle planifié",
            f"Cycle n°{assignment_id} créé avec succès ({count} séances planifiées).",
        )