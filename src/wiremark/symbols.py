from __future__ import annotations

from html import escape
from math import atan2, cos, sin

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QPainterPath, QPen, QPolygonF
from PySide6.QtWidgets import (
    QGraphicsEllipseItem,
    QGraphicsItem,
    QGraphicsItemGroup,
    QGraphicsLineItem,
    QGraphicsPathItem,
    QGraphicsPolygonItem,
    QGraphicsTextItem,
)

from wiremark.custom_symbols import get_custom_symbol


ITEM_INDEX_ROLE = 0
ITEM_KIND_ROLE = 1

DEFAULT_LAYERS = {
    "highlight": -100,
    "wire": 0,
    "arrow": 0,
    "component": 100,
    "text": 100,
}

COMPONENT_TERMINALS = {
    "resistor": [(-40, 0), (40, 0)],
    "capacitor": [(-40, 0), (40, 0)],
    "inductor": [(-40, 0), (40, 0)],
    "diode": [(-40, 0), (40, 0)],
    "led": [(-40, 0), (40, 0)],
    "ground": [(0, -40)],
    "voltage_source": [(-60, 0), (60, 0)],
    "current_source": [(-60, 0), (60, 0)],
    "battery": [(-40, 0), (40, 0)],
    "switch": [(-40, 0), (40, 0)],
    "op_amp": [(-60, -20), (-60, 20), (60, 0)],
    "junction": [(0, 0)],
    "nmos": [(-60, 0), (40, -60), (40, 60), (60, 0)],
    "pmos": [(-60, 0), (40, -60), (40, 60), (60, 0)],
    "cmos_pair": [(-80, 0), (80, 0), (0, -80), (0, 80)],
    "nmos_body_1": [(-60, 0), (40, -60), (40, 60), (60, 0)],
    "nmos_body_2": [(-60, 0), (0, -60), (0, 60), (60, 0)],
    "nmos_body_3": [(-60, 0), (40, -40), (40, 40), (60, 0)],
    "pmos_body_1": [(-60, 0), (40, -60), (40, 60), (60, 0)],
    "pmos_body_2": [(-60, 0), (0, -60), (0, 60), (60, 0)],
    "pmos_body_3": [(-60, 0), (40, -40), (40, 40), (60, 0)],
    "nmos_1": [(-60, 0), (40, -60), (40, 60)],
    "nmos_2": [(-60, 0), (0, -60), (0, 60)],
    "nmos_3": [(-60, 0), (40, -40), (40, 40)],
    "pmos_1": [(-60, 0), (40, -60), (40, 60)],
    "pmos_2": [(-60, 0), (0, -60), (0, 60)],
    "pmos_3": [(-60, 0), (40, -40), (40, 40)],
}


def component_terminals(component: str) -> list[tuple[int, int]]:
    if component in COMPONENT_TERMINALS:
        return COMPONENT_TERMINALS[component]
    custom_symbol = get_custom_symbol(component)
    return custom_symbol.terminals if custom_symbol is not None else []


def make_component_item(item: dict, index: int) -> QGraphicsItemGroup:
    group = QGraphicsItemGroup()
    group.setData(ITEM_INDEX_ROLE, index)
    group.setData(ITEM_KIND_ROLE, "document")
    group.setFlags(_document_flags())

    component = item.get("component", "resistor")
    stroke = item.get("stroke", "#000000")
    builder = _COMPONENT_BUILDERS.get(component)
    if builder is not None:
        builder(group, stroke)
    else:
        custom_symbol = get_custom_symbol(component)
        if custom_symbol is not None:
            _draw_custom_symbol(group, custom_symbol.primitives, stroke)
        else:
            _draw_resistor(group, stroke)

    label = item.get("label")
    if label:
        text = QGraphicsTextItem(str(label))
        text.setDefaultTextColor(QColor(stroke))
        text.setPos(-16, 22)
        _make_child_noninteractive(text)
        group.addToGroup(text)

    # QGraphicsItemGroup.addToGroup() preserves child scene coordinates. Build
    # children while the group is at the origin, then move the parent group.
    group.setPos(float(item.get("x", 0)), float(item.get("y", 0)))
    group.setRotation(float(item.get("rotation", 0)))

    return group


def make_wire_item(item: dict, index: int) -> QGraphicsItemGroup:
    points = item.get("points", [[0, 0], [40, 0]])
    group = _document_group(index)
    path = _path_from_points(points)

    hit_item = QGraphicsPathItem(path)
    hit_color = QColor("#000000")
    hit_color.setAlpha(1)
    hit_item.setPen(_pen(hit_color, width=12))
    _make_child_noninteractive(hit_item)
    group.addToGroup(hit_item)

    visible_item = QGraphicsPathItem(path)
    visible_item.setPen(_pen(_color(item.get("stroke", "#000000"), item.get("stroke_opacity", 255))))
    _make_child_noninteractive(visible_item)
    group.addToGroup(visible_item)
    return group


def make_text_item(item: dict, index: int) -> QGraphicsTextItem:
    text = QGraphicsTextItem()
    text.setData(ITEM_INDEX_ROLE, index)
    text.setData(ITEM_KIND_ROLE, "document")
    text.setFlags(_document_flags())
    color = _color(item.get("color", "#000000"), item.get("opacity", 255))
    text.setDefaultTextColor(color)
    font = text.font()
    size = int(item.get("size", 14))
    font.setPointSize(size)
    text.setFont(font)
    if item.get("latex", False):
        text.setHtml(latex_text_to_html(str(item.get("text", "Text")), size, color.name()))
        text.setOpacity(max(0, min(255, int(item.get("opacity", 255)))) / 255)
    else:
        text.setPlainText(str(item.get("text", "Text")))
    text.setPos(float(item.get("x", 0)), float(item.get("y", 0)))
    text.setRotation(float(item.get("rotation", 0)))
    return text


GREEK_SYMBOLS = {
    "alpha": "α",
    "beta": "β",
    "gamma": "γ",
    "delta": "δ",
    "epsilon": "ε",
    "zeta": "ζ",
    "eta": "η",
    "theta": "θ",
    "lambda": "λ",
    "mu": "μ",
    "nu": "ν",
    "xi": "ξ",
    "pi": "π",
    "rho": "ρ",
    "sigma": "σ",
    "tau": "τ",
    "phi": "φ",
    "chi": "χ",
    "psi": "ψ",
    "omega": "ω",
    "Delta": "Δ",
    "Omega": "Ω",
}


def latex_text_to_html(text: str, size: int = 14, color: str = "#000000") -> str:
    return f'<span style="font-size: {size}pt; color: {escape(color)};">{render_latex_spans(text)}</span>'


def render_latex_spans(text: str) -> str:
    result = []
    index = 0
    while index < len(text):
        if text[index] != "$":
            next_math = text.find("$", index)
            if next_math == -1:
                next_math = len(text)
            result.append(escape(text[index:next_math]))
            index = next_math
            continue
        end = text.find("$", index + 1)
        if end == -1:
            result.append(escape(text[index:]))
            break
        result.append(render_math_text(text[index + 1:end]))
        index = end + 1
    return "".join(result)


def render_math_text(text: str) -> str:
    result = []
    index = 0
    while index < len(text):
        char = text[index]
        if char in {"_", "^"}:
            tag = "sub" if char == "_" else "sup"
            value, index = read_script_value(text, index + 1)
            result.append(f"<{tag}>{render_math_text(value)}</{tag}>")
            continue
        if char == "\\":
            name, next_index = read_command(text, index + 1)
            result.append(escape(GREEK_SYMBOLS.get(name, f"\\{name}")))
            index = next_index
            continue
        result.append(escape(char))
        index += 1
    return "".join(result)


def read_script_value(text: str, index: int) -> tuple[str, int]:
    if index >= len(text):
        return "", index
    if text[index] == "{":
        end = text.find("}", index + 1)
        if end == -1:
            return text[index + 1:], len(text)
        return text[index + 1:end], end + 1
    if text[index] == "\\":
        name, next_index = read_command(text, index + 1)
        return f"\\{name}", next_index
    return text[index], index + 1


def read_command(text: str, index: int) -> tuple[str, int]:
    start = index
    while index < len(text) and text[index].isalpha():
        index += 1
    if index == start and index < len(text):
        index += 1
    return text[start:index], index


def make_arrow_item(item: dict, index: int) -> QGraphicsItemGroup:
    start, control, end = _arrow_points(item.get("points", [[0, 0], [20, -20], [40, 0]]))
    stroke = _color(item.get("stroke", "#cc0000"), item.get("stroke_opacity", 255))
    group = _document_group(index)

    path = QPainterPath(QPointF(start[0], start[1]))
    path.quadTo(QPointF(control[0], control[1]), QPointF(end[0], end[1]))
    _add_path(group, path, stroke)

    angle = atan2(end[1] - control[1], end[0] - control[0])
    size = 12
    left = QPointF(
        end[0] - size * cos(angle - 0.45),
        end[1] - size * sin(angle - 0.45),
    )
    tip = QPointF(end[0], end[1])
    right = QPointF(
        end[0] - size * cos(angle + 0.45),
        end[1] - size * sin(angle + 0.45),
    )
    polygon = QGraphicsPolygonItem(QPolygonF([tip, left, right]))
    polygon.setPen(_pen(stroke))
    polygon.setBrush(stroke)
    _make_child_noninteractive(polygon)
    group.addToGroup(polygon)
    return group


def make_highlight_item(item: dict, index: int, visible_path: QPainterPath | None = None) -> QGraphicsItemGroup:
    group = _document_group(index)
    rect_path = visible_path or highlight_path(item)
    path_item = QGraphicsPathItem(rect_path)
    path_item.setPen(_pen(_color(item.get("stroke", "#2f6fed"), item.get("stroke_opacity", 255))))
    path_item.setBrush(_color(item.get("fill", "#fff4a3"), item.get("fill_opacity", 90)))
    _make_child_noninteractive(path_item)
    group.addToGroup(path_item)
    return group


def make_item(item: dict, index: int) -> QGraphicsItem:
    item_type = item.get("type")
    if item_type == "component":
        graphics_item = make_component_item(item, index)
    elif item_type == "wire":
        graphics_item = make_wire_item(item, index)
    elif item_type == "text":
        graphics_item = make_text_item(item, index)
    elif item_type == "arrow":
        graphics_item = make_arrow_item(item, index)
    elif item_type == "highlight":
        graphics_item = make_highlight_item(item, index)
    else:
        graphics_item = make_text_item({"text": f"Unknown item: {item_type}"}, index)
    graphics_item.setZValue(item_z_value(item, index))
    return graphics_item


def make_item_with_visible_path(item: dict, index: int, visible_path: QPainterPath | None = None) -> QGraphicsItem:
    if item.get("type") == "highlight" and visible_path is not None:
        graphics_item = make_highlight_item(item, index, visible_path)
        graphics_item.setZValue(item_z_value(item, index))
        return graphics_item
    return make_item(item, index)


def highlight_path(item: dict) -> QPainterPath:
    points = item.get("points", [[0, 0], [80, 60]])
    start = points[0]
    end = points[-1]
    rect_path = QPainterPath()
    if item.get("rounded", False):
        rect_path.addRoundedRect(start[0], start[1], end[0] - start[0], end[1] - start[1], 12, 12)
    else:
        rect_path.addRect(start[0], start[1], end[0] - start[0], end[1] - start[1])
    return rect_path


def default_layer(item: dict) -> int:
    return DEFAULT_LAYERS.get(str(item.get("type", "")), 0)


def item_layer(item: dict) -> int:
    return int(item.get("layer", default_layer(item)))


def item_z_value(item: dict, index: int) -> float:
    return item_layer(item) + index / 1000


def _document_group(index: int) -> QGraphicsItemGroup:
    group = QGraphicsItemGroup()
    group.setData(ITEM_INDEX_ROLE, index)
    group.setData(ITEM_KIND_ROLE, "document")
    group.setFlags(_document_flags())
    return group


def _document_flags() -> QGraphicsItem.GraphicsItemFlags:
    return (
        QGraphicsItem.GraphicsItemFlag.ItemIsSelectable
        | QGraphicsItem.GraphicsItemFlag.ItemIsMovable
        | QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges
    )


def _make_child_noninteractive(item: QGraphicsItem) -> None:
    item.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable, False)
    item.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable, False)
    item.setAcceptedMouseButtons(Qt.MouseButton.NoButton)


def _arrow_points(points: list) -> tuple[list[float], list[float], list[float]]:
    if len(points) >= 3:
        return points[0], points[1], points[2]
    start = points[0]
    end = points[-1]
    return start, [(start[0] + end[0]) / 2, (start[1] + end[1]) / 2 - 40], end


def _path_from_points(points: list) -> QPainterPath:
    first = points[0]
    path = QPainterPath(QPointF(first[0], first[1]))
    for point in points[1:]:
        path.lineTo(point[0], point[1])
    return path


def _color(color: str | QColor, opacity: int = 255) -> QColor:
    result = QColor(color)
    result.setAlpha(max(0, min(255, int(opacity))))
    return result


def _pen(color: str | QColor, width: int = 2) -> QPen:
    pen = QPen(QColor(color), width)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    return pen


def _add_line(group: QGraphicsItemGroup, x1: float, y1: float, x2: float, y2: float, color: str) -> None:
    line = QGraphicsLineItem(x1, y1, x2, y2)
    line.setPen(_pen(color))
    _make_child_noninteractive(line)
    group.addToGroup(line)


def _add_path(group: QGraphicsItemGroup, path: QPainterPath, color: str) -> None:
    item = QGraphicsPathItem(path)
    item.setPen(_pen(color))
    _make_child_noninteractive(item)
    group.addToGroup(item)


def _draw_resistor(group: QGraphicsItemGroup, color: str) -> None:
    _add_line(group, -40, 0, -28, 0, color)
    path = QPainterPath(QPointF(-28, 0))
    for x, y in [(-22, -12), (-12, 12), (-2, -12), (8, 12), (18, -12), (28, 0)]:
        path.lineTo(x, y)
    _add_path(group, path, color)
    _add_line(group, 28, 0, 40, 0, color)


def _draw_capacitor(group: QGraphicsItemGroup, color: str) -> None:
    _add_line(group, -40, 0, -10, 0, color)
    _add_line(group, -10, -20, -10, 20, color)
    _add_line(group, 10, -20, 10, 20, color)
    _add_line(group, 10, 0, 40, 0, color)


def _draw_inductor(group: QGraphicsItemGroup, color: str) -> None:
    _add_line(group, -40, 0, -30, 0, color)
    path = QPainterPath(QPointF(-30, 0))
    for start in [-30, -15, 0, 15]:
        path.cubicTo(start + 4, -18, start + 11, -18, start + 15, 0)
    _add_path(group, path, color)
    _add_line(group, 30, 0, 40, 0, color)


def _draw_diode(group: QGraphicsItemGroup, color: str) -> None:
    _add_line(group, -40, 0, -16, 0, color)
    _add_line(group, 16, 0, 40, 0, color)
    polygon = QGraphicsPolygonItem(QPolygonF([QPointF(-16, -20), QPointF(-16, 20), QPointF(14, 0)]))
    polygon.setPen(_pen(color))
    polygon.setBrush(Qt.BrushStyle.NoBrush)
    _make_child_noninteractive(polygon)
    group.addToGroup(polygon)
    _add_line(group, 16, -20, 16, 20, color)


def _draw_led(group: QGraphicsItemGroup, color: str) -> None:
    _draw_diode(group, color)
    _draw_arrow_mark(group, 6, -24, 24, -42, color)
    _draw_arrow_mark(group, 20, -16, 38, -34, color)


def _draw_ground(group: QGraphicsItemGroup, color: str) -> None:
    _add_line(group, 0, -40, 0, -8, color)
    _add_line(group, -24, -8, 24, -8, color)
    _add_line(group, -16, 4, 16, 4, color)
    _add_line(group, -8, 16, 8, 16, color)


def _draw_voltage_source(group: QGraphicsItemGroup, color: str) -> None:
    _add_line(group, -60, 0, -24, 0, color)
    _add_line(group, 24, 0, 60, 0, color)
    circle = QGraphicsEllipseItem(-24, -24, 48, 48)
    circle.setPen(_pen(color))
    _make_child_noninteractive(circle)
    group.addToGroup(circle)
    _add_line(group, -7, -8, 7, -8, color)
    _add_line(group, 0, -15, 0, -1, color)
    _add_line(group, -7, 10, 7, 10, color)


def _draw_current_source(group: QGraphicsItemGroup, color: str) -> None:
    _draw_voltage_source(group, color)
    _draw_arrow_mark(group, 0, 14, 0, -14, color)


def _draw_battery(group: QGraphicsItemGroup, color: str) -> None:
    _add_line(group, -40, 0, -16, 0, color)
    _add_line(group, -16, -24, -16, 24, color)
    _add_line(group, 0, -14, 0, 14, color)
    _add_line(group, 16, -24, 16, 24, color)
    _add_line(group, 16, 0, 40, 0, color)


def _draw_switch(group: QGraphicsItemGroup, color: str) -> None:
    _add_line(group, -40, 0, -20, 0, color)
    _add_line(group, 20, 0, 40, 0, color)
    _add_line(group, -20, 0, 12, -20, color)
    _add_terminal_dot(group, -20, 0, color)
    _add_terminal_dot(group, 20, 0, color)


def _draw_op_amp(group: QGraphicsItemGroup, color: str) -> None:
    polygon = QGraphicsPolygonItem(QPolygonF([QPointF(-40, -40), QPointF(-40, 40), QPointF(40, 0)]))
    polygon.setPen(_pen(color))
    polygon.setBrush(Qt.BrushStyle.NoBrush)
    _make_child_noninteractive(polygon)
    group.addToGroup(polygon)
    _add_line(group, -60, -20, -40, -20, color)
    _add_line(group, -60, 20, -40, 20, color)
    _add_line(group, 40, 0, 60, 0, color)
    _add_text(group, "+", -32, 10, color)
    _add_text(group, "-", -30, -32, color)


def _draw_junction(group: QGraphicsItemGroup, color: str) -> None:
    _add_terminal_dot(group, 0, 0, color, radius=5)


def _draw_nmos(group: QGraphicsItemGroup, color: str) -> None:
    _draw_mosfet(group, color, pmos=False)


def _draw_pmos(group: QGraphicsItemGroup, color: str) -> None:
    _draw_mosfet(group, color, pmos=True)


def _draw_nmos_body_1(group: QGraphicsItemGroup, color: str) -> None:
    _draw_mosfet_variant(group, color, pmos=False, body=True, variant=1)


def _draw_nmos_body_2(group: QGraphicsItemGroup, color: str) -> None:
    _draw_mosfet_variant(group, color, pmos=False, body=True, variant=2)


def _draw_nmos_body_3(group: QGraphicsItemGroup, color: str) -> None:
    _draw_mosfet_variant(group, color, pmos=False, body=True, variant=3)


def _draw_pmos_body_1(group: QGraphicsItemGroup, color: str) -> None:
    _draw_mosfet_variant(group, color, pmos=True, body=True, variant=1)


def _draw_pmos_body_2(group: QGraphicsItemGroup, color: str) -> None:
    _draw_mosfet_variant(group, color, pmos=True, body=True, variant=2)


def _draw_pmos_body_3(group: QGraphicsItemGroup, color: str) -> None:
    _draw_mosfet_variant(group, color, pmos=True, body=True, variant=3)


def _draw_nmos_1(group: QGraphicsItemGroup, color: str) -> None:
    _draw_mosfet_variant(group, color, pmos=False, body=False, variant=1)


def _draw_nmos_2(group: QGraphicsItemGroup, color: str) -> None:
    _draw_mosfet_variant(group, color, pmos=False, body=False, variant=2)


def _draw_nmos_3(group: QGraphicsItemGroup, color: str) -> None:
    _draw_mosfet_variant(group, color, pmos=False, body=False, variant=3)


def _draw_pmos_1(group: QGraphicsItemGroup, color: str) -> None:
    _draw_mosfet_variant(group, color, pmos=True, body=False, variant=1)


def _draw_pmos_2(group: QGraphicsItemGroup, color: str) -> None:
    _draw_mosfet_variant(group, color, pmos=True, body=False, variant=2)


def _draw_pmos_3(group: QGraphicsItemGroup, color: str) -> None:
    _draw_mosfet_variant(group, color, pmos=True, body=False, variant=3)


def _draw_cmos_pair(group: QGraphicsItemGroup, color: str) -> None:
    _add_line(group, 0, -80, 0, -55, color)
    _add_line(group, 0, 55, 0, 80, color)
    _add_line(group, -80, 0, -28, 0, color)
    _add_line(group, 28, 0, 80, 0, color)
    _add_line(group, 28, -42, 28, 42, color)
    _add_line(group, -28, -42, -28, 42, color)
    _add_line(group, -12, -55, -12, -18, color)
    _add_line(group, -12, 18, -12, 55, color)
    _add_line(group, 0, -55, 28, -42, color)
    _add_line(group, 0, 55, 28, 42, color)
    _add_terminal_dot(group, -28, 0, color, radius=3)
    _add_terminal_dot(group, 28, 0, color, radius=3)
    _add_text(group, "P", -8, -76, color)
    _add_text(group, "N", -8, 56, color)


def _draw_mosfet(group: QGraphicsItemGroup, color: str, pmos: bool) -> None:
    # Educational MOSFET layout: gate left, drain top, source bottom, body at right.
    gate_x = -40
    channel_x = 0
    body_x = 20

    _add_line(group, -60, 0, gate_x - 10, 0, color)
    if pmos:
        bubble = QGraphicsEllipseItem(gate_x - 10, -5, 10, 10)
        bubble.setPen(_pen(color))
        _make_child_noninteractive(bubble)
        group.addToGroup(bubble)
    _add_line(group, gate_x, -40, gate_x, 40, color)

    _add_line(group, channel_x, -40, channel_x, -20, color)
    _add_line(group, channel_x, 20, channel_x, 40, color)
    _add_line(group, channel_x, -40, channel_x, -60, color)
    _add_line(group, channel_x, 40, channel_x, 60, color)
    _add_line(group, channel_x, -60, 40, -60, color)
    _add_line(group, channel_x, 60, 40, 60, color)

    _add_line(group, body_x, -20, body_x, 20, color)
    _add_line(group, channel_x, -20, body_x, -20, color)
    _add_line(group, channel_x, 20, body_x, 20, color)
    _add_line(group, body_x, 0, 60, 0, color)

    if pmos:
        _draw_arrow_mark(group, 40, 0, body_x, 0, color)
    else:
        _draw_arrow_mark(group, body_x, 0, 40, 0, color)


def _draw_mosfet_variant(
    group: QGraphicsItemGroup,
    color: str,
    pmos: bool,
    body: bool,
    variant: int,
) -> None:
    if variant == 1:
        _draw_mosfet_style_1(group, color, pmos, body)
    elif variant == 2:
        _draw_mosfet_style_2(group, color, pmos, body)
    else:
        _draw_mosfet_style_3(group, color, pmos, body)


def _draw_mosfet_style_1(group: QGraphicsItemGroup, color: str, pmos: bool, body: bool) -> None:
    gate_x = -40
    channel_x = 0
    body_x = 20
    _add_line(group, -60, 0, gate_x - 10, 0, color)
    if pmos:
        _add_bubble(group, gate_x - 10, 0, color)
    _add_line(group, gate_x, -40, gate_x, 40, color)
    _add_line(group, channel_x, -40, channel_x, -20, color)
    _add_line(group, channel_x, 20, channel_x, 40, color)
    _add_line(group, channel_x, -40, channel_x, -60, color)
    _add_line(group, channel_x, 40, channel_x, 60, color)
    _add_line(group, channel_x, -60, 40, -60, color)
    _add_line(group, channel_x, 60, 40, 60, color)
    if body:
        _add_line(group, body_x, -20, body_x, 20, color)
        _add_line(group, channel_x, -20, body_x, -20, color)
        _add_line(group, channel_x, 20, body_x, 20, color)
        _add_line(group, body_x, 0, 60, 0, color)
    _draw_arrow_mark(group, 40 if pmos else 20, 0, 20 if pmos else 40, 0, color)


def _draw_mosfet_style_2(group: QGraphicsItemGroup, color: str, pmos: bool, body: bool) -> None:
    gate_x = -40
    channel_x = 0
    _add_line(group, -60, 0, gate_x - 10, 0, color)
    if pmos:
        _add_bubble(group, gate_x - 10, 0, color)
    _add_line(group, gate_x, -40, gate_x, 40, color)
    _add_line(group, channel_x, -40, channel_x, 40, color)
    _add_line(group, channel_x, -40, channel_x, -60, color)
    _add_line(group, channel_x, 40, channel_x, 60, color)
    if body:
        _add_line(group, 20, -20, 20, 20, color)
        _add_line(group, channel_x, 0, 60, 0, color)
    _draw_arrow_mark(group, 20 if pmos else -20, 0, -20 if pmos else 20, 0, color)


def _draw_mosfet_style_3(group: QGraphicsItemGroup, color: str, pmos: bool, body: bool) -> None:
    gate_x = -40
    channel_x = 0
    _add_line(group, -60, 0, gate_x - 10, 0, color)
    if pmos:
        _add_bubble(group, gate_x - 10, 0, color)
    _add_line(group, gate_x, -40, gate_x, 40, color)
    _add_line(group, channel_x, -40, channel_x, 40, color)
    _add_line(group, channel_x, -20, 40, -40, color)
    _add_line(group, 40, -40, 40, -40, color)
    _add_line(group, channel_x, 20, 40, 40, color)
    _add_line(group, 40, 40, 40, 40, color)
    if body:
        _add_line(group, 20, -20, 20, 20, color)
        _add_line(group, 20, 0, 60, 0, color)
    _draw_arrow_mark(group, 40 if pmos else 10, 0, 10 if pmos else 40, 0, color)


def _add_bubble(group: QGraphicsItemGroup, x: float, y: float, color: str) -> None:
    bubble = QGraphicsEllipseItem(x - 5, y - 5, 10, 10)
    bubble.setPen(_pen(color))
    _make_child_noninteractive(bubble)
    group.addToGroup(bubble)


def _draw_custom_symbol(group: QGraphicsItemGroup, primitives: list[dict], color: str) -> None:
    for primitive in primitives:
        primitive_type = primitive.get("type")
        stroke = primitive.get("stroke", color)
        if primitive_type == "line":
            points = primitive.get("points", [])
            if len(points) >= 2:
                _add_line(group, points[0][0], points[0][1], points[1][0], points[1][1], stroke)
        elif primitive_type == "polyline":
            points = primitive.get("points", [])
            if points:
                path = _path_from_points(points)
                _add_path(group, path, stroke)
        elif primitive_type == "rect":
            x, y, w, h = primitive.get("rect", [0, 0, 20, 20])
            path = QPainterPath()
            path.addRect(x, y, w, h)
            _add_path(group, path, stroke)
        elif primitive_type == "ellipse":
            x, y, w, h = primitive.get("rect", [0, 0, 20, 20])
            ellipse = QGraphicsEllipseItem(x, y, w, h)
            ellipse.setPen(_pen(stroke))
            _make_child_noninteractive(ellipse)
            group.addToGroup(ellipse)
        elif primitive_type == "polygon":
            polygon = QGraphicsPolygonItem(QPolygonF([QPointF(point[0], point[1]) for point in primitive.get("points", [])]))
            polygon.setPen(_pen(stroke))
            polygon.setBrush(Qt.BrushStyle.NoBrush)
            _make_child_noninteractive(polygon)
            group.addToGroup(polygon)
        elif primitive_type == "text":
            _add_text(group, str(primitive.get("text", "")), primitive.get("x", 0), primitive.get("y", 0), stroke)


def _draw_arrow_mark(group: QGraphicsItemGroup, x1: float, y1: float, x2: float, y2: float, color: str) -> None:
    _add_line(group, x1, y1, x2, y2, color)
    angle = atan2(y2 - y1, x2 - x1)
    size = 8
    _add_line(group, x2, y2, x2 - size * cos(angle - 0.65), y2 - size * sin(angle - 0.65), color)
    _add_line(group, x2, y2, x2 - size * cos(angle + 0.65), y2 - size * sin(angle + 0.65), color)


def _add_terminal_dot(group: QGraphicsItemGroup, x: float, y: float, color: str, radius: int = 4) -> None:
    dot = QGraphicsEllipseItem(x - radius, y - radius, radius * 2, radius * 2)
    dot.setPen(_pen(color))
    dot.setBrush(QColor(color))
    _make_child_noninteractive(dot)
    group.addToGroup(dot)


def _add_text(group: QGraphicsItemGroup, text: str, x: float, y: float, color: str) -> None:
    item = QGraphicsTextItem(text)
    item.setDefaultTextColor(QColor(color))
    item.setPos(x, y)
    _make_child_noninteractive(item)
    group.addToGroup(item)


_COMPONENT_BUILDERS = {
    "resistor": _draw_resistor,
    "capacitor": _draw_capacitor,
    "inductor": _draw_inductor,
    "diode": _draw_diode,
    "led": _draw_led,
    "ground": _draw_ground,
    "voltage_source": _draw_voltage_source,
    "current_source": _draw_current_source,
    "battery": _draw_battery,
    "switch": _draw_switch,
    "op_amp": _draw_op_amp,
    "junction": _draw_junction,
    "nmos": _draw_nmos,
    "pmos": _draw_pmos,
    "cmos_pair": _draw_cmos_pair,
    "nmos_body_1": _draw_nmos_body_1,
    "nmos_body_2": _draw_nmos_body_2,
    "nmos_body_3": _draw_nmos_body_3,
    "pmos_body_1": _draw_pmos_body_1,
    "pmos_body_2": _draw_pmos_body_2,
    "pmos_body_3": _draw_pmos_body_3,
    "nmos_1": _draw_nmos_1,
    "nmos_2": _draw_nmos_2,
    "nmos_3": _draw_nmos_3,
    "pmos_1": _draw_pmos_1,
    "pmos_2": _draw_pmos_2,
    "pmos_3": _draw_pmos_3,
}
