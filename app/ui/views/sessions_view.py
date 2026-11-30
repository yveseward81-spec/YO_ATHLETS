# app/ui/views/sessions_view.py
import os
import sqlite3
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox, QFrame, QHBoxLayout, QHeaderView, QLabel, 
    QLineEdit, QMessageBox, QPushButton, QSizePolicy, 
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget
)
from app.core.database import delete_session, get_all_sessions, update_session_status
from app.core.i18n import i18n
from app.ui.dialogs.session_dialog import SessionDialog
from app.ui.theme import Theme


class SessionsView(QWidget):
    """Vue de gestion et de planification des séances d'entraînement."""

    def __init__(self, db_path: str = None, parent=None):
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.MinimumExpanding)

        if db_path:
            self.db_path = db_path
        else:
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
            self.db_path = os.path.join(base_dir, "database", "yo_athlets.db")

        self.all_sessions_cache = []

        self.setup_ui()
        self.load_sessions()

        i18n.language_changed.connect(self.retranslate_ui)
        self.retranslate_ui()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(16)

        # 1. En-tête Principal
        header_card = QFrame()
        header_card.setStyleSheet(f"QFrame {{ background-color: {Theme.SURFACE}; border-radius: 12px; border: 1px solid {Theme.BORDER}; }}")
        header_lyt = QHBoxLayout(header_card)
        header_lyt.setContentsMargins(20, 16, 20, 16)

        self.lbl_title = QLabel()
        self.lbl_title.setStyleSheet(f"font-size: 20px; font-weight: 800; color: {Theme.SECONDARY}; border: none;")

        self.btn_add_session = QPushButton()
        self.btn_add_session.setStyleSheet(f"""
            QPushButton {{
                background-color: {Theme.PRIMARY}; color: #0A0F1D; font-weight: 800;
                padding: 10px 20px; border-radius: 8px; border: none; font-size: 13px;
            }}
            QPushButton:hover {{ background-color: {Theme.PRIMARY_HOVER}; }}
        """)
        self.btn_add_session.setCursor(Qt.PointingHandCursor)
        self.btn_add_session.clicked.connect(self.open_add_dialog)

        header_lyt.addWidget(self.lbl_title)
        header_lyt.addStretch()
        header_lyt.addWidget(self.btn_add_session)
        main_layout.addWidget(header_card)

        # 2. Cartes KPI rapides
        self.kpi_layout = QHBoxLayout()
        self.kpi_layout.setSpacing(12)

        self.kpi_total = self._create_kpi_card("Total Séances", "0", Theme.PRIMARY)
        self.kpi_planned = self._create_kpi_card("Planifiées", "0", Theme.WARNING)
        self.kpi_executed = self._create_kpi_card("Exécutées", "0", Theme.SUCCESS)
        self.kpi_cancelled = self._create_kpi_card("Non Exécutées", "0", Theme.ACCENT_RED)

        self.kpi_layout.addWidget(self.kpi_total)
        self.kpi_layout.addWidget(self.kpi_planned)
        self.kpi_layout.addWidget(self.kpi_executed)
        self.kpi_layout.addWidget(self.kpi_cancelled)
        main_layout.addLayout(self.kpi_layout)

        # 3. Barre de recherche et filtres
        filter_card = QFrame()
        filter_card.setStyleSheet(f"QFrame {{ background-color: {Theme.SURFACE}; border-radius: 10px; border: 1px solid {Theme.BORDER}; }}")
        filter_lyt = QHBoxLayout(filter_card)
        filter_lyt.setContentsMargins(12, 10, 12, 10)
        filter_lyt.setSpacing(12)

        self.search_bar = QLineEdit()
        self.search_bar.setStyleSheet(f"""
            QLineEdit {{
                background-color: {Theme.BACKGROUND}; border: 1px solid {Theme.BORDER}; 
                border-radius: 8px; padding: 8px 14px; font-size: 13px; color: {Theme.TEXT_MAIN};
            }}
            QLineEdit:focus {{ border: 1px solid {Theme.PRIMARY}; }}
        """)
        self.search_bar.textChanged.connect(self.apply_filters)

        self.combo_status_filter = QComboBox()
        self.combo_status_filter.setStyleSheet(f"""
            QComboBox {{
                background-color: {Theme.BACKGROUND}; border: 1px solid {Theme.BORDER}; 
                border-radius: 8px; padding: 8px 14px; font-size: 13px; color: {Theme.TEXT_MAIN}; min-width: 160px;
            }}
            QComboBox:focus {{ border: 1px solid {Theme.PRIMARY}; }}
        """)
        self.combo_status_filter.currentIndexChanged.connect(self.apply_filters)

        filter_lyt.addWidget(self.search_bar, stretch=1)
        filter_lyt.addWidget(self.combo_status_filter)
        main_layout.addWidget(filter_card)

        # 4. Tableau des Séances - Métriques optimisées anti-débordement
        table_card = QFrame()
        table_card.setStyleSheet(f"QFrame {{ background-color: {Theme.SURFACE}; border-radius: 12px; border: 1px solid {Theme.BORDER}; }}")
        table_lyt = QVBoxLayout(table_card)
        table_lyt.setContentsMargins(16, 16, 16, 16)

        self.table_sessions = QTableWidget()
        self.table_sessions.setColumnCount(7)

        header = self.table_sessions.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents) # ID
        header.setSectionResizeMode(1, QHeaderView.Stretch)            # Titre de la Séance (Élastique)
        header.setSectionResizeMode(2, QHeaderView.Fixed)              # Athlète (Fixe réduit)
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents) # Date & Heure
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents) # Durée
        header.setSectionResizeMode(5, QHeaderView.Fixed)              # Statut (Fixe élargi)
        header.setSectionResizeMode(6, QHeaderView.Fixed)              # Actions (Fixe pour tous les boutons)
        
        self.table_sessions.setColumnWidth(2, 120)  # Athlète
        self.table_sessions.setColumnWidth(5, 150)  # Statut (Élargi pour loger parfaitement "Non Exécutée")
        self.table_sessions.setColumnWidth(6, 290)  # Actions

        self.table_sessions.verticalHeader().setDefaultSectionSize(58)
        self.table_sessions.verticalHeader().setVisible(False)
        self.table_sessions.setFocusPolicy(Qt.NoFocus)
        self.table_sessions.setStyleSheet(f"""
            QTableWidget {{ 
                background-color: transparent; border: none; gridline-color: {Theme.BORDER}; 
                font-size: 13px; color: {Theme.TEXT_MAIN}; 
            }}
            QHeaderView::section {{ 
                background-color: {Theme.BACKGROUND}; color: {Theme.TEXT_MUTED}; 
                font-weight: 700; border: none; padding: 10px 16px; 
            }}
            QTableWidget::item {{ 
                padding: 8px 12px; color: {Theme.TEXT_MAIN}; border-bottom: 1px solid {Theme.BORDER};
            }}
            QTableWidget::item:selected {{
                background-color: rgba(0, 240, 255, 0.1); color: {Theme.PRIMARY};
            }}
        """)
        self.table_sessions.cellDoubleClicked.connect(self.on_row_double_clicked)

        table_lyt.addWidget(self.table_sessions)
        main_layout.addWidget(table_card, stretch=1)

    def _create_kpi_card(self, title: str, value: str, accent_color: str) -> QFrame:
        card = QFrame()
        card.setStyleSheet(f"""
            QFrame {{
                background-color: {Theme.SURFACE}; border: 1px solid {Theme.BORDER};
                border-radius: 10px; border-top: 3px solid {accent_color};
            }}
        """)
        lyt = QVBoxLayout(card)
        lyt.setContentsMargins(14, 12, 14, 12)
        lyt.setSpacing(4)

        lbl_t = QLabel(title)
        lbl_t.setObjectName("kpi_title")
        lbl_t.setStyleSheet(f"color: {Theme.TEXT_MUTED}; font-size: 11px; font-weight: 600; border: none;")

        lbl_v = QLabel(value)
        lbl_v.setObjectName("kpi_value")
        lbl_v.setStyleSheet(f"color: {Theme.TEXT_MAIN}; font-size: 20px; font-weight: 800; border: none;")

        lyt.addWidget(lbl_t)
        lyt.addWidget(lbl_v)
        return card

    def retranslate_ui(self):
        is_fr = i18n.current_lang == "FR"

        self.lbl_title.setText("⚡ Planification & Suivi des Séances" if is_fr else "⚡ Sessions Scheduling & Tracking")
        self.btn_add_session.setText("+ Planifier une Séance" if is_fr else "+ Schedule Session")
        self.search_bar.setPlaceholderText("🔍 Filtrer par titre ou athlète..." if is_fr else "🔍 Filter by title or athlete...")

        self.kpi_total.findChild(QLabel, "kpi_title").setText("Total Séances" if is_fr else "Total Sessions")
        self.kpi_planned.findChild(QLabel, "kpi_title").setText("Planifiées" if is_fr else "Scheduled")
        self.kpi_executed.findChild(QLabel, "kpi_title").setText("Exécutées" if is_fr else "Completed")
        self.kpi_cancelled.findChild(QLabel, "kpi_title").setText("Non Exécutées" if is_fr else "Cancelled")

        current_data = self.combo_status_filter.currentData()
        self.combo_status_filter.blockSignals(True)
        self.combo_status_filter.clear()
        if is_fr:
            self.combo_status_filter.addItem("Tous les statuts", "ALL")
            self.combo_status_filter.addItem("Planifiées", "Planifiée")
            self.combo_status_filter.addItem("Exécutées", "Exécutée")
            self.combo_status_filter.addItem("Non Exécutées", "Non Exécutée")
        else:
            self.combo_status_filter.addItem("All Statuses", "ALL")
            self.combo_status_filter.addItem("Scheduled", "Planifiée")
            self.combo_status_filter.addItem("Completed", "Exécutée")
            self.combo_status_filter.addItem("Cancelled", "Non Exécutée")

        if current_data:
            idx = self.combo_status_filter.findData(current_data)
            if idx >= 0:
                self.combo_status_filter.setCurrentIndex(idx)
        self.combo_status_filter.blockSignals(False)

        headers = (
            ["ID", "Titre de la Séance", "Athlète", "Date & Heure", "Durée", "Statut", "Actions"]
            if is_fr else
            ["ID", "Session Title", "Athlete", "Date & Time", "Duration", "Status", "Actions"]
        )
        self.table_sessions.setHorizontalHeaderLabels(headers)
        self.load_sessions()

    def _create_status_badge(self, status: str) -> QWidget:
        is_fr = i18n.current_lang == "FR"
        raw = str(status).strip()

        if raw in ("Planifiée", "Scheduled"):
            bg, border, text_col = "#3B2A0A", "#B45309", Theme.WARNING
            lbl_txt = "Planifiée" if is_fr else "Scheduled"
        elif raw in ("Exécutée", "Terminée", "Completed", "Executed"):
            bg, border, text_col = "#064E3B", "#059669", Theme.SUCCESS
            lbl_txt = "Exécutée" if is_fr else "Completed"
        elif raw in ("Non Exécutée", "Annulée", "Cancelled", "Not Executed"):
            bg, border, text_col = "#38081A", "#9F1239", Theme.ACCENT_RED
            lbl_txt = "Non Exécutée" if is_fr else "Cancelled"
        else:
            bg, border, text_col = Theme.BACKGROUND, Theme.BORDER, Theme.TEXT_MUTED
            lbl_txt = raw

        lbl = QLabel(lbl_txt)
        lbl.setAlignment(Qt.AlignCenter)
        lbl.setMinimumWidth(115)  # Ajusté pour éviter la coupure du texte "Non Exécutée"
        lbl.setStyleSheet(f"""
            QLabel {{
                background-color: {bg}; 
                color: {text_col}; 
                font-weight: 800; 
                font-size: 11px;
                border-radius: 10px; 
                border: 1px solid {border}; 
                padding: 4px 6px;
            }}
        """)

        container = QWidget()
        container.setStyleSheet("background: transparent; border: none;")
        lay = QHBoxLayout(container)
        lay.setContentsMargins(2, 0, 2, 0)
        lay.setAlignment(Qt.AlignCenter)
        lay.addWidget(lbl)
        return container

    def load_sessions(self):
        self.all_sessions_cache = get_all_sessions(self.db_path)
        self._update_kpi_counters(self.all_sessions_cache)
        self.apply_filters()

    def _update_kpi_counters(self, sessions: list):
        total = len(sessions)
        planned = sum(1 for s in sessions if str(s.get("status")) in ("Planifiée", "Scheduled"))
        executed = sum(1 for s in sessions if str(s.get("status")) in ("Exécutée", "Terminée", "Completed", "Executed"))
        cancelled = sum(1 for s in sessions if str(s.get("status")) in ("Non Exécutée", "Annulée", "Cancelled", "Not Executed"))

        self.kpi_total.findChild(QLabel, "kpi_value").setText(str(total))
        self.kpi_planned.findChild(QLabel, "kpi_value").setText(str(planned))
        self.kpi_executed.findChild(QLabel, "kpi_value").setText(str(executed))
        self.kpi_cancelled.findChild(QLabel, "kpi_value").setText(str(cancelled))

    def apply_filters(self):
        query = self.search_bar.text().strip().lower()
        selected_status = self.combo_status_filter.currentData() or "ALL"

        filtered = []
        for s in self.all_sessions_cache:
            st = str(s.get("status", ""))
            if selected_status != "ALL":
                if selected_status == "Planifiée" and st not in ("Planifiée", "Scheduled"):
                    continue
                elif selected_status == "Exécutée" and st not in ("Exécutée", "Terminée", "Completed", "Executed"):
                    continue
                elif selected_status == "Non Exécutée" and st not in ("Non Exécutée", "Annulée", "Cancelled", "Not Executed"):
                    continue

            title = str(s.get("title", "")).lower()
            athlete = str(s.get("athlete_display", "")).lower()
            if query and query not in title and query not in athlete:
                continue

            filtered.append(s)

        self._render_table(filtered)

    def _render_table(self, sessions: list):
        is_fr = i18n.current_lang == "FR"
        self.table_sessions.setRowCount(0)

        for row_idx, s in enumerate(sessions):
            self.table_sessions.insertRow(row_idx)
            s_id = s.get("id")

            item_id = QTableWidgetItem(f"#{s_id}")
            item_id.setTextAlignment(Qt.AlignCenter)
            item_id.setForeground(Qt.gray)
            self.table_sessions.setItem(row_idx, 0, item_id)

            item_title = QTableWidgetItem(str(s.get("title") or ""))
            font_title = item_title.font()
            font_title.setBold(True)
            item_title.setFont(font_title)
            self.table_sessions.setItem(row_idx, 1, item_title)

            item_ath = QTableWidgetItem(str(s.get("athlete_display") or "-"))
            self.table_sessions.setItem(row_idx, 2, item_ath)

            item_date = QTableWidgetItem(str(s.get("session_date") or "-"))
            item_date.setTextAlignment(Qt.AlignCenter)
            self.table_sessions.setItem(row_idx, 3, item_date)

            dur = s.get("duration") or 0
            item_dur = QTableWidgetItem(f"{dur} min")
            item_dur.setTextAlignment(Qt.AlignCenter)
            self.table_sessions.setItem(row_idx, 4, item_dur)

            self.table_sessions.setCellWidget(row_idx, 5, self._create_status_badge(s.get("status")))

            # Barre d'actions harmonisée avec boutons texte et boutons icônes compacts (✍️ et 🗑️)
            action_widget = QWidget()
            action_widget.setStyleSheet("background: transparent; border: none;")
            action_layout = QHBoxLayout(action_widget)
            action_layout.setContentsMargins(4, 2, 4, 2)
            action_layout.setSpacing(6)
            action_layout.setAlignment(Qt.AlignCenter)

            btn_style_base = f"""
                QPushButton {{
                    font-weight: 700;
                    font-size: 11px;
                    border-radius: 6px;
                    padding: 4px;
                }}
            """

            # 1. Bouton Exécuter
            btn_done = QPushButton("Exécuter" if is_fr else "Run")
            btn_done.setCursor(Qt.PointingHandCursor)
            btn_done.setFixedWidth(75)
            btn_done.setFixedHeight(32)
            btn_done.setStyleSheet(btn_style_base + f"""
                QPushButton {{
                    background-color: #064E3B; border: 1px solid #059669; color: {Theme.SUCCESS};
                }}
                QPushButton:hover {{ background-color: #047857; color: #FFFFFF; }}
            """)
            btn_done.clicked.connect(lambda checked=False, sid=s_id: self.change_status(sid, "Exécutée"))

            # 2. Bouton Annuler / Miss
            btn_missed = QPushButton("Annuler" if is_fr else "Miss")
            btn_missed.setCursor(Qt.PointingHandCursor)
            btn_missed.setFixedWidth(75)
            btn_missed.setFixedHeight(32)
            btn_missed.setStyleSheet(btn_style_base + f"""
                QPushButton {{
                    background-color: #38081A; border: 1px solid #9F1239; color: {Theme.ACCENT_RED};
                }}
                QPushButton:hover {{ background-color: #4C0519; color: #FFFFFF; }}
            """)
            btn_missed.clicked.connect(lambda checked=False, sid=s_id: self.change_status(sid, "Non Exécutée"))

            # 3. Bouton Icône Éditer ✍️
            btn_edit = QPushButton("✍️")
            btn_edit.setCursor(Qt.PointingHandCursor)
            btn_edit.setFixedWidth(36)
            btn_edit.setFixedHeight(32)
            btn_edit.setToolTip("Éditer la séance" if is_fr else "Edit Session")
            btn_edit.setStyleSheet(btn_style_base + f"""
                QPushButton {{
                    background-color: {Theme.BACKGROUND}; border: 1px solid {Theme.BORDER}; color: {Theme.PRIMARY};
                    font-size: 13px;
                }}
                QPushButton:hover {{ background-color: {Theme.SURFACE}; border-color: {Theme.PRIMARY}; }}
            """)
            btn_edit.clicked.connect(lambda checked=False, sid=s_id: self.open_edit_dialog(sid))

            # 4. Bouton Icône Corbeille 🗑️
            btn_delete = QPushButton("🗑️")
            btn_delete.setCursor(Qt.PointingHandCursor)
            btn_delete.setFixedWidth(36)
            btn_delete.setFixedHeight(32)
            btn_delete.setToolTip("Supprimer la séance" if is_fr else "Delete Session")
            btn_delete.setStyleSheet(btn_style_base + f"""
                QPushButton {{
                    background-color: #38081A; border: 1px solid #9F1239; color: {Theme.ACCENT_RED};
                    font-size: 13px;
                }}
                QPushButton:hover {{ background-color: {Theme.ACCENT_RED}; color: #FFFFFF; }}
            """)
            btn_delete.clicked.connect(lambda checked=False, sid=s_id: self.confirm_delete_session(sid))

            action_layout.addWidget(btn_done)
            action_layout.addWidget(btn_missed)
            action_layout.addWidget(btn_edit)
            action_layout.addWidget(btn_delete)

            old_widget = self.table_sessions.cellWidget(row_idx, 6)
            if old_widget:
                old_widget.setParent(None)
                old_widget.deleteLater()

            self.table_sessions.setCellWidget(row_idx, 6, action_widget)

    def change_status(self, session_id: int, new_status: str):
        if update_session_status(session_id, new_status, self.db_path):
            self.load_sessions()

    def open_add_dialog(self):
        dialog = SessionDialog(db_path=self.db_path, parent=self)
        if dialog.exec():
            self.load_sessions()

    def open_edit_dialog(self, session_id: int):
        dialog = SessionDialog(db_path=self.db_path, session_id=session_id, parent=self)
        if dialog.exec():
            self.load_sessions()

    def on_row_double_clicked(self, row, col):
        item_id = self.table_sessions.item(row, 0)
        if item_id:
            try:
                sid = int(item_id.text().replace("#", "").strip())
                self.open_edit_dialog(sid)
            except ValueError:
                pass

    def confirm_delete_session(self, session_id: int):
        """Affiche une boîte de dialogue de confirmation stylisée et exécute la suppression de la séance."""
        is_fr = getattr(i18n, "current_lang", "FR") == "FR"
        
        msg_box = QMessageBox(self)
        msg_box.setWindowTitle("Confirmation de suppression" if is_fr else "Delete Confirmation")
        msg_box.setText(f"Voulez-vous vraiment supprimer la séance #{session_id} ?" if is_fr else f"Are you sure you want to delete session #{session_id}?")
        msg_box.setIcon(QMessageBox.Question)

        btn_yes = msg_box.addButton("Oui" if is_fr else "Yes", QMessageBox.YesRole)
        btn_no = msg_box.addButton("Non" if is_fr else "No", QMessageBox.NoRole)
        msg_box.setDefaultButton(btn_no)

        msg_box.setStyleSheet(f"""
            QMessageBox {{
                background-color: {Theme.SURFACE};
                color: {Theme.TEXT_MAIN};
            }}
            QLabel {{
                color: {Theme.TEXT_MAIN};
                font-size: 13px;
                font-weight: 600;
            }}
            QPushButton {{
                background-color: {Theme.PRIMARY};
                color: {Theme.BACKGROUND};
                font-weight: 700;
                border-radius: 6px;
                padding: 6px 16px;
                min-width: 70px;
                border: none;
            }}
            QPushButton:hover {{
                background-color: {Theme.PRIMARY_HOVER};
            }}
        """)

        msg_box.exec()

        if msg_box.clickedButton() == btn_yes:
            try:
                success = delete_session(session_id, self.db_path)
                if success:
                    self.load_sessions()
                else:
                    QMessageBox.critical(
                        self, 
                        "Erreur BDD" if is_fr else "DB Error", 
                        "Impossible de supprimer la séance en base." if is_fr else "Could not delete session from database."
                    )
            except Exception as e:
                QMessageBox.critical(self, "Erreur BDD", f"Erreur de suppression : {e}")

    def toggle_session_status(self, session_id: int, current_status: str = None):
        is_done = current_status in ("Exécutée", "Terminée", "Completed", "Executed")
        new_st = "Planifiée" if is_done else "Exécutée"
        update_session_status(session_id, new_st, self.db_path)
        self.load_sessions()