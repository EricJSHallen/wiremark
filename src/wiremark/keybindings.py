from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass
from pathlib import Path
import json


@dataclass(frozen=True)
class KeybindingDefinition:
    label: str
    shortcuts: tuple[str, ...]


DEFAULT_KEYBINDINGS: OrderedDict[str, KeybindingDefinition] = OrderedDict(
    (
        ("file.new", KeybindingDefinition("New", ("Ctrl+N",))),
        ("file.open", KeybindingDefinition("Open", ("Ctrl+O",))),
        ("file.save", KeybindingDefinition("Save", ("Ctrl+S",))),
        ("file.save_as", KeybindingDefinition("Save As", ("Ctrl+Shift+S",))),
        ("file.quit", KeybindingDefinition("Quit", ("Ctrl+Q",))),
        ("edit.undo", KeybindingDefinition("Undo", ("Ctrl+Z",))),
        ("edit.redo", KeybindingDefinition("Redo", ("Ctrl+Y", "Ctrl+Shift+Z"))),
        ("edit.copy", KeybindingDefinition("Copy", ("Ctrl+C",))),
        ("edit.paste", KeybindingDefinition("Paste", ("Ctrl+V",))),
        ("edit.delete", KeybindingDefinition("Delete", ("Del",))),
        ("edit.rotate", KeybindingDefinition("Rotate", ("R",))),
        ("arrange.bring_forward", KeybindingDefinition("Bring Forward", ("Ctrl+]",))),
        ("arrange.send_backward", KeybindingDefinition("Send Backward", ("Ctrl+[",))),
        ("arrange.bring_to_front", KeybindingDefinition("Bring To Front", ("Ctrl+Shift+]",))),
        ("arrange.send_to_back", KeybindingDefinition("Send To Back", ("Ctrl+Shift+[",))),
        ("view.zoom_in", KeybindingDefinition("Zoom In", ("Ctrl++", "Ctrl+="))),
        ("view.zoom_out", KeybindingDefinition("Zoom Out", ("Ctrl+-",))),
        ("view.reset_zoom", KeybindingDefinition("Reset Zoom", ("Ctrl+0",))),
        ("view.fit_circuit", KeybindingDefinition("Fit Circuit To View", ("F",))),
        ("tool.select", KeybindingDefinition("Select Tool", ("V",))),
        ("tool.wire", KeybindingDefinition("Wire", ("W",))),
        ("tool.direct_wire", KeybindingDefinition("Direct Wire", ("D",))),
        ("tool.text", KeybindingDefinition("Text", ("T",))),
        ("tool.arrow", KeybindingDefinition("Arrow", ("A",))),
        ("tool.highlight", KeybindingDefinition("Highlight Box", ("H",))),
        ("tool.cancel", KeybindingDefinition("Cancel", ("Esc",))),
    )
)


def keybindings_path() -> Path:
    return Path.home() / ".config" / "wiremark" / "keybindings.json"


def load_keybinding_overrides(path: Path | None = None) -> dict[str, str]:
    target = path or keybindings_path()
    if not target.exists():
        return {}
    data = json.loads(target.read_text(encoding="utf-8"))
    return {key: str(value) for key, value in data.items() if key in DEFAULT_KEYBINDINGS}


def save_keybinding_overrides(overrides: dict[str, str], path: Path | None = None) -> None:
    target = path or keybindings_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    clean = {key: value for key, value in overrides.items() if key in DEFAULT_KEYBINDINGS}
    target.write_text(json.dumps(clean, indent=2) + "\n", encoding="utf-8")


def reset_keybindings(path: Path | None = None) -> None:
    target = path or keybindings_path()
    if target.exists():
        target.unlink()


def resolved_keybindings(overrides: dict[str, str] | None = None) -> dict[str, tuple[str, ...]]:
    overrides = overrides or {}
    result: dict[str, tuple[str, ...]] = {}
    for action_id, definition in DEFAULT_KEYBINDINGS.items():
        if action_id in overrides:
            result[action_id] = (overrides[action_id],) if overrides[action_id] else ()
        else:
            result[action_id] = definition.shortcuts
    return result


def default_shortcut_text(action_id: str) -> str:
    return ", ".join(DEFAULT_KEYBINDINGS[action_id].shortcuts)
