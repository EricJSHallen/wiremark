from __future__ import annotations


Point = tuple[int, int]


def orthogonal_wire_points(start: Point, end: Point) -> list[list[int]]:
    """Return a wire route with no diagonal segments and at most one bend."""
    if start[0] == end[0] or start[1] == end[1]:
        return [[start[0], start[1]], [end[0], end[1]]]
    return [[start[0], start[1]], [start[0], end[1]], [end[0], end[1]]]
