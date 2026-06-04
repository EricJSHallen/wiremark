from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import json


PROJECT_VERSION = 1
DEFAULT_GRID_SIZE = 20


@dataclass
class Document:
    title: str = "Untitled"
    grid_size: int = DEFAULT_GRID_SIZE
    background: str = "#ffffff"
    clip_overlapping_highlights: bool = False
    items: list[dict] = field(default_factory=list)
    path: Path | None = None
    modified: bool = False

    def to_dict(self) -> dict:
        return {
            "version": PROJECT_VERSION,
            "title": self.title,
            "grid_size": self.grid_size,
            "background": self.background,
            "clip_overlapping_highlights": self.clip_overlapping_highlights,
            "items": self.items,
        }

    @classmethod
    def from_dict(cls, data: dict, path: Path | None = None) -> "Document":
        return cls(
            title=data.get("title", "Untitled"),
            grid_size=int(data.get("grid_size", DEFAULT_GRID_SIZE)),
            background=data.get("background", "#ffffff"),
            clip_overlapping_highlights=bool(data.get("clip_overlapping_highlights", False)),
            items=list(data.get("items", [])),
            path=path,
            modified=False,
        )

    @classmethod
    def load(cls, path: Path) -> "Document":
        with path.open("r", encoding="utf-8") as project_file:
            data = json.load(project_file)
        return cls.from_dict(data, path=path)

    def save(self, path: Path | None = None) -> None:
        target = path or self.path
        if target is None:
            raise ValueError("Cannot save a document without a path")

        with target.open("w", encoding="utf-8") as project_file:
            json.dump(self.to_dict(), project_file, indent=2)
            project_file.write("\n")

        self.path = target
        self.title = target.stem
        self.modified = False
