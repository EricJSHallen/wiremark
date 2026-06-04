from __future__ import annotations

from copy import deepcopy

from PySide6.QtCore import QPoint, QRectF, Qt
from PySide6.QtGui import QColor, QKeySequence, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QGraphicsItem, QGraphicsRectItem, QGraphicsScene, QGraphicsView, QInputDialog, QLineEdit

from wiremark.document import DEFAULT_GRID_SIZE, Document
from wiremark.geometry import orthogonal_wire_points
from wiremark.options import ToolOptions
from wiremark.symbols import ITEM_INDEX_ROLE, default_layer, highlight_path, item_layer, item_z_value, make_component_item, make_item, make_item_with_visible_path
from wiremark.tools import Tool


HANDLE_INDEX_ROLE = 10
HANDLE_KIND_ROLE = 11
HANDLE_POINT_ROLE = 12
OVERLAY_KIND_ROLE = 13


class CircuitScene(QGraphicsScene):
    def __init__(self, document: Document, parent=None) -> None:
        super().__init__(parent)
        self.document = document
        self.setSceneRect(QRectF(-2000, -2000, 4000, 4000))
        self.setBackgroundBrush(QColor(document.background))


class CircuitCanvas(QGraphicsView):
    def __init__(self, document: Document, tool_options: ToolOptions | None = None, parent=None) -> None:
        super().__init__(parent)
        self.document = document
        self.tool_options = tool_options or ToolOptions()
        self.grid_size = document.grid_size or DEFAULT_GRID_SIZE
        self.grid_visible = True
        self.snap_enabled = True
        self._zoom = 1.0
        self.current_tool = Tool.SELECT
        self.selected_component_key: str | None = None
        self.placement_rotation = 0
        self.last_component_preview_pos: tuple[int, int] | None = None
        self.pending_point: tuple[int, int] | None = None
        self.pending_arrow_points: list[tuple[int, int]] = []
        self.preview_item: QGraphicsItem | None = None
        self.document_graphics_items: list[QGraphicsItem] = []
        self.selection_overlays: list[QGraphicsItem] = []
        self.edit_handle_overlays: list[QGraphicsItem] = []
        self.selection_changed_callback = None
        self.is_panning = False
        self.last_pan_pos = QPoint()
        self.is_dragging_items = False
        self.is_dragging_handle = False
        self.active_handle: dict | None = None
        self.handle_drag_before: list[dict] | None = None
        self.drag_start_scene: tuple[float, float] | None = None
        self.drag_original_indexes: list[int] = []
        self.drag_original_positions: dict[int, tuple[float, float]] = {}
        self.drag_last_delta = (0, 0)
        self.clipboard_items: list[dict] = []
        self.undo_stack: list[list[dict]] = []
        self.redo_stack: list[list[dict]] = []

        self.scene = CircuitScene(document, self)
        self.setScene(self.scene)
        self.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing)
        self.setDragMode(QGraphicsView.DragMode.RubberBandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.AnchorViewCenter)
        self.setViewportUpdateMode(QGraphicsView.ViewportUpdateMode.FullViewportUpdate)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.scene.selectionChanged.connect(self.handle_selection_changed)
        self.load_document_items()

    def set_tool_options(self, options: ToolOptions) -> None:
        self.tool_options = options

    def apply_or_set_tool_options(self, options: ToolOptions) -> None:
        self.tool_options = options
        selected = self.selected_document_graphics_items()
        if not selected:
            return
        before = deepcopy(self.document.items)
        changed = False
        selected_indexes = [int(item.data(ITEM_INDEX_ROLE)) for item in selected]
        for scene_item in selected:
            item = self.document.items[int(scene_item.data(ITEM_INDEX_ROLE))]
            if self.apply_options_to_item(item, options):
                changed = True
        if changed:
            self.undo_stack.append(before)
            self.redo_stack.clear()
            self.document.modified = True
            self.load_document_items()
            self.restore_selection(selected_indexes)

    def apply_options_to_item(self, item: dict, options: ToolOptions) -> bool:
        item_type = item.get("type")
        before = dict(item)
        if item_type in {"component", "wire"}:
            item["stroke"] = options.stroke
            item["stroke_opacity"] = options.stroke_opacity
        elif item_type == "arrow":
            item["stroke"] = options.stroke
            item["stroke_opacity"] = options.stroke_opacity
        elif item_type == "highlight":
            item["stroke"] = options.stroke
            item["stroke_opacity"] = options.stroke_opacity
            item["fill"] = options.fill
            item["fill_opacity"] = options.fill_opacity
            item["rounded"] = options.rounded_highlights
        elif item_type == "text":
            item["color"] = options.text_color
            item["opacity"] = options.text_opacity
            item["size"] = options.text_size
            item["latex"] = options.latex_text_enabled
        return item != before

    def set_tool(self, tool: Tool) -> None:
        self.current_tool = tool
        self.pending_point = None
        self.pending_arrow_points = []
        self.clear_preview()
        if tool != Tool.COMPONENT:
            self.selected_component_key = None
        self.setDragMode(
            QGraphicsView.DragMode.RubberBandDrag
            if tool == Tool.SELECT
            else QGraphicsView.DragMode.NoDrag
        )
        self.setCursor(
            Qt.CursorShape.ArrowCursor
            if tool == Tool.SELECT
            else Qt.CursorShape.CrossCursor
        )

    def set_component_for_placement(self, component_key: str) -> None:
        if component_key != self.selected_component_key:
            self.placement_rotation = 0
        self.selected_component_key = component_key
        self.set_tool(Tool.COMPONENT)
        self.selected_component_key = component_key

    def cancel_current_tool(self) -> None:
        self.pending_point = None
        self.pending_arrow_points = []
        self.selected_component_key = None
        self.clear_preview()
        self.set_tool(Tool.SELECT)

    def load_document_items(self) -> None:
        self.clear_selection_overlays()
        self.clear_edit_handle_overlays()
        self.scene.clear()
        self.document_graphics_items = []
        self.preview_item = None
        visible_highlight_paths = self.visible_highlight_paths() if self.document.clip_overlapping_highlights else {}
        for index, item in enumerate(self.document.items):
            scene_item = make_item_with_visible_path(item, index, visible_highlight_paths.get(index))
            self.document_graphics_items.append(scene_item)
            self.scene.addItem(scene_item)
        self.update_selection_overlays()

    def visible_highlight_paths(self) -> dict[int, QPainterPath]:
        highlight_indexes = [
            index
            for index, item in enumerate(self.document.items)
            if item.get("type") == "highlight"
        ]
        paths = {index: highlight_path(self.document.items[index]) for index in highlight_indexes}
        visible_paths = {}
        for index in highlight_indexes:
            occluding_path = QPainterPath()
            for other_index in highlight_indexes:
                if self.highlight_is_above(other_index, index):
                    occluding_path = occluding_path.united(paths[other_index])
            visible_paths[index] = paths[index].subtracted(occluding_path)
        return visible_paths

    def highlight_is_above(self, candidate_index: int, base_index: int) -> bool:
        return item_z_value(self.document.items[candidate_index], candidate_index) > item_z_value(
            self.document.items[base_index], base_index
        )

    def add_document_item(self, item: dict) -> None:
        self.push_history()
        self.document.items.append(item)
        self.document.modified = True
        self.load_document_items()

    def push_history(self) -> None:
        self.undo_stack.append(deepcopy(self.document.items))
        self.redo_stack.clear()
        if len(self.undo_stack) > 100:
            self.undo_stack.pop(0)

    def undo(self) -> None:
        if not self.undo_stack:
            return
        self.redo_stack.append(deepcopy(self.document.items))
        self.document.items = self.undo_stack.pop()
        self.document.modified = True
        self.load_document_items()

    def redo(self) -> None:
        if not self.redo_stack:
            return
        self.undo_stack.append(deepcopy(self.document.items))
        self.document.items = self.redo_stack.pop()
        self.document.modified = True
        self.load_document_items()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.MiddleButton:
            self.is_panning = True
            self.last_pan_pos = event.position().toPoint()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            event.accept()
            return
        if self.current_tool == Tool.SELECT and event.button() == Qt.MouseButton.LeftButton:
            scene_pos = self.mapToScene(event.position().toPoint())
            handle = self.edit_handle_at(scene_pos)
            if handle is not None:
                self.begin_handle_drag(handle)
                event.accept()
                return
            document_item = self.document_graphics_item_at(scene_pos)
            if event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
                self.toggle_item_selection_at(scene_pos)
                event.accept()
                return
            if document_item is not None:
                self.setCursor(Qt.CursorShape.ClosedHandCursor)
        if event.button() != Qt.MouseButton.LeftButton or self.current_tool == Tool.SELECT:
            super().mousePressEvent(event)
            if event.button() == Qt.MouseButton.LeftButton and self.current_tool == Tool.SELECT:
                scene_pos = self.mapToScene(event.position().toPoint())
                if self.document_graphics_item_at(scene_pos) is not None:
                    self.begin_snapped_drag(scene_pos.x(), scene_pos.y())
            return

        scene_pos = self.mapToScene(event.position().toPoint())
        x, y = self.snap_point(scene_pos.x(), scene_pos.y())

        if self.current_tool == Tool.COMPONENT:
            self.place_component(x, y)
        elif self.current_tool == Tool.WIRE:
            self.place_two_point_item("wire", x, y, "#000000")
        elif self.current_tool == Tool.DIRECT_WIRE:
            self.place_two_point_item("wire", x, y, "#000000", route="direct")
        elif self.current_tool == Tool.ARROW:
            self.place_arrow_point(x, y)
        elif self.current_tool == Tool.HIGHLIGHT:
            self.place_two_point_item(
                "highlight",
                x,
                y,
                self.tool_options.stroke,
                fill=self.tool_options.fill,
            )
        elif self.current_tool == Tool.TEXT:
            self.place_text(x, y)

        event.accept()

    def mouseMoveEvent(self, event) -> None:
        if self.is_panning:
            pos = event.position().toPoint()
            delta = pos - self.last_pan_pos
            self.last_pan_pos = pos
            self.horizontalScrollBar().setValue(self.horizontalScrollBar().value() - delta.x())
            self.verticalScrollBar().setValue(self.verticalScrollBar().value() - delta.y())
            event.accept()
            return
        if self.current_tool == Tool.COMPONENT:
            scene_pos = self.mapToScene(event.position().toPoint())
            snapped = self.snap_point(scene_pos.x(), scene_pos.y())
            self.update_component_preview(snapped)
        elif self.current_tool in {Tool.WIRE, Tool.DIRECT_WIRE, Tool.HIGHLIGHT, Tool.ARROW}:
            scene_pos = self.mapToScene(event.position().toPoint())
            self.update_drawing_preview(self.snap_point(scene_pos.x(), scene_pos.y()))
        else:
            if self.is_dragging_handle and event.buttons() & Qt.MouseButton.LeftButton:
                scene_pos = self.mapToScene(event.position().toPoint())
                self.update_handle_drag(scene_pos.x(), scene_pos.y())
                event.accept()
                return
            if self.is_dragging_items and event.buttons() & Qt.MouseButton.LeftButton:
                scene_pos = self.mapToScene(event.position().toPoint())
                self.update_snapped_drag(scene_pos.x(), scene_pos.y())
            self.update_hover_cursor(event.position().toPoint())
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.MiddleButton:
            self.is_panning = False
            self.setCursor(Qt.CursorShape.ArrowCursor if self.current_tool == Tool.SELECT else Qt.CursorShape.CrossCursor)
            event.accept()
            return
        super().mouseReleaseEvent(event)
        if self.current_tool == Tool.SELECT and event.button() == Qt.MouseButton.LeftButton:
            if self.is_dragging_handle:
                self.finish_handle_drag()
            elif self.is_dragging_items:
                self.finish_snapped_drag()
            else:
                self.sync_moved_items()
            self.setCursor(Qt.CursorShape.OpenHandCursor)

    def mouseDoubleClickEvent(self, event) -> None:
        if self.current_tool == Tool.SELECT and event.button() == Qt.MouseButton.LeftButton:
            scene_pos = self.mapToScene(event.position().toPoint())
            item = self.document_graphics_item_at(scene_pos)
            if item is not None:
                index = int(item.data(ITEM_INDEX_ROLE))
                if 0 <= index < len(self.document.items) and self.document.items[index].get("type") == "text":
                    self.prompt_edit_text_item(index)
                    event.accept()
                    return
        super().mouseDoubleClickEvent(event)

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key.Key_Escape:
            self.cancel_current_tool()
            event.accept()
            return
        if event.matches(QKeySequence.StandardKey.Undo):
            self.undo()
            event.accept()
            return
        if event.matches(QKeySequence.StandardKey.Copy):
            self.copy_selected_items()
            event.accept()
            return
        if event.matches(QKeySequence.StandardKey.Paste):
            self.paste_clipboard_items()
            event.accept()
            return
        if event.matches(QKeySequence.StandardKey.Redo) or (
            event.key() == Qt.Key.Key_Z
            and event.modifiers()
            == (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
        ):
            self.redo()
            event.accept()
            return
        if event.key() in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace):
            self.delete_selected_items()
            event.accept()
            return
        if event.key() == Qt.Key.Key_R:
            if self.current_tool == Tool.COMPONENT:
                self.rotate_component_preview()
                event.accept()
                return
            self.rotate_selected_items()
            event.accept()
            return
        super().keyPressEvent(event)

    def place_component(self, x: int, y: int) -> None:
        if not self.selected_component_key:
            return
        self.add_document_item(
            {
                "type": "component",
                "component": self.selected_component_key,
                "x": x,
                "y": y,
                "rotation": self.placement_rotation,
                "stroke": "#000000",
                "fill": None,
                "label": "",
                "layer": default_layer({"type": "component"}),
            }
        )
        if self.selected_component_key:
            self.set_component_for_placement(self.selected_component_key)
            self.update_component_preview((x, y))

    def place_two_point_item(
        self,
        item_type: str,
        x: int,
        y: int,
        stroke: str,
        fill: str | None = None,
        route: str | None = None,
    ) -> None:
        if self.pending_point is None:
            self.pending_point = (x, y)
            self.update_drawing_preview((x, y))
            return

        start = self.pending_point
        self.pending_point = None
        self.clear_preview()
        points = (
            orthogonal_wire_points(start, (x, y))
            if item_type == "wire" and route != "direct"
            else [list(start), [x, y]]
        )
        item = {"type": item_type, "points": points, "stroke": stroke, "layer": default_layer({"type": item_type})}
        if route is not None:
            item["route"] = route
        if fill is not None:
            item["fill"] = fill
        if item_type == "highlight":
            item["stroke_opacity"] = self.tool_options.stroke_opacity
            item["fill_opacity"] = self.tool_options.fill_opacity
            item["rounded"] = self.tool_options.rounded_highlights
        self.add_document_item(item)

    def place_arrow_point(self, x: int, y: int) -> None:
        self.pending_arrow_points.append((x, y))
        if len(self.pending_arrow_points) < 3:
            self.update_drawing_preview((x, y))
            return

        start, end, control = self.pending_arrow_points
        self.pending_arrow_points = []
        self.clear_preview()
        self.add_document_item(
            {
                "type": "arrow",
                "points": [list(start), list(control), list(end)],
                "stroke": self.tool_options.stroke,
                "stroke_opacity": self.tool_options.stroke_opacity,
                "layer": default_layer({"type": "arrow"}),
            }
        )

    def place_text(self, x: int, y: int) -> None:
        text, ok = QInputDialog.getText(self, "Add Text", "Text:")
        if not ok or not text:
            return
        self.add_document_item(
            {
                "type": "text",
                "x": x,
                "y": y,
                "text": text,
                "size": self.tool_options.text_size,
                "color": self.tool_options.text_color,
                "opacity": self.tool_options.text_opacity,
                "latex": self.tool_options.latex_text_enabled,
                "layer": default_layer({"type": "text"}),
            }
        )

    def delete_selected_items(self) -> None:
        indexes = sorted(
            {
                int(document_item.data(ITEM_INDEX_ROLE))
                for document_item in self.selected_document_graphics_items()
            },
            reverse=True,
        )
        if not indexes:
            return
        self.push_history()
        for index in indexes:
            if 0 <= index < len(self.document.items):
                self.document.items.pop(index)
        self.document.modified = True
        self.load_document_items()

    def rotate_selected_items(self) -> None:
        changed = False
        before = deepcopy(self.document.items)
        for scene_item in self.selected_document_graphics_items():
            index = scene_item.data(ITEM_INDEX_ROLE)
            document_item = self.document.items[int(index)]
            item_type = document_item.get("type")
            if item_type in {"component", "text"}:
                document_item["rotation"] = (int(document_item.get("rotation", 0)) + 90) % 360
                changed = True
            elif item_type in {"wire", "arrow", "highlight"}:
                points = document_item.get("points", [])
                if points:
                    document_item["points"] = self.rotated_points(points)
                    changed = True
        if changed:
            self.undo_stack.append(before)
            self.redo_stack.clear()
            self.document.modified = True
            self.load_document_items()

    def rotate_selected_components(self) -> None:
        self.rotate_selected_items()

    def rotate_current_context(self) -> None:
        if self.current_tool == Tool.COMPONENT:
            self.rotate_component_preview()
            return
        self.rotate_selected_items()

    def bring_selected_forward(self) -> None:
        self.adjust_selected_layers(1)

    def send_selected_backward(self) -> None:
        self.adjust_selected_layers(-1)

    def bring_selected_to_front(self) -> None:
        selected_indexes = self.selected_document_indexes()
        if not selected_indexes:
            return
        top_layer = max((item_layer(item) for item in self.document.items), default=0)
        self.set_selected_layer(top_layer + 1, selected_indexes)

    def send_selected_to_back(self) -> None:
        selected_indexes = self.selected_document_indexes()
        if not selected_indexes:
            return
        bottom_layer = min((item_layer(item) for item in self.document.items), default=0)
        self.set_selected_layer(bottom_layer - 1, selected_indexes)

    def adjust_selected_layers(self, delta: int) -> None:
        selected_indexes = self.selected_document_indexes()
        if not selected_indexes:
            return
        before = deepcopy(self.document.items)
        for index in selected_indexes:
            self.document.items[index]["layer"] = item_layer(self.document.items[index]) + delta
        self.undo_stack.append(before)
        self.redo_stack.clear()
        self.document.modified = True
        self.load_document_items()
        self.restore_selection(selected_indexes)

    def set_selected_layer(self, layer: int, selected_indexes: list[int]) -> None:
        before = deepcopy(self.document.items)
        for index in selected_indexes:
            self.document.items[index]["layer"] = layer
        self.undo_stack.append(before)
        self.redo_stack.clear()
        self.document.modified = True
        self.load_document_items()
        self.restore_selection(selected_indexes)

    def selected_document_indexes(self) -> list[int]:
        indexes = []
        for scene_item in self.selected_document_graphics_items():
            index = int(scene_item.data(ITEM_INDEX_ROLE))
            if 0 <= index < len(self.document.items):
                indexes.append(index)
        return indexes

    def rotated_points(self, points: list[list[int]]) -> list[list[int]]:
        xs = [point[0] for point in points]
        ys = [point[1] for point in points]
        cx = (min(xs) + max(xs)) / 2
        cy = (min(ys) + max(ys)) / 2
        rotated = []
        for x, y in points:
            nx = cx - (y - cy)
            ny = cy + (x - cx)
            rotated.append(list(self.snap_point(nx, ny)))
        return rotated

    def sync_moved_items(self) -> None:
        changed = False
        before = deepcopy(self.document.items)
        for scene_item in self.selected_document_graphics_items():
            index = scene_item.data(ITEM_INDEX_ROLE)
            document_item = self.document.items[int(index)]
            x, y = self.snap_point(scene_item.pos().x(), scene_item.pos().y())
            if document_item.get("type") in {"component", "text"}:
                if document_item.get("x") != x or document_item.get("y") != y:
                    document_item["x"] = x
                    document_item["y"] = y
                    changed = True
            elif x != 0 or y != 0:
                self.apply_item_delta(document_item, x, y)
                changed = True

        if changed:
            self.undo_stack.append(before)
            self.redo_stack.clear()
            self.document.modified = True
            self.load_document_items()

    def apply_item_delta(self, item: dict, dx: int, dy: int) -> None:
        item_type = item.get("type")
        if item_type in {"component", "text"}:
            item["x"] = int(item.get("x", 0)) + dx
            item["y"] = int(item.get("y", 0)) + dy
            return
        if item_type in {"wire", "arrow", "highlight"}:
            item["points"] = [[int(point[0]) + dx, int(point[1]) + dy] for point in item.get("points", [])]

    def begin_snapped_drag(self, x: float, y: float) -> None:
        indexes = [int(item.data(ITEM_INDEX_ROLE)) for item in self.selected_document_graphics_items()]
        if not indexes:
            return
        self.is_dragging_items = True
        self.drag_start_scene = (x, y)
        self.drag_original_indexes = indexes
        self.drag_original_positions = {
            int(item.data(ITEM_INDEX_ROLE)): (item.pos().x(), item.pos().y())
            for item in self.selected_document_graphics_items()
        }
        self.drag_last_delta = (0, 0)

    def update_snapped_drag(self, x: float, y: float) -> None:
        if self.drag_start_scene is None:
            return
        dx = round((x - self.drag_start_scene[0]) / self.grid_size) * self.grid_size
        dy = round((y - self.drag_start_scene[1]) / self.grid_size) * self.grid_size
        self.drag_last_delta = (dx, dy)
        for item in self.selected_document_graphics_items():
            index = int(item.data(ITEM_INDEX_ROLE))
            if index not in self.drag_original_indexes:
                continue
            ox, oy = self.drag_original_positions.get(index, (0, 0))
            item.setPos(ox + dx, oy + dy)
        self.update_selection_overlays()

    def finish_snapped_drag(self) -> None:
        dx, dy = self.drag_last_delta
        indexes = list(self.drag_original_indexes)
        self.is_dragging_items = False
        self.drag_start_scene = None
        self.drag_original_indexes = []
        self.drag_original_positions = {}
        self.drag_last_delta = (0, 0)
        if dx == 0 and dy == 0:
            self.load_document_items()
            self.restore_selection(indexes)
            return
        before = deepcopy(self.document.items)
        for index in indexes:
            if 0 <= index < len(self.document.items):
                self.apply_item_delta(self.document.items[index], dx, dy)
        self.undo_stack.append(before)
        self.redo_stack.clear()
        self.document.modified = True
        self.load_document_items()
        self.restore_selection(indexes)

    def copy_selected_items(self) -> None:
        self.clipboard_items = [deepcopy(item) for item in self.selected_document_items()]

    def paste_clipboard_items(self) -> None:
        if not self.clipboard_items:
            return
        self.push_history()
        self.set_tool(Tool.SELECT)
        start_index = len(self.document.items)
        pasted = []
        for item in deepcopy(self.clipboard_items):
            self.apply_item_delta(item, self.grid_size, self.grid_size)
            pasted.append(item)
        self.document.items.extend(pasted)
        self.document.modified = True
        self.load_document_items()
        self.restore_selection(list(range(start_index, start_index + len(pasted))))

    def prompt_edit_text_item(self, index: int) -> None:
        if not 0 <= index < len(self.document.items):
            return
        item = self.document.items[index]
        text, ok = QInputDialog.getText(
            self,
            "Edit Text",
            "Text:",
            QLineEdit.EchoMode.Normal,
            str(item.get("text", "")),
        )
        if ok:
            self.edit_text_item(index, text)

    def edit_text_item(self, index: int, text: str) -> None:
        if not 0 <= index < len(self.document.items):
            return
        item = self.document.items[index]
        if item.get("type") != "text" or item.get("text", "") == text:
            return
        before = deepcopy(self.document.items)
        item["text"] = text
        self.undo_stack.append(before)
        self.redo_stack.clear()
        self.document.modified = True
        self.load_document_items()
        self.restore_selection([index])

    def begin_handle_drag(self, handle: QGraphicsItem) -> None:
        self.is_dragging_handle = True
        self.active_handle = {
            "index": int(handle.data(HANDLE_INDEX_ROLE)),
            "kind": str(handle.data(HANDLE_KIND_ROLE)),
            "point": int(handle.data(HANDLE_POINT_ROLE)),
        }
        self.handle_drag_before = deepcopy(self.document.items)
        self.setCursor(Qt.CursorShape.ClosedHandCursor)

    def update_handle_drag(self, x: float, y: float) -> None:
        if self.active_handle is None:
            return
        index = int(self.active_handle["index"])
        if not 0 <= index < len(self.document.items):
            return
        point = self.snap_point(x, y)
        if self.edit_item_handle(index, self.active_handle["kind"], self.active_handle["point"], point):
            self.document.modified = True
            self.load_document_items()
            self.restore_selection([index])

    def finish_handle_drag(self) -> None:
        before = self.handle_drag_before
        active = self.active_handle
        self.is_dragging_handle = False
        self.active_handle = None
        self.handle_drag_before = None
        if before is None or before == self.document.items:
            return
        self.undo_stack.append(before)
        self.redo_stack.clear()
        self.document.modified = True
        if active is not None:
            self.restore_selection([int(active["index"])])

    def edit_item_handle(self, index: int, kind: str, point_index: int, point: tuple[int, int]) -> bool:
        if not 0 <= index < len(self.document.items):
            return False
        item = self.document.items[index]
        item_type = item.get("type")
        if item_type == "highlight" and kind == "highlight_corner":
            return self.resize_highlight_corner(item, point_index, point)
        if item_type in {"wire", "arrow"} and kind == "point":
            return self.edit_item_point(item, point_index, point)
        return False

    def edit_item_point(self, item: dict, point_index: int, point: tuple[int, int]) -> bool:
        points = item.get("points", [])
        if not 0 <= point_index < len(points):
            return False
        next_point = [point[0], point[1]]
        if points[point_index] == next_point:
            return False
        points[point_index] = next_point
        return True

    def resize_highlight_corner(self, item: dict, corner: int, point: tuple[int, int]) -> bool:
        points = item.get("points", [])
        if len(points) < 2:
            return False
        x1, y1 = points[0]
        x2, y2 = points[-1]
        if corner == 0:
            x1, y1 = point
        elif corner == 1:
            x2, y1 = point
        elif corner == 2:
            x2, y2 = point
        elif corner == 3:
            x1, y2 = point
        else:
            return False
        next_points = self.normalized_rect_points((x1, y1), (x2, y2))
        if points[:2] == next_points:
            return False
        item["points"] = next_points
        return True

    def normalized_rect_points(self, first: tuple[int, int], second: tuple[int, int]) -> list[list[int]]:
        x1, y1 = first
        x2, y2 = second
        return [[min(x1, x2), min(y1, y2)], [max(x1, x2), max(y1, y2)]]

    def clear_preview(self) -> None:
        if self.preview_item is not None and self.preview_item.scene() is self.scene:
            self.scene.removeItem(self.preview_item)
        self.preview_item = None

    def update_component_preview(self, position: tuple[int, int] | None) -> None:
        self.clear_preview()
        if not self.selected_component_key or position is None:
            return
        preview = make_component_item(
            {
                "type": "component",
                "component": self.selected_component_key,
                "x": 0,
                "y": 0,
                "rotation": self.placement_rotation,
                "stroke": "#000000",
            },
            -1,
        )
        self.configure_preview(preview)
        preview.setPos(position[0], position[1])
        self.last_component_preview_pos = position
        self.scene.addItem(preview)
        self.preview_item = preview

    def rotate_component_preview(self) -> None:
        if self.current_tool != Tool.COMPONENT:
            return
        self.placement_rotation = (self.placement_rotation + 90) % 360
        self.update_component_preview(self.last_component_preview_pos)

    def update_drawing_preview(self, position: tuple[int, int]) -> None:
        self.clear_preview()
        item: dict | None = None
        if self.current_tool == Tool.WIRE and self.pending_point is not None:
            item = {
                "type": "wire",
                "points": orthogonal_wire_points(self.pending_point, position),
                "stroke": "#000000",
            }
        elif self.current_tool == Tool.DIRECT_WIRE and self.pending_point is not None:
            item = {
                "type": "wire",
                "route": "direct",
                "points": [list(self.pending_point), list(position)],
                "stroke": "#000000",
            }
        elif self.current_tool == Tool.HIGHLIGHT and self.pending_point is not None:
            item = {
                "type": "highlight",
                "points": [list(self.pending_point), list(position)],
                "stroke": self.tool_options.stroke,
                "stroke_opacity": self.tool_options.stroke_opacity,
                "fill": self.tool_options.fill,
                "fill_opacity": self.tool_options.fill_opacity,
                "rounded": self.tool_options.rounded_highlights,
            }
        elif self.current_tool == Tool.ARROW:
            if len(self.pending_arrow_points) == 1:
                start = self.pending_arrow_points[0]
                item = {
                    "type": "wire",
                    "points": [list(start), list(position)],
                    "stroke": self.tool_options.stroke,
                    "stroke_opacity": self.tool_options.stroke_opacity,
                }
            elif len(self.pending_arrow_points) == 2:
                start, end = self.pending_arrow_points
                item = {
                    "type": "arrow",
                    "points": [list(start), list(position), list(end)],
                    "stroke": self.tool_options.stroke,
                    "stroke_opacity": self.tool_options.stroke_opacity,
                }
        if item is None:
            return
        preview = make_item(item, -1)
        self.configure_preview(preview)
        self.scene.addItem(preview)
        self.preview_item = preview

    def configure_preview(self, item: QGraphicsItem) -> None:
        item.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable, False)
        item.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable, False)
        item.setAcceptedMouseButtons(Qt.MouseButton.NoButton)
        item.setOpacity(0.35)
        item.setZValue(1000)

    def update_hover_cursor(self, viewport_pos) -> None:
        scene_pos = self.mapToScene(viewport_pos)
        if self.document_graphics_item_at(scene_pos) is not None:
            self.setCursor(Qt.CursorShape.OpenHandCursor)
        else:
            self.setCursor(Qt.CursorShape.ArrowCursor)

    def document_graphics_item_at(self, scene_pos) -> QGraphicsItem | None:
        for item in self.scene.items(scene_pos):
            if item.data(OVERLAY_KIND_ROLE) is not None:
                continue
            document_item = self.resolve_document_graphics_item(item)
            if document_item is not None:
                return document_item
        return None

    def selected_document_graphics_items(self) -> list[QGraphicsItem]:
        items: dict[int, QGraphicsItem] = {}
        for selected in self.scene.selectedItems():
            document_item = self.resolve_document_graphics_item(selected)
            if document_item is None:
                continue
            index = int(document_item.data(ITEM_INDEX_ROLE))
            if index >= 0:
                items[index] = document_item
        return list(items.values())

    def restore_selection(self, indexes: list[int]) -> None:
        wanted = set(indexes)
        for item in self.scene.items():
            index = item.data(ITEM_INDEX_ROLE)
            if index is not None and int(index) in wanted:
                item.setSelected(True)
        self.update_selection_overlays()

    def toggle_item_selection(self, item: QGraphicsItem) -> None:
        document_item = self.resolve_document_graphics_item(item)
        if document_item is None:
            return
        document_item.setSelected(not document_item.isSelected())
        self.update_selection_overlays()

    def toggle_item_selection_at(self, scene_pos) -> bool:
        document_item = self.document_graphics_item_at(scene_pos)
        if document_item is None:
            return False
        self.toggle_item_selection(document_item)
        return True

    def handle_selection_changed(self) -> None:
        self.update_selection_overlays()
        if self.selection_changed_callback is not None:
            selected = self.selected_document_items()
            self.selection_changed_callback(selected[0] if selected else None)

    def selected_document_items(self) -> list[dict]:
        items = []
        for scene_item in self.selected_document_graphics_items():
            index = int(scene_item.data(ITEM_INDEX_ROLE))
            if 0 <= index < len(self.document.items):
                items.append(self.document.items[index])
        return items

    def snap_selected_graphics_items(self) -> None:
        for item in self.selected_document_graphics_items():
            x, y = self.snap_point(item.pos().x(), item.pos().y())
            if item.pos().x() != x or item.pos().y() != y:
                item.setPos(x, y)
        self.update_selection_overlays()

    def clear_selection_overlays(self) -> None:
        for overlay in self.selection_overlays:
            if overlay.scene() is self.scene:
                self.scene.removeItem(overlay)
        self.selection_overlays = []

    def clear_edit_handle_overlays(self) -> None:
        for overlay in self.edit_handle_overlays:
            if overlay.scene() is self.scene:
                self.scene.removeItem(overlay)
        self.edit_handle_overlays = []

    def update_selection_overlays(self) -> None:
        self.clear_selection_overlays()
        self.clear_edit_handle_overlays()
        selected_items = self.selected_document_graphics_items()
        for item in selected_items:
            rect = item.sceneBoundingRect().adjusted(-6, -6, 6, 6)
            overlay = QGraphicsRectItem(rect)
            pen = QPen(QColor("#1f6feb"), 2, Qt.PenStyle.DashLine)
            overlay.setPen(pen)
            overlay.setBrush(Qt.BrushStyle.NoBrush)
            overlay.setZValue(2000)
            overlay.setAcceptedMouseButtons(Qt.MouseButton.NoButton)
            overlay.setData(OVERLAY_KIND_ROLE, "selection")
            self.scene.addItem(overlay)
            self.selection_overlays.append(overlay)
        if len(selected_items) == 1:
            self.update_edit_handle_overlays(int(selected_items[0].data(ITEM_INDEX_ROLE)))

    def update_edit_handle_overlays(self, index: int) -> None:
        if not 0 <= index < len(self.document.items):
            return
        item = self.document.items[index]
        item_type = item.get("type")
        if item_type == "highlight":
            points = item.get("points", [])
            if len(points) < 2:
                return
            (x1, y1), (x2, y2) = points[0], points[-1]
            for corner, point in enumerate(((x1, y1), (x2, y1), (x2, y2), (x1, y2))):
                self.add_edit_handle(index, "highlight_corner", corner, point[0], point[1])
        elif item_type in {"wire", "arrow"}:
            for point_index, point in enumerate(item.get("points", [])):
                self.add_edit_handle(index, "point", point_index, point[0], point[1])

    def add_edit_handle(self, index: int, kind: str, point_index: int, x: float, y: float) -> None:
        size = 10
        handle = QGraphicsRectItem(x - size / 2, y - size / 2, size, size)
        handle.setPen(QPen(QColor("#1f6feb"), 2))
        handle.setBrush(QColor("#ffffff"))
        handle.setZValue(3000)
        handle.setAcceptedMouseButtons(Qt.MouseButton.LeftButton)
        handle.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable, False)
        handle.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable, False)
        handle.setData(HANDLE_INDEX_ROLE, index)
        handle.setData(HANDLE_KIND_ROLE, kind)
        handle.setData(HANDLE_POINT_ROLE, point_index)
        handle.setData(OVERLAY_KIND_ROLE, "handle")
        self.scene.addItem(handle)
        self.edit_handle_overlays.append(handle)

    def edit_handle_at(self, scene_pos) -> QGraphicsItem | None:
        item = self.scene.itemAt(scene_pos, self.transform())
        while item is not None:
            if item.data(HANDLE_INDEX_ROLE) is not None:
                return item
            item = item.parentItem()
        return None

    def resolve_document_graphics_item(self, item: QGraphicsItem | None) -> QGraphicsItem | None:
        while item is not None:
            index = item.data(ITEM_INDEX_ROLE)
            if index is not None and int(index) >= 0:
                return item
            item = item.parentItem()
        return None

    def drawBackground(self, painter: QPainter, rect: QRectF) -> None:
        super().drawBackground(painter, rect)
        if not self.grid_visible:
            return

        left = int(rect.left()) - (int(rect.left()) % self.grid_size)
        top = int(rect.top()) - (int(rect.top()) % self.grid_size)

        lines = []
        x = left
        while x < rect.right():
            lines.append((x, rect.top(), x, rect.bottom()))
            x += self.grid_size

        y = top
        while y < rect.bottom():
            lines.append((rect.left(), y, rect.right(), y))
            y += self.grid_size

        pen = QPen(QColor("#e1e4e8"))
        pen.setWidth(0)
        painter.setPen(pen)
        for x1, y1, x2, y2 in lines:
            painter.drawLine(x1, y1, x2, y2)

        major_pen = QPen(QColor("#c8ccd0"))
        major_pen.setWidth(0)
        painter.setPen(major_pen)
        major_step = self.grid_size * 5
        major_left = int(rect.left()) - (int(rect.left()) % major_step)
        major_top = int(rect.top()) - (int(rect.top()) % major_step)

        x = major_left
        while x < rect.right():
            painter.drawLine(x, rect.top(), x, rect.bottom())
            x += major_step

        y = major_top
        while y < rect.bottom():
            painter.drawLine(rect.left(), y, rect.right(), y)
            y += major_step

    def wheelEvent(self, event) -> None:
        factor = 1.15 if event.angleDelta().y() > 0 else 1 / 1.15
        self.zoom_by(factor)
        event.accept()

    def zoom_by(self, factor: float) -> None:
        next_zoom = self._zoom * factor
        if not 0.2 <= next_zoom <= 5.0:
            return
        self._zoom = next_zoom
        self.scale(factor, factor)

    def reset_zoom(self) -> None:
        self.resetTransform()
        self._zoom = 1.0

    def fit_to_circuit(self) -> None:
        bounds = QRectF()
        for item in self.document_graphics_items:
            item_bounds = item.sceneBoundingRect()
            bounds = item_bounds if bounds.isNull() else bounds.united(item_bounds)
        if bounds.isNull() or bounds.isEmpty():
            bounds = self.scene.sceneRect()
        bounds = bounds.adjusted(-40, -40, 40, 40)
        self.resetTransform()
        self.fitInView(bounds, Qt.AspectRatioMode.KeepAspectRatio)
        self._zoom = self.transform().m11()

    def toggle_grid(self) -> None:
        self.grid_visible = not self.grid_visible
        self.viewport().update()

    def toggle_snap(self) -> None:
        self.snap_enabled = not self.snap_enabled

    def toggle_clip_overlapping_highlights(self, enabled: bool | None = None) -> None:
        next_value = not self.document.clip_overlapping_highlights if enabled is None else enabled
        if self.document.clip_overlapping_highlights == next_value:
            return
        self.document.clip_overlapping_highlights = next_value
        self.document.modified = True
        self.load_document_items()

    def snap_point(self, x: float, y: float) -> tuple[int, int]:
        if not self.snap_enabled:
            return int(x), int(y)
        return round(x / self.grid_size) * self.grid_size, round(y / self.grid_size) * self.grid_size
