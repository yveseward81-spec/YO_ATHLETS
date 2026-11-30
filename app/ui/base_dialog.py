import math
from PySide6.QtCore import Qt, QEvent
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QWidget, 
    QPushButton, QScrollArea, QFrame, QApplication
)

class BaseDialog(QDialog):
    """Classe de base pour les boîtes de dialogue de l'application.
    Gère le responsive selon l'écran, le scroll interne et le pied de page fixe.
    """
    def __init__(self, parent=None, title="Dialogue", ratio_w=0.6, ratio_h=0.8):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.ratio_w = ratio_w
        self.ratio_h = ratio_h
        
        # Structure principale
        self._main_layout = QVBoxLayout(self)
        self._main_layout.setContentsMargins(16, 16, 16, 16)
        self._main_layout.setSpacing(12)
        
        # Zone défilante pour le contenu
        self.scroll_area = QScrollArea(self)
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QFrame.NoFrame)
        
        self.content_widget = QWidget()
        self.content_layout = QVBoxLayout(self.content_widget)
        self.content_layout.setContentsMargins(0, 0, 0, 0)
        self.content_layout.setSpacing(12)
        
        self.scroll_area.setWidget(self.content_widget)
        self._main_layout.addWidget(self.scroll_area)
        
        # Pied de page (boutons d'action)
        self._setup_footer()
        
        # Dimensionnement initial
        self.adjust_to_screen()

    def _setup_footer(self):
        """Crée la barre d'actions inférieure (Enregistrer / Annuler)."""
        footer_layout = QHBoxLayout()
        footer_layout.setContentsMargins(0, 8, 0, 0)
        footer_layout.addStretch()

        self.btn_cancel = QPushButton("Annuler", self)
        self.btn_cancel.clicked.connect(self.reject)
        
        self.btn_save = QPushButton("Enregistrer", self)
        self.btn_save.setDefault(True)
        self.btn_save.clicked.connect(self.accept)

        footer_layout.addWidget(self.btn_cancel)
        footer_layout.addWidget(self.btn_save)
        self._main_layout.addLayout(footer_layout)

    def adjust_to_screen(self):
        """Ajuste les dimensions selon la taille de l'écran principal."""
        screen = QApplication.primaryScreen()
        if screen:
            geo = screen.availableGeometry()
            width = math.floor(geo.width() * self.ratio_w)
            height = math.floor(geo.height() * self.ratio_h)
            self.resize(width, height)


class MediaGridWidget(QWidget):
    """Composant de grille responsive pour les médias."""
    MEDIA_CARD_MIN_WIDTH = 180

    def __init__(self, parent=None):
        super().__init__(parent)
        self.grid_layout = QGridLayout(self)
        self.grid_layout.setContentsMargins(0, 0, 0, 0)
        self.grid_layout.setSpacing(10)
        self._media_items = []

    def _calculate_columns(self) -> int:
        available_width = self.width() or 400
        cols = math.floor(available_width / self.MEDIA_CARD_MIN_WIDTH)
        return max(1, min(cols, 4))

    def update_grid(self):
        """Redistribue les cartes médias selon la largeur disponible."""
        # Nettoyage visuel du layout
        for i in reversed(range(self.grid_layout.count())):
            item = self.grid_layout.takeAt(i)
            if item.widget():
                item.widget().setParent(None)

        cols = self._calculate_columns()
        for index, widget in enumerate(self._media_items):
            row = index // cols
            col = index % cols
            self.grid_layout.addWidget(widget, row, col)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.update_grid()