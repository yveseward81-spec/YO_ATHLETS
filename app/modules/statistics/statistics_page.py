# -*- coding: utf-8 -*-

from pathlib import Path

from PySide6.QtCore import Qt, QDate, QTime, QUrl
from PySide6.QtGui import QPixmap
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtMultimediaWidgets import QVideoWidget
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDateEdit,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QTimeEdit,
    QVBoxLayout,
    QWidget,
)

from app.core.database import BASE_DIR, get_connection


VIDEO_EXTENSIONS = {
    ".mp4", ".mov", ".avi", ".mkv", ".wmv",
    ".webm", ".m4v", ".mpeg", ".mpg",
}

IMAGE_EXTENSIONS = {
    ".jpg", ".jpeg", ".png", ".bmp", ".gif", ".webp",
}

MEDIA_CARD_MIN_WIDTH = 280
MEDIA_CARD_MAX_WIDTH = 500
MEDIA_PREVIEW_MIN_HEIGHT = 160
MEDIA_PREVIEW_MAX_HEIGHT = 280
MEDIA_GRID_SPACING = 12
MEDIA_GRID_MAX_COLUMNS = 4


class EditableComboBox(QComboBox):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setEditable(True)
        self.setInsertPolicy(QComboBox.NoInsert)
        self.setMaxVisibleItems(15)


class NewAthleteDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Nouveau pratiquant")
        self.setMinimumWidth(550)

        layout = QFormLayout(self)
        layout.setSpacing(10)

        self.first_name = QLineEdit()
        self.last_name = QLineEdit()
        self.birth_date = QLineEdit()
        self.gender = QComboBox()
        self.email = QLineEdit()
        self.phone = QLineEdit()
        self.level = QComboBox()
        self.notes = QTextEdit()

        self.birth_date.setPlaceholderText("JJ/MM/AAAA")
        self.email.setPlaceholderText("exemple@email.com")
        self.phone.setPlaceholderText("06 00 00 00 00")
        self.gender.addItems(["", "Femme", "Homme", "Autre"])
        self.level.addItems(["", "Débutant", "Intermédiaire", "Avancé", "Expert"])
        self.notes.setMinimumHeight(90)
        self.notes.setPlaceholderText("Ajouter une remarque...")

        layout.addRow("Prénom :", self.first_name)
        layout.addRow("Nom :", self.last_name)
        layout.addRow("Date de naissance :", self.birth_date)
        layout.addRow("Genre :", self.gender)
        layout.addRow("Email :", self.email)
        layout.addRow("Téléphone :", self.phone)
        layout.addRow("Niveau :", self.level)
        layout.addRow("Notes :", self.notes)

        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self._validate)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def _validate(self):
        if not self.first_name.text().strip():
            QMessageBox.warning(self, "Prénom obligatoire", "Veuillez saisir le prénom.")
            self.first_name.setFocus()
            return
        if not self.last_name.text().strip():
            QMessageBox.warning(self, "Nom obligatoire", "Veuillez saisir le nom.")
            self.last_name.setFocus()
            return
        self.accept()

    def get_data(self):
        return {
            "first_name": self.first_name.text().strip(),
            "last_name": self.last_name.text().strip(),
            "birth_date": self.birth_date.text().strip(),
            "gender": self.gender.currentText().strip(),
            "email": self.email.text().strip(),
            "phone": self.phone.text().strip(),
            "level": self.level.currentText().strip(),
            "notes": self.notes.toPlainText().strip(),
        }


class MediaSelectionDialog(QDialog):
    def __init__(self, selected_ids=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Ajouter des médias à la séance")
        self.setMinimumSize(950, 680)
        self.selected_ids = set(selected_ids or [])
        self.media_rows = []
        self._preview_original_pixmap = None

        self.media_player = QMediaPlayer(self)
        self.audio_output = QAudioOutput(self)
        self.media_player.setAudioOutput(self.audio_output)

        main_layout = QVBoxLayout(self)
        splitter = QSplitter(Qt.Horizontal)

        left = QWidget()
        left_layout = QVBoxLayout(left)
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Rechercher un média...")
        self.search_input.textChanged.connect(self.filter_media)
        left_layout.addWidget(self.search_input)

        self.media_list = QListWidget()
        self.media_list.setSelectionMode(QAbstractItemView.SingleSelection)
        self.media_list.itemSelectionChanged.connect(self._selection_changed)
        left_layout.addWidget(self.media_list)
        splitter.addWidget(left)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        title = QLabel("Aperçu du média")
        title.setStyleSheet("font-size:18px;font-weight:600;")
        right_layout.addWidget(title)

        self.preview_label = QLabel("Sélectionnez un média")
        self.preview_label.setAlignment(Qt.AlignCenter)
        self.preview_label.setMinimumSize(400, 300)
        self.preview_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.preview_label.setStyleSheet(
            "QLabel{border:1px solid #ccc;border-radius:6px;background:#f5f5f5;color:#777;}"
        )
        right_layout.addWidget(self.preview_label, 1)

        self.video_widget = QVideoWidget()
        self.video_widget.setMinimumSize(400, 300)
        self.video_widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.video_widget.setAspectRatioMode(Qt.KeepAspectRatio)
        self.video_widget.setStyleSheet(
            "QVideoWidget{background:#111;border:1px solid #ccc;border-radius:6px;}"
        )
        self.video_widget.hide()
        self.media_player.setVideoOutput(self.video_widget)
        right_layout.addWidget(self.video_widget, 1)

        controls = QHBoxLayout()
        self.play_button = QPushButton("▶ Lire")
        self.stop_button = QPushButton("■ Stop")
        self.play_button.setEnabled(False)
        self.stop_button.setEnabled(False)
        self.play_button.clicked.connect(self.play_video)
        self.stop_button.clicked.connect(self.stop_video)
        controls.addWidget(self.play_button)
        controls.addWidget(self.stop_button)
        controls.addStretch()
        right_layout.addLayout(controls)

        splitter.addWidget(right)
        splitter.setSizes([400, 550])
        main_layout.addWidget(splitter, 1)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        main_layout.addWidget(buttons)

        self.load_media()

    def load_media(self):
        connection = get_connection()
        try:
            rows = connection.execute(
                """
                SELECT id, title, media_type, file_path, file_size
                FROM media
                ORDER BY created_at DESC, id DESC
                """
            ).fetchall()
        finally:
            connection.close()
        self.media_rows = [dict(row) for row in rows]
        self._display_rows(self.media_rows)

    def filter_media(self, text):
        search = text.strip().lower()
        if not search:
            self._display_rows(self.media_rows)
            return
        rows = []
        for media in self.media_rows:
            values = (
                (media.get("title") or "").lower(),
                (media.get("file_path") or "").lower(),
                (media.get("media_type") or "").lower(),
            )
            if any(search in value for value in values):
                rows.append(media)
        self._display_rows(rows)

    def _display_rows(self, rows):
        self.media_list.clear()
        for media in rows:
            file_path = media.get("file_path") or ""
            name = media.get("title") or (Path(file_path).name if file_path else "Média sans nom")
            media_type = media.get("media_type") or "inconnu"
            item = QListWidgetItem(f"{name} ({media_type})")
            item.setData(Qt.UserRole, media)
            item.setCheckState(Qt.Checked if media.get("id") in self.selected_ids else Qt.Unchecked)
            self.media_list.addItem(item)

    def _resolve_path(self, media):
        path = Path(media.get("file_path") or "")
        return path if path.is_absolute() else BASE_DIR / path

    def _is_video(self, media, path):
        media_type = (media.get("media_type") or "").lower()
        return media_type == "video" or media_type.startswith("video/") or path.suffix.lower() in VIDEO_EXTENSIONS

    def _is_image(self, media, path):
        media_type = (media.get("media_type") or "").lower()
        return media_type == "image" or media_type.startswith("image/") or path.suffix.lower() in IMAGE_EXTENSIONS

    def _selection_changed(self):
        selected = self.media_list.selectedItems()
        if not selected:
            self._clear_preview()
            return
        self._show_preview(selected[0].data(Qt.UserRole))

    def _show_preview(self, media):
        self.media_player.stop()
        self.play_button.setEnabled(False)
        self.stop_button.setEnabled(False)
        self.preview_label.clear()
        self._preview_original_pixmap = None

        path = self._resolve_path(media)
        if not path.exists():
            self.video_widget.hide()
            self.preview_label.show()
            self.preview_label.setText("Fichier introuvable")
            return

        if self._is_image(media, path):
            pixmap = QPixmap(str(path))
            if pixmap.isNull():
                self.video_widget.hide()
                self.preview_label.show()
                self.preview_label.setText("Impossible de charger l'image")
                return
            self.video_widget.hide()
            self.preview_label.show()
            self._preview_original_pixmap = pixmap
            self._set_preview_pixmap(pixmap)
            return

        if self._is_video(media, path):
            self.preview_label.hide()
            self.video_widget.show()
            self.media_player.setSource(QUrl.fromLocalFile(str(path)))
            self.play_button.setEnabled(True)
            self.stop_button.setEnabled(True)
            return

        self.video_widget.hide()
        self.preview_label.show()
        self.preview_label.setText("Aperçu non disponible pour ce type de média")

    def _set_preview_pixmap(self, pixmap):
        size = self.preview_label.contentsRect().size()
        if size.width() <= 0 or size.height() <= 0:
            size = self.preview_label.minimumSize()
        self.preview_label.setPixmap(
            pixmap.scaled(size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        )

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self._preview_original_pixmap is not None:
            self._set_preview_pixmap(self._preview_original_pixmap)

    def _clear_preview(self):
        self.media_player.stop()
        self.media_player.setSource(QUrl())
        self.video_widget.hide()
        self.preview_label.show()
        self.preview_label.clear()
        self.preview_label.setText("Sélectionnez un média")
        self.play_button.setEnabled(False)
        self.stop_button.setEnabled(False)
        self._preview_original_pixmap = None

    def play_video(self):
        if not self.media_player.source().isEmpty():
            self.media_player.play()

    def stop_video(self):
        self.media_player.stop()

    def get_selected_media(self):
        result = []
        for index in range(self.media_list.count()):
            item = self.media_list.item(index)
            if item.checkState() == Qt.Checked:
                media = item.data(Qt.UserRole)
                if media is not None:
                    result.append(media)
        return result

    def closeEvent(self, event):
        self.media_player.stop()
        super().closeEvent(event)


class SessionExerciseDialog(QDialog):
    def __init__(self, exercise=None, parent=None):
        super().__init__(parent)
        self.exercise = exercise
        self.setWindowTitle("Ajouter un exercice" if exercise is None else "Modifier l'exercice")
        self.setMinimumWidth(500)

        layout = QFormLayout(self)
        self.exercise_combo = QComboBox()
        self.sets = QSpinBox()
        self.repetitions = QSpinBox()
        self.duration = QSpinBox()
        self.rest_time = QSpinBox()
        self.notes = EditableComboBox()

        self.sets.setRange(0, 100)
        self.repetitions.setRange(0, 1000)
        self.duration.setRange(0, 3600)
        self.rest_time.setRange(0, 3600)
        self.duration.setSuffix(" sec")
        self.rest_time.setSuffix(" sec")
        self.notes.addItems([
            "",
            "Bonne exécution",
            "À corriger",
            "Charge légère",
            "Charge modérée",
            "Charge élevée",
            "Bonne amplitude",
            "Amplitude à améliorer",
            "Rythme maîtrisé",
            "Besoin d'accompagnement",
        ])

        self._load_exercises()
        layout.addRow("Exercice :", self.exercise_combo)
        layout.addRow("Séries :", self.sets)
        layout.addRow("Répétitions :", self.repetitions)
        layout.addRow("Durée :", self.duration)
        layout.addRow("Repos :", self.rest_time)
        layout.addRow("Notes :", self.notes)

        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self._validate)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

        if exercise is not None:
            self._load_data()

    def _load_exercises(self):
        connection = get_connection()
        try:
            rows = connection.execute(
                """
                SELECT id, name, category
                FROM exercises
                WHERE name IS NOT NULL AND TRIM(name) != ''
                ORDER BY name COLLATE NOCASE ASC, id ASC
                """
            ).fetchall()
        finally:
            connection.close()

        self.exercise_combo.clear()
        for row in rows:
            name = row["name"] or ""
            category = row["category"] or ""
            display = f"{name} — {category}" if category else name
            self.exercise_combo.addItem(display, row["id"])

    def _load_data(self):
        index = self.exercise_combo.findData(self.exercise.get("exercise_id"))
        if index >= 0:
            self.exercise_combo.setCurrentIndex(index)
        self.sets.setValue(self.exercise.get("sets") or 0)
        self.repetitions.setValue(self.exercise.get("repetitions") or 0)
        self.duration.setValue(self.exercise.get("duration") or 0)
        self.rest_time.setValue(self.exercise.get("rest_time") or 0)
        self.notes.setEditText(self.exercise.get("notes") or "")

    def _validate(self):
        if self.exercise_combo.currentData() is None:
            QMessageBox.warning(self, "Exercice obligatoire", "Sélectionnez un exercice.")
            return
        self.accept()

    def get_data(self):
        return {
            "exercise_id": self.exercise_combo.currentData(),
            "exercise_name": self.exercise_combo.currentText().strip(),
            "sets": self.sets.value(),
            "repetitions": self.repetitions.value(),
            "duration": self.duration.value(),
            "rest_time": self.rest_time.value(),
            "notes": self.notes.currentText().strip(),
        }


class SessionMediaCard(QGroupBox):
    def __init__(self, media, parent=None):
        super().__init__(parent)
        self.media = media
        self.media_player = None
        self.audio_output = None
        self.video_widget = None
        self.image_label = None
        self.original_pixmap = None

        self.setTitle(self._media_title())
        self.setMinimumWidth(MEDIA_CARD_MIN_WIDTH)
        self.setMaximumWidth(MEDIA_CARD_MAX_WIDTH)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        path = self._resolve_path()
        if not path.exists():
            self._message(layout, "Fichier introuvable")
        elif self._is_image(path):
            self._build_image(layout, path)
        elif self._is_video(path):
            self._build_video(layout, path)
        else:
            self._message(layout, "Aperçu non disponible")

    def _media_title(self):
        title = (self.media.get("title") or "").strip()
        if title:
            return title
        path = self.media.get("file_path") or ""
        return Path(path).name if path else "Média sans nom"

    def _resolve_path(self):
        path = Path(self.media.get("file_path") or "")
        return path if path.is_absolute() else BASE_DIR / path

    def _is_video(self, path):
        media_type = (self.media.get("media_type") or "").lower()
        return media_type == "video" or media_type.startswith("video/") or path.suffix.lower() in VIDEO_EXTENSIONS

    def _is_image(self, path):
        media_type = (self.media.get("media_type") or "").lower()
        return media_type == "image" or media_type.startswith("image/") or path.suffix.lower() in IMAGE_EXTENSIONS

    def _message(self, layout, text):
        label = QLabel(text)
        label.setAlignment(Qt.AlignCenter)
        label.setMinimumHeight(MEDIA_PREVIEW_MIN_HEIGHT)
        layout.addWidget(label)

    def _preview_container(self):
        container = QWidget()
        container.setMinimumHeight(MEDIA_PREVIEW_MIN_HEIGHT)
        container.setMaximumHeight(MEDIA_PREVIEW_MAX_HEIGHT)
        container.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        container.setStyleSheet("background:#f5f5f5;border:1px solid #ccc;border-radius:6px;")
        return container

    def _build_image(self, layout, path):
        container = self._preview_container()
        inner = QVBoxLayout(container)
        inner.setContentsMargins(4, 4, 4, 4)
        self.image_label = QLabel()
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setStyleSheet("border:none;background:transparent;")
        self.image_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.original_pixmap = QPixmap(str(path))
        if self.original_pixmap.isNull():
            self.image_label.setText("Impossible de charger l'image")
        else:
            self._update_image()
        inner.addWidget(self.image_label)
        layout.addWidget(container)
        layout.addWidget(self._info_label(path))

    def _build_video(self, layout, path):
        container = self._preview_container()
        inner = QVBoxLayout(container)
        inner.setContentsMargins(0, 0, 0, 0)
        self.media_player = QMediaPlayer(self)
        self.audio_output = QAudioOutput(self)
        self.media_player.setAudioOutput(self.audio_output)
        self.video_widget = QVideoWidget(container)
        self.video_widget.setAspectRatioMode(Qt.KeepAspectRatio)
        self.video_widget.setStyleSheet("background:#111;border:none;")
        self.media_player.setVideoOutput(self.video_widget)
        inner.addWidget(self.video_widget)
        layout.addWidget(container)

        controls = QHBoxLayout()
        play = QPushButton("▶ Lire")
        stop = QPushButton("■ Stop")
        play.clicked.connect(self.media_player.play)
        stop.clicked.connect(self.media_player.stop)
        controls.addWidget(play)
        controls.addWidget(stop)
        controls.addStretch()
        layout.addLayout(controls)
        layout.addWidget(self._info_label(path))
        self.media_player.setSource(QUrl.fromLocalFile(str(path)))

    def _info_label(self, path):
        try:
            size = path.stat().st_size
            if size >= 1024 * 1024:
                size_text = f"{size / (1024 * 1024):.1f} Mo"
            elif size >= 1024:
                size_text = f"{size / 1024:.1f} Ko"
            else:
                size_text = f"{size} octets"
        except OSError:
            size_text = ""
        suffix = path.suffix.upper() if path.suffix else ""
        parts = [item for item in (suffix, size_text) if item]
        label = QLabel(" • ".join(parts))
        label.setAlignment(Qt.AlignCenter)
        label.setStyleSheet("color:#666;font-size:11px;")
        return label

    def _update_image(self):
        if self.image_label is None or self.original_pixmap is None or self.original_pixmap.isNull():
            return
        size = self.image_label.contentsRect().size()
        if size.width() <= 0 or size.height() <= 0:
            return
        self.image_label.setPixmap(
            self.original_pixmap.scaled(size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        )

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_image()

    def stop(self):
        if self.media_player is not None:
            self.media_player.stop()

    def closeEvent(self, event):
        self.stop()
        super().closeEvent(event)


class SessionDialog(QDialog):
    def __init__(self, session=None, parent=None):
        super().__init__(parent)
        self.session = session
        self.exercise_rows = []
        self.media_rows = []
        self.media_cards = []

        self.setWindowTitle("Modifier la séance" if session is not None else "Nouvelle séance")
        self.setMinimumSize(1000, 750)
        self.resize(1150, 850)

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(10)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)
        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setSpacing(12)
        content_layout.setContentsMargins(5, 5, 5, 5)
        scroll.setWidget(content)
        root.addWidget(scroll, 1)

        form = QFormLayout()
        form.setSpacing(8)

        self.athlete_combo = EditableComboBox()
        self.title = EditableComboBox()
        self.session_date = QDateEdit(QDate.currentDate())
        self.start_time = QTimeEdit(QTime.currentTime())
        self.duration = QSpinBox()
        self.session_type = QComboBox()
        self.objective = EditableComboBox()
        self.notes = EditableComboBox()

        self.session_date.setCalendarPopup(True)
        self.session_date.setDisplayFormat("dd/MM/yyyy")
        self.start_time.setDisplayFormat("HH:mm")
        self.duration.setRange(0, 1440)
        self.duration.setSuffix(" min")

        self._setup_athletes()
        self._setup_titles()
        self._setup_types()
        self._setup_objectives()
        self._setup_notes()

        athlete_row = QHBoxLayout()
        athlete_row.addWidget(self.athlete_combo, 1)
        self.new_athlete_button = QPushButton("+ Nouveau pratiquant")
        self.new_athlete_button.clicked.connect(self.add_new_athlete)
        athlete_row.addWidget(self.new_athlete_button)

        form.addRow("Pratiquant :", athlete_row)
        form.addRow("Titre :", self.title)
        form.addRow("Date :", self.session_date)
        form.addRow("Heure :", self.start_time)
        form.addRow("Durée :", self.duration)
        form.addRow("Type :", self.session_type)
        form.addRow("Objectif :", self.objective)
        form.addRow("Notes :", self.notes)
        content_layout.addLayout(form)

        exercises_group = QGroupBox("Exercices de la séance")
        exercises_layout = QVBoxLayout(exercises_group)
        exercises_layout.setContentsMargins(8, 8, 8, 8)
        ex_actions = QHBoxLayout()
        ex_actions.addStretch()
        self.add_exercise_button = QPushButton("+ Ajouter un exercice")
        self.edit_exercise_button = QPushButton("Modifier")
        self.delete_exercise_button = QPushButton("Supprimer")
        self.edit_exercise_button.setEnabled(False)
        self.delete_exercise_button.setEnabled(False)
        self.add_exercise_button.clicked.connect(self.add_exercise)
        self.edit_exercise_button.clicked.connect(self.edit_exercise)
        self.delete_exercise_button.clicked.connect(self.delete_exercise)
        ex_actions.addWidget(self.add_exercise_button)
        ex_actions.addWidget(self.edit_exercise_button)
        ex_actions.addWidget(self.delete_exercise_button)
        exercises_layout.addLayout(ex_actions)

        self.exercise_list = QListWidget()
        self.exercise_list.setMaximumHeight(150)
        self.exercise_list.itemSelectionChanged.connect(self._exercise_selection_changed)
        self.exercise_list.itemDoubleClicked.connect(lambda _: self.edit_exercise())
        exercises_layout.addWidget(self.exercise_list)
        content_layout.addWidget(exercises_group)

        # Groupe Médias ajusté pour ne plus cacher la barre de validation
        media_group = QGroupBox("Médias de la séance")
        media_group.setMaximumHeight(350)
        media_layout = QVBoxLayout(media_group)
        media_layout.setContentsMargins(8, 8, 8, 8)
        
        media_actions = QHBoxLayout()
        media_actions.addStretch()
        self.add_media_button = QPushButton("+ Ajouter un média")
        self.remove_media_button = QPushButton("Retirer")
        self.remove_media_button.setEnabled(False)
        self.add_media_button.clicked.connect(self.add_media)
        self.remove_media_button.clicked.connect(self.remove_media)
        media_actions.addWidget(self.add_media_button)
        media_actions.addWidget(self.remove_media_button)
        media_layout.addLayout(media_actions)

        splitter = QSplitter(Qt.Horizontal)
        media_left = QWidget()
        media_left_layout = QVBoxLayout(media_left)
        media_left_layout.setContentsMargins(0, 0, 0, 0)
        self.media_list = QListWidget()
        self.media_list.itemSelectionChanged.connect(self._media_selection_changed)
        media_left_layout.addWidget(self.media_list)
        splitter.addWidget(media_left)

        media_right = QWidget()
        media_right_layout = QVBoxLayout(media_right)
        media_right_layout.setContentsMargins(0, 0, 0, 0)
        preview_title = QLabel("Aperçu des médias de la séance")
        preview_title.setStyleSheet("font-size:14px;font-weight:600;")
        media_right_layout.addWidget(preview_title)

        self.media_scroll = QScrollArea()
        self.media_scroll.setWidgetResizable(True)
        self.media_scroll.setFrameShape(QScrollArea.NoFrame)
        self.media_scroll.setMaximumHeight(250)
        
        self.media_container = QWidget()
        self.media_grid = QGridLayout(self.media_container)
        self.media_grid.setSpacing(MEDIA_GRID_SPACING)
        self.media_grid.setContentsMargins(4, 4, 4, 4)
        self.media_scroll.setWidget(self.media_container)
        media_right_layout.addWidget(self.media_scroll)
        
        splitter.addWidget(media_right)
        splitter.setSizes([250, 750])
        media_layout.addWidget(splitter)
        content_layout.addWidget(media_group)

        # Barre des boutons toujours fixée en bas du QDialog
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        self.save_button = buttons.button(QDialogButtonBox.Save)
        self.cancel_button = buttons.button(QDialogButtonBox.Cancel)
        self.save_button.setText("Enregistrer")
        self.save_button.setMinimumHeight(38)
        self.cancel_button.setMinimumHeight(38)
        buttons.accepted.connect(self._validate)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons, 0, Qt.AlignBottom)

        if session is not None:
            self._load_session()

    def _setup_athletes(self):
        connection = get_connection()
        try:
            rows = connection.execute(
                """
                SELECT id, first_name, last_name
                FROM athletes
                WHERE first_name IS NOT NULL AND TRIM(first_name) != ''
                  AND last_name IS NOT NULL AND TRIM(last_name) != ''
                ORDER BY last_name COLLATE NOCASE, first_name COLLATE NOCASE
                """
            ).fetchall()
        finally:
            connection.close()
        self.athlete_combo.clear()
        self.athlete_combo.addItem("Sélectionner un pratiquant", None)
        for row in rows:
            self.athlete_combo.addItem(
                f"{row['last_name']} {row['first_name']}",
                row["id"],
            )

    def add_new_athlete(self):
        dialog = NewAthleteDialog(self)
        if dialog.exec() != QDialog.Accepted:
            return
        data = dialog.get_data()
        connection = get_connection()
        athlete_id = None
        try:
            existing = connection.execute(
                """
                SELECT id FROM athletes
                WHERE LOWER(TRIM(first_name)) = LOWER(TRIM(?))
                  AND LOWER(TRIM(last_name)) = LOWER(TRIM(?))
                LIMIT 1
                """,
                (data["first_name"], data["last_name"]),
            ).fetchone()
            if existing is not None:
                athlete_id = existing["id"]
            else:
                cursor = connection.execute(
                    """
                    INSERT INTO athletes(
                        first_name, last_name, birth_date,
                        gender, email, phone, level, notes
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        data["first_name"], data["last_name"],
                        data["birth_date"], data["gender"],
                        data["email"], data["phone"],
                        data["level"], data["notes"],
                    ),
                )
                athlete_id = cursor.lastrowid
            connection.commit()
        except Exception as error:
            connection.rollback()
            QMessageBox.critical(self, "Erreur", f"Impossible d'enregistrer le pratiquant.\n\n{error}")
            return
        finally:
            connection.close()
        self._setup_athletes()
        index = self.athlete_combo.findData(athlete_id)
        if index >= 0:
            self.athlete_combo.setCurrentIndex(index)
        QMessageBox.information(self, "Pratiquant", "Le pratiquant est disponible dans YO ATHLETS.")

    def _setup_titles(self):
        self.title.addItems([
            "", "Séance cardio", "Séance coordination", "Séance endurance",
            "Séance mobilité", "Séance puissance", "Séance préparation physique",
            "Séance préparation à la compétition", "Séance récupération",
            "Séance remise en forme", "Séance renforcement musculaire",
        ])

    def _setup_types(self):
        self.session_type.addItems([
            "", "Cardio", "Circuit training", "Coordination", "Endurance", "Mobilité",
            "Préparation physique", "Puissance", "Récupération", "Remise en forme",
            "Renforcement musculaire", "Souplesse", "Vitesse",
        ])

    def _setup_objectives(self):
        self.objective.addItems([
            "", "Améliorer la condition physique", "Améliorer la coordination",
            "Améliorer la mobilité", "Améliorer la souplesse", "Améliorer la vitesse",
            "Développer l'endurance", "Développer la force", "Développer la puissance",
            "Préparation à la compétition", "Prévention des blessures", "Récupération",
            "Reprise progressive",
        ])

    def _setup_notes(self):
        self.notes.addItems([
            "", "À surveiller lors de la prochaine séance", "Bonne implication", "Bonne intensité",
            "Bonne récupération", "Bonne séance", "Bonne technique", "Douleur signalée",
            "Fatigue importante", "Intensité à augmenter", "Intensité à diminuer",
            "Motivation à renforcer", "Récupération à surveiller", "Technique à corriger",
        ])

    def _load_session(self):
        index = self.athlete_combo.findData(self.session["athlete_id"])
        if index >= 0:
            self.athlete_combo.setCurrentIndex(index)
        self.title.setEditText(self.session["title"] or "")

        date_value = self.session["session_date"] or ""
        session_date = QDate.fromString(date_value, "yyyy-MM-dd")
        if not session_date.isValid():
            session_date = QDate.fromString(date_value, "dd/MM/yyyy")
        if session_date.isValid():
            self.session_date.setDate(session_date)

        time_value = self.session["start_time"] or ""
        session_time = QTime.fromString(time_value, "HH:mm")
        if session_time.isValid():
            self.start_time.setTime(session_time)

        self.duration.setValue(self.session["duration"] or 0)
        self.session_type.setCurrentText(self.session["session_type"] or "")
        self.objective.setEditText(self.session["objective"] or "")
        self.notes.setEditText(self.session["notes"] or "")
        self._load_session_exercises()
        self._load_session_media()

    def _load_session_exercises(self):
        connection = get_connection()
        try:
            rows = connection.execute(
                """
                SELECT se.*, e.name AS exercise_name, e.category AS exercise_category
                FROM session_exercises se
                INNER JOIN exercises e ON e.id = se.exercise_id
                WHERE se.session_id = ?
                ORDER BY se.exercise_order ASC, se.id ASC
                """,
                (self.session["id"],),
            ).fetchall()
        finally:
            connection.close()
        self.exercise_rows = [dict(row) for row in rows]
        self.exercise_list.clear()
        for data in self.exercise_rows:
            self._add_exercise_to_list(data)

    def _load_session_media(self):
        connection = get_connection()
        try:
            rows = connection.execute(
                """
                SELECT m.id, m.title, m.media_type, m.file_path, m.file_size
                FROM session_media sm
                INNER JOIN media m ON m.id = sm.media_id
                WHERE sm.session_id = ?
                ORDER BY sm.id ASC
                """,
                (self.session["id"],),
            ).fetchall()
        finally:
            connection.close()
        self.media_rows = [dict(row) for row in rows]
        self._refresh_media_list()

    def _add_exercise_to_list(self, data):
        name = data.get("exercise_name") or ""
        category = data.get("exercise_category") or ""
        display = f"{name} — {category}" if category else name
        item = QListWidgetItem(
            f"{display} | {data.get('sets') or 0} séries | "
            f"{data.get('repetitions') or 0} répétitions | "
            f"{data.get('duration') or 0} sec | "
            f"repos {data.get('rest_time') or 0} sec"
        )
        item.setData(Qt.UserRole, data)
        self.exercise_list.addItem(item)

    def _exercise_selection_changed(self):
        enabled = bool(self.exercise_list.selectedItems())
        self.edit_exercise_button.setEnabled(enabled)
        self.delete_exercise_button.setEnabled(enabled)

    def add_exercise(self):
        dialog = SessionExerciseDialog(parent=self)
        if dialog.exec() != QDialog.Accepted:
            return
        data = dialog.get_data()
        data["exercise_order"] = len(self.exercise_rows) + 1
        self.exercise_rows.append(data)
        self._add_exercise_to_list(data)

    def edit_exercise(self):
        selected = self.exercise_list.selectedItems()
        if not selected:
            return
        row = self.exercise_list.row(selected[0])
        if row < 0:
            return
        dialog = SessionExerciseDialog(self.exercise_rows[row], self)
        if dialog.exec() != QDialog.Accepted:
            return
        data = dialog.get_data()
        data["exercise_order"] = row + 1
        self.exercise_rows[row] = data
        self.exercise_list.takeItem(row)
        self._add_exercise_to_list(data)
        self.exercise_list.setCurrentRow(row)

    def delete_exercise(self):
        selected = self.exercise_list.selectedItems()
        if not selected:
            return
        if QMessageBox.question(
            self,
            "Supprimer l'exercice",
            "Voulez-vous supprimer cet exercice de la séance ?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        ) != QMessageBox.Yes:
            return
        row = self.exercise_list.row(selected[0])
        self.exercise_list.takeItem(row)
        del self.exercise_rows[row]
        for index, data in enumerate(self.exercise_rows, start=1):
            data["exercise_order"] = index
        self._exercise_selection_changed()

    def add_media(self):
        selected_ids = {media["id"] for media in self.media_rows}
        dialog = MediaSelectionDialog(selected_ids, self)
        if dialog.exec() != QDialog.Accepted:
            return
        existing = {media["id"] for media in self.media_rows}
        for media in dialog.get_selected_media():
            if media["id"] not in existing:
                self.media_rows.append(media)
        self._refresh_media_list()
        if self.media_rows:
            self.media_list.setCurrentRow(len(self.media_rows) - 1)

    def remove_media(self):
        selected = self.media_list.selectedItems()
        if not selected:
            return
        media = selected[0].data(Qt.UserRole)
        if QMessageBox.question(
            self,
            "Retirer le média",
            "Retirer ce média de la séance ?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        ) != QMessageBox.Yes:
            return
        self.media_rows = [media_row for media_row in self.media_rows if media_row["id"] != media["id"]]
        self._refresh_media_list()

    def _refresh_media_list(self):
        self.media_list.clear()
        self.remove_media_button.setEnabled(False)
        for media in self.media_rows:
            path = media.get("file_path") or ""
            name = media.get("title") or (Path(path).name if path else "Média sans nom")
            media_type = media.get("media_type") or "inconnu"
            item = QListWidgetItem(f"{name} ({media_type})")
            item.setData(Qt.UserRole, media)
            self.media_list.addItem(item)
        self._rebuild_media_cards()

    def _calculate_media_columns(self):
        width = self.media_scroll.viewport().width()
        if width <= 0:
            width = 800
        available = max(width - 30, MEDIA_CARD_MIN_WIDTH)
        columns = int(available // (MEDIA_CARD_MIN_WIDTH + MEDIA_GRID_SPACING))
        return max(1, min(MEDIA_GRID_MAX_COLUMNS, columns))

    def _rebuild_media_cards(self):
        for card in self.media_cards:
            card.stop()
            card.deleteLater()
        self.media_cards = []

        while self.media_grid.count():
            item = self.media_grid.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

        if not self.media_rows:
            empty = QLabel("Aucun média associé à cette séance.")
            empty.setAlignment(Qt.AlignCenter)
            empty.setMinimumHeight(100)
            self.media_grid.addWidget(empty, 0, 0)
            return

        columns = self._calculate_media_columns()
        for column in range(columns):
            self.media_grid.setColumnStretch(column, 1)

        for index, media in enumerate(self.media_rows):
            card = SessionMediaCard(media, self.media_container)
            self.media_cards.append(card)
            row = index // columns
            column = index % columns
            self.media_grid.addWidget(card, row, column)

    def _media_selection_changed(self):
        self.remove_media_button.setEnabled(bool(self.media_list.selectedItems()))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "media_grid"):
            self._rebuild_media_cards()

    def _validate(self):
        if self.athlete_combo.currentData() is None:
            QMessageBox.warning(self, "Pratiquant obligatoire", "Sélectionnez un pratiquant.")
            return
        if not self.title.currentText().strip():
            QMessageBox.warning(self, "Titre obligatoire", "Le titre de la séance est obligatoire.")
            self.title.setFocus()
            return
        if not self.exercise_rows:
            QMessageBox.warning(self, "Exercice obligatoire", "Ajoutez au moins un exercice à la séance.")
            return
        self.accept()

    def get_data(self):
        return {
            "athlete_id": self.athlete_combo.currentData(),
            "title": self.title.currentText().strip(),
            "session_date": self.session_date.date().toString("yyyy-MM-dd"),
            "start_time": self.start_time.time().toString("HH:mm"),
            "duration": self.duration.value(),
            "session_type": self.session_type.currentText().strip(),
            "objective": self.objective.currentText().strip(),
            "notes": self.notes.currentText().strip(),
            "exercises": self.exercise_rows,
            "media": self.media_rows,
        }

    def closeEvent(self, event):
        for card in self.media_cards:
            card.stop()
        super().closeEvent(event)


class SessionsPage(QWidget):
    def __init__(self):
        super().__init__()
        self.selected_session_id = None
        self._build_ui()
        self.load_sessions()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(20)

        header = QHBoxLayout()
        title = QLabel("Séances")
        title.setStyleSheet("font-size:30px;font-weight:700;")
        header.addWidget(title)
        header.addStretch()

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Rechercher une séance...")
        self.search_input.setFixedWidth(280)
        self.search_input.textChanged.connect(self.filter_sessions)
        header.addWidget(self.search_input)

        new_button = QPushButton("+ Nouvelle séance")
        new_button.setMinimumHeight(40)
        new_button.clicked.connect(self.add_session)
        header.addWidget(new_button)
        layout.addLayout(header)

        actions = QHBoxLayout()
        self.edit_button = QPushButton("Modifier")
        self.delete_button = QPushButton("Supprimer")
        self.edit_button.setEnabled(False)
        self.delete_button.setEnabled(False)
        self.edit_button.clicked.connect(self.edit_session)
        self.delete_button.clicked.connect(self.delete_session)
        actions.addWidget(self.edit_button)
        actions.addWidget(self.delete_button)
        actions.addStretch()
        layout.addLayout(actions)

        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels([
            "ID", "Pratiquant", "Titre", "Date",
            "Heure", "Durée", "Type", "Objectif",
        ])
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.itemSelectionChanged.connect(self._selection_changed)
        self.table.doubleClicked.connect(lambda _: self.edit_session())
        layout.addWidget(self.table, 1)

        self.status_label = QLabel()
        self.status_label.setStyleSheet("color:#666;")
        layout.addWidget(self.status_label)

    def _query(self, search=""):
        connection = get_connection()
        try:
            if search:
                return connection.execute(
                    """
                    SELECT s.id, s.athlete_id, s.title, s.session_date,
                           s.start_time, s.duration, s.session_type,
                           s.objective, s.status, s.program_assignment_id,
                           s.program_session_id, a.first_name, a.last_name
                    FROM sessions s
                    LEFT JOIN athletes a ON a.id = s.athlete_id
                    WHERE s.title LIKE ?
                       OR a.first_name LIKE ?
                       OR a.last_name LIKE ?
                       OR s.session_type LIKE ?
                       OR s.objective LIKE ?
                    ORDER BY s.session_date DESC, s.start_time DESC, s.id DESC
                    """,
                    tuple(f"%{search}%" for _ in range(5)),
                ).fetchall()
            return connection.execute(
                """
                SELECT s.id, s.athlete_id, s.title, s.session_date,
                       s.start_time, s.duration, s.session_type,
                       s.objective, s.status, s.program_assignment_id,
                       s.program_session_id, a.first_name, a.last_name
                FROM sessions s
                LEFT JOIN athletes a ON a.id = s.athlete_id
                ORDER BY s.session_date DESC, s.start_time DESC, s.id DESC
                """
            ).fetchall()
        finally:
            connection.close()

    def load_sessions(self):
        try:
            self._display_rows(self._query())
        except Exception as error:
            QMessageBox.critical(self, "Erreur SQLite", f"Impossible de charger les séances.\n\n{error}")

    def filter_sessions(self, text):
        try:
            self._display_rows(self._query(text.strip()))
        except Exception as error:
            QMessageBox.critical(self, "Erreur SQLite", f"Recherche impossible.\n\n{error}")

    def _display_rows(self, rows):
        self.table.setRowCount(0)
        self.selected_session_id = None
        self.edit_button.setEnabled(False)
        self.delete_button.setEnabled(False)

        for data in rows:
            row = self.table.rowCount()
            self.table.insertRow(row)
            athlete = f"{data['last_name'] or ''} {data['first_name'] or ''}".strip() or "Pratiquant supprimé"
            date_value = data["session_date"] or ""
            parsed = QDate.fromString(date_value, "yyyy-MM-dd")
            if parsed.isValid():
                date_value = parsed.toString("dd/MM/yyyy")
            values = [
                data["id"], athlete, data["title"], date_value,
                data["start_time"],
                f"{data['duration']} min" if data["duration"] else "",
                data["session_type"], data["objective"],
            ]
            for col, value in enumerate(values):
                item = QTableWidgetItem(str(value or ""))
                if col == 0:
                    item.setData(Qt.UserRole, data["id"])
                self.table.setItem(row, col, item)

        self.status_label.setText(f"{len(rows)} séance(s)")

    def _selection_changed(self):
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            self.selected_session_id = None
            self.edit_button.setEnabled(False)
            self.delete_button.setEnabled(False)
            return
        item = self.table.item(rows[0].row(), 0)
        try:
            self.selected_session_id = int(item.data(Qt.UserRole))
        except (TypeError, ValueError):
            self.selected_session_id = None
        enabled = self.selected_session_id is not None
        self.edit_button.setEnabled(enabled)
        self.delete_button.setEnabled(enabled)

    def _save_exercises(self, connection, session_id, exercises):
        for order, exercise in enumerate(exercises, start=1):
            exercise_id = exercise.get("exercise_id")
            if exercise_id is None:
                raise ValueError("Un exercice ne possède pas d'ID.")
            exists = connection.execute("SELECT id FROM exercises WHERE id = ?", (exercise_id,)).fetchone()
            if exists is None:
                raise ValueError(f"L'exercice ID {exercise_id} n'existe plus.")
            connection.execute(
                """
                INSERT INTO session_exercises(
                    session_id, exercise_id, exercise_order,
                    sets, repetitions, duration, rest_time, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    session_id, exercise_id, order,
                    exercise.get("sets") or 0,
                    exercise.get("repetitions") or 0,
                    exercise.get("duration") or 0,
                    exercise.get("rest_time") or 0,
                    exercise.get("notes") or "",
                ),
            )

    def _save_media(self, connection, session_id, media_rows):
        seen = set()
        for media in media_rows:
            media_id = media.get("id")
            if media_id is None or media_id in seen:
                continue
            if connection.execute("SELECT id FROM media WHERE id = ?", (media_id,)).fetchone() is None:
                raise ValueError(f"Le média ID {media_id} n'existe plus.")
            seen.add(media_id)
            connection.execute(
                "INSERT OR IGNORE INTO session_media(session_id, media_id) VALUES (?, ?)",
                (session_id, media_id),
            )

    def add_session(self):
        self._save_session(None)

    def edit_session(self):
        if self.selected_session_id is None:
            QMessageBox.information(self, "Aucune séance", "Sélectionnez d'abord une séance.")
            return
        connection = get_connection()
        try:
            session = connection.execute("SELECT * FROM sessions WHERE id = ?", (self.selected_session_id,)).fetchone()
        finally:
            connection.close()
        if session is None:
            QMessageBox.warning(self, "Séance introuvable", "La séance sélectionnée n'existe plus.")
            self.load_sessions()
            return
        self._save_session(session)

    def _save_session(self, session):
        dialog = SessionDialog(session, self)
        if dialog.exec() != QDialog.Accepted:
            return
        data = dialog.get_data()
        connection = get_connection()
        try:
            if connection.execute("SELECT id FROM athletes WHERE id = ?", (data["athlete_id"],)).fetchone() is None:
                raise ValueError("Le pratiquant sélectionné n'existe plus.")

            if session is None:
                cursor = connection.execute(
                    """
                    INSERT INTO sessions(
                        athlete_id, title, session_date, start_time,
                        duration, session_type, objective, notes, status
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'planned')
                    """,
                    (
                        data["athlete_id"], data["title"], data["session_date"],
                        data["start_time"], data["duration"], data["session_type"],
                        data["objective"], data["notes"],
                    ),
                )
                session_id = cursor.lastrowid
            else:
                session_id = session["id"]
                connection.execute(
                    """
                    UPDATE sessions SET
                        athlete_id = ?, title = ?, session_date = ?,
                        start_time = ?, duration = ?, session_type = ?,
                        objective = ?, notes = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                    """,
                    (
                        data["athlete_id"], data["title"], data["session_date"],
                        data["start_time"], data["duration"], data["session_type"],
                        data["objective"], data["notes"], session_id,
                    ),
                )
                connection.execute("DELETE FROM session_exercises WHERE session_id = ?", (session_id,))
                connection.execute("DELETE FROM session_media WHERE session_id = ?", (session_id,))

            self._save_exercises(connection, session_id, data["exercises"])
            self._save_media(connection, session_id, data["media"])
            connection.commit()
        except Exception as error:
            connection.rollback()
            QMessageBox.critical(self, "Erreur d'enregistrement", f"Impossible d'enregistrer la séance.\n\n{error}")
            return
        finally:
            connection.close()

        self.load_sessions()
        QMessageBox.information(self, "Séance enregistrée", "La séance a bien été enregistrée dans YO ATHLETS.")

    def delete_session(self):
        if self.selected_session_id is None:
            return
        row = self.table.currentRow()
        title_item = self.table.item(row, 2) if row >= 0 else None
        title = title_item.text() if title_item else "cette séance"
        if QMessageBox.question(
            self,
            "Supprimer la séance",
            f"Voulez-vous supprimer la séance « {title} » ?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        ) != QMessageBox.Yes:
            return

        connection = get_connection()
        try:
            connection.execute("DELETE FROM session_exercises WHERE session_id = ?", (self.selected_session_id,))
            connection.execute("DELETE FROM session_media WHERE session_id = ?", (self.selected_session_id,))
            connection.execute("DELETE FROM planning_events WHERE session_id = ?", (self.selected_session_id,))
            connection.execute("DELETE FROM sessions WHERE id = ?", (self.selected_session_id,))
            connection.commit()
        except Exception as error:
            connection.rollback()
            QMessageBox.critical(self, "Erreur", f"Suppression impossible.\n\n{error}")
            return
        finally:
            connection.close()
        self.selected_session_id = None
        self.load_sessions()