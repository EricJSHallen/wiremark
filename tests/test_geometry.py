from wiremark.geometry import orthogonal_wire_points


def test_vertical_wire_stays_two_points() -> None:
    assert orthogonal_wire_points((20, 40), (20, 120)) == [[20, 40], [20, 120]]


def test_horizontal_wire_stays_two_points() -> None:
    assert orthogonal_wire_points((20, 40), (120, 40)) == [[20, 40], [120, 40]]


def test_diagonal_wire_gets_one_vertical_first_bend() -> None:
    assert orthogonal_wire_points((20, 40), (120, 100)) == [[20, 40], [20, 100], [120, 100]]
