from __future__ import annotations

from ctypes.util import find_library
import importlib.util
import platform
import sys


def _status_line(ok: bool, message: str) -> str:
    prefix = "OK" if ok else "MISSING"
    return f"[{prefix}] {message}"


def main() -> int:
    print("Wiremark startup dependency check")
    print(f"Python: {sys.version.split()[0]}")
    print(f"System: {platform.platform()}")

    exit_code = 0

    pyside_available = importlib.util.find_spec("PySide6") is not None
    print(_status_line(pyside_available, "PySide6 Python package"))
    if not pyside_available:
        print("Install project dependencies with: pip install -e .[dev]")
        exit_code = 1

    xcb_cursor_available = find_library("xcb-cursor") is not None
    print(_status_line(xcb_cursor_available, "libxcb-cursor0 system library"))
    if not xcb_cursor_available:
        print("Install on Linux Mint with: sudo apt install libxcb-cursor0")
        exit_code = 1

    if exit_code == 0:
        print("Startup dependencies look usable. Try: wiremark")
    else:
        print("Fix the missing dependencies above before launching the GUI.")

    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
