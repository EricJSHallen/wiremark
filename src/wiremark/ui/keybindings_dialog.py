from __future__ import annotations

from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QKeySequenceEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from wiremark.keybindings import DEFAULT_KEYBINDINGS, default_shortcut_text


class KeybindingsDialog(QDialog):
    def __init__(self, overrides: dict[str, str] | None = None, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Keybindings")
        self.resize(720, 520)
        self.overrides = dict(overrides or {})

        layout = QVBoxLayout(self)
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["Action", "Shortcut", "Default"])
        layout.addWidget(self.table)

        controls = QHBoxLayout()
        change_button = QPushButton("Change...")
        change_button.clicked.connect(self.change_selected_shortcut)
        clear_button = QPushButton("Clear")
        clear_button.clicked.connect(self.clear_selected_shortcut)
        reset_selected_button = QPushButton("Reset Selected")
        reset_selected_button.clicked.connect(self.reset_selected_shortcut)
        reset_all_button = QPushButton("Reset All to Defaults")
        reset_all_button.clicked.connect(self.reset_all_shortcuts)
        for button in (change_button, clear_button, reset_selected_button, reset_all_button):
            controls.addWidget(button)
        layout.addLayout(controls)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.populate_table()

    def populate_table(self) -> None:
        self.table.setRowCount(0)
        for action_id, definition in DEFAULT_KEYBINDINGS.items():
            row = self.table.rowCount()
            self.table.insertRow(row)
            action_item = QTableWidgetItem(definition.label)
            action_item.setData(256, action_id)
            self.table.setItem(row, 0, action_item)
            self.table.setItem(row, 1, QTableWidgetItem(self.shortcut_text(action_id)))
            self.table.setItem(row, 2, QTableWidgetItem(default_shortcut_text(action_id)))

    def shortcut_text(self, action_id: str) -> str:
        return self.overrides.get(action_id, default_shortcut_text(action_id))

    def selected_action_id(self) -> str | None:
        row = self.table.currentRow()
        if row < 0:
            return None
        item = self.table.item(row, 0)
        return str(item.data(256)) if item is not None else None

    def change_selected_shortcut(self) -> None:
        action_id = self.selected_action_id()
        if action_id is None:
            return
        dialog = ShortcutCaptureDialog(self.shortcut_text(action_id), self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        shortcut = dialog.shortcut_text()
        if not shortcut:
            return
        conflict = self.conflicting_action(shortcut, action_id)
        if conflict is not None:
            QMessageBox.warning(self, "Shortcut Conflict", f"{shortcut} is already used by {DEFAULT_KEYBINDINGS[conflict].label}.")
            return
        default = default_shortcut_text(action_id)
        if shortcut == default:
            self.overrides.pop(action_id, None)
        else:
            self.overrides[action_id] = shortcut
        self.populate_table()

    def clear_selected_shortcut(self) -> None:
        action_id = self.selected_action_id()
        if action_id is not None:
            self.overrides[action_id] = ""
            self.populate_table()

    def reset_selected_shortcut(self) -> None:
        action_id = self.selected_action_id()
        if action_id is not None:
            self.overrides.pop(action_id, None)
            self.populate_table()

    def reset_all_shortcuts(self) -> None:
        self.overrides.clear()
        self.populate_table()

    def conflicting_action(self, shortcut: str, current_action_id: str) -> str | None:
        for action_id, definition in DEFAULT_KEYBINDINGS.items():
            if action_id == current_action_id:
                continue
            values = (self.overrides[action_id],) if action_id in self.overrides else definition.shortcuts
            if shortcut in values:
                return action_id
        return None


class ShortcutCaptureDialog(QDialog):
    def __init__(self, current: str, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Change Shortcut")
        layout = QVBoxLayout(self)
        self.editor = QKeySequenceEdit(QKeySequence(current.split(", ")[0] if current else ""))
        layout.addWidget(self.editor)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def shortcut_text(self) -> str:
        return self.editor.keySequence().toString(QKeySequence.SequenceFormat.NativeText)
