# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

"""Tests for cross-reference target resolution in ``validate_refs``."""

import sys
from pathlib import Path

WORKFLOW = Path(__file__).resolve().parents[1] / "workflow"
sys.path.insert(0, str(WORKFLOW))

import validate_refs as refs  # noqa: E402


def test_class_in_wrong_module_is_rejected() -> None:
    """A class that moved to another module must not resolve."""
    ok, message = refs.validate_reference(
        "~manim_extensions.mobjects.PerpendicularLine"
    )
    assert not ok
    assert "not found in module 'manim_extensions.mobjects'" in message


def test_class_in_current_module_is_accepted() -> None:
    """The class resolves at the module that actually defines it."""
    ok, message = refs.validate_reference(
        "~manim_extensions.geometry.PerpendicularLine"
    )
    assert ok
    assert message == "class manim_extensions.geometry.PerpendicularLine"


def test_module_target_is_accepted() -> None:
    """A bare module path resolves without an attribute to look up."""
    ok, _ = refs.validate_reference("~manim_extensions.geometry")
    assert ok


def test_missing_module_is_rejected() -> None:
    """A path whose module does not exist at all must not resolve."""
    ok, message = refs.validate_reference("~manim_extensions.no_such_module.Thing")
    assert not ok
    assert message.startswith("cannot resolve")


def test_unqualified_target_is_skipped() -> None:
    """Targets without a leading ``~`` are left to Sphinx."""
    ok, message = refs.validate_reference(".Gear")
    assert ok
    assert message.startswith("skipped")
