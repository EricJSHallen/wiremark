from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ComponentDefinition:
    key: str
    name: str
    category: str = "Basic"


COMPONENTS: tuple[ComponentDefinition, ...] = (
    ComponentDefinition("resistor", "Resistor"),
    ComponentDefinition("capacitor", "Capacitor"),
    ComponentDefinition("inductor", "Inductor"),
    ComponentDefinition("diode", "Diode"),
    ComponentDefinition("led", "LED"),
    ComponentDefinition("ground", "Ground"),
    ComponentDefinition("voltage_source", "Voltage Source"),
    ComponentDefinition("current_source", "Current Source"),
    ComponentDefinition("battery", "Battery"),
    ComponentDefinition("switch", "Switch"),
    ComponentDefinition("op_amp", "Op Amp"),
    ComponentDefinition("junction", "Junction Dot"),
)


COMPONENT_BY_KEY = {component.key: component for component in COMPONENTS}
