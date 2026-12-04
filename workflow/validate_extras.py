# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

"""Validate the optional-dependency table in ``pyproject.toml``.

Rules enforced here:

* an extra that names a module must declare at least one dependency;
* ``all`` must reference every module extra, and no unknown extra;
* ``all`` itself must not be empty;
* the installation page documents every module extra, and documents no
  extra that ``pyproject.toml`` does not define.

An empty extra can never gain dependencies without changing the module's
install contract, so it is permanent metadata noise.  Adding a dependency
to a module means adding the extra at the same time.
"""

from __future__ import annotations

import re
import sys
import tomllib

from _context import DISTRIBUTION, ROOT

PYPROJECT = ROOT / "pyproject.toml"
INSTALL_PAGE = ROOT / "docs" / "source" / "installation" / "index.rst"
TOOLING_EXTRAS = {"dev", "docs", "all"}

SELF_REFERENCE = re.compile(rf"^{re.escape(DISTRIBUTION)}\[([^\]]+)\]$")
DOCUMENTED_EXTRA = re.compile(rf"{re.escape(DISTRIBUTION)}\[([^\]]+)\]")


def load_extras() -> dict[str, list[str]]:
    """Return ``project.optional-dependencies`` from ``pyproject.toml``."""
    with PYPROJECT.open("rb") as file:
        data = tomllib.load(file)
    return data["project"]["optional-dependencies"]


def all_references(value: list[str]) -> set[str]:
    """Return the extras named by the ``all`` self-reference."""
    for requirement in value:
        match = SELF_REFERENCE.match(requirement)
        if match:
            return {name.strip() for name in match.group(1).split(",") if name.strip()}
    return set()


def documented_extras(path: Path = INSTALL_PAGE) -> set[str]:
    """Return the extras named by ``pip install ...`` lines in the docs.

    Parameters
    ----------
    path : Path
        The installation page to scan.

    Returns
    -------
    set of str
        Every extra mentioned as ``manim_extensions[extra]`` or in a
        comma-separated list such as ``[automata,code_blocks]``.
    """
    found: set[str] = set()
    for match in DOCUMENTED_EXTRA.finditer(path.read_text(encoding="utf-8")):
        for name in match.group(1).split(","):
            name = name.strip()
            # ``manim_extensions[...]`` in prose is a placeholder, not an extra.
            if re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", name):
                found.add(name)
    return found


def docs_sync_issues(extras: dict[str, list[str]], documented: set[str]) -> list[str]:
    """Compare the extras in ``pyproject.toml`` with the installation page.

    Parameters
    ----------
    extras : dict of str to list of str
        ``project.optional-dependencies``.
    documented : set of str
        Extras named on the installation page.

    Returns
    -------
    list of str
        One message per extra that is missing from either side.
    """
    known = set(extras)
    issues = [
        f"extra '{name}' is not documented in docs/source/installation/index.rst"
        for name in sorted(known - documented)
    ]
    issues.extend(
        f"docs/source/installation/index.rst documents unknown extra '{name}'"
        for name in sorted(documented - known)
    )
    return issues


def main() -> int:
    """Report extras that are empty or missing from ``all``."""
    extras = load_extras()
    issues: list[str] = []

    module_extras = set(extras) - TOOLING_EXTRAS
    for name in sorted(module_extras):
        if not extras[name]:
            issues.append(f"extra '{name}' is empty; remove it or add its dependencies")

    referenced = all_references(extras.get("all", []))
    missing = module_extras - referenced
    unknown = referenced - module_extras
    if missing:
        issues.append(f"'all' is missing extras: {', '.join(sorted(missing))}")
    if unknown:
        issues.append(f"'all' references unknown extras: {', '.join(sorted(unknown))}")
    if not referenced:
        issues.append("'all' does not reference any module extra")

    issues.extend(docs_sync_issues(extras, documented_extras()))

    if issues:
        for issue in issues:
            print(f"FAIL optional-extras: {issue}")
        return 1

    print(f"PASS optional-extras ({len(module_extras)} module extras)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
