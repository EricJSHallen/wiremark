from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QCheckBox,
    QColorDialog,
    QFormLayout,
    QGridLayout,
    QLabel,
    QMenu,
    QPushButton,
    QSlider,
    QSpinBox,
    QVBoxLayout,
    QWidget,
    QWidgetAction,
)
from PySide6.QtCore import Qt

from wiremark.options import ToolOptions


SWATCHES = [
    "#000000", "#222222", "#444444", "#666666", "#888888", "#aaaaaa", "#cccccc", "#ffffff",
    "#7f1d1d", "#b91c1c", "#dc2626", "#ef4444", "#f97316", "#fb923c", "#facc15", "#fde047",
    "#365314", "#4d7c0f", "#65a30d", "#84cc16", "#166534", "#16a34a", "#22c55e", "#86efac",
    "#164e63", "#0891b2", "#06b6d4", "#67e8f9", "#1e3a8a", "#2563eb", "#3b82f6", "#93c5fd",
    "#581c87", "#7e22ce", "#a855f7", "#d8b4fe", "#831843", "#db2777", "#ec4899", "#f9a8d4",
    "#fff4a3", "#fde68a", "#bbf7d0", "#bfdbfe", "#ddd6fe", "#fecdd3", "#fed7aa", "#e5e7eb",
]


class PropertiesPanel(QWidget):
    options_changed = Signal(object)

    def __init__(self, options: ToolOptions, parent=None) -> None:
        super().__init__(parent)
        self.options = options
        self._loading = False

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Tool Options"))

        form = QFormLayout()
        layout.addLayout(form)

        self.stroke_button = self.make_color_button(options.stroke, self.choose_stroke_color)
        form.addRow("Border/arrow color", self.stroke_button)

        self.fill_button = self.make_color_button(options.fill, self.choose_fill_color)
        form.addRow("Highlight fill", self.fill_button)

        self.text_button = self.make_color_button(options.text_color, self.choose_text_color)
        form.addRow("Text color", self.text_button)

        self.stroke_opacity = self.make_slider(options.stroke_opacity)
        self.stroke_opacity.valueChanged.connect(self.update_options)
        form.addRow("Border opacity", self.stroke_opacity)

        self.fill_opacity = self.make_slider(options.fill_opacity)
        self.fill_opacity.valueChanged.connect(self.update_options)
        form.addRow("Fill opacity", self.fill_opacity)

        self.text_opacity = self.make_slider(options.text_opacity)
        self.text_opacity.valueChanged.connect(self.update_options)
        form.addRow("Text opacity", self.text_opacity)

        self.text_size = QSpinBox()
        self.text_size.setRange(6, 96)
        self.text_size.setValue(options.text_size)
        self.text_size.valueChanged.connect(self.update_options)
        form.addRow("Text size", self.text_size)

        self.latex_text_enabled = QCheckBox("LaTeX-style text")
        self.latex_text_enabled.setChecked(options.latex_text_enabled)
        self.latex_text_enabled.toggled.connect(self.update_options)
        layout.addWidget(self.latex_text_enabled)

        self.rounded_highlights = QCheckBox("Rounded highlight edges")
        self.rounded_highlights.setChecked(options.rounded_highlights)
        self.rounded_highlights.toggled.connect(self.update_options)
        layout.addWidget(self.rounded_highlights)

        layout.addStretch(1)

    def make_slider(self, value: int) -> QSlider:
        slider = QSlider(Qt.Orientation.Horizontal)
        slider.setRange(0, 255)
        slider.setValue(value)
        return slider

    def make_color_button(self, color: str, callback) -> QPushButton:
        button = QPushButton(color)
        menu = QMenu(button)
        grid_widget = QWidget(menu)
        grid = QGridLayout(grid_widget)
        grid.setContentsMargins(6, 6, 6, 6)
        grid.setSpacing(3)
        for index, swatch in enumerate(SWATCHES):
            swatch_button = QPushButton()
            swatch_button.setFixedSize(18, 18)
            swatch_button.setToolTip(swatch)
            swatch_button.setStyleSheet(f"background-color: {swatch}; border: 1px solid #555;")
            swatch_button.clicked.connect(lambda checked=False, value=swatch: (callback(value), menu.close()))
            grid.addWidget(swatch_button, index // 8, index % 8)
        grid_action = QWidgetAction(menu)
        grid_action.setDefaultWidget(grid_widget)
        menu.addAction(grid_action)
        menu.addSeparator()
        menu.addAction("Custom...").triggered.connect(lambda: callback(None))
        button.setMenu(menu)
        self.set_button_color(button, color)
        return button

    def choose_stroke_color(self, color: str | None = None) -> None:
        self.choose_color("Border/Arrow Color", "stroke", self.stroke_button, color)

    def choose_fill_color(self, color: str | None = None) -> None:
        self.choose_color("Highlight Fill Color", "fill", self.fill_button, color)

    def choose_text_color(self, color: str | None = None) -> None:
        self.choose_color("Text Color", "text_color", self.text_button, color)

    def choose_color(self, title: str, attribute: str, button: QPushButton, value: str | None = None) -> None:
        if value is None:
            color = QColorDialog.getColor(QColor(getattr(self.options, attribute)), self, title)
            if not color.isValid():
                return
            value = color.name()
        setattr(self.options, attribute, value)
        self.set_button_color(button, value)
        self.update_options()

    def set_button_color(self, button: QPushButton, color: str) -> None:
        button.setText(color)
        button.setStyleSheet(f"background-color: {color};")

    def update_options(self) -> None:
        if self._loading:
            return
        self.options.stroke_opacity = self.stroke_opacity.value()
        self.options.fill_opacity = self.fill_opacity.value()
        self.options.text_opacity = self.text_opacity.value()
        self.options.text_size = self.text_size.value()
        self.options.latex_text_enabled = self.latex_text_enabled.isChecked()
        self.options.rounded_highlights = self.rounded_highlights.isChecked()
        self.options_changed.emit(self.options)

    def load_from_item(self, item: dict | None) -> None:
        if item is None:
            return
        item_type = item.get("type")
        self._loading = True
        try:
            if item_type in {"component", "wire", "arrow", "highlight"}:
                self.options.stroke = item.get("stroke", self.options.stroke)
                self.options.stroke_opacity = int(item.get("stroke_opacity", self.options.stroke_opacity))
            if item_type == "highlight":
                self.options.fill = item.get("fill", self.options.fill)
                self.options.fill_opacity = int(item.get("fill_opacity", self.options.fill_opacity))
                self.options.rounded_highlights = bool(item.get("rounded", self.options.rounded_highlights))
            if item_type == "text":
                self.options.text_color = item.get("color", self.options.text_color)
                self.options.text_opacity = int(item.get("opacity", self.options.text_opacity))
                self.options.text_size = int(item.get("size", self.options.text_size))
                self.options.latex_text_enabled = bool(item.get("latex", self.options.latex_text_enabled))
            self.set_button_color(self.stroke_button, self.options.stroke)
            self.set_button_color(self.fill_button, self.options.fill)
            self.set_button_color(self.text_button, self.options.text_color)
            self.stroke_opacity.setValue(self.options.stroke_opacity)
            self.fill_opacity.setValue(self.options.fill_opacity)
            self.text_opacity.setValue(self.options.text_opacity)
            self.text_size.setValue(self.options.text_size)
            self.latex_text_enabled.setChecked(self.options.latex_text_enabled)
            self.rounded_highlights.setChecked(self.options.rounded_highlights)
        finally:
            self._loading = False
