# app/widgets/topbar.py
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
)

class TopBar(QFrame):
    search_requested = Signal()
    notifications_requested = Signal()
    profile_requested = Signal()

    def __init__(self):
        super().__init__()

        self.setObjectName("TopBar")
        self.setFixedHeight(70)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(20, 10, 20, 10)
        layout.setSpacing(12)

        self.title = QLabel("YO ATHLETS")
        self.title.setObjectName("TopBarTitle")
        self.title.setStyleSheet("color: #00E5FF; font-size: 18px; font-weight: 800; background: transparent;")

        layout.addWidget(self.title)
        layout.addStretch()

        self.search = QLineEdit()
        self.search.setPlaceholderText("Rechercher...")
        self.search.setFixedWidth(260)
        self.search.setFixedHeight(40)
        self.search.setToolTip("Rechercher")
        self.search.setStyleSheet("background-color: #0B1220; color: #F8FAFC; border: 1px solid #2A3854; border-radius: 6px; padding: 6px;")

        layout.addWidget(self.search)

        self.search_button = QPushButton("🔍")
        self.notifications_button = QPushButton("🔔")
        self.profile_button = QPushButton("👤")

        for button in (
            self.search_button,
            self.notifications_button,
            self.profile_button,
        ):
            button.setCursor(Qt.PointingHandCursor)
            button.setFixedSize(40, 40)
            button.setStyleSheet("""
                QPushButton {
                    background-color: #161F33;
                    color: #00E5FF;
                    border: 1px solid #00E5FF;
                    border-radius: 6px;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background-color: #00E5FF;
                    color: #0A0F1D;
                }
            """)

        layout.addWidget(self.search_button)
        layout.addWidget(self.notifications_button)
        layout.addWidget(self.profile_button)

        self.search_button.clicked.connect(self.search_requested.emit)
        self.notifications_button.clicked.connect(self.notifications_requested.emit)
        self.profile_button.clicked.connect(self.profile_requested.emit)