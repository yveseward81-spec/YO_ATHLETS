# app/ui/views/library/trending_catalog_view.py
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame, QScrollArea, QGridLayout, QMessageBox
from PySide6.QtCore import Qt, Signal
from app.ui.theme import Theme
from app.core.i18n import i18n

class TrendingCatalogView(QWidget):
    session_assigned = Signal(str, str)

    def __init__(self, db_path: str = None, parent=None):
        super().__init__(parent)
        self.db_path = db_path
        self.setup_ui()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(16)

        header_card = QFrame()
        header_card.setStyleSheet(f"background-color: {Theme.SURFACE}; border-radius: 12px; border: 1px solid {Theme.BORDER};")
        h_layout = QVBoxLayout(header_card)
        h_layout.setContentsMargins(20, 16, 20, 16)

        self.lbl_title = QLabel("🔥 Catalogue des Séances Tendances & Abonnements")
        self.lbl_title.setStyleSheet(f"font-size: 18px; font-weight: 800; color: {Theme.SECONDARY}; border: none;")
        
        self.lbl_subtitle = QLabel("Accédez aux programmes gratuits ou débloquez l'accès VIP pour le coaching personnalisé.")
        self.lbl_subtitle.setStyleSheet(f"font-size: 13px; color: {Theme.TEXT_MUTED}; border: none;")

        h_layout.addWidget(self.lbl_title)
        h_layout.addWidget(self.lbl_subtitle)
        main_layout.addWidget(header_card)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")

        grid_container = QWidget()
        grid_container.setStyleSheet("background: transparent;")
        self.grid_layout = QGridLayout(grid_container)
        self.grid_layout.setContentsMargins(0, 0, 0, 0)
        self.grid_layout.setSpacing(16)

        programs = [
            {"title": "Street Workout Fondamental", "cat": "Calisthenics", "type": "Gratuit", "desc": "Bases de la force au poids de corps sans matériel."},
            {"title": "Hypertrophie Maximale VIP", "cat": "Force Athlétique", "type": "Payant", "desc": "Programme avancé de 12 semaines avec suivi IA et avatar 3D."},
            {"title": "Mobilité & Prévention Blessures", "cat": "Récupération", "type": "Gratuit", "desc": "Routine essentielle pour libérer les tensions articulaires."},
            {"title": "Sèche & Définition Musculaire VIP", "cat": "Cardio & Force", "type": "Payant", "desc": "Séances filmées haute intensité orientées perte de gras."}
        ]

        row, col = 0, 0
        for prog in programs:
            card = self.create_program_card(prog)
            self.grid_layout.addWidget(card, row, col)
            col += 1
            if col > 1:
                col = 0
                row += 1

        scroll.setWidget(grid_container)
        main_layout.addWidget(scroll, stretch=1)

    def create_program_card(self, prog: dict) -> QFrame:
        card = QFrame()
        accent = Theme.SUCCESS if prog["type"] == "Gratuit" else Theme.PRIMARY
        card.setStyleSheet(f"QFrame {{ background-color: {Theme.SURFACE}; border-radius: 12px; border: 1px solid {Theme.BORDER}; border-top: 4px solid {accent}; padding: 16px; }}")
        layout = QVBoxLayout(card)
        layout.setSpacing(8)

        lbl_t = QLabel(prog["title"])
        lbl_t.setStyleSheet(f"font-size: 16px; font-weight: 800; color: {Theme.SECONDARY}; border: none;")

        lbl_badge = QLabel(f"ACCÈS {prog['type'].upper()}".strip())
        badge_color = Theme.SUCCESS if prog["type"] == "Gratuit" else Theme.PRIMARY
        lbl_badge.setStyleSheet(f"color: {badge_color}; font-size: 11px; font-weight: 700; border: none;")

        lbl_desc = QLabel(prog["desc"])
        lbl_desc.setWordWrap(True)
        lbl_desc.setStyleSheet(f"color: {Theme.TEXT_MUTED}; font-size: 12px; border: none;")

        btn_action = QPushButton("Assigner à l'athlète" if prog["type"] == "Gratuit" else "Débloquer VIP (Stripe)")
        btn_action.setCursor(Qt.PointingHandCursor)
        btn_action.clicked.connect(lambda checked=False, p=prog: self.handle_program_action(p))

        layout.addWidget(lbl_t)
        layout.addWidget(lbl_badge)
        layout.addWidget(lbl_desc)
        layout.addStretch()
        layout.addWidget(btn_action)

        return card

    def handle_program_action(self, prog: dict):
        if prog["type"] == "Gratuit":
            QMessageBox.information(self, "Succès", f"Le programme '{prog['title']}' a été assigné gratuitement !")
            self.session_assigned.emit(prog["title"], "Gratuit")
        else:
            QMessageBox.information(self, "Paiement VIP", f"Redirection vers Stripe pour le déblocage du programme '{prog['title']}' (49€/mois).")
            self.session_assigned.emit(prog["title"], "Payant")
