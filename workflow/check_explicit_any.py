# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

"""Require a documented reason for explicit ``Any``/``object`` annotations.

Runs ``mypy --disallow-any-explicit`` and treats each finding as an error
unless the source statement carries ``# explicit-any-ok: <reason>``.  A
direct AST pass applies the same rule to ``object`` annotations, because
``object`` hides a heterogeneous dynamic boundary just like ``Any``.  This
keeps unavoidable dynamic boundaries auditable instead of hiding them in a
baseline: the exception is visible at the exact statement it applies to.
"""

from __future__ import annotations

import ast
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ERROR_RE = re.compile(
    r'^(?P<path>.+?):(?P<line>\d+): error: Explicit "Any" is not allowed'
)
EXCUSE_RE = re.compile(r"#\s*explicit-any-ok:\s*\S+")


def _source_line(root: Path, path: str, line: int) -> str:
    """Read the source line a mypy finding points at."""
    source_path = Path(path)
    if not source_path.is_absolute():
        source_path = root / source_path
    return source_path.read_text(encoding="utf-8").splitlines()[line - 1]


def _source_lines(root: Path, path: str) -> list[str]:
    """Read all lines of a finding's source file."""
    source_path = Path(path)
    if not source_path.is_absolute():
        source_path = root / source_path
    return source_path.read_text(encoding="utf-8").splitlines()


def _statement_block(lines: list[str], line: int) -> list[str]:
    """Collect the logical statement starting at ``line``.

    Multi-line signatures put ``**kwargs: Any`` on an inner line while mypy
    reports the ``def`` line.  Scanning to the closing colon lets the documented
    reason sit on the annotation it explains rather than on the ``def``.
    """
    block: list[str] = []
    depth = 0
    for index in range(line - 1, min(line + 40, len(lines))):
        current = lines[index]
        block.append(current)
        depth += current.count("(") + current.count("[") + current.count("{")
        depth -= current.count(")") + current.count("]") + current.count("}")
        code_before_comment = current.split("#", 1)[0].rstrip()
        if depth <= 0 and (
            code_before_comment.endswith(":")
            or re.search(r":\s*(?:\.\.\.|pass)\s*$", code_before_comment)
        ):
            break
    return block


def _block_is_excused(block: list[str]) -> bool:
    """Accept one documented reason for a multi-line statement.

    Black may move a trailing comment from the ``def`` line to the closing
    parenthesis, so the reason is attached to the logical statement rather
    than to a fixed line.
    """
    any_lines = [entry for entry in block if re.search(r"\bAny\b", entry)]
    return bool(any_lines) and any(EXCUSE_RE.search(entry) for entry in block)


def _annotation_has_object(node: ast.AST | None) -> bool:
    """Return true when ``object`` appears anywhere in an annotation."""
    if node is None:
        return False
    if isinstance(node, ast.Name):
        return node.id == "object"
    return any(_annotation_has_object(child) for child in ast.iter_child_nodes(node))


def _is_conventional_object_boundary(node: ast.FunctionDef, arg: ast.arg) -> bool:
    """Exempt Python data-model comparisons and wrapper receivers."""
    if node.name in ("__eq__", "__ne__", "__lt__", "__gt__", "__le__", "__ge__"):
        return arg.arg == "other"
    return arg.arg in ("self", "cls")


def scan_object_annotations(root: Path, package: Path) -> tuple[list[str], list[str]]:
    """Apply the explicit-boundary rule to AST ``object`` annotations."""
    violations: list[str] = []
    excused: list[str] = []
    for path in sorted(package.rglob("*.py")):
        if "__pycache__" in path.parts:
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except SyntaxError:
            continue
        lines = path.read_text(encoding="utf-8").splitlines()
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                args = node.args
                annotations = []
                for arg in args.posonlyargs + args.args + args.kwonlyargs:
                    if arg.annotation and _annotation_has_object(arg.annotation):
                        annotations.append((arg.lineno, arg.arg, arg.annotation))
                if (
                    args.vararg
                    and args.vararg.annotation
                    and _annotation_has_object(args.vararg.annotation)
                ):
                    annotations.append(
                        (args.vararg.lineno, args.vararg.arg, args.vararg.annotation)
                    )
                if (
                    args.kwarg
                    and args.kwarg.annotation
                    and _annotation_has_object(args.kwarg.annotation)
                ):
                    annotations.append(
                        (args.kwarg.lineno, args.kwarg.arg, args.kwarg.annotation)
                    )
                if node.returns and _annotation_has_object(node.returns):
                    annotations.append((node.lineno, "return", node.returns))
                block = _statement_block(lines, node.lineno)
                block_excused = any(EXCUSE_RE.search(entry) for entry in block)
                for lineno, name, annotation in annotations:
                    arg_node = next(
                        (
                            a
                            for group in (
                                args.posonlyargs,
                                args.args,
                                args.kwonlyargs,
                            )
                            for a in group
                            if a.arg == name
                        ),
                        None,
                    )
                    if arg_node is not None and _is_conventional_object_boundary(
                        node, arg_node
                    ):
                        continue
                    location = f"{path.relative_to(root)}:{lineno}"
                    detail = f"{node.name}: {name}: {ast.unparse(annotation)}"
                    if block_excused:
                        excused.append(f"{location}: {detail}")
                    else:
                        violations.append(f"{location}: {detail}")
            elif isinstance(node, ast.AnnAssign) and node.annotation:
                if not _annotation_has_object(node.annotation):
                    continue
                block = _statement_block(lines, node.lineno)
                target = ast.unparse(node.target)
                location = f"{path.relative_to(root)}:{node.lineno}"
                detail = f"{target}: {ast.unparse(node.annotation)}"
                if any(EXCUSE_RE.search(entry) for entry in block):
                    excused.append(f"{location}: {detail}")
                else:
                    violations.append(f"{location}: {detail}")
    return violations, excused


def parse_output(root: Path, output: str) -> tuple[list[str], list[str]]:
    """Split explicit-``Any`` findings into violations and documented lines."""
    violations: list[str] = []
    excused: list[str] = []
    seen: set[tuple[str, int]] = set()
    cache: dict[str, list[str]] = {}
    for line in output.splitlines():
        match = ERROR_RE.match(line)
        if match is None:
            continue
        path = match.group("path")
        number = int(match.group("line"))
        if (path, number) in seen:
            continue
        seen.add((path, number))
        lines = cache.setdefault(path, _source_lines(root, path))
        block = _statement_block(lines, number)
        location = f"{path}:{number}"
        any_lines = [entry for entry in block if re.search(r"\bAny\b", entry)]
        if not any_lines:
            # mypy can report an inherited alias at the ``def`` line even though
            # the statement itself contains no explicit Any.
            excused.append(f"{location}: {lines[number - 1].strip()}")
        elif EXCUSE_RE.search(lines[number - 1]) or _block_is_excused(block):
            excused.append(f"{location}: {lines[number - 1].strip()}")
        else:
            violations.append(f"{location}: {lines[number - 1].strip()}")
    return violations, excused


def run_mypy(root: Path, package: Path) -> tuple[int, str]:
    """Run the strict explicit-``Any`` pass from the project root."""
    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "mypy",
            "--disallow-any-explicit",
            str(package),
        ],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    return completed.returncode, completed.stdout + completed.stderr


def main(argv: list[str] | None = None) -> int:
    """Fail when any explicit ``Any`` lacks a documented reason."""
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--package", type=Path)
    args = parser.parse_args(argv)

    root = args.root.resolve()
    package = args.package or root / "manim_extensions"
    exit_code, output = run_mypy(root, package)
    if exit_code not in (0, 1):
        print(output, end="")
        return exit_code

    any_violations, any_excused = parse_output(root, output)
    object_violations, object_excused = scan_object_annotations(root, package)
    violations = any_violations + object_violations
    excused = any_excused + object_excused
    if violations:
        print("Explicit Any/object without `# explicit-any-ok: <reason>`:\n")
        for entry in violations:
            print(entry)
        print(f"\n{len(violations)} undocumented explicit boundary finding(s).")
        return 1

    print(
        f"PASS explicit Any/object policy: {len(excused)} documented "
        "exception(s), no undocumented boundary."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
