# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

"""Tests for reST samples nested inside ``code-block`` directives.

Documentation pages show reST examples as code, so the sample lives inside
a ``code-block`` whose body is normally exempt from indentation checks.  A
directive inside such a sample is still reST and must follow the same
indentation rules as a real one; otherwise a page can teach the wrong
layout while every gate stays green.
"""

import sys
from pathlib import Path

WORKFLOW = Path(__file__).resolve().parents[1] / "workflow"
sys.path.insert(0, str(WORKFLOW))

import validate_rst as rst  # noqa: E402


def test_manim_sample_with_four_space_body_is_reported() -> None:
    """A ``.. manim::`` sample indented +4 is a defect (the rule is +3)."""
    lines = [
        ".. code-block:: rst",
        "",
        "    .. manim:: Scale",
        "        :save_last_frame:",
        "",
        "        from manim import *",
    ]
    hits = rst.check_indentation(lines)
    # Both the option line and the first body line sit at +4.
    assert [index for index, _ in hits] == [3, 5]
    assert all("expected +3" in message for _, message in hits)


def test_manim_sample_with_three_space_body_passes() -> None:
    """The documented +3 body indent is accepted."""
    lines = [
        ".. code-block:: rst",
        "",
        "    .. manim:: Scale",
        "       :save_last_frame:",
        "",
        "       from manim import *",
        "",
        "       class Scale(Scene):",
        "           def construct(self):",
        "               ...",
    ]
    assert rst.check_indentation(lines) == []


def test_code_block_sample_keeps_raw_code_exempt() -> None:
    """Ordinary code inside a ``code-block`` is still not indent-checked."""
    lines = [
        ".. code-block:: python",
        "",
        "    def f( x):",
        "     return x",
    ]
    assert rst.check_indentation(lines) == []
