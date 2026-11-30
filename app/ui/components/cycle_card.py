# app/ui/components/cycle_card.py
from PySide6.QtWidgets import QFrame, QVBoxLayout, QLabel, QPushButton, QHBoxLayout
from PySide6.QtCore import Signal, Qt

class CycleCard(QFrame):
    """Carte vendeuse pour un cycle - PHASE 2 Jour 2 Bug #5"""
    buy_clicked = Signal(str) # cycle_id

    def __init__(self, cycle_data: dict, parent=None):
        super().__init__(parent)
        self.cycle_data = cycle_data
        self.setObjectName("CycleCard")
        self.setStyleSheet("""
            #CycleCard {
                background-color: #1E1E2E;
                border-radius: 16px;
                border: 1px solid #333;
            }
            QLabel { color: white; }
        """)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)

        # Titre
        title = QLabel(self.cycle_data.get("name", "Cycle"))
        title.setStyleSheet("font-size: 18px; font-weight: bold;")

        # Description
        desc = QLabel(self.cycle_data.get("description", ""))
        desc.setWordWrap(True)
        desc.setStyleSheet("color: #A0A0A0; font-size: 13px;")

        # Prix + durée
        bottom = QHBoxLayout()
        price = QLabel(f"{self.cycle_data.get('price', 49.99)}€")
        price.setStyleSheet("font-size: 22px; font-weight: 800; color: #6C5CE7;")

        duration = QLabel(f"{self.cycle_data.get('duration_weeks', 12)} semaines")
        duration.setStyleSheet("color: #888;")

        bottom.addWidget(price)
        bottom.addStretch()
        bottom.addWidget(duration)

        # CTA
        btn = QPushButton("🚀 Choisir ce cycle")
        btn.setCursor(Qt.PointingHandCursor)
        btn.setStyleSheet("""
            QPushButton {
                background-color: #6C5CE7;
                color: white;
                padding: 10px;
                border-radius: 8px;
                font-weight: bold;
                font-size: 14px;
            }
            QPushButton:hover { background-color: #5A4BD1; }
        """)
        btn.clicked.connect(lambda: self.buy_clicked.emit(self.cycle_data.get("id")))

        layout.addWidget(title)
        layout.addWidget(desc)
        layout.addLayout(bottom)
        layout.addWidget(btn)

        self.setFixedWidth(300)
        self.setFixedHeight(220)