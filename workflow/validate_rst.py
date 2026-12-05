# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

"""Validate reStructuredText formatting in docs and Python docstrings.

RST requires every block-level element (bullet list, enumeration list,
directive, line block, field list, transition, table, ...) to be
separated from the preceding paragraph by a blank line.  When that blank
line is missing the result is *not* a parse error in most cases:
docutils silently renders the would-be list as ordinary prose, so the
breakage only shows up in the rendered output.

This script catches the problem with two complementary checks:

1. **Abutting-block check** (regex-based).  Flags a bullet, enumeration,
   directive, line-block, field-list, transition or table marker that
   directly follows a non-blank prose line.  Consecutive items of the
   same list, list-table rows and section underlines are allowed.  Lines
   inside a directive or literal block (indented more than the ``..
   directive::`` / ``::`` line) are skipped, because they are code, not
   RST.
2. **docutils parse check**.  Parses each RST fragment with docutils and
   reports ``WARNING``/``ERROR``/``SEVERE`` system messages.  Sphinx
   extension directives and roles (``.. manim::``, ``:class:``, ...) and
   ``.. include::`` resolution failures are filtered out, since they
   only occur in standalone parsing and are resolved by Sphinx.

Both ``docs/source/**/*.rst`` files and docstrings in
``manim_extensions/**/*.py`` are scanned.

Usage::

    python workflow/validate_rst.py
    python workflow/validate_rst.py --only manim_extensions/geometry.py

Exit code 0 means no violations; exit code 1 means at least one was
found.
"""

from __future__ import annotations

import argparse
import ast
import io
import re
import sys
import textwrap
import warnings
from pathlib import Path

# docutils emits deprecation warnings on import under Python 3.12+; the
# lint runs in CI where warnings are noise, so suppress them.
warnings.filterwarnings("ignore", category=DeprecationWarning)

# docutils is a docs-extra dependency, not a runtime one: the indentation
# and whitespace rules work without it, so the module stays importable in a
# plain install and only the docutils parse needs the extra.
try:  # noqa: SIM105
    import docutils.frontend  # noqa: E402
    import docutils.nodes  # noqa: E402
    import docutils.parsers.rst  # noqa: E402
    import docutils.utils  # noqa: E402
except ImportError:  # pragma: no cover - exercised without the docs extra
    docutils = None  # type: ignore[assignment]

from _context import DOCS, ROOT, SRC

SKIP_DIR_PARTS = {"fontawesome", "__pycache__", ".git"}

# ---------------------------------------------------------------------------
# Block-start patterns (matched against a stripped line).
# ---------------------------------------------------------------------------
BULLET_RE = re.compile(r"^[-*+][ \t]+")
# Enumerated list items: arabic, auto-enumerator (#), single letter, or
# roman numerals, followed by a period and whitespace.
ENUM_RE = re.compile(r"^(\d+|#|[a-zA-Z]|[ivxlcdmIVXLCDM]+)\.[ \t]+")
DIRECTIVE_RE = re.compile(r"^\.\.[ \t]+\w[\w.:-]*::")
LINEBLOCK_RE = re.compile(r"^\|[ \t]")
# A field list item starts with ``:name:`` and is followed by whitespace
# or end-of-line.  An inline interpreted-text role such as ``:class:`text```
# has a backtick right after the closing colon and must NOT match.
FIELD_RE = re.compile(r"^:[^:\n]+:(?:[ \t]+|$)")
TRANSITION_RE = re.compile(r"^-{4,}$")
# Simple table borders contain internal whitespace (e.g. ``====  ====``);
# a bare run of ``=`` with no spaces is a section title underline.
SIMPLE_TABLE_RE = re.compile(r"^=[ \t]+=[ \t=]*$")
GRID_TABLE_RE = re.compile(r"^\+[-=+:]+\+$")
# A section underline is a bare run of one punctuation character with no
# internal whitespace (====, ----, ~~~~, ...).
SECTION_UNDERLINE_RE = re.compile(r"^[=\-~`'\"^_*+#]{3,}$")
# A line ending in ``::`` (that is not itself a directive) introduces a
# literal block; the following indented lines are code.
LITERAL_BLOCK_RE = re.compile(r"::$")

# ---------------------------------------------------------------------------
# Indentation rules
# ---------------------------------------------------------------------------
# Normal RST block content (directive body, list continuation,
# definition-list description) is indented 3 spaces relative to its
# parent block.  Code block content (literal block after ``::``, or the
# body of a code-producing directive) is indented 4 spaces.
NORMAL_DELTA = 3
CODE_DELTA = 4

# Directives whose body is code and whose first body line must be
# indented +4 (literal ``::`` blocks and ``raw``/``math`` directives).
# Subsequent lines are code with their own indentation and are not
# checked.
CODE_DIRECTIVES = frozenset({"raw", "math", "math-block"})

# Directives whose body is code but whose top-level body indentation
# follows the normal RST convention of +3 (``manim``, ``nbcell``, ...).
# The first body line must be +3; subsequent lines are code and are
# not checked.
MANIM_LIKE_DIRECTIVES = frozenset({"manim", "nbcell"})

# Directives whose body is a code snippet with arbitrary indentation.
# The body is completely exempt from indentation checking (any indent
# is valid, so ``code-block`` can hold Python/TeX/... code that uses
# its own canonical indentation).
CODE_SNIPPET_DIRECTIVES = frozenset({"code-block", "sourcecode", "code"})

# Languages of code snippets whose body is itself reST: those are samples
# that teach the markup, so the body is validated as markup.
RST_SAMPLE_LANGUAGES = frozenset({"rst", "rest", "rst-code", "restructuredtext"})

# A comment directive that disables indentation checking for the block
# that immediately follows it:
#
#     .. rst-check: skip-indent
#     .. code-block:: text
#        ...
SKIP_INDENT_DIRECTIVE_RE = re.compile(r"^\.\.[ \t]+rst-check:[ \t]*skip-indent$")

# docutils messages caused by Sphinx extensions, standalone parsing, or
# numpydoc section conventions (section headers, ``**kwargs``/``*args``
# notation, consecutive definition-list entries).  All of these render
# correctly under Sphinx+numpydoc but confuse plain docutils.
SKIP_PHRASES = (
    "Unknown directive type",
    "Unknown interpreted text role",
    "No directive entry",
    "No role entry",
    'Error in "include" directive',
    '"include" directive',
    # Sphinx ``raw`` directive supports :file:; plain docutils
    # cannot resolve the path, so it reports a SEVERE. Sphinx build
    # already verifies the file exists.
    'Problems with "raw" directive path',
)

QUOTE_PREFIX_RE = re.compile(r"^[ \t]*[rRbBuU]*(\"\"\"|\"|'''|')")
QUOTE_SUFFIX_RE = re.compile(r"(\"\"\"|\"|'''|')[ \t]*$")


def _block_kind(stripped: str) -> str | None:
    """Return the RST block kind ``stripped`` starts, or ``None``."""
    if BULLET_RE.match(stripped):
        return "bullet list"
    if ENUM_RE.match(stripped):
        # A line like "3.14" or "1.0" is not a list item: ENUM_RE requires
        # whitespace after the period, so "1.0" (no space) is rejected.
        return "enumeration list"
    if DIRECTIVE_RE.match(stripped):
        return "directive"
    if LINEBLOCK_RE.match(stripped):
        return "line block"
    if FIELD_RE.match(stripped):
        return "field list"
    if TRANSITION_RE.match(stripped):
        return "transition"
    if SIMPLE_TABLE_RE.match(stripped) or GRID_TABLE_RE.match(stripped):
        return "table"
    return None


def check_abutting(lines: list[str]) -> list[tuple[int, str]]:
    """Find block elements that abut the previous line without a blank line.

    Parameters
    ----------
    lines : list of str
        The RST source lines, already dedented (internal indentation is
        preserved, since relative indentation drives the check).

    Returns
    -------
    list of (int, str)
        ``(0-based line index, message)`` for each violation.
    """
    hits: list[tuple[int, str]] = []
    # Indent of the directive / literal-block whose content we are inside.
    # Lines indented deeper than this are code and are skipped.
    block_content_indent: int | None = None

    for i, line in enumerate(lines):
        stripped = line.strip()
        indent = len(line) - len(line.lstrip())

        if not stripped:
            # A blank line does not by itself end a directive/literal
            # block (code blocks contain blank lines), so keep
            # block_content_indent as-is.
            continue

        if block_content_indent is not None and indent > block_content_indent:
            continue  # inside directive / literal-block content

        # We left the previous block's content region.
        block_content_indent = None

        # Disambiguate a section title underline from a transition or a
        # table border: a bare run of punctuation that directly follows a
        # plain-text line is the underline of that title, not a new block.
        if SECTION_UNDERLINE_RE.match(stripped):
            prev_stripped = lines[i - 1].strip() if i > 0 else ""
            if prev_stripped and _block_kind(prev_stripped) is None:
                continue  # title underline

        kind = _block_kind(stripped)
        if kind is None:
            # Lines ending in ``::`` open a literal block.
            if LITERAL_BLOCK_RE.search(stripped):
                block_content_indent = indent
            continue

        # A directive opens a content block of its own.
        if kind == "directive":
            block_content_indent = indent

        if i == 0:
            continue
        prev_line = lines[i - 1]
        prev_stripped = prev_line.strip()
        if not prev_stripped:
            continue  # blank line precedes -> valid

        # Consecutive item of the same list / row is fine.
        if _block_kind(prev_stripped) == kind:
            continue

        prev_indent = len(prev_line) - len(prev_line.lstrip())
        if prev_indent > indent:
            # The previous line is a continuation of the preceding list
            # item / block; the current block legitimately follows it.
            continue

        # A section underline legitimately precedes the first block.
        if SECTION_UNDERLINE_RE.match(prev_stripped):
            continue

        hits.append(
            (i, f"{kind} directly follows the previous line (missing blank line)")
        )

    return hits


def _directive_name(stripped: str) -> str:
    """Return the lower-cased directive name from a ``.. name::`` line."""
    # ``.. manim:: Foo``  ->  ``manim``
    body = stripped[3:]  # strip leading ".."
    body = body.lstrip()
    name = body.split("::", 1)[0]
    return name.split()[0].lower() if name else ""


def _directive_argument(stripped: str) -> str | None:
    """Return the lower-cased first argument of a directive line.

    ``.. code-block:: rst`` -> ``"rst"``; a directive without an argument
    returns ``None``.
    """
    if "::" not in stripped:
        return None
    argument = stripped.split("::", 1)[1].strip()
    return argument.split()[0].lower() if argument else None


def _rst_sample_hits(
    lines: list[str], frame: list, end: int, depth: int
) -> list[tuple[int, str]]:
    """Validate a reST sample that was written inside a code block.

    A ``.. code-block:: rst`` body is displayed text to docutils, but it is
    reST to the reader: the page teaches that layout.  Such a sample is
    dedented and checked with the same rules as a real document, so an
    example cannot drift from the conventions it documents.

    Parameters
    ----------
    lines : list of str
        The enclosing RST source lines.
    frame : list
        The closed block frame (``[parent, delta, is_code, skip, name,
        start, language]``).
    end : int
        Index of the first line after the block content.
    depth : int
        Current recursion depth; capped so a pathological nesting cannot
        recurse without bound.

    Returns
    -------
    list of (int, str)
        Violations, with indices into ``lines``.
    """
    if depth >= 3 or frame[3]:
        return []
    if frame[4] not in CODE_SNIPPET_DIRECTIVES:
        return []
    if frame[6] not in RST_SAMPLE_LANGUAGES:
        return []
    start = frame[5] + 1
    body = lines[start:end]
    first = next((k for k, line in enumerate(body) if line.strip()), None)
    if first is None:
        return []
    body = body[first:]
    base = min(len(line) - len(line.lstrip()) for line in body if line.strip())
    dedented = [line[base:] if line.strip() else "" for line in body]
    offset = start + first
    return [
        (offset + index, message)
        for index, message in check_indentation(dedented, _depth=depth + 1)
    ]


def check_indentation(lines: list[str], *, _depth: int = 0) -> list[tuple[int, str]]:
    """Check that block content uses the required indentation.

    Rules
    -----
    * Normal directive body (``note``, ``warning``, ...): +3 spaces.
    * Code directive body (``code-block``, ``raw``, ``math``, ...):
      first line +4, subsequent lines are code (not checked).
    * Manim-like directive body (``manim``, ``nbcell``): first line +3,
      subsequent lines are code (not checked).  Option lines must also
      align with the body indent (+3).
    * Literal block (after ``::``): first line +4, subsequent lines are
      code (not checked).
    * Bullet / enumeration list-item continuation: aligned with the
      text after the marker (e.g. ``* item`` -> +2).
    * Definition-list description (e.g. numpydoc ``name : type``): +4.

    Tables, section underlines, directive option lines (``:option:``)
    and their multi-line values are exempt, except the manim-like option
    alignment above.  A block immediately
    following ``.. rst-check: skip-indent`` is exempt from indentation
    checks entirely (use for ASCII art or other intentional layouts).

    Parameters
    ----------
    lines : list of str
        The RST source lines, already dedented (internal indentation is
        preserved, since relative indentation drives the check).

    Returns
    -------
    list of (int, str)
        ``(0-based line index, message)`` for each violation.
    """
    hits: list[tuple[int, str]] = []
    # Stack of [parent_indent, expected_delta, is_code_block, skip_indent,
    # directive name, start line, snippet language].  ``skip_indent`` is
    # set from ``.. rst-check: skip-indent`` only.
    #
    # The bottom frame is always an implicit "root" block with
    # parent_indent=0, expected_delta=None — meaning no indentation is
    # enforced at the top level.  Dedented docstrings and .rst files
    # can have prose at any absolute indentation; we only care about
    # *relative* indents inside nested blocks (directive bodies, bullets,
    # definition descriptions, code blocks).
    stack: list[list] = [[0, None, False, False, None]]
    # Indent of the first body line of the current code block (once set,
    # deeper lines are treated as code and exempt).
    code_body_indent: int | None = None
    # Indent of the most recent directive option line, for multi-line
    # option values.
    last_option_indent: int | None = None
    # Set by ``.. rst-check: skip-indent``; consumed by the next block.
    pending_skip = False

    for i, line in enumerate(lines):
        stripped = line.strip()
        if not stripped:
            continue
        indent = len(line) - len(line.lstrip())

        # ``.. rst-check: skip-indent`` disables indentation checking
        # for the block that immediately follows.
        if SKIP_INDENT_DIRECTIVE_RE.match(stripped):
            pending_skip = True
            continue

        # Section-title underlines and table rows follow their own
        # alignment; do not enforce the delta on them.
        if SECTION_UNDERLINE_RE.match(stripped):
            continue
        if SIMPLE_TABLE_RE.match(stripped) or GRID_TABLE_RE.match(stripped):
            continue

        # Pop blocks whose content region this line is no longer inside.
        # Always keep the implicit root frame at the bottom.
        while len(stack) > 1 and stack[-1][0] >= indent:
            frame = stack.pop()
            code_body_indent = None
            hits.extend(_rst_sample_hits(lines, frame, i, _depth))

        in_code = stack[-1][2]
        skip_indent = stack[-1][3]

        # A directive option line (``:name: value``) that lives inside a
        # directive is allowed at the same indent as the body.
        # Only meaningful inside a real block (expected_delta is set).
        expected_delta = stack[-1][1]
        is_option = (
            expected_delta is not None
            and DIRECTIVE_RE.match(stripped) is None
            and FIELD_RE.match(stripped) is not None
        )
        # A line deeper than the last option is a multi-line option value.
        is_option_value = (
            last_option_indent is not None
            and indent > last_option_indent
            and not is_option
            and not _block_kind(stripped)
        )

        if is_option:
            option_parent = stack[-1][0]
            if indent != option_parent + NORMAL_DELTA:
                hits.append(
                    (
                        i,
                        f"directive option indent +{indent - option_parent} "
                        f"(expected +{expected_delta})",
                    )
                )
            last_option_indent = indent
        elif not is_option_value:
            last_option_indent = None

        # Lines inside a skip-indent block are wholly exempt.
        if skip_indent:
            continue
        # Code-block deeper lines are Python/TeX content — let flake8
        # or ruff handle those, we only enforce the body boundary.
        # Inside a code snippet only a directive line is reST: everything
        # else is code in the snippet's own language and must not open RST
        # blocks (code samples are full of ``*args`` and ``..`` ellipses).
        if in_code and stack[-1][4] in CODE_SNIPPET_DIRECTIVES:
            if not DIRECTIVE_RE.match(stripped):
                if code_body_indent is None:
                    code_body_indent = indent
                continue
        elif in_code and code_body_indent is not None and indent >= code_body_indent:
            continue
        if is_option or is_option_value:
            continue

        parent_indent = stack[-1][0]

        # ---- indentation check --------------------------------------------
        # Code-block first body line must land on body indent (parent +
        # expected_delta).  Subsequent lines are code and exempt (above).
        # Prose: every non-empty line must land on either the block's
        # body indent or parent + CODE_DELTA (definition description).

        if in_code:
            # First body line (code_body_indent is None so we didn't
            # short-circuit above): must hit expected_delta.
            if expected_delta is not None:
                delta = indent - parent_indent
                if delta != expected_delta:
                    hits.append(
                        (
                            i,
                            f"unexpected indent +{delta} "
                            f"(expected +{expected_delta})",
                        )
                    )
            code_body_indent = indent
        elif expected_delta is not None:
            delta = indent - parent_indent

            if delta == expected_delta:
                pass  # right on the body indent — valid
            elif (
                not in_code
                and indent > parent_indent
                and indent == parent_indent + CODE_DELTA
                and stack[-1][4] != "list"
            ):
                # definition-list / numpydoc field description (+4)
                pass
            else:
                hits.append(
                    (
                        i,
                        f"unexpected indent +{delta} "
                        f"(expected +{expected_delta}"
                        + (
                            f" or +{CODE_DELTA}"
                            if (
                                not in_code
                                and indent > parent_indent
                                and stack[-1][4] != "list"
                            )
                            else ""
                        )
                        + ")",
                    )
                )

        # Open a new block if this line starts one.  Option lines and
        # their continuations never open a block.
        if is_option or is_option_value:
            continue
        if DIRECTIVE_RE.match(stripped):
            name = _directive_name(stripped)
            if name in CODE_DIRECTIVES:
                ed, ic = CODE_DELTA, True
            elif name in MANIM_LIKE_DIRECTIVES:
                ed, ic = NORMAL_DELTA, True
            elif name in CODE_SNIPPET_DIRECTIVES:
                # Entirely exempt from indentation checking — the body
                # holds code in the source language's canonical indent.
                ed, ic = None, True
            else:
                ed, ic = NORMAL_DELTA, False
            stack.append(
                [
                    indent,
                    ed,
                    ic,
                    pending_skip,
                    name,
                    i,
                    _directive_argument(stripped),
                ]
            )
            code_body_indent = None
            pending_skip = False
        elif LITERAL_BLOCK_RE.search(stripped):
            stack.append([indent, CODE_DELTA, True, pending_skip, "literal", i, None])
            code_body_indent = None
            pending_skip = False
        elif BULLET_RE.match(stripped) or ENUM_RE.match(stripped):
            # List-item continuation must align with the text after the
            # marker (``* item`` -> text at +2, ``1. item`` -> +3).
            m = BULLET_RE.match(stripped) or ENUM_RE.match(stripped)
            marker_width = len(m.group(0))
            stack.append([indent, marker_width, False, pending_skip, "list", i, None])
            pending_skip = False
        elif indent > parent_indent:
            # A bare line indented deeper than its prose parent.  Treat
            # as a numpydoc definition-list term (``name : type``) whose
            # description uses the same +CODE_DELTA convention.  Never
            # descend here when the parent is a code block — Python
            # indentation inside code is not an RST nesting.  Also
            # skip when the parent is the implicit root frame: prose
            # indented deeper than root is just a docstring body
            # (function/method docstrings start indented under the
            # class/function), not a nested RST list.
            parent_is_code = bool(stack[-1][2])
            parent_is_root = expected_delta is None
            if not parent_is_code and not parent_is_root:
                stack.append([indent, CODE_DELTA, False, pending_skip, None, i, None])
                pending_skip = False

    # A block that reaches EOF without a dedent still holds a sample.
    while len(stack) > 1:
        frame = stack.pop()
        hits.extend(_rst_sample_hits(lines, frame, len(lines), _depth))

    # ``.. code-block:: rst`` samples were validated by recursion when
    # their frame closed; a nested directive may have been reported twice.
    return sorted(dict.fromkeys(hits))


def check_trailing_whitespace(lines: list[str]) -> list[tuple[int, str]]:
    """Flag lines that end in spaces or tabs.

    Trailing whitespace is invisible in the source and in the rendered
    page, but it makes diffs noisy and, inside indented code blocks, it
    hides blank lines that are easy to mis-edit.  Hard line breaks in RST
    use ``|`` or a backslash, never trailing spaces, so every hit can be
    removed.

    Parameters
    ----------
    lines : list of str
        The RST source lines.

    Returns
    -------
    list of (int, str)
        ``(0-based line index, message)`` for each violation.
    """
    return [
        (index, "trailing whitespace")
        for index, line in enumerate(lines)
        if line != line.rstrip()
    ]


def _docutils_settings():
    """Build docutils settings that never halt and report every level.

    The reporter's stream is pointed at a throwaway buffer so docutils
    does not echo every system message to stderr (we read the messages
    back from the parsed document tree instead).
    """
    parser = docutils.parsers.rst.Parser()
    settings = docutils.frontend.get_default_settings(parser)
    settings.halt_level = 5
    settings.report_level = 1
    settings.warning_stream = io.StringIO()
    return settings


VARARG_TOKENS = ("**kwargs", "*args")
# A numpydoc entry whose *name* is vararg notation: ``*nodes``, ``**kwargs``,
# ``**config : Any``.  Docutils reads the leading marker as inline markup.
VARARG_TERM_RE = re.compile(r"^\*\*?[A-Za-z_]\w*(?:\s*:.*)?$")


def _mentions_varargs(text: str, line: int) -> bool:
    """Return whether the 1-based ``line`` of ``text`` spells varargs.

    Parameters
    ----------
    text : str
        The RST source that docutils parsed.
    line : int
        The 1-based line number reported by docutils (``0`` when the
        message carries no position).

    Returns
    -------
    bool
        ``True`` when the offending line contains ``**kwargs`` or
        ``*args``, i.e. the inline-markup warning is a numpydoc artefact.
    """
    lines = text.splitlines()
    if not 1 <= line <= len(lines):
        return False
    stripped = lines[line - 1].strip()
    return bool(VARARG_TERM_RE.match(stripped)) or any(
        token in stripped for token in VARARG_TOKENS
    )


def check_docutils(
    text: str, *, suppress_private_section_titles: bool = False
) -> list[tuple[int, str]]:
    """Parse ``text`` with docutils and return real (non-Sphinx) issues.

    Parameters
    ----------
    text : str
        The RST source to parse.

    Returns
    -------
    list of (int, str)
        ``(1-based line, message)`` for each docutils warning/error that
        is not caused by Sphinx extensions or standalone ``include``
        resolution.
    """
    if docutils is None:  # pragma: no cover - needs the docs extra
        return [(1, "docutils is not installed")]

    parser = docutils.parsers.rst.Parser()
    doc = docutils.utils.new_document("<rst>", _docutils_settings())
    try:
        parser.parse(text, doc)
    except Exception as exc:  # pragma: no cover - defensive
        return [(1, f"docutils crashed: {exc}")]

    issues: list[tuple[int, str]] = []
    for msg in doc.findall(docutils.nodes.system_message):
        if msg["level"] < 2:  # INFO is too noisy
            continue
        text_ = msg.astext()
        if any(phrase in text_ for phrase in SKIP_PHRASES):
            continue
        # ``**kwargs`` / ``*args`` written in prose is valid numpydoc
        # notation that docutils reads as an unbalanced inline marker.
        # Only those lines are exempt: a genuine ``**bold`` typo is still
        # reported.
        if (
            "Inline strong start-string" in text_
            or "Inline emphasis start-string" in text_
        ) and _mentions_varargs(text, msg["line"]):
            continue
        # ``Unexpected section title`` is only noise for private objects
        # that autodoc never renders. Public docstrings must fix it.
        if suppress_private_section_titles and "Unexpected section title" in text_:
            continue
        first_line = text_.splitlines()[0]
        issues.append((int(msg["line"]), first_line[:160]))
    return issues


# ---------------------------------------------------------------------------
# Source collection
# ---------------------------------------------------------------------------
def iter_rst_files() -> list[Path]:
    """Return every ``.rst`` file under ``docs/source``."""
    return sorted(p for p in DOCS.rglob("*.rst") if not SKIP_DIR_PARTS & set(p.parts))


def _iter_docstring_nodes(
    node: ast.AST, public: bool = True
) -> list[tuple[ast.AST, bool]]:
    """Return ``(node, is_public)`` for every docstring-bearing node."""
    if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
        public = public and not node.name.startswith("_")
    out: list[tuple[ast.AST, bool]] = []
    if (
        isinstance(
            node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
        )
        and node.body
        and isinstance(node.body[0], ast.Expr)
    ):
        value = node.body[0].value
        if isinstance(value, ast.Constant) and isinstance(
            getattr(value, "value", None), str
        ):
            out.append((node, public))
    for child in ast.iter_child_nodes(node):
        if isinstance(child, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            out.extend(_iter_docstring_nodes(child, public))
    return out


def extract_docstrings(
    source: str,
) -> list[tuple[int, list[tuple[int, str]], bool]]:
    """Extract docstrings from ``source`` with original line numbers.

    Parameters
    ----------
    source : str
        Python source code.

    Returns
    -------
    list of (start_line, lines, is_public)
        For each docstring, its 1-based start line, a list of
        ``(source_line_no, dedented_text)`` pairs spanning the docstring
        body (quote characters removed), and whether autodoc renders the
        owning object (public classes/functions/module).
    """
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []

    src_lines = source.splitlines()
    results: list[tuple[int, list[tuple[int, str]], bool]] = []

    for node, public in _iter_docstring_nodes(tree):
        val = node.body[0].value
        start = val.lineno
        end = val.end_lineno
        raw = list(src_lines[start - 1 : end])

        # The docstring's own indentation must not become RST indentation.
        # Capture the leading whitespace before stripping the quote, then
        # remove that same prefix from every following line so
        # ``textwrap.dedent`` can see the real relative indentation.
        prefix = ""
        if raw:
            prefix = raw[0][: len(raw[0]) - len(raw[0].lstrip())]
        # Strip the opening quote prefix from the first line.
        if raw:
            m = QUOTE_PREFIX_RE.match(raw[0])
            if m:
                raw[0] = raw[0][m.end() :]
            else:
                raw[0] = ""
            if prefix:
                raw[1:] = [
                    line[len(prefix) :] if line.startswith(prefix) else line
                    for line in raw[1:]
                ]
        # Strip the closing quote suffix from the last line.
        if len(raw) > 1:
            m = QUOTE_SUFFIX_RE.search(raw[-1])
            if m:
                raw[-1] = raw[-1][: m.start()]
            else:
                raw[-1] = ""
        elif raw:
            # Single-line docstring: strip both quotes from one line.
            m = QUOTE_SUFFIX_RE.search(raw[0])
            if m:
                raw[0] = raw[0][: m.start()]

        dedented = textwrap.dedent("\n".join(raw))
        ded_lines = dedented.split("\n")
        pairs = [(start + i, ded_lines[i]) for i in range(len(ded_lines))]
        results.append((start, pairs, public))

    return results


def iter_py_files() -> list[Path]:
    """Return every ``.py`` file under ``manim_extensions`` (vendored assets skipped)."""
    out = []
    for p in SRC.rglob("*.py"):
        if SKIP_DIR_PARTS & set(p.parts):
            continue
        if p.name == "__init__.py":
            continue
        out.append(p)
    return sorted(out)


# ---------------------------------------------------------------------------
# Reporting
# ---------------------------------------------------------------------------


def check_automodule_options(lines: list[str]) -> list[tuple[int, str]]:
    """Reject member options on ``automodule`` reference pages.

    Module pages render only the module docstring; the autodoc skip handler in
    ``docs/source/conf.py`` also drops every module member.  A page that asks
    for ``:members:`` contradicts that layout and would silently produce
    duplicate API entries.
    """
    issues: list[tuple[int, str]] = []
    forbidden = (":members:", ":undoc-members:", ":private-members:")
    for index, line in enumerate(lines):
        if ".. automodule::" not in line:
            continue
        cursor = index + 1
        while cursor < len(lines):
            stripped = lines[cursor].strip()
            if stripped and not stripped.startswith(":"):
                break
            if stripped.startswith(forbidden):
                issues.append(
                    (
                        cursor + 1,
                        "automodule: module pages render the docstring only; remove member options",
                    )
                )
            cursor += 1
    return issues


def check_reference_page_layout(lines: list[str]) -> list[tuple[int, str]]:
    """Reject multiple classes on one page and inline classes on module pages.

    Every class owns exactly one single-class page.  A module or package page
    lists its classes in ``autosummary`` and delegates their bodies to those
    pages, so an inline ``autoclass`` block there duplicates the class and
    violates the one-page rule.  Type aliases belong to their defining module
    page; a recursive package-level ``autoall`` block re-emits aliases from
    every submodule on the landing page.
    """
    issues: list[tuple[int, str]] = []
    summary_lines = [i for i, line in enumerate(lines) if ".. autosummary::" in line]
    class_lines = [i for i, line in enumerate(lines) if ".. autoclass::" in line]
    module_lines = [i for i, line in enumerate(lines) if ".. automodule::" in line]
    if class_lines and module_lines:
        issues.append(
            (
                class_lines[0] + 1,
                "reference layout: module page contains inline autoclass; "
                "list the class in autosummary and create a single-class page",
            )
        )
    elif summary_lines and class_lines:
        issues.append(
            (
                class_lines[0] + 1,
                "reference layout: page mixes autosummary with inline autoclass; "
                "add the class to autosummary and create a single-class page",
            )
        )
    if len(class_lines) > 1:
        issues.append(
            (
                class_lines[1] + 1,
                "reference layout: page documents multiple classes; "
                "give every class its own page",
            )
        )
    for index, line in enumerate(lines):
        if ".. autoall::" not in line:
            continue
        options: list[str] = []
        cursor = index + 1
        while cursor < len(lines):
            stripped = lines[cursor].strip()
            if stripped and not stripped.startswith(":"):
                break
            if stripped:
                options.append(stripped)
            cursor += 1
        if any(
            option.startswith(":types:") and "class" in option for option in options
        ):
            issues.append(
                (
                    index + 1,
                    "reference layout: autoall class block renders classes inline; "
                    "list them in autosummary and give every class its own page",
                )
            )
        if any(option.startswith(":recursive:") for option in options) and any(
            option.startswith(":types:") and "typealias" in option for option in options
        ):
            issues.append(
                (
                    index + 1,
                    "reference layout: recursive type-alias block on a package "
                    "page; move it to the module that defines the aliases",
                )
            )
    return issues


def check_rst_file(path: Path) -> list[tuple[str, int, str]]:
    """Run both checks on a single ``.rst`` file."""
    text = path.read_text(encoding="utf-8")
    rel = str(path.relative_to(ROOT))
    issues: list[tuple[str, int, str]] = []

    lines = text.split("\n")
    for idx, msg in check_abutting(lines):
        issues.append((rel, idx + 1, msg))
    for idx, msg in check_indentation(lines):
        issues.append((rel, idx + 1, f"indentation: {msg}"))
    for idx, msg in check_trailing_whitespace(lines):
        issues.append((rel, idx + 1, msg))
    for line_no, msg in check_docutils(text):
        issues.append((rel, line_no, f"docutils: {msg}"))
    if "reference" in path.parts:
        for line_no, msg in check_automodule_options(lines):
            issues.append((rel, line_no, msg))
        for line_no, msg in check_reference_page_layout(lines):
            issues.append((rel, line_no, msg))
    return issues


def check_py_file(path: Path) -> list[tuple[str, int, str]]:
    """Run both checks on every docstring in a Python file."""
    source = path.read_text(encoding="utf-8")
    rel = str(path.relative_to(ROOT))
    issues: list[tuple[str, int, str]] = []

    for _start, pairs, is_public in extract_docstrings(source):
        line_map = [ln for ln, _ in pairs]
        texts = [t for _, t in pairs]
        for idx, msg in check_abutting(texts):
            issues.append((rel, line_map[idx], msg))
        for idx, msg in check_indentation(texts):
            issues.append((rel, line_map[idx], f"indentation: {msg}"))
        joined = "\n".join(texts)
        for offset, msg in check_docutils(
            joined, suppress_private_section_titles=not is_public
        ):
            # docutils line numbers are 1-based offsets into the docstring.
            src_line = (
                line_map[offset - 1] if 1 <= offset <= len(line_map) else line_map[0]
            )
            issues.append((rel, src_line, f"docutils: {msg}"))
    return issues


def main() -> int:
    """Run the RST validation and report violations."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--only",
        type=str,
        default=None,
        help="Restrict the scan to a single file path (relative to repo root).",
    )
    args = parser.parse_args()

    issues: list[tuple[str, int, str]] = []

    if args.only:
        target = (ROOT / args.only).resolve()
        if not target.exists():
            print(f"ERROR: {args.only} does not exist")
            return 1
        if target.suffix == ".rst":
            issues.extend(check_rst_file(target))
        elif target.suffix == ".py":
            issues.extend(check_py_file(target))
        else:
            print(f"ERROR: unsupported file type: {target.suffix}")
            return 1
    else:
        for rst in iter_rst_files():
            issues.extend(check_rst_file(rst))
        for py in iter_py_files():
            issues.extend(check_py_file(py))

    # De-duplicate (a line can be flagged by both checks).
    seen: set[tuple[str, int, str]] = set()
    unique: list[tuple[str, int, str]] = []
    for issue in issues:
        if issue not in seen:
            seen.add(issue)
            unique.append(issue)

    if not unique:
        print("PASS  rst-format")
        return 0

    unique.sort(key=lambda x: (x[0], x[1]))
    print(f"FAIL  rst-format  {len(unique)} issue(s)\n")
    for rel, line_no, msg in unique:
        print(f"  {rel}:{line_no}  {msg}")
    print(f"\nTotal: {len(unique)} issue(s)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
