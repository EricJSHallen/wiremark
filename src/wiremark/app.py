import sys

from PySide6.QtWidgets import QApplication

from wiremark.ui.main_window import MainWindow


def run() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Wiremark")
    app.setOrganizationName("Wiremark")

    window = MainWindow()
    window.resize(1200, 800)
    window.show()

    return app.exec()
