# Wiremark

Wiremark is a small desktop application for drawing clean circuit diagrams. It is intended for diagram construction and explanation only, not circuit simulation.

The project targets Linux Mint first and uses Python with PySide6/Qt.

## Current Status

This repository currently contains the project foundation:

- A minimal PySide6 desktop window
- Tabbed documents
- A grid-based drawing canvas
- Click-to-place vector circuit symbols
- Cursor-following component placement preview
- Selectable and movable document objects
- Straight wire, text, curved arrow, and highlight tools
- Basic project planning in `PLAN.md`

## Development Setup

Install system dependencies:

```bash
sudo apt install python3 python3-venv python3-pip libxcb-cursor0
```

`libxcb-cursor0` is required by recent Qt/PySide6 versions on Linux Mint when using the normal X11/XCB desktop backend.

Create and activate a virtual environment:

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -e .[dev]
```

Run the app:

```bash
wiremark
```

Or directly:

```bash
python -m wiremark
```

Check startup dependencies without opening the GUI:

```bash
wiremark-check
```

## Linux Mint Startup Troubleshooting

If the app fails with this message:

```text
qt.qpa.plugin: From 6.5.0, xcb-cursor0 or libxcb-cursor0 is needed to load the Qt xcb platform plugin.
qt.qpa.plugin: Could not load the Qt platform plugin "xcb" in "" even though it was found.
```

Install the missing system library:

```bash
sudo apt install libxcb-cursor0
```

Then try again:

```bash
wiremark
```

If it still fails, run:

```bash
wiremark-check
QT_QPA_PLATFORM=xcb wiremark
```

## Scope

Wiremark is not intended to become a simulator, PCB layout tool, or SPICE frontend. The goal is a simple, clean drawing tool with circuit symbols, grid snapping, annotations, color controls, and image export.
