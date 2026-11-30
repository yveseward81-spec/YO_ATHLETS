# app/ui/views/settings_view.py
import sqlite3
import os
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, 
    QFrame, QLineEdit, QComboBox, QFormLayout, QMessageBox,
    QTabWidget, QCheckBox, QSizePolicy
)
from PySide6.QtCore import Qt
from app.core.i18n import i18n
from app.ui.theme import Theme


class SettingsView(QWidget):
    """Vue de configuration et paramètres de l'application YO ATHLETS avec support multilingue et persistance SQLite."""

    def __init__(self, db_path: str = None, parent=None):
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        
        if db_path and os.path.exists(db_path):
            self.db_path = db_path
        else:
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
            self.db_path = os.path.join(base_dir, "database", "yo_athlets.db")

        self._ensure_settings_table()
        self.init_ui()
        self._load_saved_settings()

        i18n.language_changed.connect(self.retranslate_ui)
        self.retranslate_ui()

    def _ensure_settings_table(self):
        try:
            os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS settings (
                        key TEXT PRIMARY KEY,
                        value TEXT
                    );
                """)
                conn.commit()
        except Exception as e:
            print(f"[Settings] Erreur d'initialisation BDD : {e}")

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(16)

        # Header Title
        header_card = QFrame()
        header_card.setStyleSheet(f"background-color: {Theme.SURFACE}; border-radius: 16px; border: 1px solid {Theme.BORDER};")
        header_lyt = QHBoxLayout(header_card)
        header_lyt.setContentsMargins(20, 16, 20, 16)

        self.lbl_title = QLabel()
        self.lbl_title.setStyleSheet(f"font-size: 18px; font-weight: 800; color: {Theme.SECONDARY};")

        header_lyt.addWidget(self.lbl_title)
        header_lyt.addStretch()

        main_layout.addWidget(header_card)

        # Content Card with Tabs
        content_card = QFrame()
        content_card.setStyleSheet(f"background-color: {Theme.SURFACE}; border-radius: 16px; border: 1px solid {Theme.BORDER};")
        content_lyt = QVBoxLayout(content_card)
        content_lyt.setContentsMargins(20, 20, 20, 20)

        self.tabs = QTabWidget()
        self.tabs.setStyleSheet(f"""
            QTabWidget::pane {{ border: none; }}
            QTabBar::tab {{
                background: {Theme.BACKGROUND}; color: {Theme.TEXT_MUTED}; font-weight: 600;
                padding: 10px 20px; border-top-left-radius: 8px; border-top-right-radius: 8px;
            }}
            QTabBar::tab:selected {{ background: {Theme.PRIMARY}; color: {Theme.BACKGROUND}; font-weight: 700; }}
        """)

        # Tab 1: General Settings
        gen_widget = QWidget()
        gen_layout = QVBoxLayout(gen_widget)
        gen_layout.setContentsMargins(10, 20, 10, 10)
        gen_layout.setSpacing(16)

        gen_form = QFormLayout()
        gen_form.setSpacing(14)

        self.lbl_org_name = QLabel()
        self.txt_club_name = QLineEdit("YO ATHLETS Performance Center")

        self.lbl_units = QLabel()
        self.combo_units = QComboBox()
        self.combo_units.addItems(["Metric (kg, km, cm)", "Imperial (lbs, miles, in)"])

        self.lbl_lang = QLabel()
        self.combo_lang = QComboBox()
        self.combo_lang.addItem("Français", "FR")
        self.combo_lang.addItem("English", "EN")

        self.combo_lang.blockSignals(True)
        current_idx = 0 if getattr(i18n, "current_lang", "FR") == "FR" else 1
        self.combo_lang.setCurrentIndex(current_idx)
        self.combo_lang.blockSignals(False)

        self.combo_lang.currentIndexChanged.connect(self._on_language_changed)

        gen_form.addRow(self.lbl_org_name, self.txt_club_name)
        gen_form.addRow(self.lbl_units, self.combo_units)
        gen_form.addRow(self.lbl_lang, self.combo_lang)

        gen_layout.addLayout(gen_form)
        gen_layout.addStretch()

        # Tab 2: Notifications & Security
        notif_widget = QWidget()
        notif_layout = QVBoxLayout(notif_widget)
        notif_layout.setContentsMargins(10, 20, 10, 10)
        notif_layout.setSpacing(12)

        self.chk_email = QCheckBox()
        self.chk_email.setChecked(True)
        self.chk_email.setStyleSheet(f"font-size: 13px; color: {Theme.TEXT_MAIN}; background: transparent;")

        self.chk_auto_backup = QCheckBox()
        self.chk_auto_backup.setChecked(True)
        self.chk_auto_backup.setStyleSheet(f"font-size: 13px; color: {Theme.TEXT_MAIN}; background: transparent;")

        notif_layout.addWidget(self.chk_email)
        notif_layout.addWidget(self.chk_auto_backup)
        notif_layout.addStretch()

        self.tabs.addTab(gen_widget, "")
        self.tabs.addTab(notif_widget, "")

        content_lyt.addWidget(self.tabs)

        # Save Button Footer
        self.btn_save = QPushButton()
        self.btn_save.setFixedWidth(160)
        self.btn_save.setCursor(Qt.PointingHandCursor)
        self.btn_save.setStyleSheet(f"""
            QPushButton {{
                background-color: {Theme.PRIMARY}; color: {Theme.BACKGROUND}; font-weight: 700;
                border-radius: 8px; padding: 10px; border: none; font-size: 13px;
            }}
            QPushButton:hover {{ background-color: {Theme.PRIMARY_HOVER}; }}
        """)
        self.btn_save.clicked.connect(self._save_settings)

        content_lyt.addWidget(self.btn_save, alignment=Qt.AlignRight)
        main_layout.addWidget(content_card, stretch=1)

    def _on_language_changed(self, index: int):
        lang_code = self.combo_lang.currentData()
        if lang_code:
            i18n.set_language(lang_code)

    def retranslate_ui(self):
        self.lbl_title.setText(i18n.t("settings_view_title"))
        self.lbl_org_name.setText(i18n.t("org_name_label"))
        self.lbl_units.setText(i18n.t("unit_system_label"))
        self.lbl_lang.setText(i18n.t("default_lang_label"))

        self.chk_email.setText(i18n.t("email_alerts_chk"))
        self.chk_auto_backup.setText(i18n.t("auto_backup_chk"))

        self.tabs.setTabText(0, i18n.t("tab_general"))
        self.tabs.setTabText(1, i18n.t("tab_notifications"))

        self.btn_save.setText(i18n.t("save_settings_btn"))

        self.combo_lang.blockSignals(True)
        target_idx = 0 if i18n.current_lang == "FR" else 1
        if self.combo_lang.currentIndex() != target_idx:
            self.combo_lang.setCurrentIndex(target_idx)
        self.combo_lang.blockSignals(False)

    def _load_saved_settings(self):
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT key, value FROM settings;")
                settings = dict(cursor.fetchall())

                if "org_name" in settings:
                    self.txt_club_name.setText(settings["org_name"])
                if "units" in settings:
                    self.combo_units.setCurrentText(settings["units"])
                if "email_alerts" in settings:
                    self.chk_email.setChecked(settings["email_alerts"] == "1")
                if "auto_backup" in settings:
                    self.chk_auto_backup.setChecked(settings["auto_backup"] == "1")
        except Exception as e:
            print(f"[Settings] Erreur de chargement des paramètres : {e}")

    def _save_settings(self):
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.executemany("""
                    INSERT INTO settings (key, value) VALUES (?, ?)
                    ON CONFLICT(key) DO UPDATE SET value=excluded.value;
                """, [
                    ("org_name", self.txt_club_name.text().strip()),
                    ("units", self.combo_units.currentText()),
                    ("email_alerts", "1" if self.chk_email.isChecked() else "0"),
                    ("auto_backup", "1" if self.chk_auto_backup.isChecked() else "0"),
                ])
                conn.commit()

            QMessageBox.information(
                self, 
                i18n.t("settings_success_title"), 
                i18n.t("settings_success_msg")
            )
        except Exception as e:
            QMessageBox.critical(
                self, 
                i18n.t("settings_error_title"), 
                i18n.t("settings_error_msg", e=str(e))
            )