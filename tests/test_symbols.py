import sys

from PySide6.QtCore import QPointF
from PySide6.QtWidgets import QApplication

from wiremark.symbols import (
    COMPONENT_TERMINALS,
    highlight_path,
    item_z_value,
    latex_text_to_html,
    make_component_item,
    make_highlight_item,
    make_item,
    make_text_item,
    make_wire_item,
    render_latex_spans,
)


def test_component_group_is_positioned_after_children_are_added() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    item = make_component_item(
        {
            "type": "component",
            "component": "resistor",
            "x": 220,
            "y": 140,
            "rotation": 0,
            "stroke": "#000000",
        },
        0,
    )

    assert round(item.scenePos().x()) == 220
    assert round(item.scenePos().y()) == 140

    bounds = item.sceneBoundingRect()
    assert 170 < bounds.left() < 220
    assert 220 < bounds.right() < 270
    assert 120 < bounds.top() < 140
    assert 140 < bounds.bottom() < 165


def test_vertical_wire_has_wide_hit_bounds() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    item = make_wire_item(
        {
            "type": "wire",
            "points": [[100, 100], [100, 220]],
            "stroke": "#000000",
        },
        0,
    )

    bounds = item.childrenBoundingRect()
    assert bounds.height() >= 120
    assert bounds.width() >= 10


def test_rounded_highlight_renders_with_expected_bounds() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    item = make_highlight_item(
        {
            "type": "highlight",
            "points": [[10, 20], [90, 80]],
            "stroke": "#3366ff",
            "stroke_opacity": 180,
            "fill": "#ffee99",
            "fill_opacity": 70,
            "rounded": True,
        },
        0,
    )

    bounds = item.childrenBoundingRect()
    assert bounds.width() >= 80
    assert bounds.height() >= 60


def test_component_terminals_are_grid_aligned() -> None:
    for terminals in COMPONENT_TERMINALS.values():
        for x, y in terminals:
            assert x % 20 == 0
            assert y % 20 == 0


def test_transistor_variants_have_terminal_metadata_and_render() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    keys = {
        "nmos_body_1",
        "nmos_body_2",
        "nmos_body_3",
        "pmos_body_1",
        "pmos_body_2",
        "pmos_body_3",
        "nmos_1",
        "nmos_2",
        "nmos_3",
        "pmos_1",
        "pmos_2",
        "pmos_3",
    }

    for key in keys:
        assert key in COMPONENT_TERMINALS
        item = make_component_item(
            {"type": "component", "component": key, "x": 0, "y": 0, "stroke": "#000000"},
            0,
        )
        assert item.childrenBoundingRect().width() > 0
        assert item.childrenBoundingRect().height() > 0


def test_default_highlight_z_value_is_below_circuit_items() -> None:
    highlight = {"type": "highlight", "points": [[0, 0], [80, 60]], "stroke": "#000000"}
    component = {"type": "component", "component": "resistor", "x": 0, "y": 0}
    wire = {"type": "wire", "points": [[0, 0], [40, 0]], "stroke": "#000000"}

    assert item_z_value(highlight, 10) < item_z_value(wire, 0)
    assert item_z_value(highlight, 10) < item_z_value(component, 0)


def test_make_item_applies_default_z_values() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    highlight_item = make_item({"type": "highlight", "points": [[0, 0], [80, 60]], "stroke": "#000000"}, 1)
    component_item = make_item({"type": "component", "component": "resistor", "x": 0, "y": 0}, 0)

    assert highlight_item.zValue() < component_item.zValue()


def test_document_order_breaks_z_ties_within_layer() -> None:
    first = {"type": "wire", "points": [[0, 0], [40, 0]], "stroke": "#000000"}
    second = {"type": "wire", "points": [[0, 20], [40, 20]], "stroke": "#000000"}

    assert item_z_value(first, 0) < item_z_value(second, 1)


def test_overlapping_highlight_path_subtraction_reduces_visible_area() -> None:
    lower = {"type": "highlight", "points": [[0, 0], [80, 80]], "stroke": "#000000"}
    upper = {"type": "highlight", "points": [[40, 40], [120, 120]], "stroke": "#000000"}

    visible = highlight_path(lower).subtracted(highlight_path(upper))

    assert visible.boundingRect() == highlight_path(lower).boundingRect()
    assert not visible.contains(QPointF(60, 60))
    assert visible.contains(QPointF(20, 20))


def test_latex_text_renders_subscript_greek_symbol() -> None:
    assert render_latex_spans("$V_\\tau$") == "V<sub>τ</sub>"


def test_latex_text_renders_braced_subscript_and_superscript() -> None:
    assert render_latex_spans("$V_{out}$ and $x^2$") == "V<sub>out</sub> and x<sup>2</sup>"


def test_latex_text_escapes_non_math_html() -> None:
    assert render_latex_spans("<b>$I_D$") == "&lt;b&gt;I<sub>D</sub>"


def test_latex_text_html_wraps_size_and_color() -> None:
    html = latex_text_to_html("$V_\\tau$", 18, "#123456")

    assert "font-size: 18pt" in html
    assert "color: #123456" in html
    assert "V<sub>τ</sub>" in html


def test_make_text_item_with_latex_has_rendered_bounds() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    item = make_text_item(
        {"type": "text", "x": 0, "y": 0, "text": "$V_\\tau$", "size": 14, "color": "#000000", "latex": True},
        0,
    )

    assert item.boundingRect().width() > 0
    assert "vertical-align:sub" in item.toHtml()
