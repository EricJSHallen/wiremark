from pathlib import Path

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QImage, QPainter


def export_scene_png(scene, path: Path, transparent: bool = False, scale: float = 1.0) -> None:
    bounds = scene.itemsBoundingRect().adjusted(-40, -40, 40, 40)
    if bounds.isEmpty():
        bounds = scene.sceneRect()
    scale = max(1.0, float(scale))

    width = max(1, round(bounds.width() * scale))
    height = max(1, round(bounds.height() * scale))
    image = QImage(width, height, QImage.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent if transparent else Qt.GlobalColor.white)

    painter = QPainter(image)
    try:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        scene.render(painter, target=QRectF(0, 0, width, height), source=bounds)
    finally:
        painter.end()

    image.save(str(path), "PNG")
