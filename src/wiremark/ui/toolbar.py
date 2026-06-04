from PySide6.QtGui import QAction
from PySide6.QtWidgets import QToolBar

from wiremark.tools import Tool


class MainToolBar(QToolBar):
    def __init__(self, parent=None) -> None:
        super().__init__("Tools", parent)
        self.setMovable(False)
        self.tool_actions: dict[Tool, QAction] = {}
        for tool, label in (
            (Tool.SELECT, "Select"),
            (Tool.WIRE, "Wire"),
            (Tool.DIRECT_WIRE, "Direct Wire"),
            (Tool.TEXT, "Text"),
            (Tool.ARROW, "Arrow"),
            (Tool.HIGHLIGHT, "Highlight"),
        ):
            action = QAction(label, self)
            action.setCheckable(True)
            self.addAction(action)
            self.tool_actions[tool] = action

        self.tool_actions[Tool.SELECT].setChecked(True)
