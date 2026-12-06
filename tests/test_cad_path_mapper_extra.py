# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

"""Extra branch coverage for the CAD path mappers."""

import numpy as np
from manim import LEFT, RIGHT, Line

from manim_extensions.cad_drawing_utils.path_mapper import (
    DashDotMobject,
    PathMapper,
    PathOffsetMobject,
)


def test_quadratic_arc_length_uses_the_analytic_formula() -> None:
    mapper = PathMapper(Line(LEFT, RIGHT))
    points = np.array([[0.0, 0.0, 0.0], [1.0, 1.0, 0.0], [2.0, 0.0, 0.0]])

    length = mapper.calc_len_bezier_quad(points)

    assert length > 2.0


def test_equalize_alpha_accepts_a_sequence() -> None:
    mapper = PathMapper(Line(LEFT, RIGHT))

    values = mapper.equalize_alpha([0.1, 0.5, 0.9])

    assert len(values) == 3
    assert values == sorted(values)


def test_dash_dot_handles_wrapped_dash_patterns(monkeypatch) -> None:
    monkeypatch.setattr(
        DashDotMobject,
        "generate_dash_pattern_dash_distributed",
        lambda self, num_dashes, dash_ratio, offset: {
            "dash_starts": np.array([3.0, 6.0]),
            "dash_ends": np.array([2.0, 5.0]),
        },
    )

    dash_dot = DashDotMobject(Line(LEFT, RIGHT), num_dashes=2)

    assert "dots" in dash_dot
    assert len(dash_dot["dots"]) == 2


def test_offset_curve_without_smoothing_uses_thirds() -> None:
    offset = PathOffsetMobject(Line(LEFT, RIGHT), lambda t: 0.1)

    points = offset.generate_offset_func_points(Smoothing=False)

    assert len(points) == len(offset.t_range) - 1
    p1, p2, p3, p4 = points[0]
    assert np.allclose(p2, (p1 * 2 + p4) / 3)
    assert np.allclose(p3, (p1 + p4 * 2) / 3)


def test_default_updater_rebuilds_the_offset_points() -> None:
    offset = PathOffsetMobject(Line(LEFT, RIGHT), lambda t: 0.1)

    offset.default_updater()

    assert offset.points.shape[0] >= 4
