from __future__ import annotations

from PySide6.QtWidgets import QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QVBoxLayout


class ExportOptionsDialog(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Export PNG Options")

        layout = QVBoxLayout(self)
        form = QFormLayout()
        layout.addLayout(form)

        self.scale_combo = QComboBox()
        for label, scale in (("1x (Default)", 1.0), ("2x", 2.0), ("3x", 3.0), ("4x", 4.0)):
            self.scale_combo.addItem(label, scale)
        form.addRow("Quality / Scale", self.scale_combo)

        self.transparent_checkbox = QCheckBox("Transparent background")
        form.addRow("Background", self.transparent_checkbox)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def selected_scale(self) -> float:
        return float(self.scale_combo.currentData())

    def transparent_background(self) -> bool:
        return self.transparent_checkbox.isChecked()
