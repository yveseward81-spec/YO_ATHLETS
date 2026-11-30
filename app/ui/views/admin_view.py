# app/ui/views/admin_view.py
import os
import sqlite3
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QTableWidget, 
    QTableWidgetItem, QHeaderView, QFrame, QPushButton, QMessageBox, QSizePolicy
)
from PySide6.QtCore import Qt
from app.ui.theme import Theme
from app.core.i18n import i18n

class AdminView(QWidget):
    """Dashboard Administrateur : Gestion système, utilisateurs et abonnements (Monétisation)."""
    def __init__(self, db_path: str = None, parent=None):
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.MinimumExpanding)

        if db_path and os.path.exists(db_path):
            self.db_path = db_path
        else:
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
            self.db_path = os.path.join(base_dir, "database", "yo_athlets.db")

        self.setup_ui()
        self.load_users()

        i18n.language_changed.connect(self.retranslate_ui)
        self.retranslate_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)

        card = QFrame()
        card.setStyleSheet(f"background-color: {Theme.SURFACE}; border-radius: 12px; border: 1px solid {Theme.BORDER}; padding: 20px;")
        c_layout = QVBoxLayout(card)
        c_layout.setSpacing(14)

        self.lbl_title = QLabel("⚡ Administration Système & Abonnements (Monétisation)")
        self.lbl_title.setStyleSheet(f"font-size: 20px; font-weight: 800; color: {Theme.PRIMARY}; border: none;")
        c_layout.addWidget(self.lbl_title)

        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["ID", "Email", "Rôle", "Statut Abonnement"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.SingleSelection)
        self.table.verticalHeader().setVisible(False)
        self.table.setStyleSheet(f"""
            QTableWidget {{
                background-color: transparent;
                color: {Theme.TEXT_MAIN};
                border: none;
                gridline-color: {Theme.BORDER};
            }}
            QHeaderView::section {{
                background-color: {Theme.BACKGROUND};
                color: {Theme.TEXT_MUTED};
                font-weight: 700;
                border: none;
                padding: 10px;
            }}
            QTableWidget::item {{
                padding: 8px;
                border-bottom: 1px solid {Theme.BORDER};
            }}
        """)
        c_layout.addWidget(self.table, stretch=1)

        self.btn_toggle = QPushButton("BASCULER LE STATUT D'ABONNEMENT ACTIF / INACTIF")
        self.btn_toggle.setCursor(Qt.PointingHandCursor)
        self.btn_toggle.setStyleSheet(f"""
            QPushButton {{
                background-color: {Theme.PRIMARY};
                color: {Theme.BACKGROUND};
                font-weight: 800;
                border-radius: 8px;
                padding: 12px;
                border: none;
            }}
            QPushButton:hover {{
                background-color: {Theme.PRIMARY_HOVER};
            }}
        """)
        self.btn_toggle.clicked.connect(self.toggle_subscription)
        c_layout.addWidget(self.btn_toggle)

        layout.addWidget(card, stretch=1)

    def load_users(self):
        if not os.path.exists(self.db_path):
            return
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM users")
            rows = cursor.fetchall()
            conn.close()

            self.table.setRowCount(len(rows))
            for row_idx, row in enumerate(rows):
                user_id = row["id"] if "id" in row.keys() else row[0]
                email = row["email"] if "email" in row.keys() else row[1]
                role = row["role"] if "role" in row.keys() else row[4]
                
                try:
                    sub_status = row["subscription_status"] if "subscription_status" in row.keys() else "active"
                except Exception:
                    sub_status = "active"

                self.table.setItem(row_idx, 0, QTableWidgetItem(str(user_id)))
                self.table.setItem(row_idx, 1, QTableWidgetItem(str(email)))
                self.table.setItem(row_idx, 2, QTableWidgetItem(str(role)))
                self.table.setItem(row_idx, 3, QTableWidgetItem(str(sub_status)))

            if rows:
                self.table.selectRow(0)
        except Exception as e:
            print(f"[AdminView] Erreur de chargement : {e}")

    def toggle_subscription(self):
        selected = self.table.currentRow()
        if selected < 0:
            QMessageBox.warning(self, "Attention", "Veuillez sélectionner un utilisateur dans la table.")
            return
        user_id = self.table.item(selected, 0).text()
        current_status = self.table.item(selected, 3).text()
        new_status = "inactive" if current_status == "active" else "active"

        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            try:
                cursor.execute("UPDATE users SET subscription_status = ? WHERE id = ?", (new_status, user_id))
            except sqlite3.OperationalError:
                cursor.execute("ALTER TABLE users ADD COLUMN subscription_status TEXT DEFAULT 'active'")
                cursor.execute("UPDATE users SET subscription_status = ? WHERE id = ?", (new_status, user_id))
            conn.commit()
            conn.close()

            self.load_users()
            QMessageBox.information(self, "Succès", f"Statut mis à jour : {new_status}")
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Impossible de mettre à jour : {e}")

    def retranslate_ui(self):
        is_fr = getattr(i18n, "current_lang", "FR") == "FR"
        self.lbl_title.setText("⚡ Administration Système & Abonnements (Monétisation)" if is_fr else "⚡ System Administration & Subscriptions (Monetization)")
        self.btn_toggle.setText("BASCULER LE STATUT D'ABONNEMENT ACTIF / INACTIF" if is_fr else "TOGGLE ACTIVE / INACTIVE SUBSCRIPTION STATUS")
        headers = ["ID", "Email", "Rôle", "Statut Abonnement"] if is_fr else ["ID", "Email", "Role", "Subscription Status"]
        self.table.setHorizontalHeaderLabels(headers)
        self.load_users()
