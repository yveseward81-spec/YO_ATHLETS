# app/ui/dialogs/session_dialog.py
import os
import sqlite3
from PySide6.QtCore import Qt, QDate, QTime, QDateTime
from PySide6.QtWidgets import (
    QComboBox, QDateEdit, QDialog, QFormLayout, 
    QFrame, QHBoxLayout, QLabel, QLineEdit, 
    QMessageBox, QPushButton, QTimeEdit, QVBoxLayout
)
from app.core.database import add_session, update_session, get_all_athletes
from app.core.i18n import i18n
from app.ui.theme import Theme


class SessionDialog(QDialog):
    """Dialogue modal Cyber-Fitness pour la création et l'édition d'une séance d'entraînement."""

    def __init__(self, db_path: str = None, session_id: int = None, parent=None):
        super().__init__(parent)

        if db_path:
            self.db_path = db_path
        else:
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
            self.db_path = os.path.join(base_dir, "database", "yo_athlets.db")

        self.session_id = session_id  # None = Création, int = Édition

        self.setFixedWidth(460)
        self.setStyleSheet(f"background-color: {Theme.BACKGROUND};")

        self.setup_ui()
        self.load_athletes_combo()

        if self.session_id:
            self.load_session_data()

        i18n.language_changed.connect(self.retranslate_ui)
        self.retranslate_ui()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(16)

        # Conteneur Surface Cyber-Fitness
        card = QFrame()
        card.setStyleSheet(f"""
            QFrame {{
                background-color: {Theme.SURFACE}; 
                border-radius: 12px; 
                border: 1px solid {Theme.BORDER};
            }}
        """)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(20, 20, 20, 20)
        card_layout.setSpacing(14)

        # En-tête
        self.lbl_modal_title = QLabel()
        self.lbl_modal_title.setStyleSheet(f"""
            font-size: 18px; 
            font-weight: 800; 
            color: {Theme.SECONDARY}; 
            border: none;
        """)
        card_layout.addWidget(self.lbl_modal_title)

        # Styles pour les champs de formulaire
        field_qss = f"""
            QLineEdit, QComboBox, QDateEdit, QTimeEdit {{
                background-color: {Theme.BACKGROUND};
                border: 1px solid {Theme.BORDER};
                border-radius: 8px;
                padding: 8px 12px;
                font-size: 13px;
                color: {Theme.TEXT_MAIN};
            }}
            QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QTimeEdit:focus {{
                border: 1px solid {Theme.PRIMARY};
            }}
            QCalendarWidget QWidget {{
                background-color: {Theme.SURFACE};
                color: {Theme.TEXT_MAIN};
            }}
            QCalendarWidget QToolButton {{
                background-color: {Theme.BACKGROUND};
                color: {Theme.TEXT_MAIN};
                border: 1px solid {Theme.BORDER};
                border-radius: 4px;
            }}
            QCalendarWidget QMenu {{
                background-color: {Theme.SURFACE};
                color: {Theme.TEXT_MAIN};
            }}
            QCalendarWidget QAbstractItemView:enabled {{
                background-color: {Theme.SURFACE};
                color: {Theme.TEXT_MAIN};
                selection-background-color: {Theme.PRIMARY};
                selection-color: {Theme.BACKGROUND};
            }}
        """

        # Formulaire
        form = QFormLayout()
        form.setSpacing(12)

        label_qss = f"color: {Theme.TEXT_MUTED}; font-weight: 600; font-size: 12px; border: none;"

        self.lbl_title = QLabel()
        self.lbl_title.setStyleSheet(label_qss)
        self.txt_title = QLineEdit()
        self.txt_title.setStyleSheet(field_qss)

        self.lbl_athlete = QLabel()
        self.lbl_athlete.setStyleSheet(label_qss)
        self.combo_athlete = QComboBox()
        self.combo_athlete.setStyleSheet(field_qss)

        # Date et Heure
        self.lbl_date = QLabel()
        self.lbl_date.setStyleSheet(label_qss)

        date_time_layout = QHBoxLayout()
        date_time_layout.setSpacing(8)

        self.date_session = QDateEdit(QDate.currentDate())
        self.date_session.setCalendarPopup(True)
        self.date_session.setStyleSheet(field_qss)

        self.time_session = QTimeEdit(QTime.currentTime())
        self.time_session.setDisplayFormat("HH:mm")
        self.time_session.setStyleSheet(field_qss)

        date_time_layout.addWidget(self.date_session, stretch=3)
        date_time_layout.addWidget(self.time_session, stretch=2)

        self.lbl_duration = QLabel()
        self.lbl_duration.setStyleSheet(label_qss)
        self.combo_duration = QComboBox()
        self.combo_duration.setStyleSheet(field_qss)
        for d in [30, 45, 60, 75, 90, 120]:
            self.combo_duration.addItem(f"{d} min", d)
        self.combo_duration.setCurrentIndex(2)  # 60 min par défaut

        self.lbl_status = QLabel()
        self.lbl_status.setStyleSheet(label_qss)
        self.combo_status = QComboBox()
        self.combo_status.setStyleSheet(field_qss)

        form.addRow(self.lbl_title, self.txt_title)
        form.addRow(self.lbl_athlete, self.combo_athlete)
        form.addRow(self.lbl_date, date_time_layout)
        form.addRow(self.lbl_duration, self.combo_duration)
        form.addRow(self.lbl_status, self.combo_status)

        card_layout.addLayout(form)
        main_layout.addWidget(card)

        # Boutons d'action
        btn_box = QHBoxLayout()
        btn_box.setSpacing(12)

        self.btn_cancel = QPushButton()
        self.btn_cancel.setCursor(Qt.PointingHandCursor)
        self.btn_cancel.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                color: {Theme.TEXT_MUTED};
                font-weight: 700;
                padding: 10px 16px;
                border-radius: 8px;
                border: 1px solid {Theme.BORDER};
                font-size: 13px;
            }}
            QPushButton:hover {{
                background-color: {Theme.SURFACE};
                color: {Theme.TEXT_MAIN};
            }}
        """)
        self.btn_cancel.clicked.connect(self.reject)

        self.btn_save = QPushButton()
        self.btn_save.setCursor(Qt.PointingHandCursor)
        self.btn_save.setStyleSheet(f"""
            QPushButton {{
                background-color: {Theme.PRIMARY};
                color: #0A0F1D;
                font-weight: 800;
                padding: 10px 20px;
                border-radius: 8px;
                border: none;
                font-size: 13px;
            }}
            QPushButton:hover {{
                background-color: {Theme.PRIMARY_HOVER};
            }}
        """)
        self.btn_save.clicked.connect(self.save_session)

        btn_box.addStretch()
        btn_box.addWidget(self.btn_cancel)
        btn_box.addWidget(self.btn_save)
        main_layout.addLayout(btn_box)

    def retranslate_ui(self):
        is_fr = i18n.current_lang == "FR"

        if self.session_id:
            self.lbl_modal_title.setText("✏️ Modifier la Séance" if is_fr else "✏️ Edit Session")
            self.setWindowTitle("Modifier la séance — YO ATHLETS" if is_fr else "Edit session — YO ATHLETS")
        else:
            self.lbl_modal_title.setText("⚡ Planifier une Séance" if is_fr else "⚡ Schedule Session")
            self.setWindowTitle("Planifier une séance — YO ATHLETS" if is_fr else "Schedule session — YO ATHLETS")

        self.lbl_title.setText("Titre de la séance :" if is_fr else "Session Title:")
        self.lbl_athlete.setText("Athlète :" if is_fr else "Athlete:")
        self.lbl_date.setText("Date et Heure :" if is_fr else "Date & Time:")
        self.lbl_duration.setText("Durée estimée :" if is_fr else "Estimated Duration:")
        self.lbl_status.setText("Statut initial :" if is_fr else "Session Status:")

        self.txt_title.setPlaceholderText("Ex: Full Body Force & Calisthenics" if is_fr else "E.g., Full Body Strength")
        self.btn_cancel.setText("Annuler" if is_fr else "Cancel")
        self.btn_save.setText("Enregistrer la Séance" if is_fr else "Save Session")

        # Statuts avec mapping standardisé
        current_data = self.combo_status.currentData()
        self.combo_status.clear()
        if is_fr:
            self.combo_status.addItem("Planifiée", "Planifiée")
            self.combo_status.addItem("Exécutée", "Exécutée")
            self.combo_status.addItem("Non Exécutée", "Non Exécutée")
        else:
            self.combo_status.addItem("Scheduled", "Planifiée")
            self.combo_status.addItem("Completed", "Exécutée")
            self.combo_status.addItem("Cancelled", "Non Exécutée")

        if current_data:
            idx = self.combo_status.findData(current_data)
            if idx >= 0:
                self.combo_status.setCurrentIndex(idx)

    def load_athletes_combo(self):
        """Charge la liste déroulante des athlètes enregistrés en base."""
        try:
            athletes = get_all_athletes(self.db_path)
            self.combo_athlete.clear()

            is_fr = i18n.current_lang == "FR"
            if not athletes:
                self.combo_athlete.addItem("⚠️ Aucun athlète enregistré" if is_fr else "⚠️ No athletes found", None)
                return

            for ath in athletes:
                label = f"{ath['first_name']} {ath['last_name']} ({ath.get('sport') or 'Général'})"
                self.combo_athlete.addItem(label, ath["id"])
        except Exception as e:
            print(f"[SessionDialog] Erreur chargement athlètes : {e}")

    def load_session_data(self):
        """Charge les informations existantes pour l'édition."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("""
                SELECT title, athlete_id, session_date, duration, status 
                FROM sessions WHERE id = ?;
            """, (self.session_id,))
            row = cursor.fetchone()
            conn.close()

            if row:
                self.txt_title.setText(row[0] or "")
                
                # Athlète
                idx = self.combo_athlete.findData(row[1])
                if idx >= 0:
                    self.combo_athlete.setCurrentIndex(idx)

                # Date & Heure
                if row[2]:
                    dt_str = str(row[2])
                    dt = QDateTime.fromString(dt_str, "yyyy-MM-dd HH:mm")
                    if not dt.isValid():
                        dt = QDateTime.fromString(dt_str, "yyyy-MM-dd")
                    
                    if dt.isValid():
                        self.date_session.setDate(dt.date())
                        if " " in dt_str:
                            self.time_session.setTime(dt.time())

                # Durée
                if row[3]:
                    try:
                        dur_val = int(str(row[3]).replace("min", "").strip())
                        idx_dur = self.combo_duration.findData(dur_val)
                        if idx_dur >= 0:
                            self.combo_duration.setCurrentIndex(idx_dur)
                    except ValueError:
                        pass

                # Statut
                if row[4]:
                    raw_st = str(row[4]).strip()
                    # Mapping si stocké en anglais
                    map_st = {
                        "Scheduled": "Planifiée",
                        "Completed": "Exécutée",
                        "Cancelled": "Non Exécutée"
                    }
                    st_key = map_st.get(raw_st, raw_st)
                    idx_st = self.combo_status.findData(st_key)
                    if idx_st >= 0:
                        self.combo_status.setCurrentIndex(idx_st)

        except Exception as e:
            print(f"[SessionDialog] Erreur chargement séance : {e}")

    def save_session(self):
        title = self.txt_title.text().strip()
        athlete_id = self.combo_athlete.currentData()
        
        # Concaténation de la date et heure au format ISO yyyy-MM-dd HH:mm
        date_str = self.date_session.date().toString("yyyy-MM-dd")
        time_str = self.time_session.time().toString("HH:mm")
        session_datetime_str = f"{date_str} {time_str}"

        duration = self.combo_duration.currentData() or 60
        status = self.combo_status.currentData() or "Planifiée"

        is_fr = i18n.current_lang == "FR"

        if not title:
            QMessageBox.warning(
                self, 
                "Validation" if is_fr else "Validation",
                "Le titre de la séance est obligatoire." if is_fr else "Session title is required."
            )
            return

        if not athlete_id:
            QMessageBox.warning(
                self, 
                "Validation" if is_fr else "Validation",
                "Veuillez sélectionner un athlète." if is_fr else "Please select an athlete."
            )
            return

        # Nom de l'athlète sans le sport
        combo_text = self.combo_athlete.currentText()
        athlete_name = combo_text.split(" (")[0].strip() if " (" in combo_text else combo_text

        if self.session_id:
            success = update_session(
                session_id=self.session_id,
                title=title,
                athlete_id=athlete_id,
                athlete_name=athlete_name,
                session_date=session_datetime_str,
                duration=duration,
                status=status,
                db_path=self.db_path
            )
        else:
            success = add_session(
                title=title,
                athlete_id=athlete_id,
                athlete_name=athlete_name,
                session_date=session_datetime_str,
                duration=duration,
                status=status,
                db_path=self.db_path
            )

        if success:
            self.accept()
        else:
            QMessageBox.critical(
                self,
                "Erreur" if is_fr else "Error",
                "Impossible d'enregistrer la séance." if is_fr else "Could not save session."
            )