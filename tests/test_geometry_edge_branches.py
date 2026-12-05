# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

"""Tests for degenerate and one-sided branches in the geometry helpers."""

import numpy as np
import pytest

from manim import Polygon

from manim_extensions.geometry import (
    GeoEllipse,
    GeoLine,
    GeoPolygon,
    GeoTriangle,
)


def _triangle(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> GeoTriangle:
    """Build a triangle from three explicit vertices."""
    triangle = GeoTriangle()
    triangle.points = Polygon(a, b, c).points
    return triangle


def test_division_points_requires_two_parts() -> None:
    """Fewer than two parts has no interior division points."""
    line = GeoLine(np.array([-1.0, 0.0, 0.0]), np.array([1.0, 0.0, 0.0]))
    assert line.division_points(1) == []
    assert len(line.division_points(4)) == 3


def test_ellipse_foci_follow_the_long_axis() -> None:
    """A tall ellipse puts its foci on the vertical axis."""
    wide = GeoEllipse(width=4.0, height=2.0)
    tall = GeoEllipse(width=2.0, height=4.0)

    wide_foci = wide.foci
    tall_foci = tall.foci

    assert np.isclose(abs(wide_foci[0][0] - wide_foci[1][0]), 2 * wide.focal_distance)
    assert np.isclose(wide_foci[0][1], wide_foci[1][1])
    assert np.isclose(abs(tall_foci[0][1] - tall_foci[1][1]), 2 * tall.focal_distance)
    assert np.isclose(tall_foci[0][0], tall_foci[1][0])


def test_concave_polygon_is_detected_in_both_windings() -> None:
    """The convexity check looks at both turn directions."""
    arrow = [[-2.0, -1.0], [2.0, -1.0], [0.0, 0.0], [2.0, 1.0], [-2.0, 1.0]]
    counter_clockwise = GeoPolygon(*[np.array([*point, 0.0]) for point in arrow])
    clockwise = GeoPolygon(*[np.array([*point, 0.0]) for point in reversed(arrow)])

    assert counter_clockwise.is_convex is False
    assert clockwise.is_convex is False


def test_triangle_shape_kind_covers_every_combination() -> None:
    """Angle and side kinds classify obtuse and isosceles triangles."""
    obtuse = _triangle(
        np.array([-2.0, 0.0, 0.0]),
        np.array([2.0, 0.0, 0.0]),
        np.array([0.5, 0.4, 0.0]),
    )
    isosceles = _triangle(
        np.array([-1.0, 0.0, 0.0]),
        np.array([1.0, 0.0, 0.0]),
        np.array([0.0, 3.0, 0.0]),
    )

    assert obtuse.shape_kind == "obtuse scalene"
    assert isosceles.shape_kind == "acute isosceles"


def test_unknown_cevian_kind_is_rejected() -> None:
    """An unrecognised cevian name raises instead of drawing something."""
    triangle = GeoTriangle()
    with pytest.raises(ValueError, match="Unknown cevian kind"):
        triangle._cevians("orthogonal")


def test_degenerate_triangle_circumcenter_is_the_centroid() -> None:
    """Collinear vertices fall back to the centroid rather than dividing by zero."""
    flat = _triangle(
        np.array([-1.0, 0.0, 0.0]),
        np.array([0.0, 0.0, 0.0]),
        np.array([1.0, 0.0, 0.0]),
    )
    assert np.allclose(flat.circumcenter, np.array([0.0, 0.0, 0.0]))


def test_parallel_ray_never_hits_the_opposite_edge() -> None:
    """A bisector ray parallel to the edge has no intersection to report."""
    from manim_extensions.geometry import _ray_segment_intersection

    hit = _ray_segment_intersection(
        np.array([0.0, 0.0, 0.0]),
        np.array([1.0, 0.0, 0.0]),
        np.array([0.0, 1.0, 0.0]),
        np.array([1.0, 1.0, 0.0]),
    )
    assert hit is None


def test_foot_of_perpendicular_on_collapsed_edge() -> None:
    """A zero-length edge projects onto its own point instead of dividing out."""
    from manim_extensions.geometry import _foot_of_perpendicular

    corner = np.array([1.0, 2.0, 0.0])
    foot = _foot_of_perpendicular(np.array([-1.0, 0.0, 0.0]), corner, corner)
    np.testing.assert_allclose(foot, corner)
