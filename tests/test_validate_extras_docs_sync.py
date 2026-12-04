# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

"""Tests for the extras/documentation sync rule in ``validate_extras``."""

import sys
from pathlib import Path

WORKFLOW = Path(__file__).resolve().parents[1] / "workflow"
sys.path.insert(0, str(WORKFLOW))

import validate_extras as extras_mod  # noqa: E402


def _write(tmp_path: Path, text: str) -> Path:
    page = tmp_path / "index.rst"
    page.write_text(text, encoding="utf-8")
    return page


def test_documented_extra_missing_from_pyproject(tmp_path) -> None:
    """An extra only mentioned in the docs is reported."""
    page = _write(
        tmp_path,
        "pip install manim_extensions[automata]\n"
        "pip install manim_extensions[ghost]\n",
    )
    issues = extras_mod.docs_sync_issues(
        {"automata": ["xmltodict"]}, extras_mod.documented_extras(page)
    )
    assert issues == [
        "docs/source/installation/index.rst documents unknown extra 'ghost'"
    ]


def test_extra_missing_from_docs(tmp_path) -> None:
    """A pyproject extra missing from the installation page is reported."""
    page = _write(tmp_path, "pip install manim_extensions[automata]\n")
    issues = extras_mod.docs_sync_issues(
        {"automata": ["xmltodict"], "code_blocks": ["tokenize-all-code"]},
        extras_mod.documented_extras(page),
    )
    assert issues == [
        "extra 'code_blocks' is not documented in docs/source/installation/index.rst"
    ]


def test_in_sync_has_no_issues(tmp_path) -> None:
    """Matching extras on both sides report nothing."""
    page = _write(tmp_path, "pip install manim_extensions[automata]\n")
    assert (
        extras_mod.docs_sync_issues(
            {"automata": ["xmltodict"]}, extras_mod.documented_extras(page)
        )
        == []
    )


def test_comma_list_and_placeholders(tmp_path) -> None:
    """A self-reference list is expanded; a bracket placeholder is ignored."""
    page = _write(
        tmp_path,
        "pip install manim_extensions[automata,code_blocks]\n"
        "``pip install manim_extensions[...]``\n",
    )
    assert extras_mod.documented_extras(page) == {"automata", "code_blocks"}


def test_repository_page_is_in_sync() -> None:
    """The checked-in installation page documents every module extra."""
    issues = extras_mod.docs_sync_issues(
        extras_mod.load_extras(), extras_mod.documented_extras()
    )
    assert issues == []
