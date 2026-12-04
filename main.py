# main.py
from dotenv import load_dotenv

load_dotenv()

import sys
import os
import ctypes
import traceback

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon, QImage, QPainter, QColor, QPixmap
from PySide6.QtWidgets import QApplication
from PySide6.QtWebEngineWidgets import QWebEngineView  # Indispensable pour initialiser le moteur web 3D
from app.ui.theme import Theme
from app.core.database import init_db


def load_yo_athlets_icon(assets_dir: str) -> QIcon:
    """Charge l'icône néon cyan/blanc haute visibilité (ou repli sur assets/logo.png)."""
    try:
        from assets.brand_logo import build_neon_app_icon
        neon_icon = build_neon_app_icon()
        if not neon_icon.isNull():
            return neon_icon
    except Exception:
        pass

    for candidate in ("logo.png", "logo .png", "logo.ico"):
        logo_path = os.path.join(assets_dir, candidate)
        if os.path.exists(logo_path):
            img = QImage(logo_path)
            if img.isNull():
                return QIcon(logo_path)

            # Si le logo a un fond blanc opaque, on le rend transparent avec traits blancs sur badge sombre
            img = img.convertToFormat(QImage.Format_ARGB32)
            bg_sample = img.pixelColor(0, 0)
            if bg_sample.alpha() > 200 and bg_sample.red() > 220 and bg_sample.green() > 220 and bg_sample.blue() > 220:
                size = 256
                scaled = img.scaled(size - 32, size - 32, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                inverted = QImage(scaled.size(), QImage.Format_ARGB32)
                for y in range(scaled.height()):
                    for x in range(scaled.width()):
                        c = scaled.pixelColor(x, y)
                        luminance = (c.red() + c.green() + c.blue()) / 3.0
                        alpha = max(0, min(255, int(255 - luminance)))
                        inverted.setPixelColor(x, y, QColor(248, 250, 252, alpha))

                badge = QImage(size, size, QImage.Format_ARGB32)
                badge.fill(Qt.transparent)
                painter = QPainter(badge)
                painter.setRenderHint(QPainter.Antialiasing)
                painter.setBrush(QColor("#0B1220"))
                painter.setPen(QColor("#00E5FF"))
                painter.drawRoundedRect(4, 4, size - 8, size - 8, 48, 48)
                ox = (size - inverted.width()) // 2
                oy = (size - inverted.height()) // 2
                painter.drawImage(ox, oy, inverted)
                painter.end()
                return QIcon(QPixmap.fromImage(badge))

            return QIcon(logo_path)
    return QIcon()


def main():
    try:
        # Identifiant d'application Windows pour dissocier l'icône de python.exe dans la barre des tâches
        if os.name == "nt":
            try:
                ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("YOATHLETS.ConsolePro.V1")
            except Exception:
                pass

        # 1. Initialisation obligatoire de QApplication en tout premier
        app = QApplication(sys.argv)
        app.setApplicationName("YO ATHLETES")

        base_dir = os.path.dirname(os.path.abspath(__file__))
        assets_dir = os.path.join(base_dir, "assets")
        app_icon = load_yo_athlets_icon(assets_dir)
        if not app_icon.isNull():
            app.setWindowIcon(app_icon)

        # 2. Initialisation préventive de QtWebEngine pour s'assurer que le rendu 3D fonctionne
        try:
            dummy_view = QWebEngineView()
            dummy_view.deleteLater()
        except Exception as e:
            print(f"[WARNING] QtWebEngine initialization check: {e}")

        # 3. Application de la charte graphique centralisée YO ATHLETES via Theme
        Theme.apply(app)

        # 4. Initialisation de la base de données SQLite3
        db_path = os.path.join(base_dir, "database", "yo_athlets.db")
        if not os.path.exists(os.path.dirname(db_path)):
            os.makedirs(os.path.dirname(db_path), exist_ok=True)
        init_db(db_path)
        print("[MAIN] Application et Base de données initialisées avec succès.")

        # 5. Chargement et affichage de la fenêtre principale
        from app.ui.main_window import MainWindow
        main_window = MainWindow(db_path=db_path)
        if not app_icon.isNull():
            main_window.setWindowIcon(app_icon)
        main_window.show()

        sys.exit(app.exec())

    except Exception as e:
        print(f"\n[CRITICAL ERROR] {e}")
        traceback.print_exc()


if __name__ == "__main__":
    main()