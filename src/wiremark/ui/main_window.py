from __future__ import annotations

from pathlib import Path
import json

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QAction, QActionGroup, QDesktopServices, QKeySequence
from PySide6.QtWidgets import (
    QDialog,
    QFileDialog,
    QLabel,
    QListWidget,
    QMainWindow,
    QMessageBox,
    QVBoxLayout,
    QSplitter,
    QTabWidget,
    QToolButton,
    QWidget,
)

from wiremark.canvas import CircuitCanvas
from wiremark.components import COMPONENTS
from wiremark.custom_symbols import custom_symbol_dir, custom_symbols, load_custom_symbols
from wiremark.document import Document
from wiremark.export import export_scene_png
from wiremark.keybindings import load_keybinding_overrides, resolved_keybindings, save_keybinding_overrides
from wiremark.options import ToolOptions
from wiremark.tools import Tool
from wiremark.ui.export_dialog import ExportOptionsDialog
from wiremark.ui.keybindings_dialog import KeybindingsDialog
from wiremark.ui.properties_panel import PropertiesPanel
from wiremark.ui.symbol_editor import SymbolEditorDialog
from wiremark.ui.toolbar import MainToolBar


class DocumentTab(QWidget):
    def __init__(self, document: Document, tool_options: ToolOptions, parent=None) -> None:
        super().__init__(parent)
        self.document = document
        self.canvas = CircuitCanvas(document, tool_options, self)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.canvas)


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Wiremark")
        self.current_tool = Tool.SELECT
        self.untitled_count = 0
        self.tool_options = ToolOptions()
        self.actions_by_id: dict[str, QAction] = {}
        self.keybinding_overrides = load_keybinding_overrides()

        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(True)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.currentChanged.connect(self.update_status)
        new_tab_button = QToolButton()
        new_tab_button.setText("+")
        new_tab_button.setToolTip("New tab")
        new_tab_button.clicked.connect(self.new_document)
        self.tabs.setCornerWidget(new_tab_button, Qt.Corner.TopRightCorner)

        self.component_list = QListWidget()
        load_custom_symbols()
        self.populate_component_list()
        self.component_list.itemClicked.connect(self.select_component_for_placement)

        sidebar = QSplitter(Qt.Orientation.Vertical)
        sidebar.addWidget(self.component_list)
        self.properties_panel = PropertiesPanel(self.tool_options)
        self.properties_panel.options_changed.connect(self.update_tool_options)
        sidebar.addWidget(self.properties_panel)
        sidebar.setSizes([500, 220])

        main_splitter = QSplitter(Qt.Orientation.Horizontal)
        main_splitter.addWidget(sidebar)
        main_splitter.addWidget(self.tabs)
        main_splitter.setSizes([240, 960])
        self.setCentralWidget(main_splitter)

        self.status_label = QLabel("Ready")
        self.statusBar().addWidget(self.status_label)

        self.toolbar = MainToolBar(self)
        self.addToolBar(self.toolbar)
        self.clip_highlights_action: QAction | None = None
        self.configure_tool_actions()
        self.create_menus()
        self.new_document()

    def configure_tool_actions(self) -> None:
        group = QActionGroup(self)
        group.setExclusive(True)
        for tool, action in self.toolbar.tool_actions.items():
            group.addAction(action)
            action.triggered.connect(lambda checked=False, selected_tool=tool: self.set_tool(selected_tool))

    def create_menus(self) -> None:
        file_menu = self.menuBar().addMenu("File")

        new_action = QAction("New", self)
        new_action.setShortcut(QKeySequence.StandardKey.New)
        new_action.triggered.connect(self.new_document)
        self.register_action("file.new", new_action)
        file_menu.addAction(new_action)

        open_action = QAction("Open", self)
        open_action.setShortcut(QKeySequence.StandardKey.Open)
        open_action.triggered.connect(self.open_document)
        self.register_action("file.open", open_action)
        file_menu.addAction(open_action)

        save_action = QAction("Save", self)
        save_action.setShortcut(QKeySequence.StandardKey.Save)
        save_action.triggered.connect(self.save_document)
        self.register_action("file.save", save_action)
        file_menu.addAction(save_action)

        save_as_action = QAction("Save As", self)
        save_as_action.setShortcut(QKeySequence.StandardKey.SaveAs)
        save_as_action.triggered.connect(self.save_document_as)
        self.register_action("file.save_as", save_as_action)
        file_menu.addAction(save_as_action)

        file_menu.addSeparator()

        export_action = QAction("Export PNG", self)
        export_action.triggered.connect(lambda: self.export_png(transparent=False))
        file_menu.addAction(export_action)

        export_transparent_action = QAction("Export Transparent PNG", self)
        export_transparent_action.triggered.connect(lambda: self.export_png(transparent=True))
        file_menu.addAction(export_transparent_action)

        export_options_action = QAction("Export PNG With Options...", self)
        export_options_action.triggered.connect(self.export_png_with_options)
        file_menu.addAction(export_options_action)

        file_menu.addSeparator()

        quit_action = QAction("Quit", self)
        quit_action.setShortcut(QKeySequence.StandardKey.Quit)
        quit_action.triggered.connect(self.close)
        self.register_action("file.quit", quit_action)
        file_menu.addAction(quit_action)

        edit_menu = self.menuBar().addMenu("Edit")
        undo_action = QAction("Undo", self)
        undo_action.setShortcut(QKeySequence.StandardKey.Undo)
        undo_action.triggered.connect(lambda: self.current_canvas_action("undo"))
        self.register_action("edit.undo", undo_action)
        edit_menu.addAction(undo_action)
        redo_action = QAction("Redo", self)
        redo_action.setShortcuts([
            QKeySequence("Ctrl+Y"),
            QKeySequence("Ctrl+Shift+Z"),
        ])
        redo_action.triggered.connect(lambda: self.current_canvas_action("redo"))
        self.register_action("edit.redo", redo_action)
        edit_menu.addAction(redo_action)
        edit_menu.addSeparator()
        edit_menu.addAction("Cut")
        copy_action = QAction("Copy", self)
        copy_action.setShortcut(QKeySequence.StandardKey.Copy)
        copy_action.triggered.connect(lambda: self.current_canvas_action("copy_selected_items"))
        self.register_action("edit.copy", copy_action)
        edit_menu.addAction(copy_action)
        paste_action = QAction("Paste", self)
        paste_action.setShortcut(QKeySequence.StandardKey.Paste)
        paste_action.triggered.connect(lambda: self.current_canvas_action("paste_clipboard_items"))
        self.register_action("edit.paste", paste_action)
        edit_menu.addAction(paste_action)
        delete_action = QAction("Delete", self)
        delete_action.setShortcut(QKeySequence(Qt.Key.Key_Delete))
        delete_action.triggered.connect(lambda: self.current_canvas_action("delete_selected_items"))
        self.register_action("edit.delete", delete_action)
        edit_menu.addAction(delete_action)
        edit_menu.addAction("Duplicate")
        rotate_action = QAction("Rotate", self)
        rotate_action.setShortcut(QKeySequence("R"))
        rotate_action.triggered.connect(lambda: self.current_canvas_action("rotate_current_context"))
        self.register_action("edit.rotate", rotate_action)
        edit_menu.addAction(rotate_action)

        arrange_menu = self.menuBar().addMenu("Arrange")
        bring_forward_action = QAction("Bring Forward", self)
        bring_forward_action.setShortcut(QKeySequence("Ctrl+]"))
        bring_forward_action.triggered.connect(lambda: self.current_canvas_action("bring_selected_forward"))
        self.register_action("arrange.bring_forward", bring_forward_action)
        arrange_menu.addAction(bring_forward_action)
        send_backward_action = QAction("Send Backward", self)
        send_backward_action.setShortcut(QKeySequence("Ctrl+["))
        send_backward_action.triggered.connect(lambda: self.current_canvas_action("send_selected_backward"))
        self.register_action("arrange.send_backward", send_backward_action)
        arrange_menu.addAction(send_backward_action)
        bring_to_front_action = QAction("Bring To Front", self)
        bring_to_front_action.setShortcut(QKeySequence("Ctrl+Shift+]"))
        bring_to_front_action.triggered.connect(lambda: self.current_canvas_action("bring_selected_to_front"))
        self.register_action("arrange.bring_to_front", bring_to_front_action)
        arrange_menu.addAction(bring_to_front_action)
        send_to_back_action = QAction("Send To Back", self)
        send_to_back_action.setShortcut(QKeySequence("Ctrl+Shift+["))
        send_to_back_action.triggered.connect(lambda: self.current_canvas_action("send_selected_to_back"))
        self.register_action("arrange.send_to_back", send_to_back_action)
        arrange_menu.addAction(send_to_back_action)

        view_menu = self.menuBar().addMenu("View")
        zoom_in_action = QAction("Zoom In", self)
        zoom_in_action.setShortcuts([QKeySequence("Ctrl++"), QKeySequence("Ctrl+=")])
        zoom_in_action.triggered.connect(lambda: self.current_canvas_action("zoom_by", 1.15))
        self.register_action("view.zoom_in", zoom_in_action)
        view_menu.addAction(zoom_in_action)
        zoom_out_action = QAction("Zoom Out", self)
        zoom_out_action.setShortcut(QKeySequence("Ctrl+-"))
        zoom_out_action.triggered.connect(lambda: self.current_canvas_action("zoom_by", 1 / 1.15))
        self.register_action("view.zoom_out", zoom_out_action)
        view_menu.addAction(zoom_out_action)
        reset_zoom_action = QAction("Reset Zoom", self)
        reset_zoom_action.setShortcut(QKeySequence("Ctrl+0"))
        reset_zoom_action.triggered.connect(lambda: self.current_canvas_action("reset_zoom"))
        self.register_action("view.reset_zoom", reset_zoom_action)
        view_menu.addAction(reset_zoom_action)
        fit_circuit_action = QAction("Fit Circuit To View", self)
        fit_circuit_action.setShortcut(QKeySequence("F"))
        fit_circuit_action.triggered.connect(lambda: self.current_canvas_action("fit_to_circuit"))
        self.register_action("view.fit_circuit", fit_circuit_action)
        view_menu.addAction(fit_circuit_action)
        view_menu.addSeparator()
        view_menu.addAction("Toggle Grid", lambda: self.current_canvas_action("toggle_grid"))
        view_menu.addAction("Toggle Snap", lambda: self.current_canvas_action("toggle_snap"))
        self.clip_highlights_action = QAction("Clip Overlapping Highlights", self)
        self.clip_highlights_action.setCheckable(True)
        self.clip_highlights_action.triggered.connect(self.set_clip_overlapping_highlights)
        view_menu.addAction(self.clip_highlights_action)

        insert_menu = self.menuBar().addMenu("Insert")
        select_action = QAction("Select Tool", self)
        select_action.setShortcut(QKeySequence("V"))
        select_action.triggered.connect(lambda: self.set_tool(Tool.SELECT))
        self.register_action("tool.select", select_action)
        insert_menu.addAction(select_action)
        wire_action = QAction("Wire", self)
        wire_action.setShortcut(QKeySequence("W"))
        wire_action.triggered.connect(lambda: self.set_tool(Tool.WIRE))
        self.register_action("tool.wire", wire_action)
        insert_menu.addAction(wire_action)
        direct_wire_action = QAction("Direct Wire", self)
        direct_wire_action.setShortcut(QKeySequence("D"))
        direct_wire_action.triggered.connect(lambda: self.set_tool(Tool.DIRECT_WIRE))
        self.register_action("tool.direct_wire", direct_wire_action)
        insert_menu.addAction(direct_wire_action)
        text_action = QAction("Text", self)
        text_action.setShortcut(QKeySequence("T"))
        text_action.triggered.connect(lambda: self.set_tool(Tool.TEXT))
        self.register_action("tool.text", text_action)
        insert_menu.addAction(text_action)
        arrow_action = QAction("Arrow", self)
        arrow_action.setShortcut(QKeySequence("A"))
        arrow_action.triggered.connect(lambda: self.set_tool(Tool.ARROW))
        self.register_action("tool.arrow", arrow_action)
        insert_menu.addAction(arrow_action)
        highlight_action = QAction("Highlight Box", self)
        highlight_action.setShortcut(QKeySequence("H"))
        highlight_action.triggered.connect(lambda: self.set_tool(Tool.HIGHLIGHT))
        self.register_action("tool.highlight", highlight_action)
        insert_menu.addAction(highlight_action)

        options_menu = self.menuBar().addMenu("Options")
        keybindings_action = QAction("Keybindings...", self)
        keybindings_action.triggered.connect(self.open_keybindings_dialog)
        options_menu.addAction(keybindings_action)

        help_menu = self.menuBar().addMenu("Help")
        help_menu.addAction("About", self.show_about)

        dev_menu = self.menuBar().addMenu("Dev")
        dev_menu.addAction("Reload Symbols", self.reload_symbols)
        dev_menu.addAction("Open Custom Symbols Folder", self.open_custom_symbols_folder)
        dev_menu.addAction("Create Custom Symbol Template", self.create_custom_symbol_template)
        dev_menu.addAction("Import Custom Symbol JSON", self.import_custom_symbol_json)
        dev_menu.addAction("Open Symbol Diagram Maker", self.open_symbol_editor)

        cancel_action = QAction("Cancel", self)
        cancel_action.setShortcut(QKeySequence("Esc"))
        cancel_action.triggered.connect(self.cancel_current_tool)
        self.register_action("tool.cancel", cancel_action)
        self.addAction(cancel_action)
        self.apply_keybindings()

    def register_action(self, action_id: str, action: QAction) -> None:
        self.actions_by_id[action_id] = action

    def apply_keybindings(self) -> None:
        for action_id, shortcuts in resolved_keybindings(self.keybinding_overrides).items():
            action = self.actions_by_id.get(action_id)
            if action is not None:
                action.setShortcuts([QKeySequence(shortcut) for shortcut in shortcuts])

    def open_keybindings_dialog(self) -> None:
        dialog = KeybindingsDialog(self.keybinding_overrides, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        self.keybinding_overrides = dict(dialog.overrides)
        save_keybinding_overrides(self.keybinding_overrides)
        self.apply_keybindings()

    def current_tab(self) -> DocumentTab | None:
        widget = self.tabs.currentWidget()
        return widget if isinstance(widget, DocumentTab) else None

    def populate_component_list(self) -> None:
        self.component_list.clear()
        for component in COMPONENTS:
            self.component_list.addItem(component.name)
            self.component_list.item(self.component_list.count() - 1).setData(
                Qt.ItemDataRole.UserRole, component.key
            )
        for symbol in custom_symbols().values():
            self.component_list.addItem(f"Custom: {symbol.name}")
            self.component_list.item(self.component_list.count() - 1).setData(
                Qt.ItemDataRole.UserRole, symbol.key
            )

    def reload_symbols(self) -> None:
        try:
            load_custom_symbols()
        except Exception as exc:
            QMessageBox.warning(self, "Custom Symbol Error", str(exc))
            return
        self.populate_component_list()
        self.status_label.setText("Reloaded custom symbols")

    def open_custom_symbols_folder(self) -> None:
        path = custom_symbol_dir()
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))

    def import_custom_symbol_json(self) -> None:
        filename, _ = QFileDialog.getOpenFileName(
            self,
            "Import Custom Symbol JSON",
            str(custom_symbol_dir()),
            "JSON Files (*.json);;All Files (*)",
        )
        if not filename:
            return
        source = Path(filename)
        target = custom_symbol_dir() / source.name
        if source.resolve() != target.resolve():
            target.write_text(source.read_text(encoding="utf-8"), encoding="utf-8")
        self.reload_symbols()

    def open_symbol_editor(self) -> None:
        dialog = SymbolEditorDialog(self)
        dialog.symbol_saved.connect(self.reload_symbols)
        dialog.exec()

    def create_custom_symbol_template(self) -> None:
        path = custom_symbol_dir() / "my_symbol.json"
        if not path.exists():
            path.write_text(
                json.dumps(
                    {
                        "key": "my_symbol",
                        "name": "My Symbol",
                        "terminals": [[-40, 0], [40, 0]],
                        "primitives": [
                            {"type": "line", "points": [[-40, 0], [-20, 0]]},
                            {"type": "rect", "rect": [-20, -20, 40, 40]},
                            {"type": "line", "points": [[20, 0], [40, 0]]},
                        ],
                    },
                    indent=2,
                )
                + "\n",
                encoding="utf-8",
            )
        self.open_custom_symbols_folder()

    def current_canvas_action(self, method_name: str, *args) -> None:
        tab = self.current_tab()
        if tab is None:
            return
        getattr(tab.canvas, method_name)(*args)
        if tab.canvas.current_tool != self.current_tool:
            self.current_tool = tab.canvas.current_tool
            action = self.toolbar.tool_actions.get(self.current_tool)
            if action is not None:
                action.setChecked(True)
        self.update_status()

    def set_clip_overlapping_highlights(self, checked: bool) -> None:
        tab = self.current_tab()
        if tab is None:
            return
        tab.canvas.toggle_clip_overlapping_highlights(checked)
        self.update_status()

    def new_document(self) -> None:
        self.untitled_count += 1
        document = Document(title=f"Untitled {self.untitled_count}")
        tab = DocumentTab(document, self.tool_options, self)
        tab.canvas.selection_changed_callback = self.properties_panel.load_from_item
        index = self.tabs.addTab(tab, document.title)
        self.tabs.setCurrentIndex(index)
        tab.canvas.set_tool(self.current_tool)
        self.update_status()

    def open_document(self) -> None:
        filename, _ = QFileDialog.getOpenFileName(
            self,
            "Open Wiremark Project",
            str(Path.home()),
            "Wiremark Files (*.wiremark);;JSON Files (*.json);;All Files (*)",
        )
        if not filename:
            return

        document = Document.load(Path(filename))
        tab = DocumentTab(document, self.tool_options, self)
        tab.canvas.selection_changed_callback = self.properties_panel.load_from_item
        index = self.tabs.addTab(tab, document.path.name if document.path else document.title)
        self.tabs.setCurrentIndex(index)
        tab.canvas.set_tool(self.current_tool)
        self.update_status()

    def save_document(self) -> None:
        tab = self.current_tab()
        if tab is None:
            return
        if tab.document.path is None:
            self.save_document_as()
            return
        tab.document.save()
        self.tabs.setTabText(self.tabs.currentIndex(), tab.document.path.name)
        self.update_status()

    def save_document_as(self) -> None:
        tab = self.current_tab()
        if tab is None:
            return
        filename, _ = QFileDialog.getSaveFileName(
            self,
            "Save Wiremark Project",
            str(Path.home() / f"{tab.document.title}.wiremark"),
            "Wiremark Files (*.wiremark);;JSON Files (*.json);;All Files (*)",
        )
        if not filename:
            return

        path = Path(filename)
        if path.suffix == "":
            path = path.with_suffix(".wiremark")
        tab.document.save(path)
        self.tabs.setTabText(self.tabs.currentIndex(), path.name)
        self.update_status()

    def export_png(self, transparent: bool = False) -> None:
        tab = self.current_tab()
        if tab is None:
            return
        filename, _ = QFileDialog.getSaveFileName(
            self,
            "Export PNG",
            str(Path.home() / f"{tab.document.title}.png"),
            "PNG Images (*.png);;All Files (*)",
        )
        if not filename:
            return

        path = Path(filename)
        if path.suffix == "":
            path = path.with_suffix(".png")
        export_scene_png(tab.canvas.scene, path, transparent=transparent)
        self.status_label.setText(f"Exported {path.name}")

    def export_png_with_options(self) -> None:
        tab = self.current_tab()
        if tab is None:
            return
        dialog = ExportOptionsDialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        filename, _ = QFileDialog.getSaveFileName(
            self,
            "Export PNG",
            str(Path.home() / f"{tab.document.title}.png"),
            "PNG Images (*.png);;All Files (*)",
        )
        if not filename:
            return

        path = Path(filename)
        if path.suffix == "":
            path = path.with_suffix(".png")
        scale = dialog.selected_scale()
        export_scene_png(
            tab.canvas.scene,
            path,
            transparent=dialog.transparent_background(),
            scale=scale,
        )
        self.status_label.setText(f"Exported {path.name} at {scale:g}x")

    def close_tab(self, index: int) -> None:
        self.tabs.removeTab(index)
        self.update_status()

    def set_tool(self, tool: Tool) -> None:
        self.current_tool = tool
        action = self.toolbar.tool_actions.get(tool)
        if action is not None:
            action.setChecked(True)
        tab = self.current_tab()
        if tab is not None:
            tab.canvas.set_tool(tool)
            tab.canvas.setFocus()
        self.update_status()

    def select_component_for_placement(self, item) -> None:
        component_key = item.data(Qt.ItemDataRole.UserRole)
        tab = self.current_tab()
        if tab is None or not component_key:
            return
        self.current_tool = Tool.COMPONENT
        tab.canvas.set_component_for_placement(component_key)
        tab.canvas.setFocus()
        self.toolbar.tool_actions[Tool.SELECT].setChecked(False)
        self.status_label.setText(f"Placing: {item.text()} | Click on the grid to place")

    def update_tool_options(self, options: ToolOptions) -> None:
        tab = self.current_tab()
        if tab is not None:
            tab.canvas.apply_or_set_tool_options(options)

    def cancel_current_tool(self) -> None:
        tab = self.current_tab()
        if tab is None:
            return
        tab.canvas.cancel_current_tool()
        self.current_tool = Tool.SELECT
        self.toolbar.tool_actions[Tool.SELECT].setChecked(True)
        self.update_status()

    def update_status(self) -> None:
        tab = self.current_tab()
        if tab is None:
            self.status_label.setText("No document")
            return
        snap = "on" if tab.canvas.snap_enabled else "off"
        grid = "visible" if tab.canvas.grid_visible else "hidden"
        if self.clip_highlights_action is not None:
            self.clip_highlights_action.setChecked(tab.document.clip_overlapping_highlights)
        self.status_label.setText(
            f"Tool: {self.current_tool.value} | Grid: {tab.document.grid_size}px {grid} | Snap: {snap}"
        )

    def show_about(self) -> None:
        QMessageBox.about(
            self,
            "About Wiremark",
            "Wiremark is a small grid-based circuit diagram editor for Linux desktop use.",
        )
