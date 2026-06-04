import sys
from unittest.mock import patch

from PySide6.QtCore import QPointF, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from wiremark.canvas import CircuitCanvas, OVERLAY_KIND_ROLE
from wiremark.document import Document
from wiremark.options import ToolOptions
from wiremark.symbols import ITEM_INDEX_ROLE
from wiremark.tools import Tool


def test_cancel_component_placement_before_any_item_is_placed() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    canvas = CircuitCanvas(Document())
    canvas.set_component_for_placement("resistor")

    assert canvas.current_tool == Tool.COMPONENT
    assert canvas.selected_component_key == "resistor"

    canvas.cancel_current_tool()

    assert canvas.current_tool == Tool.SELECT
    assert canvas.selected_component_key is None
    assert canvas.document.items == []


def test_selected_highlight_gets_tool_options_applied() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    document = Document(
        items=[
            {
                "type": "highlight",
                "points": [[0, 0], [80, 60]],
                "stroke": "#000000",
                "fill": "#ffffff",
            }
        ]
    )
    canvas = CircuitCanvas(document)
    item = canvas.document_graphics_item_at(canvas.mapToScene(canvas.mapFromScene(40, 30)))
    assert item is not None
    item.setSelected(True)

    canvas.apply_or_set_tool_options(
        ToolOptions(
            stroke="#3366ff",
            fill="#ffee99",
            stroke_opacity=180,
            fill_opacity=70,
            rounded_highlights=True,
        )
    )

    assert document.items[0]["stroke"] == "#3366ff"
    assert document.items[0]["fill"] == "#ffee99"
    assert document.items[0]["stroke_opacity"] == 180
    assert document.items[0]["fill_opacity"] == 70
    assert document.items[0]["rounded"] is True


def test_placed_items_get_default_layers() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    canvas = CircuitCanvas(Document())
    canvas.set_component_for_placement("resistor")
    canvas.place_component(0, 0)
    canvas.place_two_point_item("highlight", 0, 0, "#000000")
    canvas.place_two_point_item("highlight", 40, 40, "#000000")
    canvas.place_two_point_item("wire", 0, 0, "#000000")
    canvas.place_two_point_item("wire", 40, 0, "#000000")

    assert canvas.document.items[0]["layer"] == 100
    assert canvas.document.items[1]["layer"] == -100
    assert canvas.document.items[2]["layer"] == 0


def test_placed_text_stores_latex_option() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    canvas = CircuitCanvas(Document(), ToolOptions(latex_text_enabled=True))

    with patch("wiremark.canvas.QInputDialog.getText", return_value=("$V_\\tau$", True)):
        canvas.place_text(20, 40)

    assert canvas.document.items[0]["text"] == "$V_\\tau$"
    assert canvas.document.items[0]["latex"] is True


def test_selected_text_gets_latex_option_applied() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    document = Document(items=[{"type": "text", "x": 0, "y": 0, "text": "V_tau", "size": 14, "color": "#000000"}])
    canvas = CircuitCanvas(document)
    item = canvas.document_graphics_item_at(canvas.mapToScene(canvas.mapFromScene(1, 1)))
    assert item is not None
    item.setSelected(True)

    canvas.apply_or_set_tool_options(ToolOptions(latex_text_enabled=True))

    assert document.items[0]["latex"] is True


def test_direct_wire_uses_raw_two_point_route() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    canvas = CircuitCanvas(Document())
    canvas.place_two_point_item("wire", 0, 0, "#000000", route="direct")
    canvas.place_two_point_item("wire", 80, 40, "#000000", route="direct")

    assert canvas.document.items[0]["route"] == "direct"
    assert canvas.document.items[0]["points"] == [[0, 0], [80, 40]]


def test_component_preview_rotation_applies_to_placed_component() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    canvas = CircuitCanvas(Document())
    canvas.set_component_for_placement("nmos_body_1")
    canvas.rotate_component_preview()
    canvas.place_component(40, 60)

    assert canvas.document.items[0]["component"] == "nmos_body_1"
    assert canvas.document.items[0]["rotation"] == 90


def test_component_placement_rotation_starts_at_zero() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    canvas = CircuitCanvas(Document())
    canvas.set_component_for_placement("resistor")
    canvas.place_component(40, 60)

    assert canvas.document.items[0]["rotation"] == 0


def test_different_component_resets_placement_rotation() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    canvas = CircuitCanvas(Document())
    canvas.set_component_for_placement("resistor")
    canvas.rotate_component_preview()
    assert canvas.placement_rotation == 90

    canvas.set_component_for_placement("capacitor")

    assert canvas.placement_rotation == 0


def test_context_rotation_rotates_preview_while_placing() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    canvas = CircuitCanvas(Document())
    canvas.set_component_for_placement("resistor")

    canvas.rotate_current_context()

    assert canvas.placement_rotation == 90


def test_small_drag_below_grid_threshold_does_not_move_component() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    document = Document(items=[{"type": "component", "component": "resistor", "x": 100, "y": 100, "rotation": 0, "stroke": "#000000"}])
    canvas = CircuitCanvas(document)
    item = canvas.document_graphics_item_at(canvas.mapToScene(canvas.mapFromScene(100, 100)))
    assert item is not None
    item.setSelected(True)

    canvas.begin_snapped_drag(0, 0)
    canvas.update_snapped_drag(7, 3)
    canvas.finish_snapped_drag()

    assert document.items[0]["x"] == 100
    assert document.items[0]["y"] == 100


def test_drag_over_grid_threshold_moves_component_one_step() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    document = Document(items=[{"type": "component", "component": "resistor", "x": 100, "y": 100, "rotation": 0, "stroke": "#000000"}])
    canvas = CircuitCanvas(document)
    item = canvas.document_graphics_item_at(canvas.mapToScene(canvas.mapFromScene(100, 100)))
    assert item is not None
    item.setSelected(True)

    canvas.begin_snapped_drag(0, 0)
    canvas.update_snapped_drag(18, 2)
    canvas.finish_snapped_drag()

    assert document.items[0]["x"] == 120
    assert document.items[0]["y"] == 100


def test_component_graphics_item_is_movable() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    document = Document(items=[{"type": "component", "component": "resistor", "x": 100, "y": 100, "rotation": 0, "stroke": "#000000"}])
    canvas = CircuitCanvas(document)
    item = canvas.document_graphics_item_at(canvas.mapToScene(canvas.mapFromScene(100, 100)))
    assert item is not None

    assert item.flags() & item.GraphicsItemFlag.ItemIsMovable


def test_copy_paste_component_creates_shifted_duplicate() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    document = Document(items=[{"type": "component", "component": "resistor", "x": 100, "y": 100, "rotation": 0, "stroke": "#000000"}])
    canvas = CircuitCanvas(document)
    item = canvas.document_graphics_item_at(canvas.mapToScene(canvas.mapFromScene(100, 100)))
    assert item is not None
    item.setSelected(True)

    canvas.copy_selected_items()
    canvas.paste_clipboard_items()

    assert len(document.items) == 2
    assert document.items[1]["x"] == 120
    assert document.items[1]["y"] == 120
    assert [int(selected.data(ITEM_INDEX_ROLE)) for selected in canvas.selected_document_graphics_items()] == [1]


def test_paste_switches_from_component_placement_to_select_tool() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    document = Document(items=[{"type": "component", "component": "resistor", "x": 100, "y": 100, "rotation": 0, "stroke": "#000000"}])
    canvas = CircuitCanvas(document)
    item = canvas.document_graphics_item_at(canvas.mapToScene(canvas.mapFromScene(100, 100)))
    assert item is not None
    item.setSelected(True)
    canvas.copy_selected_items()

    canvas.set_component_for_placement("capacitor")
    canvas.paste_clipboard_items()

    assert canvas.current_tool == Tool.SELECT
    assert canvas.selected_component_key is None


def test_copy_paste_wire_shifts_all_points() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    document = Document(items=[{"type": "wire", "points": [[0, 0], [40, 0]], "stroke": "#000000"}])
    canvas = CircuitCanvas(document)
    item = canvas.document_graphics_item_at(canvas.mapToScene(canvas.mapFromScene(20, 0)))
    assert item is not None
    item.setSelected(True)

    canvas.copy_selected_items()
    canvas.paste_clipboard_items()

    assert document.items[1]["points"] == [[20, 20], [60, 20]]


def test_layer_commands_update_selected_item_and_restore_selection() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    document = Document(
        items=[
            {"type": "highlight", "points": [[0, 0], [80, 60]], "stroke": "#000000"},
            {"type": "wire", "points": [[0, 0], [40, 0]], "stroke": "#000000"},
        ]
    )
    canvas = CircuitCanvas(document)
    item = canvas.document_graphics_item_at(canvas.mapToScene(canvas.mapFromScene(40, 30)))
    assert item is not None
    item.setSelected(True)

    canvas.bring_selected_forward()

    assert document.items[0]["layer"] == -99
    assert [int(selected.data(ITEM_INDEX_ROLE)) for selected in canvas.selected_document_graphics_items()] == [0]
    assert len(canvas.undo_stack) == 1


def test_send_selected_to_back_uses_lowest_layer() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    document = Document(
        items=[
            {"type": "highlight", "points": [[0, 0], [80, 60]], "stroke": "#000000", "layer": -100},
            {"type": "component", "component": "resistor", "x": 120, "y": 0, "layer": 100},
        ]
    )
    canvas = CircuitCanvas(document)
    item = canvas.document_graphics_item_at(canvas.mapToScene(canvas.mapFromScene(120, 0)))
    assert item is not None
    item.setSelected(True)

    canvas.send_selected_to_back()

    assert document.items[1]["layer"] == -101


def test_clip_overlapping_highlights_disabled_by_default() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    document = Document(
        items=[
            {"type": "highlight", "points": [[0, 0], [80, 80]], "stroke": "#000000"},
            {"type": "highlight", "points": [[40, 40], [120, 120]], "stroke": "#000000"},
        ]
    )
    canvas = CircuitCanvas(document)

    assert canvas.visible_highlight_paths()[0].boundingRect().width() == 80
    assert document.clip_overlapping_highlights is False


def test_clip_overlapping_highlights_uses_document_order_for_ties() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    document = Document(
        clip_overlapping_highlights=True,
        items=[
            {"type": "highlight", "points": [[0, 0], [80, 80]], "stroke": "#000000", "layer": -100},
            {"type": "highlight", "points": [[40, 40], [120, 120]], "stroke": "#000000", "layer": -100},
        ],
    )
    canvas = CircuitCanvas(document)

    visible_paths = canvas.visible_highlight_paths()

    assert not visible_paths[0].contains(QPointF(60, 60))
    assert visible_paths[0].contains(QPointF(20, 20))
    assert visible_paths[1].contains(QPointF(60, 60))


def test_clip_overlapping_highlights_uses_layer_order() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    document = Document(
        clip_overlapping_highlights=True,
        items=[
            {"type": "highlight", "points": [[0, 0], [80, 80]], "stroke": "#000000", "layer": -99},
            {"type": "highlight", "points": [[40, 40], [120, 120]], "stroke": "#000000", "layer": -100},
        ],
    )
    canvas = CircuitCanvas(document)

    visible_paths = canvas.visible_highlight_paths()

    assert visible_paths[0].contains(QPointF(60, 60))
    assert not visible_paths[1].contains(QPointF(60, 60))


def test_toggle_clip_overlapping_highlights_marks_document_modified() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    document = Document()
    canvas = CircuitCanvas(document)

    canvas.toggle_clip_overlapping_highlights(True)

    assert document.clip_overlapping_highlights is True
    assert document.modified is True


def test_zoom_by_changes_zoom_level() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    canvas = CircuitCanvas(Document())
    canvas.zoom_by(1.15)

    assert canvas._zoom > 1.0


def test_fit_to_circuit_handles_non_empty_document() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    document = Document(items=[{"type": "component", "component": "resistor", "x": 500, "y": 500, "stroke": "#000000"}])
    canvas = CircuitCanvas(document)
    canvas.resize(600, 400)

    canvas.fit_to_circuit()

    assert canvas._zoom > 0


def test_fit_to_circuit_handles_empty_document() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    canvas = CircuitCanvas(Document())

    canvas.fit_to_circuit()

    assert canvas._zoom > 0


def test_rotating_wire_keeps_points_on_grid() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    document = Document(items=[{"type": "wire", "points": [[0, 0], [0, 40], [80, 40]], "stroke": "#000000"}])
    canvas = CircuitCanvas(document)
    item = canvas.document_graphics_item_at(canvas.mapToScene(canvas.mapFromScene(0, 20)))
    assert item is not None
    item.setSelected(True)

    canvas.rotate_selected_items()

    for x, y in document.items[0]["points"]:
        assert x % 20 == 0
        assert y % 20 == 0


def test_rotating_text_updates_rotation_property() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    document = Document(items=[{"type": "text", "x": 0, "y": 0, "text": "A", "size": 14, "color": "#000000"}])
    canvas = CircuitCanvas(document)
    item = canvas.document_graphics_item_at(canvas.mapToScene(canvas.mapFromScene(1, 1)))
    assert item is not None
    item.setSelected(True)

    canvas.rotate_selected_items()

    assert document.items[0]["rotation"] == 90


def test_selected_highlight_shows_resize_handles() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    document = Document(items=[{"type": "highlight", "points": [[0, 0], [80, 60]], "stroke": "#000000"}])
    canvas = CircuitCanvas(document)
    item = canvas.document_graphics_item_at(canvas.mapToScene(canvas.mapFromScene(40, 30)))
    assert item is not None
    item.setSelected(True)

    assert len(canvas.edit_handle_overlays) == 4


def test_selected_highlight_remains_hittable_through_overlays() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    document = Document(items=[{"type": "highlight", "points": [[0, 0], [80, 60]], "stroke": "#000000"}])
    canvas = CircuitCanvas(document)
    hit_pos = canvas.mapToScene(canvas.mapFromScene(40, 30))
    item = canvas.document_graphics_item_at(hit_pos)
    assert item is not None
    item.setSelected(True)

    selected_item = canvas.document_graphics_item_at(hit_pos)

    assert selected_item is not None
    assert int(selected_item.data(ITEM_INDEX_ROLE)) == 0


def test_selected_wire_remains_hittable_through_handles() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    document = Document(items=[{"type": "wire", "points": [[0, 0], [40, 0], [40, 40]], "stroke": "#000000"}])
    canvas = CircuitCanvas(document)
    hit_pos = canvas.mapToScene(canvas.mapFromScene(20, 0))
    item = canvas.document_graphics_item_at(hit_pos)
    assert item is not None
    item.setSelected(True)

    selected_item = canvas.document_graphics_item_at(hit_pos)

    assert selected_item is not None
    assert int(selected_item.data(ITEM_INDEX_ROLE)) == 0


def test_selected_arrow_remains_hittable_through_handles() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    document = Document(items=[{"type": "arrow", "points": [[0, 0], [20, -20], [40, 0]], "stroke": "#000000"}])
    canvas = CircuitCanvas(document)
    hit_pos = canvas.mapToScene(canvas.mapFromScene(20, -10))
    item = canvas.document_graphics_item_at(hit_pos)
    assert item is not None
    item.setSelected(True)

    selected_item = canvas.document_graphics_item_at(hit_pos)

    assert selected_item is not None
    assert int(selected_item.data(ITEM_INDEX_ROLE)) == 0


def test_selected_text_remains_hittable_through_overlay() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    document = Document(items=[{"type": "text", "x": 0, "y": 0, "text": "A", "size": 14, "color": "#000000"}])
    canvas = CircuitCanvas(document)
    hit_pos = canvas.mapToScene(canvas.mapFromScene(1, 1))
    item = canvas.document_graphics_item_at(hit_pos)
    assert item is not None
    item.setSelected(True)

    selected_item = canvas.document_graphics_item_at(hit_pos)

    assert selected_item is not None
    assert int(selected_item.data(ITEM_INDEX_ROLE)) == 0


def test_edit_handle_hit_testing_still_detects_handles() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    document = Document(items=[{"type": "highlight", "points": [[0, 0], [80, 60]], "stroke": "#000000"}])
    canvas = CircuitCanvas(document)
    item = canvas.document_graphics_item_at(canvas.mapToScene(canvas.mapFromScene(40, 30)))
    assert item is not None
    item.setSelected(True)

    handle = canvas.edit_handle_at(canvas.mapToScene(canvas.mapFromScene(0, 0)))

    assert handle is not None
    assert handle.data(OVERLAY_KIND_ROLE) == "handle"


def test_mouse_click_selection_does_not_drop_document_graphics_items() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    cases = [
        ({"type": "highlight", "points": [[0, 0], [80, 60]], "stroke": "#000000"}, (40, 30)),
        ({"type": "wire", "points": [[0, 0], [40, 0], [40, 40]], "stroke": "#000000"}, (20, 0)),
        ({"type": "arrow", "points": [[0, 0], [20, -20], [40, 0]], "stroke": "#000000"}, (20, -10)),
        ({"type": "text", "x": 0, "y": 0, "text": "A", "size": 14, "color": "#000000"}, (1, 1)),
    ]
    for document_item, scene_point in cases:
        document = Document(items=[document_item])
        canvas = CircuitCanvas(document)
        canvas.resize(600, 400)
        canvas.show()
        app.processEvents()

        viewport_point = canvas.mapFromScene(*scene_point)
        QTest.mouseClick(
            canvas.viewport(),
            Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.NoModifier,
            viewport_point,
        )
        app.processEvents()

        assert canvas.document_graphics_items
        assert canvas.document_graphics_item_at(canvas.mapToScene(viewport_point)) is not None
        assert canvas.selected_document_graphics_items()


def test_shift_selection_helper_adds_second_item_to_selection() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    document = Document(
        items=[
            {"type": "component", "component": "resistor", "x": 0, "y": 0, "stroke": "#000000"},
            {"type": "component", "component": "capacitor", "x": 120, "y": 0, "stroke": "#000000"},
        ]
    )
    canvas = CircuitCanvas(document)
    first = canvas.document_graphics_item_at(canvas.mapToScene(canvas.mapFromScene(0, 0)))
    assert first is not None
    first.setSelected(True)

    changed = canvas.toggle_item_selection_at(canvas.mapToScene(canvas.mapFromScene(120, 0)))

    selected = sorted(int(item.data(ITEM_INDEX_ROLE)) for item in canvas.selected_document_graphics_items())
    assert changed is True
    assert selected == [0, 1]


def test_shift_selection_helper_deselects_selected_item() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    document = Document(
        items=[
            {"type": "component", "component": "resistor", "x": 0, "y": 0, "stroke": "#000000"},
            {"type": "component", "component": "capacitor", "x": 120, "y": 0, "stroke": "#000000"},
        ]
    )
    canvas = CircuitCanvas(document)
    first = canvas.document_graphics_item_at(canvas.mapToScene(canvas.mapFromScene(0, 0)))
    second = canvas.document_graphics_item_at(canvas.mapToScene(canvas.mapFromScene(120, 0)))
    assert first is not None
    assert second is not None
    first.setSelected(True)
    second.setSelected(True)

    changed = canvas.toggle_item_selection_at(canvas.mapToScene(canvas.mapFromScene(120, 0)))

    selected = sorted(int(item.data(ITEM_INDEX_ROLE)) for item in canvas.selected_document_graphics_items())
    assert changed is True
    assert selected == [0]


def test_shift_selection_helper_empty_canvas_preserves_selection() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    document = Document(items=[{"type": "component", "component": "resistor", "x": 0, "y": 0, "stroke": "#000000"}])
    canvas = CircuitCanvas(document)
    item = canvas.document_graphics_item_at(canvas.mapToScene(canvas.mapFromScene(0, 0)))
    assert item is not None
    item.setSelected(True)

    changed = canvas.toggle_item_selection_at(canvas.mapToScene(canvas.mapFromScene(300, 300)))

    selected = [int(item.data(ITEM_INDEX_ROLE)) for item in canvas.selected_document_graphics_items()]
    assert changed is False
    assert selected == [0]


def test_resize_highlight_corner_updates_points() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    canvas = CircuitCanvas(Document())
    item = {"type": "highlight", "points": [[0, 0], [80, 60]], "stroke": "#000000"}

    changed = canvas.resize_highlight_corner(item, 2, (100, 120))

    assert changed is True
    assert item["points"] == [[0, 0], [100, 120]]


def test_resize_highlight_corner_normalizes_inverted_points() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    canvas = CircuitCanvas(Document())
    item = {"type": "highlight", "points": [[0, 0], [80, 60]], "stroke": "#000000"}

    changed = canvas.resize_highlight_corner(item, 0, (120, 100))

    assert changed is True
    assert item["points"] == [[80, 60], [120, 100]]


def test_edit_wire_point_updates_only_target_point() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    canvas = CircuitCanvas(Document())
    item = {"type": "wire", "points": [[0, 0], [40, 0], [40, 40]], "stroke": "#000000"}

    changed = canvas.edit_item_point(item, 1, (80, 20))

    assert changed is True
    assert item["points"] == [[0, 0], [80, 20], [40, 40]]


def test_edit_arrow_control_point_updates_middle_point() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    canvas = CircuitCanvas(Document())
    item = {"type": "arrow", "points": [[0, 0], [20, -20], [40, 0]], "stroke": "#000000"}

    changed = canvas.edit_item_point(item, 1, (40, -60))

    assert changed is True
    assert item["points"] == [[0, 0], [40, -60], [40, 0]]


def test_edit_text_item_updates_text_and_supports_undo() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    document = Document(items=[{"type": "text", "x": 0, "y": 0, "text": "Old", "size": 14, "color": "#000000"}])
    canvas = CircuitCanvas(document)

    canvas.edit_text_item(0, "New")

    assert document.items[0]["text"] == "New"
    assert document.modified is True
    assert len(canvas.undo_stack) == 1

    canvas.undo()

    assert document.items[0]["text"] == "Old"
