from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ToolOptions:
    stroke: str = "#cc0000"
    fill: str = "#fff4a3"
    stroke_opacity: int = 255
    fill_opacity: int = 90
    text_color: str = "#000000"
    text_opacity: int = 255
    text_size: int = 14
    latex_text_enabled: bool = False
    rounded_highlights: bool = False
