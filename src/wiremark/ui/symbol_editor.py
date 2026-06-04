from __future__ import annotations

from copy import deepcopy
from pathlib import Path

from PySide6.QtCore import QRectF, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFormLayout,
    QGraphicsEllipseItem,
    QGraphicsItemGroup,
    QGraphicsScene,
    QGraphicsView,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from wiremark.custom_symbols import custom_symbol_dir, custom_symbols, load_custom_symbol, load_custom_symbols, save_custom_symbol


class SymbolPreview(QGraphicsView):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.scene = QGraphicsScene(self)
        self.setScene(self.scene)
        self.setSceneRect(QRectF(-160, -160, 320, 320))
        self.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing)
        self.setMinimumSize(360, 320)

    def set_symbol(self, data: dict, highlighted_primitive: int | None = None) -> None:
        self.scene.clear()
        self.draw_grid()
        # Render from raw primitives without writing a temporary custom symbol.
        from wiremark.symbols import _draw_custom_symbol  # local import keeps this dev-only editor isolated

        for index, primitive in enumerate(data.get("primitives", [])):
            item = QGraphicsItemGroup()
            rendered_primitive = deepcopy(primitive)
            color = "#000000"
            if index == highlighted_primitive:
                color = "#1f6feb"
                rendered_primitive["stroke"] = color
                item.setZValue(50)
            _draw_custom_symbol(item, [rendered_primitive], color)
            self.scene.addItem(item)
        for x, y in data.get("terminals", []):
            dot = QGraphicsEllipseItem(int(x) - 5, int(y) - 5, 10, 10)
            dot.setPen(QPen(QColor("#cc0000"), 2))
            dot.setBrush(QColor("#ffdddd"))
            dot.setZValue(100)
            self.scene.addItem(dot)

    def draw_grid(self) -> None:
        grid_pen = QPen(QColor("#e1e4e8"))
        grid_pen.setWidth(0)
        axis_pen = QPen(QColor("#8c959f"))
        axis_pen.setWidth(0)
        for value in range(-160, 181, 20):
            self.scene.addLine(value, -160, value, 160, axis_pen if value == 0 else grid_pen)
            self.scene.addLine(-160, value, 160, value, axis_pen if value == 0 else grid_pen)


class SymbolEditorDialog(QDialog):
    symbol_saved = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Symbol Diagram Maker")
        self.resize(920, 620)
        self.current_path: Path | None = None
        self._loading = False

        root = QHBoxLayout(self)
        left = QVBoxLayout()
        root.addLayout(left, 1)

        self.symbol_selector = QComboBox()
        self.symbol_selector.currentIndexChanged.connect(self.load_selected_symbol)
        left.addWidget(QLabel("Custom Symbol"))
        left.addWidget(self.symbol_selector)

        form = QFormLayout()
        self.key_edit = QLineEdit()
        self.name_edit = QLineEdit()
        self.key_edit.textChanged.connect(self.refresh_preview)
        self.name_edit.textChanged.connect(self.refresh_preview)
        form.addRow("Key", self.key_edit)
        form.addRow("Name", self.name_edit)
        left.addLayout(form)

        left.addWidget(QLabel("Primitives"))
        self.primitive_table = QTableWidget(0, 2)
        self.primitive_table.setHorizontalHeaderLabels(["Type", "Data"])
        self.primitive_table.itemChanged.connect(self.refresh_preview)
        self.primitive_table.currentCellChanged.connect(self.refresh_preview)
        left.addWidget(self.primitive_table, 1)

        primitive_buttons = QHBoxLayout()
        for label, callback in (
            ("Add Line", self.add_line),
            ("Add Rect", self.add_rect),
            ("Add Ellipse", self.add_ellipse),
            ("Add Text", self.add_text),
            ("Delete Primitive", self.delete_primitive),
        ):
            button = QPushButton(label)
            button.clicked.connect(callback)
            primitive_buttons.addWidget(button)
        left.addLayout(primitive_buttons)

        left.addWidget(QLabel("Terminals"))
        self.terminal_table = QTableWidget(0, 2)
        self.terminal_table.setHorizontalHeaderLabels(["X", "Y"])
        self.terminal_table.itemChanged.connect(self.refresh_preview)
        left.addWidget(self.terminal_table)

        terminal_buttons = QHBoxLayout()
        add_terminal = QPushButton("Add Terminal")
        add_terminal.clicked.connect(self.add_terminal)
        delete_terminal = QPushButton("Delete Terminal")
        delete_terminal.clicked.connect(self.delete_terminal)
        terminal_buttons.addWidget(add_terminal)
        terminal_buttons.addWidget(delete_terminal)
        left.addLayout(terminal_buttons)

        action_buttons = QHBoxLayout()
        for label, callback in (
            ("New", self.new_symbol),
            ("Reload", self.reload_symbols),
            ("Save", self.save_symbol),
            ("Save As", self.save_symbol_as),
        ):
            button = QPushButton(label)
            button.clicked.connect(callback)
            action_buttons.addWidget(button)
        left.addLayout(action_buttons)

        right = QVBoxLayout()
        root.addLayout(right, 1)
        right.addWidget(QLabel("Preview"))
        self.preview = SymbolPreview()
        right.addWidget(self.preview)
        right.addWidget(QLabel("Primitive data examples: line [[-40,0],[40,0]], rect [-20,-20,40,40], text [0,0,\"Label\"]"))

        self.reload_symbols()
        if self.symbol_selector.count() == 0:
            self.new_symbol()

    def reload_symbols(self) -> None:
        if not self._loading:
            load_custom_symbols()
        self._loading = True
        try:
            current = self.key_edit.text()
            self.symbol_selector.clear()
            for symbol in custom_symbols().values():
                self.symbol_selector.addItem(symbol.name, symbol.key)
            index = self.symbol_selector.findData(current)
            if index >= 0:
                self.symbol_selector.setCurrentIndex(index)
        finally:
            self._loading = False
        if self.symbol_selector.count() > 0 and not self.key_edit.text():
            self.load_selected_symbol(0)

    def load_selected_symbol(self, index: int) -> None:
        if self._loading or index < 0:
            return
        key = self.symbol_selector.itemData(index)
        path = custom_symbol_dir() / f"{key}.json"
        if not path.exists():
            return
        symbol = load_custom_symbol(path)
        self.current_path = path
        self.set_symbol_data(
            {
                "key": symbol.key,
                "name": symbol.name,
                "terminals": [list(point) for point in symbol.terminals],
                "primitives": deepcopy(symbol.primitives),
            }
        )

    def new_symbol(self) -> None:
        self.current_path = None
        self.set_symbol_data(
            {
                "key": "new_symbol",
                "name": "New Symbol",
                "terminals": [[-40, 0], [40, 0]],
                "primitives": [{"type": "line", "points": [[-40, 0], [40, 0]]}],
            }
        )

    def set_symbol_data(self, data: dict) -> None:
        self._loading = True
        try:
            self.key_edit.setText(str(data.get("key", "")))
            self.name_edit.setText(str(data.get("name", "")))
            self.primitive_table.setRowCount(0)
            for primitive in data.get("primitives", []):
                self.add_primitive_row(primitive)
            self.terminal_table.setRowCount(0)
            for x, y in data.get("terminals", []):
                row = self.terminal_table.rowCount()
                self.terminal_table.insertRow(row)
                self.terminal_table.setItem(row, 0, QTableWidgetItem(str(int(x))))
                self.terminal_table.setItem(row, 1, QTableWidgetItem(str(int(y))))
        finally:
            self._loading = False
        self.refresh_preview()

    def symbol_data(self) -> dict:
        primitives = []
        for row in range(self.primitive_table.rowCount()):
            primitive_type = self.primitive_table.item(row, 0).text().strip()
            data = self.primitive_table.item(row, 1).text().strip()
            primitives.append(self.primitive_from_row(primitive_type, data))
        terminals = []
        for row in range(self.terminal_table.rowCount()):
            terminals.append([int(self.terminal_table.item(row, 0).text()), int(self.terminal_table.item(row, 1).text())])
        return {
            "key": self.key_edit.text().strip(),
            "name": self.name_edit.text().strip() or self.key_edit.text().strip(),
            "terminals": terminals,
            "primitives": primitives,
        }

    def primitive_from_row(self, primitive_type: str, data: str) -> dict:
        import ast

        value = ast.literal_eval(data)
        if primitive_type in {"line", "polyline", "polygon"}:
            return {"type": primitive_type, "points": value}
        if primitive_type in {"rect", "ellipse"}:
            return {"type": primitive_type, "rect": value}
        if primitive_type == "text":
            return {"type": "text", "x": int(value[0]), "y": int(value[1]), "text": str(value[2])}
        raise ValueError(f"Unsupported primitive type: {primitive_type}")

    def primitive_to_row_data(self, primitive: dict) -> tuple[str, str]:
        primitive_type = primitive.get("type", "line")
        if primitive_type in {"line", "polyline", "polygon"}:
            return primitive_type, repr(primitive.get("points", []))
        if primitive_type in {"rect", "ellipse"}:
            return primitive_type, repr(primitive.get("rect", [0, 0, 40, 40]))
        if primitive_type == "text":
            return primitive_type, repr([primitive.get("x", 0), primitive.get("y", 0), primitive.get("text", "Text")])
        return "line", repr([[0, 0], [40, 0]])

    def add_primitive_row(self, primitive: dict) -> None:
        row = self.primitive_table.rowCount()
        primitive_type, data = self.primitive_to_row_data(primitive)
        self.primitive_table.insertRow(row)
        self.primitive_table.setItem(row, 0, QTableWidgetItem(primitive_type))
        self.primitive_table.setItem(row, 1, QTableWidgetItem(data))

    def add_line(self) -> None:
        self.add_primitive_row({"type": "line", "points": [[-40, 0], [40, 0]]})
        self.refresh_preview()

    def add_rect(self) -> None:
        self.add_primitive_row({"type": "rect", "rect": [-20, -20, 40, 40]})
        self.refresh_preview()

    def add_ellipse(self) -> None:
        self.add_primitive_row({"type": "ellipse", "rect": [-20, -20, 40, 40]})
        self.refresh_preview()

    def add_text(self) -> None:
        text, ok = QInputDialog.getText(self, "Add Symbol Text", "Text:")
        if ok and text:
            self.add_primitive_row({"type": "text", "x": 0, "y": 0, "text": text})
            self.refresh_preview()

    def delete_primitive(self) -> None:
        row = self.primitive_table.currentRow()
        if row >= 0:
            self.primitive_table.removeRow(row)
            self.refresh_preview()

    def add_terminal(self) -> None:
        row = self.terminal_table.rowCount()
        self.terminal_table.insertRow(row)
        self.terminal_table.setItem(row, 0, QTableWidgetItem("0"))
        self.terminal_table.setItem(row, 1, QTableWidgetItem("0"))
        self.refresh_preview()

    def delete_terminal(self) -> None:
        row = self.terminal_table.currentRow()
        if row >= 0:
            self.terminal_table.removeRow(row)
            self.refresh_preview()

    def refresh_preview(self) -> None:
        if self._loading:
            return
        try:
            self.preview.set_symbol(self.symbol_data(), self.selected_primitive_index())
        except Exception:
            self.preview.set_symbol({"key": "invalid", "primitives": [], "terminals": []})

    def selected_primitive_index(self) -> int | None:
        row = self.primitive_table.currentRow()
        return row if row >= 0 else None

    def save_symbol(self) -> None:
        try:
            path = save_custom_symbol(self.symbol_data())
        except Exception as exc:
            QMessageBox.warning(self, "Symbol Save Error", str(exc))
            return
        self.current_path = path
        self.reload_symbols()
        self.symbol_saved.emit()

    def save_symbol_as(self) -> None:
        key, ok = QInputDialog.getText(self, "Save Symbol As", "New key:", text=self.key_edit.text())
        if ok and key:
            self.key_edit.setText(key.strip())
            self.save_symbol()
