# assets/brand_logo.py
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QColor, QIcon, QImage, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QGraphicsBlurEffect, QGraphicsScene, QLabel


def _blur_qimage(image: QImage, radius: float = 10.0) -> QImage:
    """Applique un flou doux sur une QImage via QGraphicsScene pour créer le halo néon."""
    scene = QGraphicsScene()
    item = QLabel()
    item.setAttribute(Qt.WA_TranslucentBackground)
    item.setPixmap(QPixmap.fromImage(image))

    blur = QGraphicsBlurEffect()
    blur.setBlurRadius(radius)
    blur.setBlurHints(QGraphicsBlurEffect.PerformanceHint)
    item.setGraphicsEffect(blur)
    scene.addItem(item)

    result = QImage(image.size(), QImage.Format_ARGB32)
    result.fill(Qt.transparent)

    painter = QPainter(result)
    painter.setRenderHint(QPainter.Antialiasing)
    scene.render(painter)
    painter.end()
    return result


def _draw_athlete_mark(painter: QPainter, size: int, stroke_width: float, color: QColor):
    """Dessine le cercle extérieur, l'athlète, les jambes croisées et les deux anneaux supérieurs."""
    pen = QPen(color, stroke_width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.NoBrush)

    cx = size * 0.5
    cy = size * 0.5
    outer_r = size * 0.42

    # 1. Grand cercle extérieur
    painter.drawEllipse(QPointF(cx, cy), outer_r, outer_r)

    # 2. Tête (cercle central supérieur)
    head_r = size * 0.062
    head_cy = size * 0.315
    painter.drawEllipse(QPointF(cx, head_cy), head_r, head_r)

    # 3. Bras levés vers les anneaux gauche et droit
    left_arm = [
        QPointF(cx, size * 0.42),
        QPointF(size * 0.37, size * 0.35),
        QPointF(size * 0.34, size * 0.29),
        QPointF(size * 0.285, size * 0.235),
    ]
    right_arm = [
        QPointF(cx, size * 0.42),
        QPointF(size * 0.63, size * 0.35),
        QPointF(size * 0.66, size * 0.29),
        QPointF(size * 0.715, size * 0.235),
    ]
    painter.drawPolyline(left_arm)
    painter.drawPolyline(right_arm)

    # 4. Double anneau gauche (extérieur + intérieur)
    ring_l_center = QPointF(size * 0.255, size * 0.205)
    painter.drawEllipse(ring_l_center, size * 0.058, size * 0.058)
    painter.drawEllipse(ring_l_center, size * 0.024, size * 0.024)

    # 5. Double anneau droit (extérieur + intérieur)
    ring_r_center = QPointF(size * 0.745, size * 0.205)
    painter.drawEllipse(ring_r_center, size * 0.058, size * 0.058)
    painter.drawEllipse(ring_r_center, size * 0.024, size * 0.024)

    # 6. Jambes croisées rejoignant le bas du cercle extérieur
    # Intersection à (cx, size * 0.42)
    # Jambe gauche partant vers le bas-droit du cercle
    painter.drawLine(QPointF(cx, size * 0.42), QPointF(size * 0.655, size * 0.845))
    # Jambe droite partant vers le bas-gauche du cercle
    painter.drawLine(QPointF(cx, size * 0.42), QPointF(size * 0.345, size * 0.845))


def build_neon_logo_pixmap(display_size: int = 56, render_size: int = 256) -> QPixmap:
    """Génère le logo final : halo cyan + contour cyan + cœur blanc épais."""
    glow_layer = QImage(render_size, render_size, QImage.Format_ARGB32)
    glow_layer.fill(Qt.transparent)
    p_glow = QPainter(glow_layer)
    p_glow.setRenderHint(QPainter.Antialiasing)
    _draw_athlete_mark(p_glow, render_size, stroke_width=render_size * 0.042, color=QColor(0, 229, 255, 190))
    p_glow.end()
    blurred_glow = _blur_qimage(glow_layer, radius=render_size * 0.035)

    cyan_layer = QImage(render_size, render_size, QImage.Format_ARGB32)
    cyan_layer.fill(Qt.transparent)
    p_cyan = QPainter(cyan_layer)
    p_cyan.setRenderHint(QPainter.Antialiasing)
    _draw_athlete_mark(p_cyan, render_size, stroke_width=render_size * 0.036, color=QColor(0, 229, 255, 255))
    p_cyan.end()

    white_core = QImage(render_size, render_size, QImage.Format_ARGB32)
    white_core.fill(Qt.transparent)
    p_white = QPainter(white_core)
    p_white.setRenderHint(QPainter.Antialiasing)
    _draw_athlete_mark(p_white, render_size, stroke_width=render_size * 0.020, color=QColor(248, 250, 252, 255))
    p_white.end()

    final_img = QImage(render_size, render_size, QImage.Format_ARGB32)
    final_img.fill(Qt.transparent)
    p_final = QPainter(final_img)
    p_final.setRenderHint(QPainter.Antialiasing)
    p_final.drawImage(0, 0, blurred_glow)
    p_final.drawImage(0, 0, cyan_layer)
    p_final.drawImage(0, 0, white_core)
    p_final.end()

    pixmap = QPixmap.fromImage(final_img)
    return pixmap.scaled(display_size, display_size, Qt.KeepAspectRatio, Qt.SmoothTransformation)


def build_neon_app_icon() -> QIcon:
    """Retourne un QIcon multi-tailles pour la fenêtre et la barre des tâches Windows."""
    icon = QIcon()
    for sz in (24, 32, 48, 64, 128, 256):
        icon.addPixmap(build_neon_logo_pixmap(display_size=sz, render_size=256))
    return icon