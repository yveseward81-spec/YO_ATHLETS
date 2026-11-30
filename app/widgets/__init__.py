# app/widgets/__init__.py
from PySide6.QtWidgets import QLabel, QWidget
from PySide6.QtCore import Qt, QTimer

def show_toast(parent: QWidget, message: str, msg_type: str = "success"):
    """Affiche un toast non bloquant en bas à droite s'autodétruisant en 3 secondes."""
    if not parent:
        return
    
    toast = QLabel(message, parent)
    toast.setWordWrap(True)
    
    bg_color = "#1A233A"
    text_color = "#00E5FF" if msg_type == "success" else "#EF4444"
    border_color = "#00E5FF" if msg_type == "success" else "#EF4444"
    
    toast.setStyleSheet(f"""
        QLabel {{
            background-color: {bg_color};
            color: {text_color};
            border: 1px solid {border_color};
            border-radius: 8px;
            padding: 12px 18px;
            font-size: 13px;
            font-weight: bold;
        }}
    """)
    
    toast.adjustSize()
    
    margin = 20
    x = parent.width() - toast.width() - margin
    y = parent.height() - toast.height() - margin
    toast.move(max(0, x), max(0, y))
    toast.show()
    toast.raise_()
    
    QTimer.singleShot(3000, toast.deleteLater)