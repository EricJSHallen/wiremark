# Wiremark Project Plan

## 1. Project Purpose

Wiremark is a small desktop program for constructing clean circuit diagrams. It should help users make diagrams for notes, teaching, documentation, and explanation.

The program will not simulate circuits. It will focus on drawing, arranging, labeling, annotating, and exporting diagrams.

## 2. Non-Goals

The project should avoid large-scope features, especially early in development.

Non-goals:

- Circuit simulation
- SPICE integration
- PCB layout
- Auto-routing
- Electrical rule checking
- Netlist generation
- Cloud storage
- Plugin systems
- Large dependency chains

## 3. Target Platform

The first target platform is Linux Mint.

The application should run as a normal Linux desktop application and should eventually be packageable as an AppImage or `.deb` file.

## 4. Technology Choices

Primary language: Python 3

GUI toolkit: PySide6, the official Qt bindings for Python

Canvas system: Qt `QGraphicsView` and `QGraphicsScene`

Project files: JSON with a `.wiremark` extension

Image export: Qt rendering to PNG, with optional SVG later

Testing: pytest

Linting/formatting: ruff

Python plus Qt is a good fit because it keeps the program simple while still providing a strong native desktop UI toolkit. Qt already supports tabs, menus, keyboard shortcuts, color dialogs, graphics scenes, printing/export, and cross-platform desktop behavior.

## 5. Application Features

Initial foundation:

- Main application window
- Menu bar
- Toolbar
- Tabbed documents
- Grid canvas
- Basic status bar

Core diagram features:

- Place components on a grid
- Draw wires
- Move selected items
- Rotate components in 90 degree increments
- Delete selected items
- Add text labels
- Add arrows
- Add colored highlight boxes
- Change stroke colors
- Change fill colors where applicable
- Save and load project files
- Export images with a solid background
- Export images with a transparent background

## 6. User Interface Layout

The main window should remain simple.

```text
+------------------------------------------------+
| Menu bar                                       |
+------------------------------------------------+
| Toolbar: select, wire, text, arrow, colors     |
+---------------+--------------------------------+
| Component     | Tabbed drawing area            |
| library       |                                |
|               | Grid canvas                    |
+---------------+--------------------------------+
| Status bar: coordinates, grid size, tool       |
+------------------------------------------------+
```

Main menus:

- File: New, Open, Save, Save As, Export PNG, Export Transparent PNG, Quit
- Edit: Undo, Redo, Cut, Copy, Paste, Delete, Duplicate
- View: Zoom In, Zoom Out, Reset Zoom, Toggle Grid, Toggle Snap
- Insert: Text, Arrow, Highlight Box
- Help: About

## 7. Canvas and Grid Behavior

Everything should be grid-based by default.

Initial grid rules:

- Default grid size is 20 pixels
- Component anchor points snap to grid intersections
- Wire endpoints snap to grid intersections
- Components rotate in 90 degree increments
- The grid should remain visible while zooming
- Snap-to-grid should be toggleable later, but enabled by default
- Wires should initially be straight line segments, with orthogonal routing added later

The canvas should support:

- Zoom in
- Zoom out
- Reset zoom
- Pan by dragging or scroll behavior later
- Selection handles later

## 8. Component Library

The first component library should be small and practical.

Initial components:

- Resistor
- Capacitor
- Inductor
- Diode
- LED
- Ground
- Voltage source
- Current source
- Battery
- Switch
- Op amp
- Junction dot
- Wire

Later components:

- NPN transistor
- PNP transistor
- MOSFET
- Fuse
- Transformer
- Logic gates
- Connector/header symbols

Components should be represented as simple vector primitives rather than bitmap images. This keeps exported images sharp and keeps the project files small.

## 9. Drawing Tools

Initial tools:

- Select tool
- Wire tool
- Component placement tool
- Text tool
- Arrow tool
- Highlight box tool

Tool behavior should be predictable. The app should avoid hidden modes and complicated modifier-key requirements.

Basic shortcuts should eventually include:

- Delete: delete selected item
- Ctrl+N: new document
- Ctrl+O: open
- Ctrl+S: save
- Ctrl+Shift+S: save as
- Ctrl+Z: undo
- Ctrl+Y: redo
- Ctrl+D: duplicate
- R: rotate selected item
- Esc: cancel current tool or selection

## 10. Text, Arrows, and Annotations

Circuit diagrams often need explanatory details. Wiremark should support annotations as first-class drawing items.

Annotation features:

- Plain text labels
- Adjustable text color
- Adjustable text size
- Arrow lines
- Colored highlight boxes
- Optional filled highlight boxes with transparency later

The goal is to make diagrams useful for explanation, documentation, and teaching.

## 11. Color Controls

The app should support color control without becoming a full illustration program.

Initial color controls:

- Stroke color
- Fill color
- Background color
- Highlight box color

Common defaults:

- Black stroke
- White background
- Transparent fill for most circuit items
- Light yellow or light blue highlight boxes

## 12. Highlight Boxes

Highlight boxes should help users call attention to sections of a circuit.

Behavior:

- Draw a rectangle on the grid
- Choose border color
- Choose fill color
- Optional transparency later
- Send backward/bring forward later

Highlight boxes should not interfere with circuit symbols more than necessary.

## 13. Tabs and Documents

The app should support multiple open circuit documents using tabs.

Each tab owns one document model and one canvas view.

Tab behavior:

- New document opens a new tab
- Closing a modified tab should eventually ask to save
- Unsaved documents should use names like `Untitled 1`
- Saved documents should display their filename

## 14. File Format

Use JSON for project files. The extension should be `.wiremark`.

The file should store diagram data, not screenshots.

Example shape:

```json
{
  "version": 1,
  "title": "Untitled",
  "grid_size": 20,
  "background": "#ffffff",
  "items": [
    {
      "type": "component",
      "component": "resistor",
      "x": 120,
      "y": 80,
      "rotation": 0,
      "stroke": "#000000",
      "fill": null,
      "label": "R1"
    },
    {
      "type": "wire",
      "points": [[120, 80], [200, 80]],
      "stroke": "#000000"
    }
  ]
}
```

The format should include a `version` field from the start so future migrations are possible.

## 15. Image Export

Image export is a major feature.

Initial export formats:

- PNG with background
- PNG with transparent background

Later export formats:

- SVG
- PDF

Export should include options for:

- Export full canvas content
- Export selected region later
- Include background
- Transparent background

## 16. Internal Architecture

Suggested modules:

- `main.py`: application entrypoint
- `app.py`: QApplication setup
- `ui/main_window.py`: main window, menus, tabs
- `canvas.py`: graphics view, scene, grid drawing
- `document.py`: document model and serialization
- `components.py`: component metadata
- `symbols.py`: vector symbol construction
- `tools.py`: tool definitions and editing state
- `export.py`: image export helpers

Keep the architecture simple. Do not introduce plugins, complex event buses, or dependency injection unless there is a real need.

## 17. Initial Milestone

The first milestone is project groundwork.

Tasks:

- Create `~/Documents/wiremark/`
- Create `PLAN.md`
- Create Python package structure
- Add `pyproject.toml`
- Add minimal PySide6 window
- Add tabbed documents
- Add grid canvas
- Add placeholder component library panel
- Add basic menus and toolbar actions

## 18. Later Milestones

Milestone 2: Drawing Basics

- Select tool
- Wire tool
- Snap-to-grid placement
- Delete selected items
- Move items
- Save/load `.wiremark` files

Milestone 3: Component Library

- Vector component symbols
- Sidebar placement
- Rotate components
- Component labels

Milestone 4: Annotation Tools

- Text tool
- Arrow tool
- Highlight box tool
- Color controls

Milestone 5: Export

- PNG export with background
- PNG export transparent
- Basic export options dialog

Milestone 6: Polish

- Undo/redo
- Keyboard shortcuts
- Better tab dirty-state handling
- Recent files
- Linux Mint packaging notes

## 19. Testing Plan

Testing should focus on data and utility behavior first.

Useful tests:

- Document serialization
- Document loading
- Grid snapping logic
- Component library definitions
- Export helper behavior where practical

GUI tests can remain limited early in development.

## 20. Packaging for Linux Mint

Early development can use a virtual environment.

Later packaging options:

- AppImage for simple distribution
- `.deb` package for Linux Mint and Ubuntu-derived systems
- Desktop launcher file

Packaging should happen after the core UI and save/export paths are stable.

## 21. Open Questions

- Should symbols follow American or IEC visual conventions by default?
- Should the app support custom user-created symbols?
- Should export include automatic cropping to diagram bounds?
- Should wires support only orthogonal routes or arbitrary line segments too?
- Should the app store colors globally per document or per object only?
