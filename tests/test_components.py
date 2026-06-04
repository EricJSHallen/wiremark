import sys

from PySide6.QtWidgets import QApplication

from wiremark.components import COMPONENT_BY_KEY
from wiremark.symbols import make_component_item


def test_initial_component_library_includes_basic_components() -> None:
    required = {
        "resistor",
        "capacitor",
        "inductor",
        "diode",
        "led",
        "ground",
        "voltage_source",
        "current_source",
        "battery",
        "switch",
        "op_amp",
        "junction",
    }

    assert required <= set(COMPONENT_BY_KEY)


def test_builtin_transistor_components_are_hidden_from_picker() -> None:
    hidden = {
        "nmos",
        "pmos",
        "cmos_pair",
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

    assert hidden.isdisjoint(COMPONENT_BY_KEY)


def test_hidden_builtin_transistor_still_renders_for_existing_documents() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None

    item = make_component_item({"type": "component", "component": "nmos", "x": 0, "y": 0}, 0)

    assert item.childrenBoundingRect().width() > 0
