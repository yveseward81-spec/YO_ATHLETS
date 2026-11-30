from PySide6.QtCore import Signal, Qt
from PySide6.QtWidgets import (
    QFrame,
    QVBoxLayout,
    QPushButton,
    QLabel,
    QSizePolicy,
)

from app.core.i18n import t


class Sidebar(QFrame):
    page_requested = Signal(str)

    def __init__(self):
        super().__init__()

        self.setObjectName("Sidebar")
        self.setFixedWidth(240)

        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(15, 20, 15, 20)
        self.layout.setSpacing(8)

        self._create_header()
        self._create_navigation()
        self.layout.addStretch()
        self._create_settings()

    def _create_header(self):
        title = QLabel(t("app_name"))
        title.setObjectName("SidebarTitle")

        subtitle = QLabel("SPORT MANAGEMENT")
        subtitle.setObjectName("SidebarSubtitle")

        self.layout.addWidget(title)
        self.layout.addWidget(subtitle)

    def _create_navigation(self):
        self.buttons = {}

        items = [
            ("dashboard", "⌂"),
            ("athletes", "♙"),
            ("sessions", "◷"),
            ("exercises", "▣"),
            ("planning", "▦"),
            ("ai", "✦"),
            ("structures", "⌂"),
            ("documents", "▤"),
            ("media", "▧"),
            ("statistics", "▥"),
        ]

        for page, icon in items:
            button = QPushButton(f"{icon}  {t(page)}")
            button.setObjectName("SidebarButton")
            button.setCursor(Qt.PointingHandCursor)
            button.setSizePolicy(
                QSizePolicy.Expanding,
                QSizePolicy.Fixed,
            )
            button.setFixedHeight(42)

            button.clicked.connect(
                lambda checked=False, name=page:
                self.page_requested.emit(name)
            )

            self.layout.addWidget(button)
            self.buttons[page] = button

    def _create_settings(self):
        button = QPushButton(f"⚙  {t('settings')}")
        button.setObjectName("SidebarButton")
        button.setCursor(Qt.PointingHandCursor)
        button.setFixedHeight(42)

        button.clicked.connect(
            lambda: self.page_requested.emit("settings")
        )

        self.layout.addWidget(button)