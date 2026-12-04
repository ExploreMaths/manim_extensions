# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

"""Tests for the trailing-whitespace rule in ``validate_rst``."""

import sys
from pathlib import Path

import pytest

# ``validate_rst`` parses with docutils, which only the docs/static jobs
# install; skip the module where the optional dependency is absent.
pytest.importorskip("docutils")

WORKFLOW = Path(__file__).resolve().parents[1] / "workflow"
sys.path.insert(0, str(WORKFLOW))

import validate_rst as rst  # noqa: E402


def test_flags_trailing_spaces() -> None:
    """A line ending in spaces is reported at its index."""
    hits = rst.check_trailing_whitespace(["Title", "=====", "text   ", ""])
    assert hits == [(2, "trailing whitespace")]


def test_flags_whitespace_only_line() -> None:
    """A blank line made of spaces still counts as trailing whitespace."""
    hits = rst.check_trailing_whitespace(["text", "    ", "more"])
    assert hits == [(1, "trailing whitespace")]


def test_clean_lines_pass() -> None:
    """Lines without trailing whitespace are accepted."""
    assert rst.check_trailing_whitespace(["a", "", "b"]) == []


def test_ragged_code_block_indentation_is_allowed() -> None:
    """ASCII art may dedent inside a code block; that is not an error."""
    source = ".. code-block:: text\n" "\n" "                 |***|\n" "    |***|***|\n"
    assert rst.check_trailing_whitespace(source.split("\n")) == []
    assert rst.check_indentation(source.split("\n")) == []
