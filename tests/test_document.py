from pathlib import Path

from wiremark.document import Document


def test_document_round_trip(tmp_path: Path) -> None:
    path = tmp_path / "example.wiremark"
    document = Document(title="Example")
    document.items.append({"type": "wire", "points": [[0, 0], [20, 0]], "stroke": "#000000"})

    document.save(path)
    loaded = Document.load(path)

    assert loaded.title == "Example"
    assert loaded.grid_size == 20
    assert loaded.clip_overlapping_highlights is False
    assert loaded.items == document.items
    assert loaded.path == path


def test_document_round_trips_clip_overlapping_highlights(tmp_path: Path) -> None:
    path = tmp_path / "clip-highlights.wiremark"
    document = Document(title="Clip Highlights", clip_overlapping_highlights=True)

    document.save(path)
    loaded = Document.load(path)

    assert loaded.clip_overlapping_highlights is True


def test_document_stores_three_point_curved_arrow(tmp_path: Path) -> None:
    path = tmp_path / "curved-arrow.wiremark"
    document = Document(title="Curved Arrow")
    document.items.append(
        {
            "type": "arrow",
            "points": [[0, 0], [40, -40], [80, 0]],
            "stroke": "#cc0000",
        }
    )

    document.save(path)
    loaded = Document.load(path)

    assert loaded.items[0]["points"] == [[0, 0], [40, -40], [80, 0]]


def test_document_stores_tool_visual_options(tmp_path: Path) -> None:
    path = tmp_path / "visual-options.wiremark"
    document = Document(title="Visual Options")
    document.items.extend(
        [
            {
                "type": "highlight",
                "points": [[0, 0], [80, 60]],
                "stroke": "#3366ff",
                "stroke_opacity": 180,
                "fill": "#ffee99",
                "fill_opacity": 70,
                "rounded": True,
            },
            {
                "type": "arrow",
                "points": [[0, 0], [40, -40], [80, 0]],
                "stroke": "#cc0000",
                "stroke_opacity": 210,
            },
            {
                "type": "text",
                "x": 20,
                "y": 40,
                "text": "Vout",
                "size": 18,
                "color": "#222222",
                "opacity": 190,
            },
        ]
    )

    document.save(path)
    loaded = Document.load(path)

    assert loaded.items == document.items
