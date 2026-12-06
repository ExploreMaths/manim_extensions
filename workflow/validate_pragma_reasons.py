# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

"""Require a reason on every ``# pragma: no cover`` comment.

Coverage pragmas hide code from the report, so each one has to say why the
branch cannot run or why it is defensive.  A bare pragma silently turns an
untested line into an invisible one; the repository convention is::

    value = fallback()  # pragma: no cover - reason

The checker walks Python files in the package, tests, scripts, workflow and
documentation trees and inspects comment tokens, so pragma-looking text inside
strings or docstrings is ignored.

Usage:
    python workflow/validate_pragma_reasons.py
"""

from __future__ import annotations

import io
import re
import sys
import tokenize
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCAN_DIRS = ("manim_extensions", "tests", "scripts", "workflow", "docs", "examples")
SKIP_PARTS = {"build", "_build", "site-packages", "__pycache__", ".git", "media"}

PRAGMA = re.compile(r"#\s*pragma:\s*no cover\b(.*)$")
REASON = re.compile(r"\s+-\s+\S")


def scan(path: Path) -> list[str]:
    """Return one message per pragma comment without a reason.

    Parameters
    ----------
    path
        Python file to inspect.

    Returns
    -------
        ``"<path>:<line>: ..."`` messages, empty when every pragma has a reason.
    """
    try:
        source = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return [f"{path}: cannot read: {exc}"]

    issues: list[str] = []
    try:
        tokens = tokenize.generate_tokens(io.StringIO(source).readline)
        for token in tokens:
            if token.type != tokenize.COMMENT:
                continue
            match = PRAGMA.search(token.string)
            if match and not REASON.match(match.group(1)):
                issues.append(
                    f"{path}:{token.start[0]}: "
                    'missing reason after "# pragma: no cover"'
                )
    except (tokenize.TokenError, IndentationError) as exc:
        issues.append(f"{path}: cannot tokenize: {exc}")
    return issues


def python_files(root: Path) -> list[Path]:
    """List Python files under the repository's source trees.

    Parameters
    ----------
    root
        Repository root.

    Returns
    -------
        Sorted paths, excluding build, cache and vendored-install directories.
    """
    files: list[Path] = []
    for name in SCAN_DIRS:
        base = root / name
        if not base.exists():
            continue
        for path in base.rglob("*.py"):
            if SKIP_PARTS.intersection(path.parts):
                continue
            files.append(path)
    return sorted(set(files))


def main() -> int:
    """Scan the repository and report the result.

    Returns
    -------
        Process exit status: 0 when clean, 1 on violations.
    """
    files = python_files(ROOT)
    issues = [message for path in files for message in scan(path)]
    if issues:
        print("Pragma reasons: missing (add ' - <reason>' after every pragma).")
        for message in issues:
            print(f"  {message}")
        print(f"FAIL validate-pragma-reasons ({len(issues)} violation(s))")
        return 1
    print(f"Pragma reasons: clean ({len(files)} files).")
    print("PASS validate-pragma-reasons")
    return 0


if __name__ == "__main__":
    sys.exit(main())
