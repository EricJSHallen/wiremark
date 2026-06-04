import sys

from PySide6.QtWidgets import QApplication

from wiremark.options import ToolOptions
from wiremark.ui.main_window import MainWindow
from wiremark.ui.properties_panel import PropertiesPanel


def test_last_tab_can_be_closed_and_new_tab_button_exists() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    window = MainWindow()
    assert window.tabs.count() == 1

    window.close_tab(0)

    assert window.tabs.count() == 0
    assert window.tabs.cornerWidget() is not None

    window.new_document()
    assert window.tabs.count() == 1


def test_properties_panel_uses_compact_color_popup() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    panel = PropertiesPanel(ToolOptions())

    assert panel.stroke_button.menu() is not None
    assert len(panel.stroke_button.menu().actions()) < 5


def test_main_window_has_dev_menu() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    window = MainWindow()
    menu_titles = [action.text() for action in window.menuBar().actions()]

    assert "Dev" in menu_titles
