# app/ui/views/library_view.py
import os
import sqlite3
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
    QPushButton, QFrame, QTableWidget, QTableWidgetItem, 
    QHeaderView, QSizePolicy, QLineEdit, QMessageBox, QInputDialog
)
from app.core.i18n import i18n
from app.ui.theme import Theme
from app.database import delete_exercise


class LibraryView(QWidget):
    """Catalogue des Tendances et Programmes d'entraînement (Bibliothèque d'exercices unifiée)."""

    def __init__(self, db_path: str = None, parent=None):
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.MinimumExpanding)

        if db_path and os.path.exists(db_path):
            self.db_path = db_path
        else:
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
            self.db_path = os.path.join(base_dir, "database", "yo_athlets.db")

        self.setup_ui()
        self.load_exercises()

        i18n.language_changed.connect(self.retranslate_ui)
        self.retranslate_ui()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(16)

        # En-tête de la vue
        header_card = QFrame()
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

        # Bouton d'ajout d'exercice VIP
        self.btn_add_exercise = QPushButton()
        self.btn_add_exercise.setCursor(Qt.PointingHandCursor)
        self.btn_add_exercise.setStyleSheet(f"""
            QPushButton {{
                background-color: {Theme.PRIMARY};
                color: {Theme.BACKGROUND};
                font-weight: 800;
                font-size: 13px;
                padding: 10px 20px;
                border-radius: 8px;
                border: none;
            }}
            QPushButton:hover {{
                background-color: {Theme.PRIMARY_HOVER};
            }}
        """)
        self.btn_add_exercise.clicked.connect(self.open_add_exercise_dialog)
        header_lyt.addWidget(self.btn_add_exercise)

        main_layout.addWidget(header_card)

        # Barre de recherche rapide
        self.search_bar = QLineEdit()
        self.search_bar.setPlaceholderText("Rechercher dans le catalogue..." if i18n.current_lang == "FR" else "Search catalog...")
        self.search_bar.setStyleSheet(f"""
            QLineEdit {{
                background-color: {Theme.SURFACE};
                border: 1px solid {Theme.BORDER};
                border-radius: 8px;
                padding: 10px 14px;
                font-size: 13px;
                color: {Theme.TEXT_MAIN};
            }}
            QLineEdit:focus {{
                border: 1px solid {Theme.PRIMARY};
            }}
        """)
        self.search_bar.textChanged.connect(self.filter_exercises)
        main_layout.addWidget(self.search_bar)

        # Tableau des exercices et tendances VIP
        table_card = QFrame()
        table_card.setStyleSheet(f"background-color: {Theme.SURFACE}; border-radius: 12px; border: 1px solid {Theme.BORDER};")
        table_lyt = QVBoxLayout(table_card)
        table_lyt.setContentsMargins(16, 16, 16, 16)

        self.table_exercises = QTableWidget()
        self.table = self.table_exercises  # Alias de compatibilité
        self.table_exercises.setColumnCount(6)
        
        header = self.table_exercises.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        header.setSectionResizeMode(2, QHeaderView.Fixed)
        header.setSectionResizeMode(3, QHeaderView.Fixed)
        header.setSectionResizeMode(4, QHeaderView.Stretch)
        header.setSectionResizeMode(5, QHeaderView.Fixed)

        self.table_exercises.setColumnWidth(2, 140)
        self.table_exercises.setColumnWidth(3, 130)
        self.table_exercises.setColumnWidth(5, 130)  # Largeur fixe augmentée pour un confort visuel total de la corbeille

        self.table_exercises.verticalHeader().setDefaultSectionSize(60)  # Hauteur de ligne augmentée pour éviter toute coupure
        self.table_exercises.verticalHeader().setVisible(False)
        self.table_exercises.setStyleSheet(f"""
            QTableWidget {{ 
                background-color: transparent; border: none; gridline-color: {Theme.BORDER}; 
                font-size: 13px; color: {Theme.TEXT_MAIN}; 
            }}
            QHeaderView::section {{ 
                background-color: {Theme.BACKGROUND}; color: {Theme.TEXT_MUTED}; 
                font-weight: 700; border: none; padding: 10px; 
            }}
            QTableWidget::item {{ 
                padding: 8px 12px; color: {Theme.TEXT_MAIN}; border-bottom: 1px solid {Theme.BORDER};
            }}
        """)

        table_lyt.addWidget(self.table_exercises)
        main_layout.addWidget(table_card, stretch=1)

    def _get_target_table(self, cursor) -> str:
        """Détermine dynamiquement la table des exercices présente dans la BDD."""
        for table_name in ("exercices", "exercises", "library_exercises"):
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?;", (table_name,))
            if cursor.fetchone():
                return table_name
        return "exercices"

    def load_exercises(self):
        if not os.path.exists(self.db_path):
            return
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            target_table = self._get_target_table(cursor)

            if target_table == "exercises":
                query = "SELECT id, title, target, status, COALESCE(description, '-') FROM exercises ORDER BY title ASC;"
            elif target_table == "library_exercises":
                query = "SELECT id, name, category, COALESCE(muscle_group, 'N/A'), COALESCE(description, '-') FROM library_exercises ORDER BY name ASC;"
            else:
                query = "SELECT id, titre, categorie, 'N/A', COALESCE(description, '-') FROM exercices ORDER BY id DESC;"

            cursor.execute(query)
            rows = cursor.fetchall()
            conn.close()

            is_fr = i18n.current_lang == "FR"
            self.table_exercises.setRowCount(0)
            for row_idx, r in enumerate(rows):
                self.table_exercises.insertRow(row_idx)
                
                item_id = QTableWidgetItem(f"#{r[0]}")
                item_id.setTextAlignment(Qt.AlignCenter)
                self.table_exercises.setItem(row_idx, 0, item_id)
                self.table_exercises.setItem(row_idx, 1, QTableWidgetItem(str(r[1] or "-")))
                self.table_exercises.setItem(row_idx, 2, QTableWidgetItem(str(r[2] or "VIP Général")))
                self.table_exercises.setItem(row_idx, 3, QTableWidgetItem(str(r[3] or "-")))
                self.table_exercises.setItem(row_idx, 4, QTableWidgetItem(str(r[4] or "-")))

                action_widget = QWidget()
                action_widget.setStyleSheet("background: transparent; border: none;")
                action_layout = QHBoxLayout(action_widget)
                action_layout.setContentsMargins(0, 0, 0, 0)
                action_layout.setAlignment(Qt.AlignCenter)

                # Bouton corbeille 🗑️ dimensions confortables et parfaitement visibles sans coupure
                btn_delete = QPushButton("🗑️")
                btn_delete.setCursor(Qt.PointingHandCursor)
                btn_delete.setFixedSize(44, 40)
                btn_delete.setToolTip("Supprimer l'exercice" if is_fr else "Delete Exercise")
                btn_delete.setStyleSheet(f"""
                    QPushButton {{
                        background-color: #38081A;
                        border: 1px solid #9F1239;
                        color: {Theme.ACCENT_RED};
                        font-size: 16px;
                        border-radius: 8px;
                        font-weight: 700;
                    }}
                    QPushButton:hover {{
                        background-color: {Theme.ACCENT_RED};
                        color: #FFFFFF;
                    }}
                """)
                btn_delete.clicked.connect(lambda checked=False, ex_id=r[0]: self.delete_exercise_by_id(ex_id))
                action_layout.addWidget(btn_delete)

                self.table_exercises.setCellWidget(row_idx, 5, action_widget)

        except Exception as e:
            print(f"[LibraryView] Erreur chargement : {e}")

    def filter_exercises(self, query: str):
        query = query.lower()
        for row in range(self.table_exercises.rowCount()):
            match = False
            for col in range(self.table_exercises.columnCount() - 1):
                item = self.table_exercises.item(row, col)
                if item and query in item.text().lower():
                    match = True
                    break
            self.table_exercises.setRowHidden(row, not match)

    def open_add_exercise_dialog(self):
        is_fr = i18n.current_lang == "FR"
        title_prompt = "Nom de l'exercice ou tendance :" if is_fr else "Exercise name or trend:"
        name, ok1 = QInputDialog.getText(self, "Catalogue VIP" if is_fr else "VIP Catalog", title_prompt)
        if not ok1 or not name.strip():
            return

        cat_prompt = "Catégorie (ex: Force, Mobilité, Puissance) :" if is_fr else "Category (e.g., Strength, Mobility, Power):"
        category, ok2 = QInputDialog.getText(self, "Catalogue VIP" if is_fr else "VIP Catalog", cat_prompt)
        if not ok2:
            category = "VIP Général"

        desc_prompt = "Description / Protocole d'exécution :" if is_fr else "Description / Protocol:"
        description, ok3 = QInputDialog.getText(self, "Catalogue VIP" if is_fr else "VIP Catalog", desc_prompt)
        if not ok3:
            description = ""

        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            target_table = self._get_target_table(cursor)

            if target_table == "exercises":
                cursor.execute("INSERT INTO exercises (title, target, description) VALUES (?, ?, ?);", 
                               (name.strip(), category.strip(), description.strip()))
            elif target_table == "library_exercises":
                cursor.execute("INSERT INTO library_exercises (name, category, description) VALUES (?, ?, ?);", 
                               (name.strip(), category.strip(), description.strip()))
            else:
                cursor.execute("INSERT INTO exercices (titre, categorie, description) VALUES (?, ?, ?);", 
                               (name.strip(), category.strip(), description.strip()))

            conn.commit()
            conn.close()
            self.load_exercises()
            QMessageBox.information(self, "Succès" if is_fr else "Success", "Élément VIP ajouté avec succès !" if is_fr else "VIP item successfully added!")
        except Exception as e:
            QMessageBox.critical(self, "Erreur" if is_fr else "Error", f"Impossible d'ajouter l'élément : {e}" if is_fr else f"Unable to add item: {e}")

    def delete_selected_exercise(self):
        """Supprime la ligne sélectionnée dans le tableau."""
        selected_rows = self.table.selectionModel().selectedRows()
        is_fr = getattr(i18n, "current_lang", "FR") == "FR"

        if not selected_rows:
            QMessageBox.information(
                self, 
                "Sélection requise" if is_fr else "Selection Required", 
                "Veuillez sélectionner un exercice à supprimer." if is_fr else "Please select an exercise to delete."
            )
            return

        row_idx = selected_rows[0].row()
        exercise_id_item = self.table.item(row_idx, 0)
        if not exercise_id_item:
            return

        try:
            exercise_id = int(exercise_id_item.text().replace("#", ""))
        except ValueError:
            return

        exercise_title = self.table.item(row_idx, 1).text()
        self._confirm_and_delete(exercise_id, exercise_title)

    def delete_exercise_by_id(self, exercise_id: int):
        """Supprime un exercice par son ID via le bouton de la ligne."""
        self._confirm_and_delete(exercise_id)

    def _confirm_and_delete(self, exercise_id: int, title_text: str = None):
        """Méthode centralisée de confirmation avec dialog entièrement stylisé aux couleurs du Theme YO ATHLETES."""
        is_fr = getattr(i18n, "current_lang", "FR") == "FR"

        msg_box = QMessageBox(self)
        msg_box.setWindowTitle("Confirmation" if is_fr else "Confirmation")
        
        if title_text:
            text = f"Voulez-vous vraiment supprimer '{title_text}' ?" if is_fr else f"Are you sure you want to delete '{title_text}'?"
        else:
            text = "Voulez-vous vraiment supprimer cet exercice ?" if is_fr else "Are you sure you want to delete this exercise?"
            
        msg_box.setText(text)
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
                success = delete_exercise(exercise_id, self.db_path)
                if success:
                    self.load_exercises()
                else:
                    QMessageBox.critical(
                        self, 
                        "Erreur BDD" if is_fr else "DB Error", 
                        "Impossible de supprimer l'exercice en base." if is_fr else "Could not delete exercise from database."
                    )
            except Exception as e:
                QMessageBox.critical(self, "Erreur BDD", f"Erreur de suppression : {e}")

    def retranslate_ui(self):
        is_fr = i18n.current_lang == "FR"

        self.lbl_title.setText("Catalogue Tendances VIP" if is_fr else "VIP Trends Catalog")
        self.lbl_subtitle.setText("Bibliothèque d'exercices de pointe et protocoles exclusifs" if is_fr else "Cutting-edge exercise library and exclusive protocols")
        self.btn_add_exercise.setText("+ Ajouter un exercice" if is_fr else "+ Add Exercise")
        self.search_bar.setPlaceholderText("Rechercher dans le catalogue VIP..." if is_fr else "Search VIP catalog...")

        headers = ["ID", "Titre", "Catégorie", "Détail / Cible", "Description", "Actions"] if is_fr else ["ID", "Title", "Category", "Target", "Description", "Actions"]
        self.table_exercises.setColumnCount(len(headers))
        self.table_exercises.setHorizontalHeaderLabels(headers)

        header = self.table_exercises.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        header.setSectionResizeMode(2, QHeaderView.Fixed)
        header.setSectionResizeMode(3, QHeaderView.Fixed)
        header.setSectionResizeMode(4, QHeaderView.Stretch)
        header.setSectionResizeMode(5, QHeaderView.Fixed)

        self.table_exercises.setColumnWidth(2, 140)
        self.table_exercises.setColumnWidth(3, 130)
        self.table_exercises.setColumnWidth(5, 130)

        self.load_exercises()
        