from pathlib import Path
import shutil

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QPixmap
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from PySide6.QtMultimediaWidgets import QVideoWidget
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
    QHeaderView,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QComboBox,
    QInputDialog,
)

from app.core.database import get_connection, BASE_DIR


class ExerciseSelectionDialog(QDialog):
    """
    Fenêtre permettant d'associer un média à un exercice.
    """

    def __init__(self, selected_exercise_id=None, parent=None):
        super().__init__(parent)

        self.setWindowTitle(
            "Associer le média à un exercice"
        )

        self.setMinimumWidth(500)

        layout = QFormLayout(self)

        self.exercise_combo = QComboBox()

        self.exercise_combo.addItem(
            "— Sélectionner un exercice —",
            None,
        )

        connection = get_connection()

        try:
            rows = connection.execute(
                """
                SELECT
                    id,
                    name
                FROM exercises
                ORDER BY
                    LOWER(name) ASC,
                    id ASC
                """
            ).fetchall()

        finally:
            connection.close()

        seen_ids = set()

        for row in rows:

            exercise_id = int(
                row["id"]
            )

            if exercise_id in seen_ids:
                continue

            seen_ids.add(
                exercise_id
            )

            name = (
                row["name"] or ""
            ).strip()

            self.exercise_combo.addItem(
                name or f"Exercice #{exercise_id}",
                exercise_id,
            )

        if selected_exercise_id is not None:

            index = self.exercise_combo.findData(
                int(selected_exercise_id)
            )

            if index >= 0:
                self.exercise_combo.setCurrentIndex(
                    index
                )

        layout.addRow(
            "Exercice :",
            self.exercise_combo,
        )

        information = QLabel(
            "Le média reste dans la bibliothèque Médias. "
            "Cette opération crée uniquement la relation "
            "entre le média et l'exercice dans la table "
            "exercise_media."
        )

        information.setWordWrap(
            True
        )

        information.setStyleSheet(
            "color: #666;"
        )

        layout.addRow(
            information
        )

        buttons = QDialogButtonBox(
            QDialogButtonBox.Ok
            | QDialogButtonBox.Cancel
        )

        buttons.accepted.connect(
            self._validate
        )

        buttons.rejected.connect(
            self.reject
        )

        layout.addRow(
            buttons
        )

    def _validate(self):

        if self.selected_id() is None:

            QMessageBox.warning(
                self,
                "Exercice requis",
                "Veuillez sélectionner un exercice.",
            )

            return

        self.accept()

    def selected_id(self):

        value = (
            self.exercise_combo.currentData()
        )

        if value is None:
            return None

        return int(
            value
        )


class MediaPage(QWidget):

    def __init__(self):

        super().__init__()

        self.selected_media_id = None
        self.selected_media_type = None
        self.selected_file_path = ""

        self.storage_dir = (
            BASE_DIR
            / "storage"
            / "media"
        )

        self.images_dir = (
            self.storage_dir
            / "images"
        )

        self.videos_dir = (
            self.storage_dir
            / "videos"
        )

        self.images_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        self.videos_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        self.media_player = QMediaPlayer(
            self
        )

        self.audio_output = QAudioOutput(
            self
        )

        self.media_player.setAudioOutput(
            self.audio_output
        )

        self._build_ui()

        self.load_media()

    # =========================================================
    # INTERFACE
    # =========================================================

    def _build_ui(self):

        layout = QVBoxLayout(
            self
        )

        layout.setContentsMargins(
            30,
            30,
            30,
            30,
        )

        layout.setSpacing(
            20
        )

        header = QHBoxLayout()

        title = QLabel(
            "Médias"
        )

        title.setStyleSheet(
            "font-size: 30px; "
            "font-weight: 700;"
        )

        header.addWidget(
            title
        )

        header.addStretch()

        self.search_input = QLineEdit()

        self.search_input.setPlaceholderText(
            "Rechercher un média..."
        )

        self.search_input.setFixedWidth(
            280
        )

        self.search_input.textChanged.connect(
            self.filter_media
        )

        header.addWidget(
            self.search_input
        )

        self.refresh_button = QPushButton(
            "↻ Actualiser"
        )

        self.refresh_button.setMinimumHeight(
            40
        )

        self.refresh_button.setCursor(
            Qt.PointingHandCursor
        )

        self.refresh_button.clicked.connect(
            self.refresh_media
        )

        header.addWidget(
            self.refresh_button
        )

        add_button = QPushButton(
            "+ Ajouter un média"
        )

        add_button.setMinimumHeight(
            40
        )

        add_button.setCursor(
            Qt.PointingHandCursor
        )

        add_button.clicked.connect(
            self.add_media
        )

        header.addWidget(
            add_button
        )

        layout.addLayout(
            header
        )

        splitter = QSplitter(
            Qt.Horizontal
        )

        # =====================================================
        # LISTE DES MÉDIAS
        # =====================================================

        list_container = QFrame()

        list_layout = QVBoxLayout(
            list_container
        )

        self.table = QTableWidget()

        self.table.setColumnCount(
            5
        )

        self.table.setHorizontalHeaderLabels(
            [
                "ID",
                "Nom",
                "Type",
                "Taille",
                "Date",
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

        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )

        self.table.setColumnHidden(
            0,
            True,
        )

        self.table.itemSelectionChanged.connect(
            self._selection_changed
        )

        list_layout.addWidget(
            self.table
        )

        actions = QHBoxLayout()

        self.associate_button = QPushButton(
            "Associer à un exercice"
        )

        self.associate_button.setEnabled(
            False
        )

        self.associate_button.clicked.connect(
            self.associate_media_to_exercise
        )

        actions.addWidget(
            self.associate_button
        )

        self.rename_button = QPushButton(
            "Renommer"
        )

        self.rename_button.setEnabled(
            False
        )

        self.rename_button.clicked.connect(
            self.rename_media
        )

        actions.addWidget(
            self.rename_button
        )

        self.delete_button = QPushButton(
            "Supprimer"
        )

        self.delete_button.setEnabled(
            False
        )

        self.delete_button.clicked.connect(
            self.delete_media
        )

        actions.addWidget(
            self.delete_button
        )

        actions.addStretch()

        list_layout.addLayout(
            actions
        )

        splitter.addWidget(
            list_container
        )

        # =====================================================
        # APERÇU
        # =====================================================

        preview_container = QFrame()

        preview_layout = QVBoxLayout(
            preview_container
        )

        preview_title = QLabel(
            "Aperçu"
        )

        preview_title.setStyleSheet(
            "font-size: 18px; "
            "font-weight: 600;"
        )

        preview_layout.addWidget(
            preview_title
        )

        self.preview_label = QLabel(
            "Sélectionnez un média"
        )

        self.preview_label.setAlignment(
            Qt.AlignCenter
        )

        self.preview_label.setMinimumSize(
            400,
            300,
        )

        self.preview_label.setStyleSheet(
            """
            QLabel {
                border: 1px solid #ccc;
                border-radius: 6px;
                background: #f5f5f5;
                color: #777;
            }
            """
        )

        preview_layout.addWidget(
            self.preview_label
        )

        self.video_widget = QVideoWidget()

        self.video_widget.setMinimumSize(
            400,
            300,
        )

        self.video_widget.setStyleSheet(
            "background: #111;"
        )

        self.media_player.setVideoOutput(
            self.video_widget
        )

        self.video_widget.hide()

        preview_layout.addWidget(
            self.video_widget
        )

        video_actions = QHBoxLayout()

        self.play_button = QPushButton(
            "▶ Lire"
        )

        self.stop_button = QPushButton(
            "■ Stop"
        )

        self.play_button.setEnabled(
            False
        )

        self.stop_button.setEnabled(
            False
        )

        self.play_button.clicked.connect(
            self.play_video
        )

        self.stop_button.clicked.connect(
            self.stop_video
        )

        video_actions.addWidget(
            self.play_button
        )

        video_actions.addWidget(
            self.stop_button
        )

        video_actions.addStretch()

        preview_layout.addLayout(
            video_actions
        )

        splitter.addWidget(
            preview_container
        )

        splitter.setSizes(
            [
                550,
                550,
            ]
        )

        layout.addWidget(
            splitter
        )

        self.status_label = QLabel()

        self.status_label.setStyleSheet(
            "color: #666;"
        )

        layout.addWidget(
            self.status_label
        )

    # =========================================================
    # CHARGEMENT
    # =========================================================

    def load_media(
        self,
        select_media_id=None,
    ):

        search = (
            self.search_input.text().strip()
            if hasattr(self, "search_input")
            else ""
        )

        if search:

            self._load_filtered_media(
                search,
                select_media_id,
            )

            return

        connection = get_connection()

        try:

            rows = connection.execute(
                """
                SELECT
                    id,
                    media_type,
                    file_path,
                    title,
                    file_size,
                    created_at
                FROM media
                ORDER BY
                    created_at DESC,
                    id DESC
                """
            ).fetchall()

        finally:

            connection.close()

        self._display_rows(
            rows,
            select_media_id,
        )

    def _load_filtered_media(
        self,
        search,
        select_media_id=None,
    ):

        connection = get_connection()

        try:

            rows = connection.execute(
                """
                SELECT
                    id,
                    media_type,
                    file_path,
                    title,
                    file_size,
                    created_at
                FROM media
                WHERE
                    title LIKE ?
                    OR file_path LIKE ?
                    OR media_type LIKE ?
                ORDER BY
                    created_at DESC,
                    id DESC
                """,
                (
                    f"%{search}%",
                    f"%{search}%",
                    f"%{search}%",
                ),
            ).fetchall()

        finally:

            connection.close()

        self._display_rows(
            rows,
            select_media_id,
        )

    def refresh_media(self):

        selected_id = (
            self.selected_media_id
        )

        self.load_media(
            selected_id
        )

        self.status_label.setText(
            f"{self.table.rowCount()} média(s) — "
            "bibliothèque actualisée."
        )

    def filter_media(
        self,
        text,
    ):

        search = text.strip()

        if not search:

            self.load_media()

            return

        self._load_filtered_media(
            search
        )

    # =========================================================
    # AFFICHAGE
    # =========================================================

    def _display_rows(
        self,
        rows,
        select_media_id=None,
    ):

        self.table.blockSignals(
            True
        )

        self.table.setRowCount(
            0
        )

        self.selected_media_id = None
        self.selected_media_type = None
        self.selected_file_path = ""

        self.delete_button.setEnabled(
            False
        )

        self.rename_button.setEnabled(
            False
        )

        self.associate_button.setEnabled(
            False
        )

        self._clear_preview()

        for row_data in rows:

            row = (
                self.table.rowCount()
            )

            self.table.insertRow(
                row
            )

            file_path = Path(
                row_data["file_path"]
            )

            file_name = (
                row_data["title"]
                or file_path.name
            )

            media_type = (
                row_data["media_type"]
                or ""
            )

            file_size = (
                self._format_size(
                    row_data["file_size"]
                )
            )

            created_at = (
                row_data["created_at"]
                or ""
            )

            values = [
                row_data["id"],
                file_name,
                media_type,
                file_size,
                created_at,
            ]

            for column, value in enumerate(
                values
            ):

                item = QTableWidgetItem(
                    str(
                        value
                        or ""
                    )
                )

                self.table.setItem(
                    row,
                    column,
                    item,
                )

        self.table.blockSignals(
            False
        )

        self.status_label.setText(
            f"{len(rows)} média(s)"
        )

        if select_media_id is not None:

            self._select_media_by_id(
                select_media_id
            )

    # =========================================================
    # SÉLECTION
    # =========================================================

    def _selection_changed(
        self,
    ):

        selected_rows = (
            self.table
            .selectionModel()
            .selectedRows()
        )

        if not selected_rows:

            self.selected_media_id = None
            self.selected_media_type = None
            self.selected_file_path = ""

            self.delete_button.setEnabled(
                False
            )

            self.rename_button.setEnabled(
                False
            )

            self.associate_button.setEnabled(
                False
            )

            self._clear_preview()

            return

        row = selected_rows[0].row()

        id_item = self.table.item(
            row,
            0,
        )

        if id_item is None:
            return

        try:

            self.selected_media_id = int(
                id_item.text()
            )

        except ValueError:

            self.selected_media_id = None

            return

        connection = get_connection()

        try:

            media = connection.execute(
                """
                SELECT
                    id,
                    media_type,
                    file_path
                FROM media
                WHERE id = ?
                """,
                (
                    self.selected_media_id,
                ),
            ).fetchone()

        finally:

            connection.close()

        if media is None:
            return

        self.selected_media_type = (
            media["media_type"]
        )

        self.selected_file_path = (
            media["file_path"]
        )

        self.delete_button.setEnabled(
            True
        )

        self.rename_button.setEnabled(
            True
        )

        self.associate_button.setEnabled(
            True
        )

        self._show_preview()

        self._update_association_status()

    # =========================================================
    # RENOMMAGE
    # =========================================================

    def rename_media(
        self,
    ):

        if self.selected_media_id is None:
            return

        connection = get_connection()

        try:

            media = connection.execute(
                """
                SELECT
                    title,
                    file_path
                FROM media
                WHERE id = ?
                """,
                (
                    self.selected_media_id,
                ),
            ).fetchone()

        finally:

            connection.close()

        if media is None:
            return

        file_path = Path(
            media["file_path"]
        )

        current_title = (
            media["title"]
            or file_path.stem
        )

        new_title, accepted = QInputDialog.getText(
            self,
            "Renommer le média",
            "Nouveau nom :",
            text=current_title,
        )

        if not accepted:
            return

        new_title = new_title.strip()

        if not new_title:

            QMessageBox.warning(
                self,
                "Nom invalide",
                "Le nom du média ne peut pas être vide.",
            )

            return

        connection = get_connection()

        try:

            connection.execute(
                """
                UPDATE media
                SET title = ?
                WHERE id = ?
                """,
                (
                    new_title,
                    self.selected_media_id,
                ),
            )

            connection.commit()

        except Exception as error:

            connection.rollback()

            QMessageBox.critical(
                self,
                "Erreur SQLite",
                (
                    "Impossible de renommer le média.\n\n"
                    f"{error}"
                ),
            )

            return

        finally:

            connection.close()

        media_id = (
            self.selected_media_id
        )

        self.load_media(
            media_id
        )

        QMessageBox.information(
            self,
            "Renommage terminé",
            "Le média a été renommé.",
        )

    # =========================================================
    # MEDIA ↔ EXERCISE
    # =========================================================

    def associate_media_to_exercise(
        self,
    ):

        if self.selected_media_id is None:
            return

        current_exercise_id = None

        connection = get_connection()

        try:

            existing = connection.execute(
                """
                SELECT
                    exercise_id
                FROM exercise_media
                WHERE media_id = ?
                ORDER BY exercise_id
                LIMIT 1
                """,
                (
                    self.selected_media_id,
                ),
            ).fetchone()

            if existing is not None:

                current_exercise_id = (
                    existing["exercise_id"]
                )

        finally:

            connection.close()

        dialog = ExerciseSelectionDialog(
            selected_exercise_id=current_exercise_id,
            parent=self,
        )

        if (
            dialog.exec()
            != QDialog.Accepted
        ):
            return

        exercise_id = (
            dialog.selected_id()
        )

        if exercise_id is None:
            return

        connection = get_connection()

        try:

            connection.execute(
                """
                INSERT OR IGNORE INTO exercise_media (
                    exercise_id,
                    media_id
                )
                VALUES (?, ?)
                """,
                (
                    exercise_id,
                    self.selected_media_id,
                ),
            )

            connection.commit()

        except Exception as error:

            connection.rollback()

            QMessageBox.critical(
                self,
                "Erreur SQLite",
                (
                    "Impossible d'associer le média "
                    "à l'exercice.\n\n"
                    f"{error}"
                ),
            )

            return

        finally:

            connection.close()

        self._update_association_status()

        QMessageBox.information(
            self,
            "Association enregistrée",
            "Le média est maintenant associé à l'exercice.",
        )

    def _get_linked_exercises(
        self,
        media_id,
    ):

        connection = get_connection()

        try:

            rows = connection.execute(
                """
                SELECT DISTINCT
                    e.id,
                    e.name
                FROM exercise_media AS em
                INNER JOIN exercises AS e
                    ON e.id = em.exercise_id
                WHERE
                    em.media_id = ?
                ORDER BY
                    LOWER(e.name) ASC,
                    e.id ASC
                """,
                (
                    media_id,
                ),
            ).fetchall()

        finally:

            connection.close()

        return rows

    def _update_association_status(
        self,
    ):

        if self.selected_media_id is None:
            return

        rows = self._get_linked_exercises(
            self.selected_media_id
        )

        if not rows:

            self.status_label.setText(
                "Média sélectionné — "
                "aucun exercice associé."
            )

            return

        names = ", ".join(
            (
                row["name"]
                or f"Exercice #{row['id']}"
            )
            for row in rows
        )

        self.status_label.setText(
            "Exercice(s) associé(s) : "
            + names
        )

    # =========================================================
    # AJOUT MEDIA
    # =========================================================

    def add_media(
        self,
    ):

        path, _ = QFileDialog.getOpenFileName(
            self,
            "Sélectionner un média",
            "",
            (
                "Médias (*.png *.jpg *.jpeg "
                "*.bmp *.webp *.mp4 *.avi "
                "*.mov *.mkv *.wmv)"
            ),
        )

        if not path:
            return

        source = Path(
            path
        )

        image_extensions = {
            ".png",
            ".jpg",
            ".jpeg",
            ".bmp",
            ".webp",
        }

        video_extensions = {
            ".mp4",
            ".avi",
            ".mov",
            ".mkv",
            ".wmv",
        }

        extension = (
            source.suffix.lower()
        )

        if extension in image_extensions:

            media_type = "image"

            destination_dir = (
                self.images_dir
            )

        elif extension in video_extensions:

            media_type = "video"

            destination_dir = (
                self.videos_dir
            )

        else:

            QMessageBox.warning(
                self,
                "Format non pris en charge",
                "Ce format de fichier n'est pas pris en charge.",
            )

            return

        destination = (
            self._unique_destination(
                destination_dir,
                source.name,
            )
        )

        try:

            shutil.copy2(
                source,
                destination,
            )

        except OSError as error:

            QMessageBox.critical(
                self,
                "Erreur",
                (
                    "Impossible de copier le fichier.\n\n"
                    f"{error}"
                ),
            )

            return

        relative_path = (
            destination.relative_to(
                BASE_DIR
            )
        )

        connection = get_connection()

        try:

            cursor = connection.execute(
                """
                INSERT INTO media (
                    media_type,
                    file_path,
                    title,
                    file_size,
                    mime_type
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    media_type,
                    str(relative_path),
                    source.stem,
                    destination.stat().st_size,
                    self._mime_type(
                        extension
                    ),
                ),
            )

            media_id = cursor.lastrowid

            connection.commit()

        except Exception as error:

            connection.rollback()

            try:

                destination.unlink(
                    missing_ok=True
                )

            except OSError:
                pass

            QMessageBox.critical(
                self,
                "Erreur SQLite",
                (
                    "Impossible d'enregistrer le média.\n\n"
                    f"{error}"
                ),
            )

            return

        finally:

            connection.close()

        self.load_media(
            media_id
        )

        association = QMessageBox.question(
            self,
            "Associer le média",
            (
                "Le média a été ajouté à la bibliothèque.\n\n"
                "Voulez-vous maintenant l'associer "
                "à un exercice ?"
            ),
            QMessageBox.Yes
            | QMessageBox.No,
            QMessageBox.Yes,
        )

        if (
            association
            == QMessageBox.Yes
        ):

            self.associate_media_to_exercise()

    def _select_media_by_id(
        self,
        media_id,
    ):

        for row in range(
            self.table.rowCount()
        ):

            item = self.table.item(
                row,
                0,
            )

            if item is None:
                continue

            try:

                current_id = int(
                    item.text()
                )

            except ValueError:

                continue

            if current_id == int(
                media_id
            ):

                self.table.selectRow(
                    row
                )

                return

    # =========================================================
    # SUPPRESSION
    # =========================================================

    def delete_media(
        self,
    ):

        if self.selected_media_id is None:
            return

        connection = get_connection()

        try:

            usage = connection.execute(
                """
                SELECT
                    EXISTS(
                        SELECT 1
                        FROM exercise_media
                        WHERE media_id = ?
                    ) AS exercise_used,

                    EXISTS(
                        SELECT 1
                        FROM session_media
                        WHERE media_id = ?
                    ) AS session_used,

                    EXISTS(
                        SELECT 1
                        FROM social_content_media
                        WHERE media_id = ?
                    ) AS social_used
                """,
                (
                    self.selected_media_id,
                    self.selected_media_id,
                    self.selected_media_id,
                ),
            ).fetchone()

        finally:

            connection.close()

        if (
            usage["exercise_used"]
            or usage["session_used"]
            or usage["social_used"]
        ):

            QMessageBox.warning(
                self,
                "Média utilisé",
                (
                    "Ce média est encore utilisé par "
                    "YO ATHLETS.\n\n"
                    "Supprimez d'abord ses associations "
                    "avant de supprimer le fichier."
                ),
            )

            return

        confirmation = QMessageBox.question(
            self,
            "Supprimer le média",
            "Voulez-vous supprimer définitivement ce média ?",
            QMessageBox.Yes
            | QMessageBox.No,
            QMessageBox.No,
        )

        if (
            confirmation
            != QMessageBox.Yes
        ):
            return

        file_path = Path(
            self.selected_file_path
        )

        if not file_path.is_absolute():

            file_path = (
                BASE_DIR
                / file_path
            )

        connection = get_connection()

        try:

            connection.execute(
                """
                DELETE FROM media
                WHERE id = ?
                """,
                (
                    self.selected_media_id,
                ),
            )

            connection.commit()

        except Exception as error:

            connection.rollback()

            QMessageBox.critical(
                self,
                "Erreur SQLite",
                (
                    "Impossible de supprimer le média.\n\n"
                    f"{error}"
                ),
            )

            return

        finally:

            connection.close()

        try:

            file_path.unlink(
                missing_ok=True
            )

        except OSError as error:

            QMessageBox.warning(
                self,
                "Fichier non supprimé",
                (
                    "L'entrée du média a été supprimée "
                    "de la bibliothèque, mais le fichier "
                    "physique n'a pas pu être supprimé.\n\n"
                    f"{error}"
                ),
            )

        self.selected_media_id = None
        self.selected_media_type = None
        self.selected_file_path = ""

        self.load_media()

    # =========================================================
    # APERÇU
    # =========================================================

    def _show_preview(
        self,
    ):

        self.media_player.stop()

        self.video_widget.hide()

        self.play_button.setEnabled(
            False
        )

        self.stop_button.setEnabled(
            False
        )

        if not self.selected_file_path:

            self._clear_preview()

            return

        file_path = Path(
            self.selected_file_path
        )

        if not file_path.is_absolute():

            file_path = (
                BASE_DIR
                / file_path
            )

        if not file_path.exists():

            self.preview_label.show()

            self.preview_label.setPixmap(
                QPixmap()
            )

            self.preview_label.setText(
                "Fichier introuvable"
            )

            return

        if (
            self.selected_media_type
            == "image"
        ):

            self._show_image(
                file_path
            )

        elif (
            self.selected_media_type
            == "video"
        ):

            self.preview_label.hide()

            self.video_widget.show()

            self.media_player.setSource(
                QUrl.fromLocalFile(
                    str(file_path)
                )
            )

            self.play_button.setEnabled(
                True
            )

            self.stop_button.setEnabled(
                True
            )

    def _show_image(
        self,
        file_path,
    ):

        self.video_widget.hide()

        self.preview_label.show()

        pixmap = QPixmap(
            str(file_path)
        )

        if pixmap.isNull():

            self.preview_label.setPixmap(
                QPixmap()
            )

            self.preview_label.setText(
                "Impossible de charger l'image"
            )

            return

        self.preview_label.setPixmap(
            pixmap.scaled(
                self.preview_label.size(),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation,
            )
        )

    def play_video(
        self,
    ):

        if (
            self.selected_media_type
            != "video"
            or not self.selected_file_path
        ):

            return

        self.media_player.play()

    def stop_video(
        self,
    ):

        self.media_player.stop()

    def _clear_preview(
        self,
    ):

        self.media_player.stop()

        self.media_player.setSource(
            QUrl()
        )

        self.video_widget.hide()

        self.preview_label.show()

        self.preview_label.setPixmap(
            QPixmap()
        )

        self.preview_label.setText(
            "Sélectionnez un média"
        )

        self.play_button.setEnabled(
            False
        )

        self.stop_button.setEnabled(
            False
        )

    # =========================================================
    # REDIMENSIONNEMENT
    # =========================================================

    def resizeEvent(
        self,
        event,
    ):

        super().resizeEvent(
            event
        )

        if (
            self.selected_media_type
            == "image"
            and self.selected_file_path
        ):

            file_path = Path(
                self.selected_file_path
            )

            if not file_path.is_absolute():

                file_path = (
                    BASE_DIR
                    / file_path
                )

            if file_path.exists():

                self._show_image(
                    file_path
                )

    # =========================================================
    # OUTILS
    # =========================================================

    @staticmethod
    def _unique_destination(
        directory,
        filename,
    ):

        destination = (
            directory
            / filename
        )

        if not destination.exists():

            return destination

        stem = destination.stem
        suffix = destination.suffix

        counter = 1

        while True:

            destination = (
                directory
                / f"{stem}_{counter}{suffix}"
            )

            if not destination.exists():

                return destination

            counter += 1

    @staticmethod
    def _format_size(
        size,
    ):

        if not size:

            return ""

        size = float(
            size
        )

        if size < 1024:

            return (
                f"{int(size)} o"
            )

        if size < 1024 ** 2:

            return (
                f"{size / 1024:.1f} Ko"
            )

        if size < 1024 ** 3:

            return (
                f"{size / (1024 ** 2):.1f} Mo"
            )

        return (
            f"{size / (1024 ** 3):.1f} Go"
        )

    @staticmethod
    def _mime_type(
        extension,
    ):

        mime_types = {
            ".png": "image/png",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".bmp": "image/bmp",
            ".webp": "image/webp",
            ".mp4": "video/mp4",
            ".avi": "video/x-msvideo",
            ".mov": "video/quicktime",
            ".mkv": "video/x-matroska",
            ".wmv": "video/x-ms-wmv",
        }

        return mime_types.get(
            extension,
            "application/octet-stream",
        )