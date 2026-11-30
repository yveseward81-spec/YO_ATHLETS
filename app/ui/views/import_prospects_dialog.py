import os
import csv
import uuid
import sqlite3
from datetime import datetime, timedelta
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, 
    QTableWidget, QTableWidgetItem, QFileDialog, QTextEdit, QLabel, QAbstractItemView, QMessageBox, QHeaderView
)
from PySide6.QtCore import Qt
from app.services.email_service import send_invitation_email


class ImportProspectsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("YO ATHLETS — Importation & Campagne de Prospects")
        self.resize(750, 500)
        self.setStyleSheet("background-color: #1E1E2E; color: #CDD6F4;")

        self.db_path = "database/YO ATHLETS.db"
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        # En-tête
        title = QLabel("📥 Importation de Prospects (Contacts)")
        title.setStyleSheet("font-size: 18px; font-weight: bold; color: #89B4FA;")
        layout.addWidget(title)

        subtitle = QLabel("Sélectionne un fichier CSV (avec colonnes 'nom' et 'email') pour générer, enregistrer et envoyer les invitations.")
        subtitle.setStyleSheet("color: #A6ADC8; font-size: 12px;")
        layout.addWidget(subtitle)

        # Zone d'actions
        actions_layout = QHBoxLayout()

        self.btn_select_file = QPushButton("📁 Choisir un fichier CSV...")
        self.btn_select_file.setStyleSheet("""
            QPushButton {
                background-color: #89B4FA; color: #11111B; font-weight: bold;
                padding: 8px 16px; border-radius: 6px;
            }
            QPushButton:hover { background-color: #B4BEFE; }
        """)
        self.btn_select_file.clicked.connect(self.load_csv_file)
        actions_layout.addWidget(self.btn_select_file)

        self.lbl_file_path = QLabel("")
        self.lbl_file_path.setStyleSheet("color: #A6ADC8; font-style: italic;")
        actions_layout.addWidget(self.lbl_file_path)

        actions_layout.addStretch()

        self.btn_delete_selected = QPushButton("🗑️ Supprimer la sélection")
        self.btn_delete_selected.setStyleSheet("""
            QPushButton {
                background-color: #313244; color: #F38BA8; border: 1px solid #F38BA8;
                font-weight: bold; padding: 6px 12px; border-radius: 6px;
            }
            QPushButton:hover { background-color: #F38BA8; color: #11111B; }
        """)
        self.btn_delete_selected.clicked.connect(self.delete_selected_rows)
        actions_layout.addWidget(self.btn_delete_selected)

        self.btn_clear_all = QPushButton("🧹 Tout vider")
        self.btn_clear_all.setStyleSheet("""
            QPushButton {
                background-color: #313244; color: #FAB387; border: 1px solid #FAB387;
                font-weight: bold; padding: 6px 12px; border-radius: 6px;
            }
            QPushButton:hover { background-color: #FAB387; color: #11111B; }
        """)
        self.btn_clear_all.clicked.connect(self.clear_table)
        actions_layout.addWidget(self.btn_clear_all)

        layout.addLayout(actions_layout)

        # Tableau des prospects
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["Nom Prénom", "E-mail", "Jeton (Token)", "Statut Envoi"])

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)

        self.table.setStyleSheet("""
            QTableWidget {
                background-color: #181825; gridline-color: #313244;
                border: 1px solid #313244; border-radius: 6px;
            }
            QHeaderView::section {
                background-color: #11111B; color: #CDD6F4; font-weight: bold;
                border: 1px solid #313244; padding: 6px;
            }
        """)
        
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.ExtendedSelection)
        layout.addWidget(self.table)

        # Log
        self.log_output = QTextEdit()
        self.log_output.setReadOnly(True)
        self.log_output.setMaximumHeight(120)
        self.log_output.setStyleSheet("""
            QTextEdit {
                background-color: #11111B; color: #A6E3A1; font-family: monospace;
                border: 1px solid #313244; border-radius: 6px; padding: 6px;
            }
        """)
        layout.addWidget(self.log_output)

        # Bouton fermer
        btn_close = QPushButton("Fermer")
        btn_close.setFixedWidth(100)
        btn_close.setStyleSheet("""
            QPushButton {
                background-color: #313244; color: #CDD6F4; padding: 8px; border-radius: 6px;
            }
            QPushButton:hover { background-color: #45475A; }
        """)
        btn_close.clicked.connect(self.accept)

        bottom_layout = QHBoxLayout()
        bottom_layout.addStretch()
        bottom_layout.addWidget(btn_close)
        layout.addLayout(bottom_layout)

    def save_invitation_to_db(self, name: str, email: str, token: str, expires_at: str):
        """Enregistre ou met à jour l'invitation dans SQLite."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO pending_invitations (name, email, token, expires_at, status)
                VALUES (?, ?, ?, ?, 'pending')
                ON CONFLICT(email) DO UPDATE SET
                    token = excluded.token,
                    expires_at = excluded.expires_at,
                    status = 'pending'
            """, (name, email, token, expires_at))
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            self.log_output.append(f"⚠️ Erreur BDD pour {email} : {e}")
            return False

    def load_csv_file(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Sélectionner un fichier CSV", "", "Fichiers CSV (*.csv)")
        if not file_path:
            return

        self.lbl_file_path.setText(os.path.basename(file_path))
        self.table.setRowCount(0)
        self.log_output.clear()

        success_count = 0
        error_count = 0
        mail_sent_count = 0
        expires_at = (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d %H:%M:%S")

        try:
            with open(file_path, mode="r", encoding="utf-8-sig") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    nom = (row.get("nom") or row.get("Nom") or row.get("nom_prenom") or "").strip()
                    email = (row.get("email") or row.get("Email") or row.get("e-mail") or "").strip()

                    if not email:
                        error_count += 1
                        continue

                    token = str(uuid.uuid4())
                    
                    # 1. Sauvegarde SQLite
                    self.save_invitation_to_db(nom, email, token, expires_at)

                    # 2. Envoi E-mail Brevo
                    mail_sent, status_msg = send_invitation_email(email, nom, token)

                    row_idx = self.table.rowCount()
                    self.table.insertRow(row_idx)

                    self.table.setItem(row_idx, 0, QTableWidgetItem(nom))
                    self.table.setItem(row_idx, 1, QTableWidgetItem(email))
                    self.table.setItem(row_idx, 2, QTableWidgetItem(token[:18] + "..."))
                    
                    status_item = QTableWidgetItem("✅ Envoyé & BDD" if mail_sent else "❌ Échec Mail")
                    self.table.setItem(row_idx, 3, status_item)

                    success_count += 1
                    if mail_sent:
                        mail_sent_count += 1

            self.log_output.append("=== Bilan de la campagne ===")
            self.log_output.append(f"📋 Prospects enregistrés en BDD : {success_count}")
            self.log_output.append(f"✉️ E-mails distribués : {mail_sent_count}/{success_count}")
            self.log_output.append(f"❌ Erreurs CSV : {error_count}")

        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Impossible de lire le fichier CSV : {e}")

    def delete_selected_rows(self):
        selected_indexes = self.table.selectionModel().selectedRows()
        if not selected_indexes:
            return
        for index in sorted(selected_indexes, key=lambda x: x.row(), reverse=True):
            self.table.removeRow(index.row())

    def clear_table(self):
        if self.table.rowCount() == 0:
            return
        reply = QMessageBox.question(
            self, "Confirmation", 
            "Voulez-vous vraiment vider le tableau ?",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self.table.setRowCount(0)
            self.log_output.clear()