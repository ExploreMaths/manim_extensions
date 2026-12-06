# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

"""Tests for ``workflow/validate_pragma_reasons.py``."""

from __future__ import annotations

import sys
from pathlib import Path

WORKFLOW = Path(__file__).resolve().parents[1] / "workflow"
sys.path.insert(0, str(WORKFLOW))

import validate_pragma_reasons as checker  # noqa: E402


def _scan(tmp_path: Path, source: str) -> list[str]:
    path = tmp_path / "sample.py"
    path.write_text(source, encoding="utf-8")
    return checker.scan(path)


def test_pragma_with_reason_is_clean(tmp_path: Path) -> None:
    assert _scan(tmp_path, "value = 1  # pragma: no cover - defensive\n") == []


def test_bare_pragma_is_reported(tmp_path: Path) -> None:
    issues = _scan(tmp_path, "value = 1  # pragma: no cover\n")

    assert len(issues) == 1
    assert "missing reason" in issues[0]


def test_empty_reason_is_reported(tmp_path: Path) -> None:
    issues = _scan(tmp_path, "value = 1  # pragma: no cover -   \n")

    assert len(issues) == 1


def test_pragma_inside_string_is_ignored(tmp_path: Path) -> None:
    source = 'TEXT = "# pragma: no cover"\n\nvalue = 1  # pragma: no cover - ok\n'

    assert _scan(tmp_path, source) == []


def test_broken_syntax_is_reported(tmp_path: Path) -> None:
    issues = _scan(tmp_path, "def broken(:\n")

    assert len(issues) == 1
    assert "cannot tokenize" in issues[0]
