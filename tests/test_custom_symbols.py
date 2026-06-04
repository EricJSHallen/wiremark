import json
import sys

from PySide6.QtWidgets import QApplication, QGraphicsItemGroup

from wiremark.custom_symbols import load_custom_symbols, save_custom_symbol
from wiremark.ui.symbol_editor import SymbolEditorDialog, SymbolPreview
from wiremark.symbols import component_terminals, make_component_item


def test_custom_symbol_loader_validates_and_registers_symbol(tmp_path) -> None:
    path = tmp_path / "my_symbol.json"
    path.write_text(
        json.dumps(
            {
                "key": "my_symbol",
                "name": "My Symbol",
                "terminals": [[-40, 0], [40, 0]],
                "primitives": [
                    {"type": "line", "points": [[-40, 0], [40, 0]]},
                ],
            }
        ),
        encoding="utf-8",
    )

    symbols = load_custom_symbols(tmp_path)

    assert "my_symbol" in symbols
    assert component_terminals("my_symbol") == [(-40, 0), (40, 0)]


def test_custom_symbol_renders_offscreen(tmp_path) -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None
    path = tmp_path / "box_symbol.json"
    path.write_text(
        json.dumps(
            {
                "key": "box_symbol",
                "name": "Box Symbol",
                "terminals": [[-40, 0], [40, 0]],
                "primitives": [
                    {"type": "line", "points": [[-40, 0], [-20, 0]]},
                    {"type": "rect", "rect": [-20, -20, 40, 40]},
                    {"type": "line", "points": [[20, 0], [40, 0]]},
                ],
            }
        ),
        encoding="utf-8",
    )
    load_custom_symbols(tmp_path)

    item = make_component_item({"type": "component", "component": "box_symbol", "x": 0, "y": 0}, 0)

    assert item.childrenBoundingRect().width() >= 80


def test_save_custom_symbol_writes_and_registers_symbol(tmp_path) -> None:
    path = save_custom_symbol(
        {
            "key": "saved_symbol",
            "name": "Saved Symbol",
            "terminals": [[-40, 0], [40, 0]],
            "primitives": [{"type": "line", "points": [[-40, 0], [40, 0]]}],
        },
        tmp_path,
    )

    assert path == tmp_path / "saved_symbol.json"
    symbols = load_custom_symbols(tmp_path)
    assert symbols["saved_symbol"].name == "Saved Symbol"


def test_save_custom_symbol_rejects_off_grid_terminal(tmp_path) -> None:
    try:
        save_custom_symbol(
            {
                "key": "bad_symbol",
                "name": "Bad Symbol",
                "terminals": [[-10, 0]],
                "primitives": [{"type": "line", "points": [[-40, 0], [40, 0]]}],
            },
            tmp_path,
        )
    except ValueError as exc:
        assert "off-grid terminal" in str(exc)
    else:
        raise AssertionError("Expected off-grid terminal to be rejected")


def test_symbol_editor_dialog_collects_symbol_data() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    dialog = SymbolEditorDialog()
    dialog.set_symbol_data(
        {
            "key": "dialog_symbol",
            "name": "Dialog Symbol",
            "terminals": [[-40, 0], [40, 0]],
            "primitives": [
                {"type": "line", "points": [[-40, 0], [40, 0]]},
                {"type": "rect", "rect": [-20, -20, 40, 40]},
            ],
        }
    )

    data = dialog.symbol_data()

    assert data["key"] == "dialog_symbol"
    assert data["name"] == "Dialog Symbol"
    assert data["terminals"] == [[-40, 0], [40, 0]]
    assert data["primitives"][1] == {"type": "rect", "rect": [-20, -20, 40, 40]}


def test_symbol_preview_highlights_selected_primitive() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    preview = SymbolPreview()
    preview.set_symbol(
        {
            "key": "preview_symbol",
            "name": "Preview Symbol",
            "terminals": [],
            "primitives": [
                {"type": "line", "points": [[-40, 0], [0, 0]]},
                {"type": "line", "points": [[0, 0], [40, 0]]},
            ],
        },
        highlighted_primitive=1,
    )

    primitive_groups = [item for item in preview.scene.items() if isinstance(item, QGraphicsItemGroup)]

    assert len(primitive_groups) == 2
    assert any(item.zValue() == 50 for item in primitive_groups)


def test_symbol_editor_selection_highlights_primitive_in_preview() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    dialog = SymbolEditorDialog()
    dialog.set_symbol_data(
        {
            "key": "dialog_symbol",
            "name": "Dialog Symbol",
            "terminals": [],
            "primitives": [
                {"type": "line", "points": [[-40, 0], [0, 0]]},
                {"type": "line", "points": [[0, 0], [40, 0]]},
            ],
        }
    )

    dialog.primitive_table.setCurrentCell(1, 0)
    dialog.refresh_preview()

    primitive_groups = [item for item in dialog.preview.scene.items() if isinstance(item, QGraphicsItemGroup)]
    assert dialog.selected_primitive_index() == 1
    assert len(primitive_groups) == 2
    assert any(item.zValue() == 50 for item in primitive_groups)
