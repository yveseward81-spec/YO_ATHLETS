# app/ui/views/avatar_view.py
import os
import sqlite3
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QFrame, QComboBox, QTextEdit, QSizePolicy
)
from app.core.i18n import i18n
from app.ui.theme import Theme
from app.core.database import DEFAULT_DB_PATH, get_all_athletes


class AvatarView(QWidget):
    """Vue de Suivi Morphologique et Biomécanique des Athlètes (YO ATHLETES)."""

    athlete_updated = Signal(int)
    media_loaded_for_avatar = Signal(dict)

    def __init__(self, db_path: str = None, parent=None):
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.MinimumExpanding)

        if db_path and os.path.exists(db_path):
            self.db_path = db_path
        else:
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
            self.db_path = os.path.join(base_dir, "database", DEFAULT_DB_PATH)

        self.attached_media = None

        self.setup_ui()
        self.load_athletes()
        i18n.language_changed.connect(self.retranslate_ui)
        self.retranslate_ui()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(16)

        # En-tête de la vue
        header_card = QFrame()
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

        main_layout.addWidget(header_card)

        # Filtre de sélection d'athlète
        filter_card = QFrame()
        f_lyt = QHBoxLayout(filter_card)
        f_lyt.setContentsMargins(20, 12, 20, 12)

        self.lbl_select_athlete = QLabel()
        self.lbl_select_athlete.setStyleSheet(f"color: {Theme.TEXT_MAIN}; font-weight: 600; border: none;")
        f_lyt.addWidget(self.lbl_select_athlete)

        self.combo_athletes = QComboBox()
        self.combo_athletes.currentIndexChanged.connect(self.on_athlete_changed)
        f_lyt.addWidget(self.combo_athletes)
        f_lyt.addStretch()

        main_layout.addWidget(filter_card)

        # Corps central : Données Morphologiques et Bilan Biomécanique
        body_layout = QHBoxLayout()
        body_layout.setSpacing(16)

        info_card = QFrame()
        i_lyt = QVBoxLayout(info_card)
        i_lyt.setContentsMargins(20, 20, 20, 20)
        i_lyt.setSpacing(12)

        self.lbl_info_title = QLabel()
        self.lbl_info_title.setStyleSheet(f"font-size: 15px; font-weight: 700; color: {Theme.SECONDARY}; border: none;")
        i_lyt.addWidget(self.lbl_info_title)

        self.txt_morpho_details = QTextEdit()
        self.txt_morpho_details.setReadOnly(True)
        self.txt_morpho_details.setStyleSheet(f"""
            QTextEdit {{
                background-color: {Theme.BACKGROUND};
                color: {Theme.TEXT_MAIN};
                border: 1px solid {Theme.BORDER};
                border-radius: 8px;
                font-size: 13px;
                padding: 10px;
            }}
        """)
        i_lyt.addWidget(self.txt_morpho_details)

        body_layout.addWidget(info_card, stretch=1)
        main_layout.addLayout(body_layout, stretch=1)

    def load_athletes(self):
        try:
            athletes = get_all_athletes(self.db_path)
            self.combo_athletes.blockSignals(True)
            self.combo_athletes.clear()
            is_fr = (i18n.current_lang == "FR")
            self.combo_athletes.addItem("Sélectionner un athlète..." if is_fr else "Select athlete...", None)
            for ath in athletes:
                self.combo_athletes.addItem(f"{ath['first_name']} {ath['last_name']} ({ath.get('sport', 'Général')})", ath['id'])
            self.combo_athletes.blockSignals(False)
        except Exception as e:
            print(f"[AvatarView] Erreur chargement athlètes : {e}")

    def on_athlete_changed(self):
        athlete_id = self.combo_athletes.currentData()
        is_fr = (i18n.current_lang == "FR")

        if not athlete_id:
            self.txt_morpho_details.clear()
            if self.attached_media:
                self._append_attached_media_summary(is_fr)
            return

        self.athlete_updated.emit(athlete_id)

        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            cursor.execute("""
                SELECT first_name, last_name, sport, email, phone, xp_points 
                FROM athletes WHERE id = ?;
            """, (athlete_id,))
            ath_info = cursor.fetchone()

            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='biomechanical_captures';")
            has_captures_table = cursor.fetchone()
            captures = []
            if has_captures_table:
                cursor.execute("""
                    SELECT posture_type, knee_angle, pelvis_stability, push_symmetry 
                    FROM biomechanical_captures WHERE athlete_id = ? ORDER BY id DESC LIMIT 1;
                """, (athlete_id,))
                captures = cursor.fetchall()

            conn.close()

            details = f"📊 **SYNTHÈSE MORPHOLOGIQUE & SUIVI BIOMÉCANIQUE**\n" + "-" * 45 + "\n\n"

            if ath_info:
                details += f"👤 **Profil Athlète :** {ath_info['first_name']} {ath_info['last_name']}\n"
                details += f"  • Discipline : {ath_info['sport'] or 'Général'}\n"
                details += f"  • Contact : {ath_info['email'] or 'N/A'} | {ath_info['phone'] or 'N/A'}\n"
                details += f"  • Points XP : {ath_info['xp_points'] or 0} XP\n\n"

            if captures:
                latest_c = captures[0]
                details += f"📐 **Dernière analyse de posture :**\n"
                details += f"  • Type : {latest_c['posture_type'] or 'Standard'}\n"
                details += f"  • Angle genou : {latest_c['knee_angle']}°\n"
                details += f"  • Stabilité pelvis : {latest_c['pelvis_stability']}%\n"
                details += f"  • Symétrie : {latest_c['push_symmetry']}%\n"
            else:
                details += f"📐 {'Aucune capture biomécanique enregistrée.' if is_fr else 'No biometric captures recorded.'}\n"

            self.txt_morpho_details.setText(details)
            if self.attached_media:
                self._append_attached_media_summary(is_fr)

        except Exception as e:
            print(f"[AvatarView] Erreur chargement données athlète : {e}")

    def load_media_for_avatar(self, media_item: dict):
        """Reçoit directement un média (dict ou chemin) vers l'espace morphologique / Avatar 3D."""
        if not media_item:
            return

        if isinstance(media_item, str):
            payload = {
                "titre": os.path.basename(media_item),
                "categorie": "Général",
                "media_type": "video" if media_item.lower().endswith((".mp4", ".mov", ".avi", ".mkv", ".webm")) else "image",
                "file_path": media_item,
                "abs_path": media_item,
            }
        else:
            payload = dict(media_item)

        self.attached_media = payload
        is_fr = (i18n.current_lang == "FR")

        if not self.txt_morpho_details.toPlainText().strip():
            header = (
                "📊 **ESPACE MORPHOLOGIQUE & AVATAR 3D**\n" + "-" * 45 + "\n\n"
                if is_fr
                else "📊 **MORPHOLOGICAL & 3D AVATAR SPACE**\n" + "-" * 45 + "\n\n"
            )
            self.txt_morpho_details.setText(header)

        self._append_attached_media_summary(is_fr)
        self.media_loaded_for_avatar.emit(payload)

    def _append_attached_media_summary(self, is_fr: bool):
        if not self.attached_media:
            return
        title = self.attached_media.get("titre") or self.attached_media.get("title") or ("Média" if is_fr else "Media")
        category = self.attached_media.get("categorie") or self.attached_media.get("category") or ("Général" if is_fr else "General")
        media_type = (self.attached_media.get("media_type") or "video").upper()
        media_path = self.attached_media.get("file_path") or self.attached_media.get("abs_path") or "-"

        block = (
            f"\n🎬 **{'Média lié à la captation / Avatar 3D' if is_fr else 'Media linked to capture / 3D Avatar'} :**\n"
            f"  • {'Titre' if is_fr else 'Title'} : {title}\n"
            f"  • {'Type' if is_fr else 'Type'} : {media_type}\n"
            f"  • {'Catégorie' if is_fr else 'Category'} : {category}\n"
            f"  • {'Fichier' if is_fr else 'File'} : {media_path}\n"
        )
        current_text = self.txt_morpho_details.toPlainText()
        if block.strip() not in current_text:
            self.txt_morpho_details.setText(current_text + block)

    def retranslate_ui(self):
        is_fr = (i18n.current_lang == "FR")
        self.lbl_title.setText("Suivi Morphologique" if is_fr else "Morphological Monitoring")
        self.lbl_subtitle.setText("Profils, bilans et mensurations des athlètes" if is_fr else "Athlete profiles, assessments and measurements")
        self.lbl_select_athlete.setText("Sélectionner un athlète :" if is_fr else "Select athlete:")
        self.lbl_info_title.setText("Données Morphologiques & Biomécaniques" if is_fr else "Morphological & Biomechanical Data")
        self.load_athletes()