# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

"""Tests for ``workflow/changelog_to_md.py``."""

from __future__ import annotations

import sys
from pathlib import Path

WORKFLOW = Path(__file__).resolve().parents[1] / "workflow"
sys.path.insert(0, str(WORKFLOW))

import changelog_to_md as renderer  # noqa: E402


def _render(tmp_path: Path, source: str, version: str = "1.0.7") -> str:
    path = tmp_path / "changelog.rst"
    path.write_text(source, encoding="utf-8")
    return renderer.render_release(version, path, "1.0.6")


def test_bold_section_headings_become_markdown(tmp_path: Path) -> None:
    body = "v1.0.7\n------\n\n**Added (2)**\n\n* first\n* second\n"

    notes = _render(tmp_path, body)

    assert "### Added (2)" in notes
    assert "- first" in notes and "- second" in notes


def test_underline_section_headings_become_markdown(tmp_path: Path) -> None:
    body = "v1.0.7\n------\n\nAdded (1)\n~~~~~~~~~~\n\n* only entry\n"

    notes = _render(tmp_path, body)

    assert "### Added (1)" in notes
    assert "~~~~" not in notes
    assert "- only entry" in notes


def test_continuation_lines_join_the_bullet(tmp_path: Path) -> None:
    body = "v1.0.7\n------\n\nFixed (1)\n~~~~~~~~~\n\n* a wrapped\n  sentence\n"

    notes = _render(tmp_path, body)

    assert "- a wrapped sentence" in notes


def test_roles_are_flattened_to_plain_names(tmp_path: Path) -> None:
    body = (
        "v1.0.7\n------\n\nChanged (1)\n~~~~~~~~~~~\n\n"
        "* :class:`~pkg.module.Name` and ``code`` and "
        ":bdg-success-line:`Latest`\n"
    )

    notes = _render(tmp_path, body)

    assert "Name" in notes
    assert "`code`" in notes
    assert ":class:`" not in notes and "bdg-success-line" not in notes


def test_release_header_links_compare_and_pypi(tmp_path: Path) -> None:
    body = "v1.0.7\n------\n\nAdded (1)\n~~~~~~~~~~\n\n* entry\n"

    with_previous = _render(tmp_path, body)
    without_previous = renderer.render_release(
        "1.0.7", tmp_path / "changelog.rst", None
    )

    assert "compare/v1.0.6...v1.0.7" in with_previous
    assert "pypi.org/project/manim-extensions/1.0.7/" in with_previous
    assert "## What's Changed" in with_previous
    assert "commits/v1.0.7" in without_previous


def test_missing_version_is_reported(tmp_path: Path, monkeypatch: object) -> None:
    path = tmp_path / "changelog.rst"
    path.write_text("v1.0.6\n------\n\nAdded (1)\n~~~~~~~~~~\n", encoding="utf-8")
    monkeypatch.setattr(
        sys, "argv", ["changelog_to_md", "--version", "1.0.7", "--changelog", str(path)]
    )

    assert renderer.main() == 1


def test_check_mode_accepts_an_existing_section(
    tmp_path: Path, monkeypatch: object
) -> None:
    path = tmp_path / "changelog.rst"
    path.write_text("v1.0.7\n------\n\nAdded (1)\n~~~~~~~~~~\n", encoding="utf-8")
    monkeypatch.setattr(
        sys,
        "argv",
        ["changelog_to_md", "--version", "1.0.7", "--check", "--changelog", str(path)],
    )

    assert renderer.main() == 0


def test_list_mode_prints_documented_versions(
    tmp_path: Path, capsys: object, monkeypatch: object
) -> None:
    path = tmp_path / "changelog.rst"
    path.write_text(
        "v1.0.7\n------\n\nAdded (1)\n~~~~~~~~~~\n\nv1.0.6\n------\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(
        sys, "argv", ["changelog_to_md", "--list", "--changelog", str(path)]
    )

    assert renderer.main() == 0
    assert "1.0.7" in capsys.readouterr().out


def test_section_without_version_fails(tmp_path: Path) -> None:
    path = tmp_path / "changelog.rst"
    path.write_text("no versions here\n", encoding="utf-8")

    try:
        renderer.render_release("1.0.7", path, None)
    except SystemExit as error:
        assert "no section" in str(error)
    else:  # pragma: no cover - the call above must raise
        raise AssertionError("render_release accepted a missing section")
