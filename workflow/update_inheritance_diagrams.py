# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

"""Regenerate the per-package ``inheritance-diagram`` blocks in the docs.

Each package-level reference page lists the public classes defined in that
package so its inheritance graph matches the chemistry reference page.  Run
``python workflow/update_inheritance_diagrams.py`` after adding or moving a
public class; a ``--check`` mode reports pages whose diagram is stale.
"""

from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "manim_extensions"
DOCS = ROOT / "docs" / "source" / "reference"

_DIRECTIVE = ".. inheritance-diagram::"
_OPTIONS = ("   :parts: 1", "   :private-bases:")


class _ClassCollector(ast.NodeVisitor):
    """Collect top-level public class FQNs for one module."""

    def __init__(self, mod_path: str) -> None:
        self.mod_path = mod_path
        self.classes: list[str] = []
        self._depth = 0

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        if self._depth == 0 and not node.name.startswith("_"):
            self.classes.append(f"manim_extensions.{self.mod_path}.{node.name}")
        self._depth += 1
        self.generic_visit(node)
        self._depth -= 1


def _mod_path(py_file: Path) -> str:
    rel = py_file.relative_to(SRC)
    mod = ".".join(rel.with_suffix("").parts)
    return mod.replace(".__init__", "")


def collect_classes() -> dict[str, list[str]]:
    groups: dict[str, list[str]] = {}
    for py_file in SRC.rglob("*.py"):
        if "__pycache__" in str(py_file):
            continue
        if py_file.name.startswith("_") and py_file.name != "__init__.py":
            continue
        try:
            tree = ast.parse(py_file.read_text(encoding="utf-8"))
        except (SyntaxError, UnicodeDecodeError):
            continue
        visitor = _ClassCollector(_mod_path(py_file))
        visitor.visit(tree)
        for fqn in visitor.classes:
            parts = fqn.split(".")
            if len(parts) < 2:
                continue
            groups.setdefault(parts[1], []).append(fqn)
    return {pkg: sorted(set(fqns)) for pkg, fqns in groups.items()}


_SKIP_DIRECTIVES = {"automodule", "vendored-status", "unlinked-class-ok-file"}


def _anchor(lines: list[str]) -> int:
    """Return the line index where the diagram block should be inserted."""
    for i, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith(".. "):
            directive = stripped[3:].split("::", 1)[0]
            if directive in _SKIP_DIRECTIVES or directive.startswith("SPDX-"):
                continue
            return i
        if i + 1 < len(lines) and set(lines[i + 1].strip()) == {"-"}:
            return i
    return len(lines)


def update_page(index: Path, fqns: list[str], check: bool) -> bool:
    text = index.read_text(encoding="utf-8")
    lines = text.splitlines()
    directive_line = next(
        (i for i, line in enumerate(lines) if line.startswith(_DIRECTIVE)), None
    )

    targets = " ".join(fqns)
    block = [f"{_DIRECTIVE} {targets}", *_OPTIONS, ""]

    if directive_line is not None:
        existing_targets = lines[directive_line].split("::", 1)[1].strip()
        if check:
            return existing_targets == targets
        lines[directive_line] = block[0]
    else:
        if check:
            return False
        anchor = _anchor(lines)
        lines[anchor:anchor] = ["", *block]

    index.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return True


def main() -> int:
    check = "--check" in __import__("sys").argv
    groups = collect_classes()
    stale: list[str] = []
    for pkg_dir in sorted(DOCS.iterdir()):
        if not pkg_dir.is_dir():
            continue
        index = pkg_dir / "index.rst"
        if not index.exists():
            continue
        fqns = groups.get(pkg_dir.name, [])
        if not fqns:
            continue
        if not update_page(index, fqns, check):
            stale.append(str(index.relative_to(ROOT)))
    if stale:
        print("Stale inheritance diagrams:")
        for name in stale:
            print(f"  - {name}")
        return 1
    print("inheritance diagrams up to date")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
