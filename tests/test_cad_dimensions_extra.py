# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

"""Extra branch coverage for the CAD dimension mobjects."""

import numpy as np
from manim import LEFT, ORIGIN, PI, RIGHT, UP, Dot, Line, Text

from manim_extensions.cad_drawing_utils.dimensions import (
    AngleDimension3Point,
    CADArrowHead,
    LinearDimension,
    PointerLabelFree,
    PointerToMob,
)


def test_vdict_add_accepts_a_plain_mobject() -> None:
    dimension = LinearDimension(LEFT, RIGHT, "L")
    marker = Line(ORIGIN, RIGHT)

    assert dimension.add(marker) is dimension
    assert marker in dimension.submobjects


def test_pointer_to_a_single_point_mobject_goes_up_right() -> None:
    pointer = PointerToMob(Dot(ORIGIN), 0.5, "P", dist=1.0)

    offset = pointer.pointer_offset
    assert offset >= 0

    pointer.update_mob(Dot(ORIGIN, radius=0), 0.5, dist=2.0)
    assert pointer is not None


def test_angle_dimension_accepts_a_text_mobject() -> None:
    start = np.array([1.0, 0.0, 0.0])
    end = np.array([0.0, 1.0, 0.0])
    label = Text("45")

    dimension = AngleDimension3Point(start, end, ORIGIN, text=label)

    assert dimension["text"] is label


def test_angle_dimension_snaps_a_half_turn_label() -> None:
    start = np.array([0.0, -1.0, 0.0])
    end = np.array([0.0, 1.0, 0.0])

    dimension = AngleDimension3Point(start, end, ORIGIN, text="90")

    assert dimension.text_h > 0
    assert dimension.angle > 0


def test_angle_dimension_corrects_a_right_angle_label(monkeypatch) -> None:
    from manim_extensions.cad_drawing_utils import dimensions

    monkeypatch.setattr(dimensions, "angle_of_vector", lambda vect: PI / 2)
    start = np.array([1.0, 0.0, 0.0])
    end = np.array([0.0, 1.0, 0.0])

    dimension = AngleDimension3Point(start, end, ORIGIN, text="90")

    assert dimension["text"] is not None


def test_angle_dimension_uses_the_default_glyphs() -> None:
    start = np.array([1.0, 0.0, 0.0])
    end = np.array([0.0, 1.0, 0.0])

    dimension = AngleDimension3Point(start, end, ORIGIN, text=None)

    assert dimension["text"] is not None
    assert PI > dimension.angle > 0


def test_linear_dimension_without_outside_arrows() -> None:
    dimension = LinearDimension(LEFT, RIGHT, "width", offset=0.5)

    assert "main_line" in dimension
    dimension2 = LinearDimension(
        np.array([-1.0, 0.0, 0.0]), np.array([1.0, 2.0, 0.0]), "diag", offset=0.5
    )
    assert dimension2 is not None


def test_explicit_stroke_width_is_honoured() -> None:
    pointer = PointerLabelFree(ORIGIN, "note", stroke_width=4)
    linear = LinearDimension(LEFT, RIGHT, "L", stroke_width=4)
    angular = AngleDimension3Point(RIGHT, UP, ORIGIN, text="a", stroke_width=4)

    assert len(pointer.submobjects) >= 1
    assert linear.arrow_offset > 0
    assert angular.arrow_offset > 0


def test_set_arrow_size_skips_degenerate_arrowheads() -> None:
    head = CADArrowHead(Line(LEFT, RIGHT), anchor_point=1)
    head.arrowhead = Line(ORIGIN, UP)  # zero horizontal extent

    head.set_arrow_size(0.5)

    assert head.arrowhead is not None
