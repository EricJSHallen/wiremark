from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import json


CUSTOM_SYMBOL_DIR = Path.home() / "Documents" / "wiremark" / "custom_symbols"


@dataclass(frozen=True)
class CustomSymbol:
    key: str
    name: str
    terminals: list[tuple[int, int]]
    primitives: list[dict]


_SYMBOLS: dict[str, CustomSymbol] = {}


def custom_symbol_dir() -> Path:
    CUSTOM_SYMBOL_DIR.mkdir(parents=True, exist_ok=True)
    return CUSTOM_SYMBOL_DIR


def load_custom_symbols(directory: Path | None = None) -> dict[str, CustomSymbol]:
    root = directory or custom_symbol_dir()
    loaded: dict[str, CustomSymbol] = {}
    if not root.exists():
        return loaded

    for path in sorted(root.glob("*.json")):
        symbol = load_custom_symbol(path)
        loaded[symbol.key] = symbol

    _SYMBOLS.clear()
    _SYMBOLS.update(loaded)
    return dict(_SYMBOLS)


def load_custom_symbol(path: Path) -> CustomSymbol:
    data = json.loads(path.read_text(encoding="utf-8"))
    return custom_symbol_from_dict(data, path)


def custom_symbol_from_dict(data: dict, path: Path | None = None) -> CustomSymbol:
    key = str(data["key"])
    name = str(data.get("name", key))
    terminals = [tuple(point) for point in data.get("terminals", [])]
    primitives = list(data.get("primitives", []))
    source = path or Path(key)
    if not key:
        raise ValueError(f"Custom symbol {source} has an empty key")
    if not primitives:
        raise ValueError(f"Custom symbol {source} has no primitives")
    for x, y in terminals:
        if int(x) % 20 != 0 or int(y) % 20 != 0:
            raise ValueError(f"Custom symbol {source} has off-grid terminal {(x, y)}")
    return CustomSymbol(key=key, name=name, terminals=[(int(x), int(y)) for x, y in terminals], primitives=primitives)


def custom_symbol_to_dict(symbol: CustomSymbol | dict) -> dict:
    if isinstance(symbol, dict):
        data = symbol
    else:
        data = {
            "key": symbol.key,
            "name": symbol.name,
            "terminals": [list(point) for point in symbol.terminals],
            "primitives": symbol.primitives,
        }
    return {
        "key": str(data.get("key", "")),
        "name": str(data.get("name", data.get("key", ""))),
        "terminals": [[int(point[0]), int(point[1])] for point in data.get("terminals", [])],
        "primitives": list(data.get("primitives", [])),
    }


def save_custom_symbol(data: dict, directory: Path | None = None) -> Path:
    payload = custom_symbol_to_dict(data)
    symbol = custom_symbol_from_dict(payload)
    root = directory or custom_symbol_dir()
    root.mkdir(parents=True, exist_ok=True)
    path = root / f"{symbol.key}.json"
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    load_custom_symbols(root)
    return path


def custom_symbols() -> dict[str, CustomSymbol]:
    return dict(_SYMBOLS)


def get_custom_symbol(key: str) -> CustomSymbol | None:
    return _SYMBOLS.get(key)
