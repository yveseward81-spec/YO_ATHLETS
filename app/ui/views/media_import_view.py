# app/ui/views/media_import_view.py
import os
from PySide6.QtCore import Qt, Signal, QUrl
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QLineEdit, QComboBox, QFileDialog, QMessageBox,
    QSizePolicy, QScrollArea, QSlider, QGridLayout, QCheckBox
)
from app.core.i18n import i18n
from app.ui.theme import Theme
from app.core.media_importer import MediaImporter

try:
    from app.core.database import DEFAULT_DB_PATH, get_all_exercices, delete_exercise
except ImportError:
    from app.database import DEFAULT_DB_PATH, get_all_exercices, delete_exercise

try:
    from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
    from PySide6.QtMultimediaWidgets import QVideoWidget
    MULTIMEDIA_AVAILABLE = True
except ImportError:
    MULTIMEDIA_AVAILABLE = False


class MediaGalleryCard(QFrame):
    """Carte de galerie style smartphone permettant la sélection multiple, l'aperçu persistant et la suppression."""

    card_clicked = Signal(dict)
    selection_changed = Signal(int, bool)
    delete_requested = Signal(int)

    def __init__(self, media_item: dict, is_selected: bool = False, is_active: bool = False, parent=None):
        super().__init__(parent)
        self.media_item = media_item
        self.media_id = media_item.get("id")
        self.is_selected = is_selected
        self.is_active = is_active
        self.setFixedSize(210, 215)
        self.setCursor(Qt.PointingHandCursor)
        self._apply_card_style()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(6)

        # Barre supérieure : Checkbox sélection + Badge type + Bouton suppression
        top_row = QHBoxLayout()
        top_row.setSpacing(6)

        self.chk_select = QCheckBox()
        self.chk_select.setChecked(self.is_selected)
        self.chk_select.setCursor(Qt.PointingHandCursor)
        self.chk_select.setStyleSheet("background: transparent; border: none;")
        self.chk_select.stateChanged.connect(self._on_check_changed)
        top_row.addWidget(self.chk_select)

        m_type = (media_item.get("media_type") or "video").lower()
        badge_text = "🎬 VIDÉO" if m_type == "video" else "🖼️ IMAGE"
        badge_color = Theme.PRIMARY if m_type == "video" else Theme.SUCCESS

        lbl_badge = QLabel(badge_text)
        lbl_badge.setStyleSheet(f"""
            color: {badge_color};
            font-size: 10px;
            font-weight: 800;
            background-color: {Theme.BACKGROUND};
            border: 1px solid {Theme.BORDER};
            border-radius: 5px;
            padding: 2px 6px;
        """)
        top_row.addWidget(lbl_badge)
        top_row.addStretch()

        btn_del = QPushButton("✕")
        btn_del.setFixedSize(24, 24)
        btn_del.setCursor(Qt.PointingHandCursor)
        btn_del.setStyleSheet(f"""
            QPushButton {{
                background-color: {Theme.DANGER_BG};
                color: {Theme.DANGER};
                border: 1px solid {Theme.DANGER};
                border-radius: 6px;
                font-size: 11px;
                font-weight: 800;
                padding: 0px;
            }}
            QPushButton:hover {{
                background-color: {Theme.ACCENT_RED};
                color: {Theme.SECONDARY};
            }}
        """)
        btn_del.clicked.connect(lambda checked=False: self.delete_requested.emit(self.media_id))
        top_row.addWidget(btn_del)
        layout.addLayout(top_row)

        # Zone miniature / aperçu visuel
        thumb_frame = QFrame()
        thumb_frame.setFixedHeight(105)
        thumb_frame.setStyleSheet(f"""
            background-color: {Theme.BACKGROUND};
            border: 1px solid {Theme.BORDER};
            border-radius: 8px;
        """)
        thumb_lyt = QVBoxLayout(thumb_frame)
        thumb_lyt.setContentsMargins(4, 4, 4, 4)

        lbl_thumb = QLabel()
        lbl_thumb.setAlignment(Qt.AlignCenter)
        lbl_thumb.setStyleSheet("background: transparent; border: none;")

        abs_path = media_item.get("abs_path") or ""
        if m_type == "image" and abs_path and os.path.exists(abs_path):
            pix = QPixmap(abs_path)
            if not pix.isNull():
                lbl_thumb.setPixmap(pix.scaled(186, 95, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            else:
                lbl_thumb.setText("🖼️")
        else:
            lbl_thumb.setText("▶ VIDÉO STOCKÉE" if m_type == "video" else "🖼️ IMAGE STOCKÉE")
            lbl_thumb.setStyleSheet(f"color: {Theme.TEXT_MUTED}; font-size: 12px; font-weight: 700; background: transparent; border: none;")

        thumb_lyt.addWidget(lbl_thumb)
        layout.addWidget(thumb_frame)

        # Titre et catégorie
        title_str = str(media_item.get("titre") or "Sans titre")
        lbl_title = QLabel(title_str)
        lbl_title.setWordWrap(False)
        lbl_title.setStyleSheet(f"color: {Theme.SECONDARY}; font-size: 12px; font-weight: 700; background: transparent; border: none;")
        layout.addWidget(lbl_title)

        cat_str = str(media_item.get("categorie") or "Général")
        lbl_cat = QLabel(cat_str)
        lbl_cat.setStyleSheet(f"color: {Theme.TEXT_MUTED}; font-size: 11px; background: transparent; border: none;")
        layout.addWidget(lbl_cat)

    def _apply_card_style(self):
        if self.is_active:
            border_col = Theme.PRIMARY
        elif self.is_selected:
            border_col = Theme.ACCENT_RED
        else:
            border_col = Theme.BORDER

        self.setStyleSheet(f"""
            MediaGalleryCard {{
                background-color: {Theme.SURFACE};
                border: 2px solid {border_col};
                border-radius: 10px;
            }}
            MediaGalleryCard:hover {{
                border-color: {Theme.PRIMARY_HOVER};
            }}
        """)

    def _on_check_changed(self, state):
        checked = (state == Qt.Checked.value)
        self.is_selected = checked
        self._apply_card_style()
        if self.media_id is not None:
            self.selection_changed.emit(self.media_id, checked)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.card_clicked.emit(self.media_item)
        super().mousePressEvent(event)


class MediaImportView(QWidget):
    """Interface professionnelle d'importation, de galerie persistante multi-médias et de passerelles IA/3D."""

    import_completed = Signal(str)
    send_to_ai_studio = Signal(dict)
    send_to_avatar = Signal(dict)

    def __init__(self, db_path: str = None, parent=None):
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        if db_path and os.path.exists(db_path):
            self.db_path = db_path
        else:
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            self.db_path = os.path.join(base_dir, "database", DEFAULT_DB_PATH)

        self.selected_paths = []
        self.stored_media = []
        self.selected_media_ids = set()
        self.active_media_item = None
        self.current_filter = "all"

        self.setup_ui()
        self.load_persisted_gallery()
        i18n.language_changed.connect(self.retranslate_ui)
        self.retranslate_ui()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setStyleSheet(f"""
            QScrollArea {{
                border: none;
                background-color: {Theme.BACKGROUND};
            }}
            QScrollBar:vertical {{
                border: none;
                background: {Theme.BACKGROUND};
                width: 8px;
                border-radius: 4px;
            }}
            QScrollBar::handle:vertical {{
                background: {Theme.BORDER};
                border-radius: 4px;
            }}
            QScrollBar::handle:vertical:hover {{
                background: {Theme.PRIMARY};
            }}
        """)

        container_widget = QWidget()
        container_widget.setStyleSheet(f"background-color: {Theme.BACKGROUND};")

        content_layout = QVBoxLayout(container_widget)
        content_layout.setContentsMargins(16, 16, 16, 16)
        content_layout.setSpacing(16)

        # 1. En-tête de la vue + Passerelles IA & Avatar 3D
        header_card = QFrame()
        header_card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        header_card.setStyleSheet(f"background-color: {Theme.SURFACE}; border-radius: 12px; border: 1px solid {Theme.BORDER};")
        header_lyt = QHBoxLayout(header_card)
        header_lyt.setContentsMargins(20, 16, 20, 16)

        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        self.lbl_title = QLabel()
        self.lbl_title.setStyleSheet(f"font-size: 20px; font-weight: 800; color: {Theme.SECONDARY}; border: none;")
        self.lbl_subtitle = QLabel()
        self.lbl_subtitle.setStyleSheet(f"font-size: 13px; color: {Theme.TEXT_MUTED}; border: none;")
        title_box.addWidget(self.lbl_title)
        title_box.addWidget(self.lbl_subtitle)
        header_lyt.addLayout(title_box)
        header_lyt.addStretch()

        self.btn_send_ai = QPushButton()
        self.btn_send_ai.setCursor(Qt.PointingHandCursor)
        self.btn_send_ai.setStyleSheet(f"""
            QPushButton {{
                background-color: {Theme.PRIMARY};
                color: {Theme.BACKGROUND};
                font-weight: 800;
                font-size: 12px;
                padding: 8px 14px;
                border-radius: 8px;
                border: none;
            }}
            QPushButton:hover {{ background-color: {Theme.PRIMARY_HOVER}; }}
        """)
        self.btn_send_ai.clicked.connect(self.emit_to_ai_studio)
        header_lyt.addWidget(self.btn_send_ai)

        self.btn_send_avatar = QPushButton()
        self.btn_send_avatar.setCursor(Qt.PointingHandCursor)
        self.btn_send_avatar.setStyleSheet(f"""
            QPushButton {{
                background-color: {Theme.BACKGROUND};
                color: {Theme.PRIMARY};
                font-weight: 800;
                font-size: 12px;
                padding: 8px 14px;
                border-radius: 8px;
                border: 1px solid {Theme.PRIMARY};
            }}
            QPushButton:hover {{
                background-color: {Theme.PRIMARY};
                color: {Theme.BACKGROUND};
            }}
        """)
        self.btn_send_avatar.clicked.connect(self.emit_to_avatar)
        header_lyt.addWidget(self.btn_send_avatar)

        content_layout.addWidget(header_card)

        # 2. Corps principal en deux colonnes (Formulaire multi-import + Lecteur/Visualiseur persistant)
        body_layout = QHBoxLayout()
        body_layout.setSpacing(16)

        form_card = QFrame()
        form_card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        form_card.setStyleSheet(f"background-color: {Theme.SURFACE}; border-radius: 12px; border: 1px solid {Theme.BORDER};")
        form_lyt = QVBoxLayout(form_card)
        form_lyt.setContentsMargins(20, 20, 20, 20)
        form_lyt.setSpacing(14)

        self.lbl_form_title = QLabel()
        self.lbl_form_title.setStyleSheet(f"font-size: 15px; font-weight: 700; color: {Theme.SECONDARY}; border: none;")
        form_lyt.addWidget(self.lbl_form_title)

        self.lbl_ex_title = QLabel()
        self.lbl_ex_title.setStyleSheet(f"color: {Theme.TEXT_MAIN}; font-weight: 600; font-size: 13px; border: none;")
        self.input_title = QLineEdit()
        self.input_title.setPlaceholderText("Ex: Muscle-up Strict - Analyse Forme")
        form_lyt.addWidget(self.lbl_ex_title)
        form_lyt.addWidget(self.input_title)

        self.lbl_category = QLabel()
        self.lbl_category.setStyleSheet(f"color: {Theme.TEXT_MAIN}; font-weight: 600; font-size: 13px; border: none;")
        self.combo_category = QComboBox()
        self.combo_category.addItems(["Force / Powerlifting", "Street Workout", "Hypertrophie", "Mobilité"])
        form_lyt.addWidget(self.lbl_category)
        form_lyt.addWidget(self.combo_category)

        self.lbl_file_select = QLabel()
        self.lbl_file_select.setStyleSheet(f"color: {Theme.TEXT_MAIN}; font-weight: 600; font-size: 13px; border: none;")

        file_row = QHBoxLayout()
        file_row.setSpacing(8)
        self.input_path = QLineEdit()
        self.input_path.setReadOnly(True)
        self.input_path.setPlaceholderText("Sélectionner un ou plusieurs médias...")

        self.btn_browse = QPushButton()
        self.btn_browse.setCursor(Qt.PointingHandCursor)
        self.btn_browse.setStyleSheet(f"""
            QPushButton {{
                background-color: {Theme.BACKGROUND};
                color: {Theme.TEXT_MAIN};
                font-weight: 700;
                border: 1px solid {Theme.BORDER};
                border-radius: 8px;
                padding: 8px 14px;
            }}
            QPushButton:hover {{
                background-color: {Theme.PRIMARY};
                color: {Theme.BACKGROUND};
            }}
        """)
        self.btn_browse.clicked.connect(self.browse_file)

        file_row.addWidget(self.input_path, stretch=1)
        file_row.addWidget(self.btn_browse)

        form_lyt.addWidget(self.lbl_file_select)
        form_lyt.addLayout(file_row)

        form_lyt.addSpacing(12)

        self.btn_submit_import = QPushButton()
        self.btn_submit_import.setCursor(Qt.PointingHandCursor)
        self.btn_submit_import.setStyleSheet(f"""
            QPushButton {{
                background-color: {Theme.ACCENT_RED}; color: {Theme.SECONDARY};
                font-weight: 800; font-size: 13px; padding: 12px; border-radius: 8px; border: none;
            }}
            QPushButton:hover {{ background-color: #E11D48; }}
        """)
        self.btn_submit_import.clicked.connect(self.process_import)
        form_lyt.addWidget(self.btn_submit_import)

        body_layout.addWidget(form_card, stretch=5)

        # Colonne Droite : Canvas & Contrôles Interactifs du Lecteur Média / Image
        preview_card = QFrame()
        preview_card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        preview_card.setStyleSheet(f"background-color: {Theme.SURFACE}; border-radius: 12px; border: 1px solid {Theme.BORDER};")
        preview_lyt = QVBoxLayout(preview_card)
        preview_lyt.setContentsMargins(20, 20, 20, 20)
        preview_lyt.setSpacing(12)

        self.lbl_preview_title = QLabel()
        self.lbl_preview_title.setStyleSheet(f"font-size: 15px; font-weight: 700; color: {Theme.SECONDARY}; border: none;")
        preview_lyt.addWidget(self.lbl_preview_title)

        self.video_canvas = QFrame()
        self.video_canvas.setMinimumHeight(260)
        self.video_canvas.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.video_canvas.setStyleSheet(f"background-color: {Theme.BACKGROUND}; border: 1px dashed {Theme.BORDER}; border-radius: 8px;")
        canvas_lyt = QVBoxLayout(self.video_canvas)
        canvas_lyt.setAlignment(Qt.AlignCenter)
        canvas_lyt.setContentsMargins(10, 10, 10, 10)

        self.lbl_canvas_placeholder = QLabel()
        self.lbl_canvas_placeholder.setAlignment(Qt.AlignCenter)
        self.lbl_canvas_placeholder.setStyleSheet(f"color: {Theme.TEXT_MUTED}; font-size: 13px; background: transparent; border: none;")
        canvas_lyt.addWidget(self.lbl_canvas_placeholder)

        self.lbl_image_preview = QLabel()
        self.lbl_image_preview.setAlignment(Qt.AlignCenter)
        self.lbl_image_preview.setFixedHeight(240)
        self.lbl_image_preview.setStyleSheet("background: transparent; border: none;")
        self.lbl_image_preview.hide()
        canvas_lyt.addWidget(self.lbl_image_preview)

        self.media_player = None
        self.audio_output = None
        if MULTIMEDIA_AVAILABLE:
            try:
                self.video_widget = QVideoWidget()
                self.video_widget.setFixedHeight(240)
                self.video_widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

                self.media_player = QMediaPlayer()
                self.audio_output = QAudioOutput()
                self.audio_output.setVolume(1.0)

                self.media_player.setAudioOutput(self.audio_output)
                self.media_player.setVideoOutput(self.video_widget)
                self.media_player.mediaStatusChanged.connect(self.handle_media_status)

                self.video_widget.hide()
                canvas_lyt.addWidget(self.video_widget)
            except Exception as e:
                print(f"[MediaImportView] Avertissement multimédia : {e}")

        preview_lyt.addWidget(self.video_canvas)

        controls_layout = QHBoxLayout()
        controls_layout.setSpacing(8)

        self.btn_play = QPushButton()
        self.btn_play.setCursor(Qt.PointingHandCursor)
        self.btn_play.setStyleSheet(f"""
            QPushButton {{
                background-color: {Theme.BACKGROUND};
                color: {Theme.TEXT_MAIN};
                font-weight: 700;
                border: 1px solid {Theme.BORDER};
                border-radius: 8px;
                padding: 8px 16px;
            }}
            QPushButton:hover {{
                background-color: {Theme.PRIMARY};
                color: {Theme.BACKGROUND};
            }}
        """)
        self.btn_play.clicked.connect(self.toggle_play_pause)
        controls_layout.addWidget(self.btn_play)

        self.position_slider = QSlider(Qt.Horizontal)
        self.position_slider.setRange(0, 0)
        self.position_slider.sliderMoved.connect(self.set_position)
        controls_layout.addWidget(self.position_slider, stretch=1)

        preview_lyt.addLayout(controls_layout)

        if self.media_player:
            self.media_player.positionChanged.connect(self.position_changed)
            self.media_player.durationChanged.connect(self.duration_changed)

        self.lbl_media_info = QLabel()
        self.lbl_media_info.setStyleSheet(f"color: {Theme.TEXT_MUTED}; font-size: 12px; border: none;")
        preview_lyt.addWidget(self.lbl_media_info)

        body_layout.addWidget(preview_card, stretch=6)
        content_layout.addLayout(body_layout)

        # 3. Galerie Multi-Panneaux Persistante (Grille style galerie smartphone)
        gallery_card = QFrame()
        gallery_card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        gallery_card.setStyleSheet(f"background-color: {Theme.SURFACE}; border-radius: 12px; border: 1px solid {Theme.BORDER};")
        gallery_lyt = QVBoxLayout(gallery_card)
        gallery_lyt.setContentsMargins(20, 18, 20, 20)
        gallery_lyt.setSpacing(12)

        gallery_top = QHBoxLayout()
        gallery_top.setSpacing(8)

        self.lbl_gallery_title = QLabel()
        self.lbl_gallery_title.setStyleSheet(f"font-size: 16px; font-weight: 800; color: {Theme.SECONDARY}; border: none;")
        gallery_top.addWidget(self.lbl_gallery_title)
        gallery_top.addStretch()

        self.btn_filter_all = QPushButton()
        self.btn_filter_all.setCursor(Qt.PointingHandCursor)
        self.btn_filter_all.clicked.connect(lambda: self.set_media_filter("all"))
        gallery_top.addWidget(self.btn_filter_all)

        self.btn_filter_videos = QPushButton()
        self.btn_filter_videos.setCursor(Qt.PointingHandCursor)
        self.btn_filter_videos.clicked.connect(lambda: self.set_media_filter("video"))
        gallery_top.addWidget(self.btn_filter_videos)

        self.btn_filter_images = QPushButton()
        self.btn_filter_images.setCursor(Qt.PointingHandCursor)
        self.btn_filter_images.clicked.connect(lambda: self.set_media_filter("image"))
        gallery_top.addWidget(self.btn_filter_images)

        self.btn_select_all = QPushButton()
        self.btn_select_all.setCursor(Qt.PointingHandCursor)
        self.btn_select_all.clicked.connect(self.select_all_visible)
        gallery_top.addWidget(self.btn_select_all)

        self.btn_clear_selection = QPushButton()
        self.btn_clear_selection.setCursor(Qt.PointingHandCursor)
        self.btn_clear_selection.clicked.connect(self.clear_selection)
        gallery_top.addWidget(self.btn_clear_selection)

        self.btn_delete_selected = QPushButton()
        self.btn_delete_selected.setCursor(Qt.PointingHandCursor)
        self.btn_delete_selected.setStyleSheet(f"""
            QPushButton {{
                background-color: {Theme.DANGER_BG};
                color: {Theme.DANGER};
                border: 1px solid {Theme.DANGER};
                border-radius: 8px;
                padding: 7px 12px;
                font-size: 12px;
                font-weight: 700;
            }}
            QPushButton:hover {{
                background-color: {Theme.ACCENT_RED};
                color: {Theme.SECONDARY};
            }}
        """)
        self.btn_delete_selected.clicked.connect(self.delete_selected_media)
        gallery_top.addWidget(self.btn_delete_selected)

        gallery_lyt.addLayout(gallery_top)

        self.gallery_grid_widget = QWidget()
        self.gallery_grid_widget.setStyleSheet("background: transparent; border: none;")
        self.gallery_grid = QGridLayout(self.gallery_grid_widget)
        self.gallery_grid.setContentsMargins(0, 6, 0, 6)
        self.gallery_grid.setSpacing(12)
        gallery_lyt.addWidget(self.gallery_grid_widget)

        content_layout.addWidget(gallery_card)
        content_layout.addStretch()

        scroll_area.setWidget(container_widget)
        main_layout.addWidget(scroll_area)

    def handle_media_status(self, status):
        if status == QMediaPlayer.MediaStatus.EndOfMedia:
            if self.media_player:
                self.media_player.setPosition(0)
                self.media_player.pause()
                self.btn_play.setText(i18n.tr("play"))

    def toggle_play_pause(self):
        if not self.media_player:
            return
        if self.media_player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.media_player.pause()
            self.btn_play.setText(i18n.tr("play"))
        else:
            self.media_player.play()
            self.btn_play.setText(i18n.tr("pause"))

    def position_changed(self, position):
        self.position_slider.setValue(position)

    def duration_changed(self, duration):
        self.position_slider.setRange(0, duration)

    def set_position(self, position):
        if self.media_player:
            self.media_player.setPosition(position)

    def browse_file(self):
        file_names, _ = QFileDialog.getOpenFileNames(
            self,
            "Sélectionner un ou plusieurs médias d'entraînement",
            "",
            "Médias (*.mp4 *.mov *.avi *.mkv *.webm *.jpg *.jpeg *.png *.webp)"
        )
        if file_names:
            self.selected_paths = list(file_names)
            if len(file_names) == 1:
                self.input_path.setText(file_names[0])
                if not self.input_title.text().strip():
                    clean_name = os.path.splitext(os.path.basename(file_names[0]))[0].replace("_", " ").title()
                    self.input_title.setText(clean_name)
                self._display_local_file_preview(file_names[0])
            else:
                self.input_path.setText(f"{len(file_names)} fichiers sélectionnés")
                self.lbl_media_info.setText(f"Statut : {len(file_names)} médias prêts pour import groupé")

    def _display_local_file_preview(self, file_path: str, title_override: str = None):
        if not file_path or not os.path.exists(file_path):
            return

        base_name = title_override or os.path.basename(file_path)
        ext = os.path.splitext(file_path)[1].lower()
        is_image = ext in {".jpg", ".jpeg", ".png", ".webp", ".bmp"}

        if is_image:
            if self.media_player:
                self.media_player.pause()
            if hasattr(self, "video_widget"):
                self.video_widget.hide()
            self.lbl_canvas_placeholder.hide()
            pix = QPixmap(file_path)
            if not pix.isNull():
                self.lbl_image_preview.setPixmap(pix.scaled(420, 230, Qt.KeepAspectRatio, Qt.SmoothTransformation))
                self.lbl_image_preview.show()
            self.lbl_media_info.setText(f"Image active : {base_name}")
        else:
            self.lbl_image_preview.hide()
            self.lbl_canvas_placeholder.hide()
            if self.media_player and hasattr(self, "video_widget"):
                try:
                    self.video_widget.show()
                    self.media_player.setSource(QUrl.fromLocalFile(file_path))
                    self.media_player.play()
                    self.btn_play.setText(i18n.tr("pause"))
                except Exception as e:
                    print(f"[MediaImportView] Erreur lecture aperçu : {e}")
            self.lbl_media_info.setText(f"Vidéo active : {base_name}")

    def load_media_into_player(self, media_item: dict):
        """Charge un média persisté de la galerie sans le supprimer ni le faire disparaître après lecture."""
        self.active_media_item = media_item
        abs_path = media_item.get("abs_path") or ""
        title = media_item.get("titre") or "Média"
        m_type = (media_item.get("media_type") or "video").lower()

        self.input_title.setText(title)
        self.input_path.setText(abs_path)

        if abs_path and os.path.exists(abs_path):
            self._display_local_file_preview(abs_path, title_override=title)
        else:
            if hasattr(self, "video_widget"):
                self.video_widget.hide()
            self.lbl_image_preview.hide()
            self.lbl_canvas_placeholder.setText(f"📦 {title} ({m_type})")
            self.lbl_canvas_placeholder.show()
            self.lbl_media_info.setText(f"Statut : {title}")

        self._render_gallery_grid()

    def process_import(self):
        title = self.input_title.text().strip()
        category = self.combo_category.currentText()
        paths = self.selected_paths if self.selected_paths else ([self.input_path.text().strip()] if self.input_path.text().strip() else [])

        if not paths:
            QMessageBox.warning(
                self,
                i18n.tr("attention"),
                i18n.tr("select_media_warning")
            )
            return

        imported_count = 0
        last_path = ""
        errors = []

        for idx, p in enumerate(paths):
            if len(paths) == 1 and title:
                item_title = title
            else:
                base_slug = os.path.splitext(os.path.basename(p))[0].replace("_", " ").title()
                item_title = f"{title} ({idx + 1})" if (title and len(paths) > 1) else base_slug

            result = MediaImporter.import_local_file(p, item_title, category, self.db_path)
            if result.get("success"):
                imported_count += 1
                last_path = result.get("path", "")
            else:
                errors.append(result.get("error", "Erreur inconnue"))

        self.selected_paths = []
        self.load_persisted_gallery()

        if imported_count > 0:
            QMessageBox.information(
                self,
                i18n.tr("success"),
                f"{imported_count} média(s) importé(s) et conservé(s) dans la galerie !"
            )
            self.lbl_media_info.setText(f"Statut : {imported_count} média(s) persisté(s) dans storage/ et BDD SQLite.")
            if last_path:
                self.import_completed.emit(last_path)
        elif errors:
            QMessageBox.critical(self, i18n.tr("error"), "\n".join(errors))

    def load_persisted_gallery(self):
        """Charge tous les médias persistés depuis SQLite pour affichage continu dans la galerie."""
        try:
            self.stored_media = get_all_exercices(db_path=self.db_path)
        except Exception as e:
            print(f"[MediaImportView] Erreur chargement galerie : {e}")
            self.stored_media = []
        self._render_gallery_grid()

    def set_media_filter(self, filter_mode: str):
        self.current_filter = filter_mode
        self._render_gallery_grid()

    def _on_card_selection_changed(self, media_id: int, is_selected: bool):
        if is_selected:
            self.selected_media_ids.add(media_id)
        else:
            self.selected_media_ids.discard(media_id)

    def select_all_visible(self):
        for item in self._filtered_items():
            mid = item.get("id")
            if mid is not None:
                self.selected_media_ids.add(mid)
        self._render_gallery_grid()

    def clear_selection(self):
        self.selected_media_ids.clear()
        self._render_gallery_grid()

    def delete_single_media(self, media_id: int):
        if media_id is None:
            return
        if delete_exercise(media_id, delete_physical_file=True, db_path=self.db_path):
            self.selected_media_ids.discard(media_id)
            if self.active_media_item and self.active_media_item.get("id") == media_id:
                self.active_media_item = None
            self.load_persisted_gallery()

    def delete_selected_media(self):
        if not self.selected_media_ids:
            return
        for mid in list(self.selected_media_ids):
            delete_exercise(mid, delete_physical_file=True, db_path=self.db_path)
            if self.active_media_item and self.active_media_item.get("id") == mid:
                self.active_media_item = None
        self.selected_media_ids.clear()
        self.load_persisted_gallery()

    def _get_target_media_for_gateway(self) -> dict:
        if self.active_media_item:
            return self.active_media_item
        if self.selected_media_ids:
            first_id = next(iter(self.selected_media_ids))
            for item in self.stored_media:
                if item.get("id") == first_id:
                    return item
        if self.stored_media:
            return self.stored_media[0]
        return {}

    def emit_to_ai_studio(self):
        payload = self._get_target_media_for_gateway()
        if payload:
            self.send_to_ai_studio.emit(payload)

    def emit_to_avatar(self):
        payload = self._get_target_media_for_gateway()
        if payload:
            self.send_to_avatar.emit(payload)

    def _filtered_items(self) -> list:
        if self.current_filter == "all":
            return self.stored_media
        return [
            m for m in self.stored_media
            if (m.get("media_type") or "video").lower() == self.current_filter
        ]

    def _render_gallery_grid(self):
        while self.gallery_grid.count():
            child = self.gallery_grid.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        items = self._filtered_items()
        if not items:
            lbl_empty = QLabel(i18n.tr("gallery_empty"))
            lbl_empty.setAlignment(Qt.AlignCenter)
            lbl_empty.setStyleSheet(f"color: {Theme.TEXT_MUTED}; font-size: 13px; padding: 24px; background: transparent; border: none;")
            self.gallery_grid.addWidget(lbl_empty, 0, 0)
            return

        cols = 3
        active_id = self.active_media_item.get("id") if self.active_media_item else None
        for idx, item in enumerate(items):
            row = idx // cols
            col = idx % cols
            mid = item.get("id")
            card = MediaGalleryCard(
                media_item=item,
                is_selected=(mid in self.selected_media_ids),
                is_active=(mid is not None and mid == active_id),
            )
            card.card_clicked.connect(self.load_media_into_player)
            card.selection_changed.connect(self._on_card_selection_changed)
            card.delete_requested.connect(self.delete_single_media)
            self.gallery_grid.addWidget(card, row, col)

    def retranslate_ui(self):
        self.lbl_title.setText(i18n.tr("media_import_title"))
        self.lbl_subtitle.setText(i18n.tr("media_import_subtitle"))
        self.lbl_form_title.setText(i18n.tr("ingestion_params"))
        self.lbl_ex_title.setText(i18n.tr("exercise_title"))
        self.lbl_category.setText(i18n.tr("training_category"))
        self.lbl_file_select.setText(i18n.tr("source_file"))
        self.btn_browse.setText(i18n.tr("browse"))
        self.btn_submit_import.setText(i18n.tr("import_store"))
        self.lbl_preview_title.setText(i18n.tr("preview_title"))
        if not self.active_media_item:
            self.lbl_canvas_placeholder.setText(i18n.tr("no_media"))
        self.btn_play.setText(i18n.tr("play"))

        self.lbl_gallery_title.setText(i18n.tr("gallery_title"))
        self.btn_filter_all.setText(i18n.tr("filter_all"))
        self.btn_filter_videos.setText(i18n.tr("filter_videos"))
        self.btn_filter_images.setText(i18n.tr("filter_images"))
        self.btn_select_all.setText(i18n.tr("select_all"))
        self.btn_clear_selection.setText(i18n.tr("clear_selection"))
        self.btn_delete_selected.setText(i18n.tr("delete_selected"))
        self.btn_send_ai.setText(i18n.tr("send_ai_studio"))
        self.btn_send_avatar.setText(i18n.tr("send_avatar_3d"))
        self._render_gallery_grid()