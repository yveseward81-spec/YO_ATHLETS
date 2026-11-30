# app/ui/views/ai_media_view.py
import os
import sqlite3
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, 
    QFrame, QComboBox, QTextEdit, QScrollArea, QMessageBox, QSlider, QSizePolicy, QLineEdit
)
from PySide6.QtWebEngineWidgets import QWebEngineView
from app.core.i18n import i18n
from app.ui.theme import Theme
from app.core.database import get_all_athletes, get_athlete_by_id
from app.core.ai.social_parser import SocialParser
from app.core.ai.avatar_animator import AvatarAnimator
from app.core.ai.avatar_html_generator import AvatarHTMLGenerator


class AiMediaView(QWidget):
    """Studio d'Analyse Biomécanique interactif avec Timeline et Coach Virtuel 3D Néon."""

    def __init__(self, db_path: str = None, parent=None):
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        if db_path and os.path.exists(db_path):
            self.db_path = db_path
        else:
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
            self.db_path = os.path.join(base_dir, "database", "yo_athlets.db")

        self.social_parser = SocialParser(self.db_path)
        self.avatar_animator = AvatarAnimator(self.db_path)

        self.setup_ui()
        self.load_athletes_combo()
        i18n.language_changed.connect(self.retranslate_ui)
        self.retranslate_ui()

        # Chargement différé du WebView pour garantir l'allocation des dimensions par PySide6
        QTimer.singleShot(150, self.init_web_avatar)

    def setup_ui(self):
        scroll_area = QScrollArea(self)
        scroll_area.setWidgetResizable(True)
        scroll_area.setStyleSheet("QScrollArea { border: none; background: transparent; }")

        container = QWidget()
        container.setStyleSheet("background: transparent;")
        main_layout = QVBoxLayout(container)
        main_layout.setContentsMargins(16, 16, 20, 20)
        main_layout.setSpacing(14)

        header_card = QFrame()
        header_card.setStyleSheet(f"background-color: {Theme.SURFACE}; border-radius: 12px; border: 1px solid {Theme.BORDER};")
        h_layout = QHBoxLayout(header_card)
        h_layout.setContentsMargins(20, 14, 20, 14)

        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        self.lbl_title = QLabel()
        self.lbl_title.setStyleSheet(f"font-size: 17px; font-weight: 800; color: {Theme.SECONDARY}; border: none;")
        self.lbl_subtitle = QLabel()
        self.lbl_subtitle.setStyleSheet(f"font-size: 12px; color: {Theme.TEXT_MUTED}; border: none;")
        title_box.addWidget(self.lbl_title)
        title_box.addWidget(self.lbl_subtitle)
        h_layout.addLayout(title_box)
        main_layout.addWidget(header_card)

        body_layout = QHBoxLayout()
        body_layout.setSpacing(16)

        params_card = QFrame()
        params_card.setStyleSheet(f"background-color: {Theme.SURFACE}; border-radius: 12px; border: 1px solid {Theme.BORDER};")
        p_layout = QVBoxLayout(params_card)
        p_layout.setContentsMargins(16, 16, 16, 16)
        p_layout.setSpacing(12)

        self.lbl_params_title = QLabel()
        self.lbl_params_title.setStyleSheet(f"font-size: 14px; font-weight: 700; color: {Theme.SECONDARY}; border: none;")
        p_layout.addWidget(self.lbl_params_title)

        self.lbl_social_label = QLabel()
        self.lbl_social_label.setStyleSheet(f"color: {Theme.TEXT_MAIN}; font-weight: 600; font-size: 12px; border: none;")
        p_layout.addWidget(self.lbl_social_label)

        self.input_social_url = QLineEdit()
        self.input_social_url.setPlaceholderText("Lien Instagram Reel / TikTok / YouTube...")
        p_layout.addWidget(self.input_social_url)

        self.btn_execute_social = QPushButton("⚡ Exécuter & Ingerer le Lien Social")
        self.btn_execute_social.setCursor(Qt.PointingHandCursor)
        self.btn_execute_social.setStyleSheet(f"""
            QPushButton {{
                background-color: {Theme.ACCENT_RED}; color: {Theme.SECONDARY};
                font-weight: 800; font-size: 12px; padding: 10px; border-radius: 8px; border: none;
            }}
            QPushButton:hover {{ background-color: #E11D48; }}
        """)
        self.btn_execute_social.clicked.connect(self.trigger_social_execution)
        p_layout.addWidget(self.btn_execute_social)

        self.lbl_athlete_label = QLabel()
        self.lbl_athlete_label.setStyleSheet(f"color: {Theme.TEXT_MAIN}; font-weight: 600; font-size: 12px; border: none;")
        p_layout.addWidget(self.lbl_athlete_label)

        self.combo_athletes = QComboBox()
        self.combo_athletes.currentIndexChanged.connect(self.on_athlete_changed)
        p_layout.addWidget(self.combo_athletes)

        self.lbl_gender_label = QLabel("Genre de l'Avatar 3D :")
        self.lbl_gender_label.setStyleSheet(f"color: {Theme.TEXT_MAIN}; font-weight: 600; font-size: 12px; border: none;")
        p_layout.addWidget(self.lbl_gender_label)

        self.combo_gender = QComboBox()
        self.combo_gender.addItems(["Homme", "Femme"])
        self.combo_gender.currentIndexChanged.connect(self.on_gender_changed)
        p_layout.addWidget(self.combo_gender)

        self.lbl_slider_title = QLabel()
        self.lbl_slider_title.setStyleSheet(f"color: {Theme.TEXT_MAIN}; font-weight: 600; font-size: 12px; border: none;")
        p_layout.addWidget(self.lbl_slider_title)

        self.timeline_slider = QSlider(Qt.Horizontal)
        self.timeline_slider.setRange(0, 100)
        self.timeline_slider.setValue(25)
        self.timeline_slider.valueChanged.connect(self.on_timeline_changed)
        p_layout.addWidget(self.timeline_slider)

        p_layout.addStretch()

        self.btn_generate = QPushButton()
        self.btn_generate.setCursor(Qt.PointingHandCursor)
        self.set_button_style(active=True)
        self.btn_generate.clicked.connect(self.trigger_social_execution)
        p_layout.addWidget(self.btn_generate)

        body_layout.addWidget(params_card, stretch=4)

        preview_card = QFrame()
        preview_card.setStyleSheet(f"background-color: {Theme.SURFACE}; border-radius: 12px; border: 1px solid {Theme.BORDER};")
        pr_layout = QVBoxLayout(preview_card)
        pr_layout.setContentsMargins(16, 16, 16, 16)
        pr_layout.setSpacing(12)

        self.lbl_preview_title = QLabel()
        self.lbl_preview_title.setStyleSheet(f"font-size: 14px; font-weight: 700; color: {Theme.SECONDARY}; border: none;")
        pr_layout.addWidget(self.lbl_preview_title)

        self.web_avatar_view = QWebEngineView()
        self.web_avatar_view.setMinimumHeight(560)
        self.web_avatar_view.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        pr_layout.addWidget(self.web_avatar_view, stretch=1)

        self.txt_visual_summary = QTextEdit()
        self.txt_visual_summary.setReadOnly(True)
        self.txt_visual_summary.setMaximumHeight(85)
        self.txt_visual_summary.setStyleSheet(f"""
            QTextEdit {{
                background-color: {Theme.BACKGROUND};
                color: {Theme.TEXT_MAIN};
                border: 1px solid {Theme.BORDER};
                border-radius: 8px;
                font-size: 11px;
                padding: 8px;
            }}
        """)
        pr_layout.addWidget(self.txt_visual_summary)

        body_layout.addWidget(preview_card, stretch=6)

        main_layout.addLayout(body_layout)
        scroll_area.setWidget(container)

        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.addWidget(scroll_area)

    def init_web_avatar(self):
        current_lang = getattr(i18n, "current_lang", "FR")
        html_content = AvatarHTMLGenerator.get_avatar_html(88.0, 95.0, "Homme", current_lang)
        self.web_avatar_view.setHtml(html_content)

    def set_button_style(self, active: bool):
        if active:
            self.btn_generate.setEnabled(True)
            self.btn_generate.setStyleSheet(f"""
                QPushButton {{
                    background-color: {Theme.PRIMARY}; color: {Theme.BACKGROUND};
                    font-weight: 800; font-size: 12px; padding: 10px; border-radius: 8px; border: none;
                }}
                QPushButton:hover {{ background-color: {Theme.PRIMARY_HOVER}; }}
            """)

    def load_athletes_combo(self):
        try:
            athletes = get_all_athletes(self.db_path)
            self.combo_athletes.clear()
            is_fr = getattr(i18n, "current_lang", "FR") == "FR"
            self.combo_athletes.addItem("Sélectionner un athlète..." if is_fr else "Select athlete...", None)
            for ath in athletes:
                self.combo_athletes.addItem(f"{ath['first_name']} {ath['last_name']} ({ath.get('sport', 'Général')})", ath['id'])
        except Exception as e:
            print(f"[AiMediaView] Erreur chargement athlètes : {e}")

    def on_athlete_changed(self):
        athlete_id = self.combo_athletes.currentData()
        if not athlete_id:
            return
        athlete_data = get_athlete_by_id(athlete_id, self.db_path)
        gender = athlete_data.get("gender", "Homme")
        self.combo_gender.setCurrentText(gender)
        first_name = athlete_data.get('first_name', '')
        self.web_avatar_view.page().runJavaScript(f"setAvatarSpeech('Athlète {first_name} chargé. Studio Coach Virtuel actif.');")

    def on_gender_changed(self):
        gender = self.combo_gender.currentText()
        self.web_avatar_view.page().runJavaScript(f"updateAvatarGender('{gender}');")

    def on_timeline_changed(self, value):
        self.web_avatar_view.page().runJavaScript(f"updateAvatarTimeline({value});")

    def trigger_social_execution(self):
        social_url = self.input_social_url.text().strip()
        athlete_id = self.combo_athletes.currentData()
        is_fr = getattr(i18n, "current_lang", "FR") == "FR"

        if not social_url:
            QMessageBox.warning(self, "Lien manquant" if is_fr else "Missing Link", "Veuillez coller un lien Instagram Reel, TikTok ou YouTube." if is_fr else "Please paste a link.")
            return

        if not athlete_id:
            QMessageBox.warning(self, "Attention" if is_fr else "Warning", "Veuillez sélectionner un athlète cible." if is_fr else "Please select an athlete.")
            return

        try:
            parsed_info = self.social_parser.parse_and_register(social_url)
            sequence = self.avatar_animator.generate_sequence_frames()
            self.avatar_animator.save_capture_to_db(athlete_id, "Reel 3D Motion", sequence)

            sample_user_metrics = {"knee_angle": 105.0}
            sample_ref_metrics = {"knee_angle": 85.0}
            coach_advice = self.avatar_animator.evaluate_feedback_loop(sample_user_metrics, sample_ref_metrics)

            title_movement = parsed_info.get('title', 'Mouvement Social')
            self.web_avatar_view.page().runJavaScript(f"executeSocialMovement('{title_movement}');")
            self.web_avatar_view.page().runJavaScript(f"setAvatarSpeech('{coach_advice}');")

            report = f"""📊 **INGESTION SOCIALE & COACHING VOCAL AUTONOME**
--------------------------------------------------
🔗 **Source :** {parsed_info['title']} ({parsed_info['source_url']})
👤 **Athlète :** {self.combo_athletes.currentText()}
🤖 **Feedback Coach :** {coach_advice}
"""
            self.txt_visual_summary.setText(report)
        except Exception as e:
            QMessageBox.critical(self, "Erreur" if is_fr else "Error", str(e))

    def retranslate_ui(self):
        is_fr = getattr(i18n, "current_lang", "FR") == "FR"
        self.lbl_title.setText("Studio d'Analyse Biomécanique & Coach Virtuel 3D" if is_fr else "Biomechanical Analysis & Virtual 3D Coach Studio")
        self.lbl_subtitle.setText("Ingestion Réseaux Sociaux, Motion Retargeting et Rendu HD Néon." if is_fr else "Social Media Ingestion, Motion Retargeting & HD Neon Render.")
        self.lbl_params_title.setText("Paramètres & Ingestion Sociale" if is_fr else "Parameters & Social Ingestion")
        self.lbl_social_label.setText("Lien Instagram Reel / TikTok / YouTube :" if is_fr else "Instagram Reel / TikTok / YouTube Link:")
        self.btn_execute_social.setText("⚡ Exécuter & Ingerer le Lien Social" if is_fr else "⚡ Execute & Ingest Social Link")
        self.lbl_athlete_label.setText("Athlète concerné :" if is_fr else "Target Athlete:")
        self.lbl_slider_title.setText("Timeline de Séquence (Frame) :" if is_fr else "Sequence Timeline (Frame) :")
        self.btn_generate.setText("✨ Importer, Animer & Analyser" if is_fr else "✨ Import, Animate & Analyze")
        self.lbl_preview_title.setText("Rendu Coach Virtuel 3D WebGL & Rétroaction Vocale" if is_fr else "HD 3D Virtual Coach WebGL Render & Voice Feedback")