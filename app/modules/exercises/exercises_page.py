# -*- coding: utf-8 -*-

from pathlib import Path
import mimetypes
import shutil

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QPixmap
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from PySide6.QtMultimediaWidgets import QVideoWidget
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
    QHeaderView,
)

from app.core.database import get_connection, BASE_DIR


CATEGORIES = [
    "",
    "Basketball",
    "Cardio",
    "Course",
    "Échauffement",
    "Étirement",
    "Football",
    "Mobilité",
    "Renforcement musculaire",
    "Autre",
]

DIFFICULTIES = [
    "",
    "Débutant",
    "Intermédiaire",
    "Avancé",
]

IMAGE_EXTENSIONS = {
    ".png",
    ".jpg",
    ".jpeg",
    ".bmp",
    ".webp",
    ".gif",
    ".tiff",
    ".tif",
    ".heic",
    ".heif",
    ".svg",
}

VIDEO_EXTENSIONS = {
    ".mp4",
    ".avi",
    ".mov",
    ".mkv",
    ".wmv",
    ".webm",
    ".m4v",
    ".flv",
    ".ogv",
    ".3gp",
    ".mts",
    ".m2ts",
}


class MediaLibrarySelectionDialog(QDialog):
    def __init__(self, selected_ids=None, parent=None):
        super().__init__(parent)

        self.selected_ids = {
            int(media_id)
            for media_id in (selected_ids or [])
        }
        self.media_rows = []

        self.setWindowTitle("Ajouter depuis la médiathèque")
        self.setMinimumSize(800, 600)

        layout = QVBoxLayout(self)

        title = QLabel("Sélectionner les médias à associer")
        title.setStyleSheet(
            "font-size:18px;font-weight:600;"
        )
        layout.addWidget(title)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(
            "Rechercher un média..."
        )
        self.search_input.textChanged.connect(
            self._filter_media
        )
        layout.addWidget(self.search_input)

        self.media_list = QListWidget()
        self.media_list.setSelectionMode(
            QAbstractItemView.SingleSelection
        )
        layout.addWidget(self.media_list, 1)

        info = QLabel(
            "Cochez un ou plusieurs médias puis validez."
        )
        info.setStyleSheet("color:#666;")
        layout.addWidget(info)

        buttons = QDialogButtonBox(
            QDialogButtonBox.Ok
            | QDialogButtonBox.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self._load_media()

    def _load_media(self):
        connection = get_connection()

        try:
            rows = connection.execute(
                """
                SELECT id, title, media_type, file_path
                FROM media
                ORDER BY
                    COALESCE(title, '') COLLATE NOCASE ASC,
                    id ASC
                """
            ).fetchall()
        finally:
            connection.close()

        self.media_rows = [
            dict(row)
            for row in rows
        ]
        self._display_media(self.media_rows)

    def _display_media(self, rows):
        self.media_list.clear()

        for media in rows:
            media_id = int(media["id"])
            title = (
                media["title"]
                or Path(media["file_path"] or "").name
                or f"Média {media_id}"
            )
            media_type = media["media_type"] or "inconnu"

            item = QListWidgetItem(
                f"{title} [{media_type}]"
            )
            item.setData(Qt.UserRole, media_id)
            item.setCheckState(
                Qt.Checked
                if media_id in self.selected_ids
                else Qt.Unchecked
            )
            self.media_list.addItem(item)

    def _filter_media(self, text):
        search = text.strip().lower()

        if not search:
            self._display_media(self.media_rows)
            return

        filtered = []

        for media in self.media_rows:
            title = (media["title"] or "").lower()
            path = (media["file_path"] or "").lower()
            media_type = (media["media_type"] or "").lower()

            if (
                search in title
                or search in path
                or search in media_type
            ):
                filtered.append(media)

        self._display_media(filtered)

    def get_selected_media_ids(self):
        result = set(self.selected_ids)

        for index in range(self.media_list.count()):
            item = self.media_list.item(index)
            media_id = item.data(Qt.UserRole)

            if media_id is None:
                continue

            media_id = int(media_id)

            if item.checkState() == Qt.Checked:
                result.add(media_id)
            else:
                result.discard(media_id)

        return sorted(result)


class ExerciseDialog(QDialog):
    def __init__(self, exercise=None, parent=None):
        super().__init__(parent)

        self.exercise = exercise
        self.exercise_id = (
            int(exercise["id"])
            if exercise is not None
            else None
        )

        self.pending_media_ids = []
        self.current_media_ids = set()

        self.media_player = QMediaPlayer(self)
        self.audio_output = QAudioOutput(self)
        self.media_player.setAudioOutput(
            self.audio_output
        )

        self._build_ui()

        if self.exercise:
            self._load_exercise()
            self._load_associated_media()

    def _build_ui(self):
        self.setWindowTitle(
            "Modifier l'exercice"
            if self.exercise
            else "Nouvel exercice"
        )
        self.setMinimumSize(1150, 780)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(15)

        title = QLabel("Informations de l'exercice")
        title.setStyleSheet(
            "font-size:22px;font-weight:700;"
        )
        main_layout.addWidget(title)

        content_layout = QHBoxLayout()
        content_layout.setSpacing(20)

        form_container = QFrame()
        form_layout = QFormLayout(form_container)
        form_layout.setSpacing(10)

        self.name = QComboBox()
        self.name.setEditable(True)
        self.name.setInsertPolicy(QComboBox.NoInsert)
        self.name.setMaxVisibleItems(12)

        self.category = QComboBox()
        self.category.addItems(CATEGORIES)

        self.description = QComboBox()
        self.description.setEditable(True)
        self.description.setInsertPolicy(QComboBox.NoInsert)

        self.muscle_group = QComboBox()
        self.muscle_group.setEditable(True)
        self.muscle_group.setInsertPolicy(QComboBox.NoInsert)

        self.difficulty = QComboBox()
        self.difficulty.addItems(DIFFICULTIES)

        self.equipment = QComboBox()
        self.equipment.setEditable(True)
        self.equipment.setInsertPolicy(QComboBox.NoInsert)

        self.instructions = QComboBox()
        self.instructions.setEditable(True)
        self.instructions.setInsertPolicy(QComboBox.NoInsert)

        self.notes = QComboBox()
        self.notes.setEditable(True)
        self.notes.setInsertPolicy(QComboBox.NoInsert)

        self.duration = QSpinBox()
        self.duration.setRange(0, 9999)
        self.duration.setSuffix(" min")

        self.sets = QSpinBox()
        self.sets.setRange(0, 999)

        self.repetitions = QSpinBox()
        self.repetitions.setRange(0, 9999)

        self.rest_time = QSpinBox()
        self.rest_time.setRange(0, 9999)
        self.rest_time.setSuffix(" sec")

        self._load_names()
        self._load_text_lists()

        form_layout.addRow("Nom :", self.name)
        form_layout.addRow("Catégorie :", self.category)
        form_layout.addRow("Description :", self.description)
        form_layout.addRow(
            "Groupe musculaire :",
            self.muscle_group,
        )
        form_layout.addRow("Difficulté :", self.difficulty)
        form_layout.addRow("Équipement :", self.equipment)
        form_layout.addRow("Durée :", self.duration)
        form_layout.addRow("Séries :", self.sets)
        form_layout.addRow(
            "Répétitions :",
            self.repetitions,
        )
        form_layout.addRow("Repos :", self.rest_time)
        form_layout.addRow(
            "Instructions :",
            self.instructions,
        )
        form_layout.addRow("Notes :", self.notes)

        content_layout.addWidget(form_container, 1)

        media_container = QFrame()
        media_layout = QVBoxLayout(media_container)
        media_layout.setSpacing(8)

        media_title = QLabel(
            "Médias associés à cet exercice"
        )
        media_title.setStyleSheet(
            "font-size:18px;font-weight:600;"
        )
        media_layout.addWidget(media_title)

        self.media_action_button = QPushButton(
            "+ Gestion des médias"
        )
        self.media_action_button.setCheckable(True)
        self.media_action_button.clicked.connect(
            self._toggle_media_actions
        )
        media_layout.addWidget(
            self.media_action_button
        )

        self.media_actions_container = QFrame()
        media_actions_layout = QVBoxLayout(
            self.media_actions_container
        )
        media_actions_layout.setContentsMargins(
            0, 0, 0, 0
        )

        self.add_from_library_button = QPushButton(
            "+ Ajouter depuis la médiathèque"
        )
        self.import_windows_button = QPushButton(
            "+ Importer depuis Windows"
        )

        self.add_from_library_button.clicked.connect(
            self._open_media_library
        )
        self.import_windows_button.clicked.connect(
            self._import_from_windows
        )

        media_actions_layout.addWidget(
            self.add_from_library_button
        )
        media_actions_layout.addWidget(
            self.import_windows_button
        )

        self.media_actions_container.hide()
        media_layout.addWidget(
            self.media_actions_container
        )

        self.associated_count_label = QLabel(
            "0 média associé"
        )
        self.associated_count_label.setStyleSheet(
            "color:#666;"
        )
        media_layout.addWidget(
            self.associated_count_label
        )

        self.media_list = QListWidget()
        self.media_list.setSelectionMode(
            QAbstractItemView.SingleSelection
        )
        self.media_list.itemSelectionChanged.connect(
            self._media_selection_changed
        )
        self.media_list.itemChanged.connect(
            self._media_item_changed
        )
        media_layout.addWidget(
            self.media_list,
            1
        )

        preview_title = QLabel(
            "Aperçu du média sélectionné"
        )
        preview_title.setStyleSheet(
            "font-weight:600;"
        )
        media_layout.addWidget(preview_title)

        self.image_preview = QLabel(
            "Sélectionnez un média"
        )
        self.image_preview.setAlignment(
            Qt.AlignCenter
        )
        self.image_preview.setMinimumSize(
            350, 180
        )
        self.image_preview.setStyleSheet(
            """
            QLabel {
                border:1px solid #ccc;
                border-radius:6px;
                background:#f5f5f5;
                color:#777;
            }
            """
        )
        media_layout.addWidget(
            self.image_preview
        )

        self.video_widget = QVideoWidget()
        self.video_widget.setMinimumSize(
            350, 200
        )
        self.video_widget.setStyleSheet(
            "background:#111;"
        )
        self.video_widget.hide()
        self.media_player.setVideoOutput(
            self.video_widget
        )
        media_layout.addWidget(
            self.video_widget
        )

        video_buttons = QHBoxLayout()

        self.play_video_button = QPushButton("▶ Lire")
        self.stop_video_button = QPushButton("■ Stop")

        self.play_video_button.clicked.connect(
            self._play_video
        )
        self.stop_video_button.clicked.connect(
            self._stop_video
        )

        video_buttons.addWidget(
            self.play_video_button
        )
        video_buttons.addWidget(
            self.stop_video_button
        )
        video_buttons.addStretch()

        media_layout.addLayout(video_buttons)

        self._set_video_buttons_enabled(False)

        content_layout.addWidget(media_container, 1)
        main_layout.addLayout(content_layout)

        buttons = QDialogButtonBox(
            QDialogButtonBox.Save
            | QDialogButtonBox.Cancel
        )
        buttons.accepted.connect(self._validate)
        buttons.rejected.connect(self.reject)
        main_layout.addWidget(buttons)

    def _toggle_media_actions(self, checked):
        self.media_actions_container.setVisible(checked)

        self.media_action_button.setText(
            "- Gestion des médias"
            if checked
            else "+ Gestion des médias"
        )

    def _load_names(self):
        connection = get_connection()

        try:
            rows = connection.execute(
                """
                SELECT DISTINCT name
                FROM exercises
                WHERE name IS NOT NULL
                AND TRIM(name) != ''
                ORDER BY name COLLATE NOCASE ASC
                """
            ).fetchall()
        finally:
            connection.close()

        self.name.clear()

        for row in rows:
            self.name.addItem(row["name"])

    def _load_text_lists(self):
        connection = get_connection()

        try:
            columns = [
                "description",
                "muscle_group",
                "equipment",
                "instructions",
                "notes",
            ]

            for column in columns:
                rows = connection.execute(
                    f"""
                    SELECT DISTINCT {column}
                    FROM exercises
                    WHERE {column} IS NOT NULL
                    AND TRIM({column}) != ''
                    ORDER BY {column} COLLATE NOCASE ASC
                    """
                ).fetchall()

                combo = getattr(self, column)
                combo.clear()

                for row in rows:
                    value = row[column]
                    if value:
                        combo.addItem(value)
        finally:
            connection.close()

    @staticmethod
    def _resolve_media_path(file_path):
        if not file_path:
            return Path()

        path = Path(str(file_path))

        if path.is_absolute():
            return path

        return Path(BASE_DIR) / path

    def _load_associated_media(self):
        if not self.exercise_id:
            self.current_media_ids = set()
            self._load_media_list()
            return

        connection = get_connection()

        try:
            rows = connection.execute(
                """
                SELECT media_id
                FROM exercise_media
                WHERE exercise_id = ?
                ORDER BY media_id ASC
                """,
                (self.exercise_id,),
            ).fetchall()
        finally:
            connection.close()

        self.current_media_ids = {
            int(row["media_id"])
            for row in rows
        }

        self._load_media_list()

    def _load_media_list(self):
        self.media_list.blockSignals(True)
        self.media_list.clear()

        connection = get_connection()

        try:
            rows = connection.execute(
                """
                SELECT
                    id,
                    title,
                    media_type,
                    file_path
                FROM media
                ORDER BY
                    COALESCE(title, '')
                    COLLATE NOCASE ASC,
                    id ASC
                """
            ).fetchall()
        finally:
            connection.close()

        for row in rows:
            media_id = int(row["id"])
            file_path = row["file_path"] or ""
            title = (
                row["title"]
                or Path(file_path).name
                or f"Média {media_id}"
            )
            media_type = row["media_type"] or "inconnu"

            item = QListWidgetItem(
                f"{title} [{media_type}]"
            )

            item.setData(
                Qt.UserRole,
                media_id
            )
            item.setData(
                Qt.UserRole + 1,
                media_type
            )
            item.setData(
                Qt.UserRole + 2,
                file_path
            )

            item.setFlags(
                item.flags()
                | Qt.ItemIsUserCheckable
            )

            item.setCheckState(
                Qt.Checked
                if media_id in self.current_media_ids
                else Qt.Unchecked
            )

            self.media_list.addItem(item)

        self.media_list.blockSignals(False)
        self._update_associated_count()

    def _media_item_changed(self, item):
        media_id = item.data(Qt.UserRole)

        if media_id is None:
            return

        media_id = int(media_id)

        if item.checkState() == Qt.Checked:
            self.current_media_ids.add(media_id)
        else:
            self.current_media_ids.discard(media_id)

        self._update_associated_count()

    def _get_checked_media_ids(self):
        result = set()

        for index in range(self.media_list.count()):
            item = self.media_list.item(index)

            if item.checkState() == Qt.Checked:
                media_id = item.data(Qt.UserRole)

                if media_id is not None:
                    result.add(int(media_id))

        return result

    def _set_checked_media_ids(self, media_ids):
        media_ids = {
            int(media_id)
            for media_id in (media_ids or [])
        }

        self.current_media_ids = set(media_ids)

        self.media_list.blockSignals(True)

        for index in range(self.media_list.count()):
            item = self.media_list.item(index)
            media_id = item.data(Qt.UserRole)

            if media_id is None:
                continue

            item.setCheckState(
                Qt.Checked
                if int(media_id) in media_ids
                else Qt.Unchecked
            )

        self.media_list.blockSignals(False)
        self._update_associated_count()

    def _update_associated_count(self):
        count = len(self._get_checked_media_ids())

        if count == 0:
            text = "0 média associé"
        elif count == 1:
            text = "1 média associé"
        else:
            text = f"{count} médias associés"

        self.associated_count_label.setText(text)

    def _open_media_library(self):
        dialog = MediaLibrarySelectionDialog(
            selected_ids=self._get_checked_media_ids(),
            parent=self,
        )

        if dialog.exec() != QDialog.Accepted:
            return

        selected_ids = dialog.get_selected_media_ids()
        self._set_checked_media_ids(selected_ids)

        if selected_ids:
            self._select_first_checked_media()

    def _import_from_windows(self):
        img_filter = " ".join(f"*{ext}" for ext in IMAGE_EXTENSIONS)
        vid_filter = " ".join(f"*{ext}" for ext in VIDEO_EXTENSIONS)

        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Sélectionner un ou plusieurs médias",
            "",
            (
                f"Médias ({img_filter} {vid_filter});;"
                f"Images ({img_filter});;"
                f"Vidéos ({vid_filter})"
            ),
        )

        if not files:
            return

        imported_ids = []
        imported_paths = []

        connection = get_connection()

        try:
            for file_name in files:
                source = Path(file_name)

                if not source.exists():
                    continue

                extension = source.suffix.lower()

                if extension in IMAGE_EXTENSIONS:
                    media_type = "image"
                    destination_dir = (
                        Path(BASE_DIR)
                        / "storage"
                        / "media"
                        / "images"
                    )
                elif extension in VIDEO_EXTENSIONS:
                    media_type = "video"
                    destination_dir = (
                        Path(BASE_DIR)
                        / "storage"
                        / "media"
                        / "videos"
                    )
                else:
                    continue

                destination_dir.mkdir(
                    parents=True,
                    exist_ok=True
                )

                destination = (
                    destination_dir / source.name
                )

                if destination.exists():
                    stem = source.stem
                    suffix = source.suffix
                    counter = 1

                    while destination.exists():
                        destination = (
                            destination_dir
                            / f"{stem}_{counter}{suffix}"
                        )
                        counter += 1

                shutil.copy2(
                    source,
                    destination
                )

                mime_type = (
                    mimetypes.guess_type(
                        destination.name
                    )[0]
                    or ""
                )

                file_size = destination.stat().st_size

                try:
                    database_path = str(
                        destination.relative_to(
                            Path(BASE_DIR)
                        )
                    )
                except ValueError:
                    database_path = str(destination)

                cursor = connection.execute(
                    """
                    INSERT INTO media(
                        media_type,
                        file_path,
                        title,
                        file_size,
                        mime_type
                    )
                    VALUES(?,?,?,?,?)
                    """,
                    (
                        media_type,
                        database_path,
                        source.stem,
                        file_size,
                        mime_type,
                    ),
                )

                media_id = int(cursor.lastrowid)
                imported_ids.append(media_id)
                imported_paths.append(destination)

                self.current_media_ids.add(media_id)

                if self.exercise_id:
                    connection.execute(
                        """
                        INSERT OR IGNORE INTO exercise_media(
                            exercise_id,
                            media_id
                        )
                        VALUES(?,?)
                        """,
                        (
                            self.exercise_id,
                            media_id,
                        ),
                    )
                else:
                    self.pending_media_ids.append(
                        media_id
                    )

            connection.commit()

        except Exception as error:
            connection.rollback()

            for path in imported_paths:
                try:
                    if path.exists():
                        path.unlink()
                except OSError:
                    pass

            QMessageBox.critical(
                self,
                "Erreur d'importation",
                (
                    "Impossible d'importer les médias :\n\n"
                    f"{error}"
                ),
            )
            return

        finally:
            connection.close()

        self._load_media_list()

        if imported_ids:
            self._set_checked_media_ids(
                self._get_checked_media_ids()
                | set(imported_ids)
            )

            self._select_media_by_ids(imported_ids)

    def _select_media_by_ids(self, media_ids):
        media_ids = {
            int(media_id)
            for media_id in media_ids
        }

        for index in range(self.media_list.count()):
            item = self.media_list.item(index)
            media_id = item.data(Qt.UserRole)

            if media_id in media_ids:
                self.media_list.setCurrentItem(item)
                break

    def _select_first_checked_media(self):
        for index in range(self.media_list.count()):
            item = self.media_list.item(index)

            if item.checkState() == Qt.Checked:
                self.media_list.setCurrentItem(item)
                return

        self._clear_media_preview()

    def _media_selection_changed(self):
        selected = self.media_list.selectedItems()

        if not selected:
            self._clear_media_preview()
            return

        self._show_media_preview(selected[0])

    def _show_media_preview(self, item):
        media_type = (
            item.data(Qt.UserRole + 1)
            or ""
        )
        file_path = (
            item.data(Qt.UserRole + 2)
            or ""
        )

        path = self._resolve_media_path(file_path)

        if not path.exists():
            self._clear_media_preview()
            self.image_preview.setText(
                "Fichier média introuvable"
            )
            return

        normalized_type = (
            str(media_type).strip().lower()
        )

        if (
            normalized_type == "image"
            or path.suffix.lower() in IMAGE_EXTENSIONS
        ):
            self._show_image_media(path)
            return

        if (
            normalized_type == "video"
            or path.suffix.lower() in VIDEO_EXTENSIONS
        ):
            self._show_video_media(path)
            return

        self._clear_media_preview()
        self.image_preview.setText(
            "Aperçu non disponible pour ce type de média"
        )

    def _show_image_media(self, path):
        self.media_player.stop()
        self.media_player.setSource(QUrl())

        self.video_widget.hide()
        self.image_preview.show()

        pixmap = QPixmap(str(path))

        if pixmap.isNull():
            self.image_preview.setPixmap(QPixmap())
            self.image_preview.setText(
                "Impossible de charger l'image"
            )
            self._set_video_buttons_enabled(False)
            return

        self.image_preview.setText("")
        self.image_preview.setPixmap(
            pixmap.scaled(
                self.image_preview.size(),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation,
            )
        )
        self._set_video_buttons_enabled(False)

    def _show_video_media(self, path):
        self.image_preview.hide()
        self.video_widget.show()

        self.media_player.stop()
        self.media_player.setSource(
            QUrl.fromLocalFile(str(path))
        )

        self._set_video_buttons_enabled(True)

    def _clear_media_preview(self):
        self.media_player.stop()
        self.media_player.setSource(QUrl())

        self.video_widget.hide()
        self.image_preview.show()
        self.image_preview.setPixmap(QPixmap())
        self.image_preview.setText(
            "Sélectionnez un média"
        )

        self._set_video_buttons_enabled(False)

    def _set_video_buttons_enabled(self, enabled):
        self.play_video_button.setEnabled(enabled)
        self.stop_video_button.setEnabled(enabled)

    def _play_video(self):
        if self.media_player.source().isEmpty():
            return

        self.media_player.play()

    def _stop_video(self):
        self.media_player.stop()

    def _load_exercise(self):
        self._set_combo_value(
            self.name,
            self.exercise["name"]
        )
        self._set_combo_value(
            self.category,
            self.exercise["category"]
        )
        self._set_combo_value(
            self.description,
            self.exercise["description"]
        )
        self._set_combo_value(
            self.muscle_group,
            self.exercise["muscle_group"]
        )
        self._set_combo_value(
            self.difficulty,
            self.exercise["difficulty"]
        )
        self._set_combo_value(
            self.equipment,
            self.exercise["equipment"]
        )
        self._set_combo_value(
            self.instructions,
            self.exercise["instructions"]
        )
        self._set_combo_value(
            self.notes,
            self.exercise["notes"]
        )

        self.duration.setValue(
            int(self.exercise["duration"] or 0)
        )
        self.sets.setValue(
            int(self.exercise["sets"] or 0)
        )
        self.repetitions.setValue(
            int(self.exercise["repetitions"] or 0)
        )
        self.rest_time.setValue(
            int(self.exercise["rest_time"] or 0)
        )

    @staticmethod
    def _set_combo_value(combo, value):
        value = value or ""
        index = combo.findText(value)

        if index >= 0:
            combo.setCurrentIndex(index)
        elif combo.isEditable():
            combo.setCurrentText(value)
        else:
            combo.setCurrentIndex(0)

    def _validate(self):
        name = self.name.currentText().strip()

        if not name:
            QMessageBox.warning(
                self,
                "Champ obligatoire",
                "Le nom de l'exercice est obligatoire.",
            )
            self.name.setFocus()
            return

        self.accept()

    def get_data(self):
        return {
            "name": self.name.currentText().strip(),
            "category": self.category.currentText().strip(),
            "description": self.description.currentText().strip(),
            "muscle_group": self.muscle_group.currentText().strip(),
            "difficulty": self.difficulty.currentText().strip(),
            "equipment": self.equipment.currentText().strip(),
            "instructions": self.instructions.currentText().strip(),
            "notes": self.notes.currentText().strip(),
            "duration": self.duration.value(),
            "sets": self.sets.value(),
            "repetitions": self.repetitions.value(),
            "rest_time": self.rest_time.value(),
        }

    def get_selected_media_ids(self):
        return sorted(
            self._get_checked_media_ids()
        )

    def reject(self):
        if (
            self.exercise_id is None
            and self.pending_media_ids
        ):
            self._cleanup_pending_media()

        self.media_player.stop()
        super().reject()

    def _cleanup_pending_media(self):
        if not self.pending_media_ids:
            return

        connection = get_connection()

        try:
            placeholders = ",".join(
                "?"
                for _ in self.pending_media_ids
            )

            rows = connection.execute(
                f"""
                SELECT id, file_path
                FROM media
                WHERE id IN ({placeholders})
                """,
                tuple(self.pending_media_ids),
            ).fetchall()

            for row in rows:
                path = self._resolve_media_path(
                    row["file_path"]
                )

                try:
                    if path.exists():
                        path.unlink()
                except OSError:
                    pass

            connection.execute(
                f"""
                DELETE FROM media
                WHERE id IN ({placeholders})
                """,
                tuple(self.pending_media_ids),
            )

            connection.commit()

        except Exception:
            connection.rollback()

        finally:
            connection.close()

        self.pending_media_ids.clear()


class ExercisesPage(QWidget):
    def __init__(self):
        super().__init__()

        self.selected_exercise_id = None

        self._build_ui()
        self.load_exercises()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(20)

        header = QHBoxLayout()

        title = QLabel("Exercices")
        title.setStyleSheet(
            "font-size:30px;font-weight:700;"
        )

        header.addWidget(title)
        header.addStretch()

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(
            "Rechercher un exercice..."
        )
        self.search_input.setFixedWidth(280)
        self.search_input.textChanged.connect(
            self.filter_exercises
        )

        header.addWidget(self.search_input)

        add_button = QPushButton(
            "+ Nouvel exercice"
        )
        add_button.setMinimumHeight(40)
        add_button.clicked.connect(
            self.add_exercise
        )

        header.addWidget(add_button)
        layout.addLayout(header)

        actions = QHBoxLayout()

        self.edit_button = QPushButton("Modifier")
        self.delete_button = QPushButton("Supprimer")

        self.edit_button.setEnabled(False)
        self.delete_button.setEnabled(False)

        self.edit_button.clicked.connect(
            self.edit_exercise
        )
        self.delete_button.clicked.connect(
            self.delete_exercise
        )

        actions.addWidget(self.edit_button)
        actions.addWidget(self.delete_button)
        actions.addStretch()

        layout.addLayout(actions)

        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels(
            [
                "Nom",
                "Catégorie",
                "Muscle",
                "Difficulté",
                "Durée",
                "Séries",
                "Répétitions",
                "Repos",
            ]
        )

        self.table.setSelectionBehavior(
            QAbstractItemView.SelectRows
        )
        self.table.setSelectionMode(
            QAbstractItemView.SingleSelection
        )
        self.table.setEditTriggers(
            QAbstractItemView.DoubleClicked
            | QAbstractItemView.EditKeyPressed
        )
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )
        self.table.setSortingEnabled(True)

        self.table.itemSelectionChanged.connect(
            self._selection_changed
        )
        self.table.itemChanged.connect(
            self._table_item_changed
        )
        self.table.doubleClicked.connect(
            self._table_double_clicked
        )

        layout.addWidget(self.table)

        self.status_label = QLabel()
        self.status_label.setStyleSheet(
            "color:#666;"
        )
        layout.addWidget(self.status_label)

    def load_exercises(self):
        connection = get_connection()

        try:
            rows = connection.execute(
                """
                SELECT
                    id,
                    name,
                    category,
                    muscle_group,
                    difficulty,
                    duration,
                    sets,
                    repetitions,
                    rest_time
                FROM exercises
                ORDER BY
                    name COLLATE NOCASE ASC,
                    id ASC
                """
            ).fetchall()
        finally:
            connection.close()

        self._display_rows(rows)

    def _display_rows(self, rows):
        self.table.blockSignals(True)
        self.table.setSortingEnabled(False)
        self.table.setRowCount(0)

        self.selected_exercise_id = None
        self.edit_button.setEnabled(False)
        self.delete_button.setEnabled(False)

        for row_data in rows:
            row = self.table.rowCount()
            self.table.insertRow(row)

            values = [
                row_data["name"],
                row_data["category"],
                row_data["muscle_group"],
                row_data["difficulty"],
                (
                    f"{row_data['duration']} min"
                    if row_data["duration"]
                    else ""
                ),
                row_data["sets"],
                row_data["repetitions"],
                (
                    f"{row_data['rest_time']} sec"
                    if row_data["rest_time"]
                    else ""
                ),
            ]

            for column, value in enumerate(values):
                item = QTableWidgetItem(
                    str(value)
                    if value is not None
                    else ""
                )

                if column == 0:
                    item.setData(
                        Qt.UserRole,
                        int(row_data["id"])
                    )

                self.table.setItem(
                    row,
                    column,
                    item
                )

        self.table.setSortingEnabled(True)
        self.table.sortItems(
            0,
            Qt.AscendingOrder
        )
        self.table.blockSignals(False)

        self.status_label.setText(
            f"{len(rows)} exercice(s)"
        )

    def filter_exercises(self, text):
        search = text.strip()

        connection = get_connection()

        try:
            rows = connection.execute(
                """
                SELECT
                    id,
                    name,
                    category,
                    muscle_group,
                    difficulty,
                    duration,
                    sets,
                    repetitions,
                    rest_time
                FROM exercises
                WHERE
                    name LIKE ?
                    OR category LIKE ?
                    OR muscle_group LIKE ?
                    OR difficulty LIKE ?
                    OR equipment LIKE ?
                    OR description LIKE ?
                    OR instructions LIKE ?
                    OR notes LIKE ?
                ORDER BY
                    name COLLATE NOCASE ASC,
                    id ASC
                """,
                (
                    f"%{search}%",
                    f"%{search}%",
                    f"%{search}%",
                    f"%{search}%",
                    f"%{search}%",
                    f"%{search}%",
                    f"%{search}%",
                    f"%{search}%",
                ),
            ).fetchall()
        finally:
            connection.close()

        self._display_rows(rows)

    def _selection_changed(self):
        selected_rows = (
            self.table
            .selectionModel()
            .selectedRows()
        )

        if not selected_rows:
            self.selected_exercise_id = None
            self.edit_button.setEnabled(False)
            self.delete_button.setEnabled(False)
            return

        row = selected_rows[0].row()
        item = self.table.item(row, 0)

        if item is None:
            return

        exercise_id = item.data(Qt.UserRole)

        if exercise_id is None:
            return

        self.selected_exercise_id = int(exercise_id)

        self.edit_button.setEnabled(True)
        self.delete_button.setEnabled(True)

    def _table_double_clicked(self, index):
        if index.column() in range(8):
            self.edit_exercise()

    def _table_item_changed(self, item):
        if self.table.signalsBlocked():
            return

        exercise_id = item.data(Qt.UserRole)

        if exercise_id is None:
            first_item = self.table.item(
                item.row(),
                0
            )

            if first_item is None:
                return

            exercise_id = first_item.data(
                Qt.UserRole
            )

        if exercise_id is None:
            return

        column = item.column()
        value = item.text().strip()

        if column == 4:
            value = self._extract_number(value)
            database_column = "duration"
        elif column == 5:
            value = self._extract_number(value)
            database_column = "sets"
        elif column == 6:
            value = self._extract_number(value)
            database_column = "repetitions"
        elif column == 7:
            value = self._extract_number(value)
            database_column = "rest_time"
        else:
            database_column = {
                0: "name",
                1: "category",
                2: "muscle_group",
                3: "difficulty",
            }.get(column)

        if database_column is None:
            return

        connection = get_connection()

        try:
            connection.execute(
                f"""
                UPDATE exercises
                SET
                    {database_column} = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (
                    value,
                    int(exercise_id),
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
                    "la modification :\n\n"
                    f"{error}"
                ),
            )

        finally:
            connection.close()

    @staticmethod
    def _extract_number(value):
        value = (
            value
            .replace("min", "")
            .replace("sec", "")
            .strip()
        )

        if not value:
            return 0

        try:
            return int(value)
        except ValueError:
            return 0

    def add_exercise(self):
        dialog = ExerciseDialog(parent=self)

        if dialog.exec() != QDialog.Accepted:
            return

        data = dialog.get_data()
        media_ids = dialog.get_selected_media_ids()

        connection = get_connection()

        try:
            cursor = connection.execute(
                """
                INSERT INTO exercises(
                    name,
                    category,
                    description,
                    muscle_group,
                    difficulty,
                    equipment,
                    instructions,
                    notes,
                    duration,
                    sets,
                    repetitions,
                    rest_time
                )
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    data["name"],
                    data["category"],
                    data["description"],
                    data["muscle_group"],
                    data["difficulty"],
                    data["equipment"],
                    data["instructions"],
                    data["notes"],
                    data["duration"],
                    data["sets"],
                    data["repetitions"],
                    data["rest_time"],
                ),
            )

            exercise_id = int(cursor.lastrowid)

            self._replace_media_links(
                connection,
                exercise_id,
                media_ids,
            )

            connection.commit()

            dialog.pending_media_ids.clear()

        except Exception as error:
            connection.rollback()

            QMessageBox.critical(
                self,
                "Erreur",
                (
                    "Impossible d'enregistrer "
                    "l'exercice :\n\n"
                    f"{error}"
                ),
            )
            return

        finally:
            connection.close()

        self.load_exercises()

    def edit_exercise(self):
        if self.selected_exercise_id is None:
            QMessageBox.information(
                self,
                "Aucun exercice",
                "Sélectionnez d'abord un exercice.",
            )
            return

        connection = get_connection()

        try:
            exercise = connection.execute(
                """
                SELECT *
                FROM exercises
                WHERE id = ?
                """,
                (self.selected_exercise_id,),
            ).fetchone()
        finally:
            connection.close()

        if exercise is None:
            QMessageBox.warning(
                self,
                "Exercice introuvable",
                "L'exercice sélectionné n'existe plus.",
            )
            self.load_exercises()
            return

        dialog = ExerciseDialog(
            exercise,
            self
        )

        if dialog.exec() != QDialog.Accepted:
            return

        data = dialog.get_data()
        media_ids = dialog.get_selected_media_ids()

        connection = get_connection()

        try:
            connection.execute(
                """
                UPDATE exercises
                SET
                    name = ?,
                    category = ?,
                    description = ?,
                    muscle_group = ?,
                    difficulty = ?,
                    equipment = ?,
                    instructions = ?,
                    notes = ?,
                    duration = ?,
                    sets = ?,
                    repetitions = ?,
                    rest_time = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (
                    data["name"],
                    data["category"],
                    data["description"],
                    data["muscle_group"],
                    data["difficulty"],
                    data["equipment"],
                    data["instructions"],
                    data["notes"],
                    data["duration"],
                    data["sets"],
                    data["repetitions"],
                    data["rest_time"],
                    self.selected_exercise_id,
                ),
            )

            self._replace_media_links(
                connection,
                self.selected_exercise_id,
                media_ids,
            )

            connection.commit()

        except Exception as error:
            connection.rollback()

            QMessageBox.critical(
                self,
                "Erreur",
                (
                    "Impossible d'enregistrer "
                    "les modifications :\n\n"
                    f"{error}"
                ),
            )
            return

        finally:
            connection.close()

        self.load_exercises()

    @staticmethod
    def _replace_media_links(
        connection,
        exercise_id,
        media_ids,
    ):
        unique_media_ids = sorted(
            {
                int(media_id)
                for media_id in (media_ids or [])
                if media_id is not None
            }
        )

        connection.execute(
            """
            DELETE FROM exercise_media
            WHERE exercise_id = ?
            """,
            (exercise_id,),
        )

        for media_id in unique_media_ids:
            connection.execute(
                """
                INSERT OR IGNORE INTO exercise_media(
                    exercise_id,
                    media_id
                )
                VALUES(?,?)
                """,
                (
                    exercise_id,
                    media_id,
                ),
            )

    def delete_exercise(self):
        if self.selected_exercise_id is None:
            return

        row = self.table.currentRow()

        if row < 0:
            return

        name_item = self.table.item(row, 0)

        if name_item is None:
            return

        name = name_item.text()

        confirmation = QMessageBox.question(
            self,
            "Supprimer l'exercice",
            (
                f"Voulez-vous supprimer "
                f"l'exercice « {name} » ?\n\n"
                "Les associations avec les médias "
                "seront également supprimées."
            ),
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )

        if confirmation != QMessageBox.Yes:
            return

        connection = get_connection()

        try:
            connection.execute(
                """
                DELETE FROM exercise_media
                WHERE exercise_id = ?
                """,
                (self.selected_exercise_id,),
            )

            connection.execute(
                """
                DELETE FROM exercises
                WHERE id = ?
                """,
                (self.selected_exercise_id,),
            )

            connection.commit()

        except Exception as error:
            connection.rollback()

            QMessageBox.critical(
                self,
                "Erreur",
                (
                    "Impossible de supprimer "
                    "l'exercice :\n\n"
                    f"{error}"
                ),
            )
            return

        finally:
            connection.close()

        self.selected_exercise_id = None
        self.load_exercises()