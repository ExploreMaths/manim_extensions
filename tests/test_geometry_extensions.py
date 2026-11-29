# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

import numpy as np
import pytest

from manim import LEFT, Line, ORIGIN, PI, Polygon, RIGHT, UP

from manim_extensions.geometry import (
    GeoAngle,
    GeoAnnularSector,
    GeoAnnulus,
    GeoArc,
    GeoCircle,
    GeoEllipse,
    GeoLine,
    GeoPolygon,
    GeoRectangle,
    GeoRegularPolygon,
    GeoSector,
    GeoSquare,
    GeoTriangle,
)


def _triangle(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> GeoTriangle:
    triangle = GeoTriangle()
    triangle.points = Polygon(a, b, c).points
    return triangle


def test_geo_line_midpoint_and_divisions() -> None:
    line = GeoLine(LEFT * 2, RIGHT * 2)
    np.testing.assert_allclose(line.midpoint, ORIGIN, atol=1e-9)
    divisions = line.division_points(3)
    assert len(divisions) == 2
    np.testing.assert_allclose(divisions[0], [-2 / 3, 0, 0], atol=1e-9)
    np.testing.assert_allclose(divisions[1], [2 / 3, 0, 0], atol=1e-9)


def test_geo_line_perpendicular_passes_through_point() -> None:
    line = GeoLine(LEFT * 2, RIGHT * 2)
    anchor = line.midpoint
    perpendicular = line.perpendicular_at(anchor)
    np.testing.assert_allclose(perpendicular.get_center(), anchor, atol=1e-9)
    original = line.get_unit_vector()
    normal = perpendicular.get_unit_vector()
    assert np.dot(original, normal) == pytest.approx(0.0, abs=1e-9)


def test_geo_circle_measurements() -> None:
    circle = GeoCircle(radius=1.5)
    assert circle.diameter == pytest.approx(3.0)
    assert circle.circumference == pytest.approx(2 * PI * 1.5)
    assert circle.area == pytest.approx(PI * 1.5**2)
    assert circle.chord_length(0, PI / 3) == pytest.approx(1.5)
    assert circle.chord_distance(2 * 1.5) == pytest.approx(0.0)


def test_geo_circle_tangent_touches_at_angle() -> None:
    circle = GeoCircle(radius=1.5)
    tangent = circle.tangent_at(0.0)
    touch = circle.get_center() + np.array([1.5, 0.0, 0.0])
    np.testing.assert_allclose(tangent.get_center(), touch, atol=1e-9)
    radial = np.array([1.0, 0.0, 0.0])
    tangent_dir = tangent.get_unit_vector()
    assert np.dot(radial, tangent_dir) == pytest.approx(0.0, abs=1e-9)


def test_geo_ellipse_measurements() -> None:
    ellipse = GeoEllipse(width=4.0, height=2.0)
    assert ellipse.semi_major == pytest.approx(2.0)
    assert ellipse.semi_minor == pytest.approx(1.0)
    assert ellipse.focal_distance == pytest.approx(np.sqrt(3.0))
    assert ellipse.eccentricity == pytest.approx(np.sqrt(3.0) / 2.0)
    foci = np.array(ellipse.foci)
    np.testing.assert_allclose(foci[:, 0], [-np.sqrt(3.0), np.sqrt(3.0)], atol=1e-9)
    assert ellipse.area == pytest.approx(2.0 * PI)
    assert ellipse.circumference_approx > 0.0


def test_geo_arc_measurements() -> None:
    arc = GeoArc(radius=1.2, angle=1.0)
    assert arc.arc_length == pytest.approx(1.2)
    assert arc.sector_area == pytest.approx(0.5 * 1.2**2)
    assert arc.segment_area == pytest.approx(0.5 * 1.2**2 * (1.0 - np.sin(1.0)))


def test_geo_sector_measurements() -> None:
    sector = GeoSector(radius=1.3, angle=1.1)
    assert sector.arc_length == pytest.approx(1.3 * 1.1)
    assert sector.area == pytest.approx(0.5 * 1.3**2 * 1.1)


def test_geo_annulus_area() -> None:
    ring = GeoAnnulus(inner_radius=0.6, outer_radius=1.2)
    assert ring.area == pytest.approx(PI * (1.2**2 - 0.6**2))


def test_geo_annular_sector_measurements() -> None:
    sector = GeoAnnularSector(inner_radius=0.6, outer_radius=1.2, angle=0.9)
    assert sector.central_angle == pytest.approx(0.9)
    assert sector.inner_arc_length == pytest.approx(0.6 * 0.9)
    assert sector.outer_arc_length == pytest.approx(1.2 * 0.9)
    assert sector.area == pytest.approx(0.5 * (1.2**2 - 0.6**2) * 0.9)


def test_geo_polygon_measurements() -> None:
    polygon = GeoPolygon([-2, -1, 0], [2, -1, 0], [2, 1, 0], [-2, 1, 0])
    assert polygon.side_lengths == pytest.approx([4.0, 2.0, 4.0, 2.0])
    assert polygon.perimeter == pytest.approx(12.0)
    assert polygon.area == pytest.approx(8.0)
    assert polygon.is_convex is True
    for angle in polygon.interior_angles:
        assert angle == pytest.approx(np.pi / 2, abs=1e-9)


def test_geo_triangle_equilateral_centers_coincide() -> None:
    triangle = GeoTriangle().scale(1.6)
    np.testing.assert_allclose(
        triangle.centroid_point, triangle.circumcenter, atol=1e-9
    )
    np.testing.assert_allclose(triangle.incenter, triangle.circumcenter, atol=1e-9)
    np.testing.assert_allclose(triangle.orthocenter, triangle.circumcenter, atol=1e-9)
    assert triangle.shape_kind == "acute equilateral"
    assert len(triangle.medians) == 3
    assert len(triangle.angle_bisectors) == 3
    assert len(triangle.altitudes) == 3
    assert len(triangle.perpendicular_bisectors) == 3
    assert len(triangle.midsegment) == 3


def test_geo_triangle_right_scalene_geometry() -> None:
    triangle = _triangle(
        np.array([0.0, 0.0, 0.0]),
        np.array([4.0, 0.0, 0.0]),
        np.array([0.0, 3.0, 0.0]),
    )
    assert triangle.side_lengths == pytest.approx([5.0, 3.0, 4.0])
    assert triangle.area == pytest.approx(6.0)
    np.testing.assert_allclose(triangle.circumcenter, [2.0, 1.5, 0.0], atol=1e-9)
    assert triangle.circumradius == pytest.approx(2.5)
    np.testing.assert_allclose(triangle.incenter, [1.0, 1.0, 0.0], atol=1e-9)
    assert triangle.inradius == pytest.approx(1.0)
    np.testing.assert_allclose(triangle.orthocenter, [0.0, 0.0, 0.0], atol=1e-9)
    assert triangle.shape_kind == "right scalene"
    np.testing.assert_allclose(
        triangle.circumcircle.get_center(), [2.0, 1.5, 0.0], atol=1e-9
    )
    np.testing.assert_allclose(
        triangle.incircle.get_center(), [1.0, 1.0, 0.0], atol=1e-9
    )


def test_geo_regular_polygon_measurements() -> None:
    polygon = GeoRegularPolygon(n=6, radius=1.3)
    assert polygon.circumradius == pytest.approx(1.3)
    assert polygon.inradius == pytest.approx(1.3 * np.cos(PI / 6))
    assert polygon.side_length == pytest.approx(1.3)
    assert polygon.interior_angle == pytest.approx(2 * PI / 3)
    assert polygon.exterior_angle == pytest.approx(PI / 3)
    assert polygon.central_angle == pytest.approx(PI / 3)
    assert polygon.diagonal_count == 9
    assert polygon.diagonal_lengths == pytest.approx([1.3 * np.sqrt(3.0), 2.6])
    assert polygon.area == pytest.approx(0.5 * 6 * 1.3**2 * np.sin(2 * PI / 6))


def test_geo_rectangle_measurements() -> None:
    rectangle = GeoRectangle(width=3.0, height=1.5)
    assert rectangle.diagonal_length == pytest.approx(np.sqrt(3.0**2 + 1.5**2))
    assert rectangle.diagonal_angle == pytest.approx(2 * np.arctan2(1.5, 3.0))
    assert rectangle.area == pytest.approx(4.5)


def test_geo_square_reuses_rectangle_measurements() -> None:
    square = GeoSquare(side_length=1.8)
    assert square.diagonal_length == pytest.approx(1.8 * np.sqrt(2.0))
    assert square.diagonal_angle == pytest.approx(PI / 2)
    assert square.area == pytest.approx(3.24)


def test_geo_angle_supplement_and_complement() -> None:
    angle = GeoAngle(Line(ORIGIN, RIGHT), Line(ORIGIN, UP))
    assert angle.measure == pytest.approx(PI / 2)
    assert angle.supplement == pytest.approx(PI / 2)
    assert angle.complement == pytest.approx(0.0)
