import sys

from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication, QGraphicsScene

from wiremark.export import export_scene_png
from wiremark.ui.export_dialog import ExportOptionsDialog


def test_export_scene_png_scale_doubles_image_dimensions(tmp_path) -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None
    scene = QGraphicsScene()
    scene.addRect(0, 0, 100, 50)
    default_path = tmp_path / "default.png"
    scaled_path = tmp_path / "scaled.png"

    export_scene_png(scene, default_path)
    export_scene_png(scene, scaled_path, scale=2.0)

    default_image = QImage(str(default_path))
    scaled_image = QImage(str(scaled_path))
    assert scaled_image.width() == default_image.width() * 2
    assert scaled_image.height() == default_image.height() * 2


def test_export_scene_png_transparent_background(tmp_path) -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None
    scene = QGraphicsScene()
    scene.setSceneRect(0, 0, 20, 20)
    path = tmp_path / "transparent.png"

    export_scene_png(scene, path, transparent=True, scale=2.0)

    image = QImage(str(path))
    assert image.pixelColor(0, 0).alpha() == 0


def test_export_options_dialog_defaults_to_current_export_behavior() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    dialog = ExportOptionsDialog()

    assert dialog.selected_scale() == 1.0
    assert dialog.transparent_background() is False
