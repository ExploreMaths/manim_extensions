# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

"""Validate numpydoc docstring sections and ``.. manim::`` examples.

This script checks that public functions, methods, and classes in
``manim_extensions`` follow the project's documentation conventions:

1. Functions/methods with parameters must have a numpydoc ``Parameters``
   section that documents every parameter (bare ``*args`` exempted).
2. Functions/methods with a non-``None`` return annotation must have a
   ``Returns`` (or ``Yields``) section. Functions that yield values must
   have a ``Yields`` section.
2b. Numpydoc sections must appear in the canonical order: Parameters,
   Other Parameters, Attributes/Methods, Returns/Yields/Receives,
   Raises, Warns, References, Examples (numpydoc's official order,
   https://numpydoc.readthedocs.io/en/latest/format.html).
2c. Advisory headers (Note, Notes, See Also, Warnings, Tips, Important,
   Caution, Danger) must be written as reST admonition blocks instead of
   numpydoc sections: ``.. note::``, ``.. seealso::``, ``.. warning::``,
   ``.. tip::``, ``.. important::``, ``.. caution::``, ``.. danger::``.
2d. ``Examples`` must be the last section of a docstring. No section
   header and no top-level admonition block may follow it; advisory
   blocks belong before ``Examples``.
3. Functions/methods that raise exceptions must have a ``Raises`` section
   that mentions every directly raised exception. For ``__init__``,
   document the exceptions in the class docstring instead.
4. Section headers must use the numpydoc format (a bare header line
   followed by a ``----------`` underline). Google-style inline headers
   such as ``Returns:`` are rejected.
4b. Section headers must be separated from the preceding paragraph by
   exactly one blank line, and the entry list must immediately follow
   the underline (a blank line between the underline and the first entry
   is rejected).  Napoleon parses a header that is flush against the
   summary as summary text, and sphinx-autodoc-typehints then injects
   the ``:type:`` line into the summary paragraph, which docutils renders
   as raw reST text; extra blank lines create inconsistent spacing in
   the rendered page.
5. Entry descriptions in the Parameters/Other Parameters/Returns/Yields/
   Receives/Raises/Attributes sections must start with a capital letter
   and end with a period. Descriptions starting with inline literals,
   cross-reference roles or type placeholders are exempt.
6. Every docstring must end with terminal punctuation (the last content
   line ends with ``. ? !`` or an allowed equivalent). URLs, code-output
   lines, formulas and TODO placeholders are exempt.
6b. A ``.. manim::`` block must sit under an ``Examples`` header — both
   when it follows another numpydoc section and when the docstring has
   no section header at all. Entry descriptions must be indented deeper
   than the entry line (flat descriptions break napoleon's parsing).
6c. Numpydoc entries must not hand-write a parenthesised type
   (``name (type) - description``), and Returns/Yields sections must not
   hand-write a type line (``Any``, ``Tuple[float, float]``,
   ``:class:`~manim.VGroup```, ``int or None``, ``list of int``):
   sphinx-autodoc-typehints injects every parameter/attribute/return type
   from the code signature (``autodoc_typehints = "description"``), so a
   manual type renders twice.
6d. The docstring closing triple-quote must be indented to the same column
   as the opening triple-quote; a closing quote flush at column 0 is
   rejected.
6e. The body of a ``Returns``/``Yields`` section must be indented exactly
   four spaces below the section header.  A prose description left at
   the header's indent is not parsed as the return description by
   napoleon and renders as a loose paragraph; a body indented eight
   spaces is over-indented and renders with an unintended code block.
6f. A docstring must start with a summary sentence, not a numpydoc section
   header. The summary must describe behaviour instead of merely repeating
   the function or class name (``paint.``, ``GaussianSurfaceScene.``).
6g. Placeholder bodies such as ``The computed result.`` or ``To be
   implemented in every bond subclass.`` are rejected; they document the
   template rather than the member.
7. Every public class docstring must carry an ``Examples`` section.
   Mobject subclasses must also include a ``.. manim::`` block in that
   section.

Every class and function is checked, including private members. Only
non-package directories such as ``tests/`` and ``workflow/`` are out of
scope.

Usage:
    python validate_doc_sections.py
"""

import argparse
import ast
import re
import sys
from pathlib import Path

from _context import ROOT, SRC

SECTION_NAMES = (
    "Parameters",
    "Returns",
    "Yields",
    "Raises",
    "Examples",
    "Attributes",
    "Methods",
)

# Dunder methods that are conventionally left undocumented.
# Decorator/protocol inner functions where docstrings are optional.
# Base class names that indicate an mobject (renderable) subclass.
MOBJECT_BASE_NAMES = {
    "Mobject",
    "VMobject",
    "VGroup",
    "SVGMobject",
    "CMobject",
    "Group",
    "Mobject1D",
    "Mobject2D",
    "Mobject3D",
}

# Additional direct manim mobject subclasses commonly used as bases.
MOBJECT_BASE_NAMES |= {
    "Line",
    "DashedLine",
    "Dot",
    "Circle",
    "Arc",
    "Annulus",
    "Arrow",
    "DoubleArrow",
    "CurvedArrow",
    "Vector",
    "Brace",
    "Polygram",
    "Polygon",
    "Rectangle",
    "Square",
    "Triangle",
    "RoundedRectangle",
    "Text",
    "Tex",
    "MathTex",
    "SingleStringMathTex",
    "Code",
    "Table",
    "Matrix",
    "ImageMobject",
    "Axes",
    "NumberPlane",
    "PolarPlane",
    "Plot",
    "BarChart",
}

# Classes that never need a renderable example.
# OpenGL-only mobjects cannot be rendered by the cairo-based docs build;
# they are documented with ``.. code-block::`` examples instead.
NON_RENDERABLE_BASES = {
    "Enum",
    "IntEnum",
    "StrEnum",
    "Flag",
    "IntFlag",
    "ABC",
    "Protocol",
    "TypedDict",
    "OpenGLMobject",
    "OpenGLVMobject",
    "OpenGLVGroup",
    "OpenGLGroup",
    "OpenGLSurface",
}

MANIM_DIRECTIVE_RE = re.compile(r"^\s*\.\.\s+manim::\s+\S+", re.MULTILINE)
# A bare ``pass`` statement inside example code is a placeholder, not a
# demonstration.  It commonly comes from copying a ``class Foo(Base): pass``
# skeleton that never exercises the documented class.
PLACEHOLDER_PASS_RE = re.compile(r"^\s+pass\s*$", re.MULTILINE)
PARAM_ENTRY_RE = re.compile(r"^(\*{0,2}[\w.]+)\s*:(?!:)\s*(.*)$")
BARE_ENTRY_RE = re.compile(r"^(\*{0,2}[\w.]+)$")
SECTION_UNDERLINE_RE = re.compile(r"^\s*-{3,}\s*$")
# numpydoc's hand-written entry form ``name (type) - description``.  The
# parenthesised type is rejected because autodoc_typehints injects the
# type from the signature and the manual one would render twice.  Both
# inline (``name (type) - desc``) and stacked (``name (type)`` on its own
# entry line) forms are caught.
NUMPYDOC_TYPE_ENTRY_RE = re.compile(r"^(\*{0,2}[\w.]+)\s*\(\s*[^)]*\)\s*([–—-].*)?$")

# Hand-written type LINES under a Returns/Yields section (entry at the item
# indent, followed by an indented description).  With
# ``autodoc_typehints = "description"`` the return type is injected from the
# signature, so a bare ``Any``, ``Tuple[float, float]``,
# ``:class:`~manim.VGroup```, ``int or None`` or ``list of int`` entry would
# render twice and drift out of sync with the signature.
RETURN_TYPE_ROLE_RE = re.compile(r"^:(class|data|obj|func|meth|mod|attr|ref):`[^`]*`$")
RETURN_TYPE_ROLE_UNION_RE = re.compile(
    r"^:(class|data|obj|func|meth|mod|attr|ref):`[^`]*`"
    r"(\s+or\s+:(class|data|obj|func|meth|mod|attr|ref):`[^`]*`|"
    r"\s*\|\s*:(class|data|obj|func|meth|mod|attr|ref):`[^`]*`)*\s*$"
)
RETURN_TYPE_GENERIC_RE = re.compile(r"^[\w.]+\s*\[[^\[\]\n]*(?:\[[^\[\]\n]*\])*\]\s*$")
RETURN_TYPE_GENERIC_UNION_RE = re.compile(
    r"^[\w.]+\s*\[[^\[\]\n]*(?:\[[^\[\]\n]*\])*\]"
    r"(?:\s*\|\s*[\w.]+\s*\[[^\[\]\n]*(?:\[[^\[\]\n]*\])*\]|"
    r"\s+or\s+[\w.]+)*\s*$"
)
RETURN_TYPE_BARE_UNION_RE = re.compile(r"^[\w.]+\s*(?:\|\s*[\w.]+|\s+or\s+[\w.]+)+\s*$")
RETURN_TYPE_PROSE_RE = re.compile(
    r"^[a-z][\w.]*(?:\s+of\s+[\w.`]+)+$"
)  # 'list of int', 'tuple of float'
RETURN_TYPE_COLON_RE = re.compile(r"^:\s*\S")  # ': np.ndarray'
RETURN_ROLE_PREFIXES = (
    ":class:",
    ":data:",
    ":obj:",
    ":func:",
    ":meth:",
    ":mod:",
    ":attr:",
    ":ref:",
)
# Bare tokens that are unambiguous type names (not return-value names such
# as ``x`` / ``y`` in a named multi-return entry).
RETURN_TYPE_TOKENS = {
    "Any",
    "Self",
    "list",
    "tuple",
    "dict",
    "str",
    "int",
    "float",
    "bool",
    "None",
    "bytes",
    "object",
    "set",
    "frozenset",
    "complex",
    "bytearray",
    "Optional",
    "Union",
    "Callable",
    "Iterable",
    "Iterator",
    "Generator",
    "Sequence",
    "Mapping",
    "Type",
    "List",
    "Dict",
    "Tuple",
    "Set",
    "Path",
    "Mobject",
    "VMobject",
    "VGroup",
    "Group",
    "SVGMobject",
    "CMobject",
    "Mobject1D",
    "Mobject2D",
    "Mobject3D",
    "OpenGLMobject",
    "OpenGLVMobject",
    "OpenGLVGroup",
    "OpenGLGroup",
    "OpenGLSurface",
    "Scene",
    "Animation",
    "AnimationGroup",
    "Succession",
    "Transform",
    "FadeOut",
    "Create",
    "ShowPassingFlash",
    "Line",
    "Circle",
    "Dot",
    "Arc",
    "Arrow",
    "Brace",
    "Polygram",
    "Polygon",
    "Rectangle",
    "Square",
    "Triangle",
    "Text",
    "Tex",
    "MathTex",
    "Code",
    "Table",
    "Matrix",
    "ImageMobject",
    "Axes",
    "NumberPlane",
    "PolarPlane",
    "Plot",
    "BarChart",
    "State",
    "Transition",
    "Element",
    "MAtomObject",
    "MMoleculeObject",
    "NamedMolecule",
    "ThreeDMolecule",
    "np.ndarray",
    "np.array",
    "numpy.ndarray",
    "pymunk.CollisionHandler",
    "ManimColor",
    "ParsableManimColor",
}
_BARE_TYPE_RE = re.compile(r"^[\w.]+\s*$")


def is_return_type_line(stripped: str) -> bool:
    """True when an entry line under Returns/Yields is a hand-written type."""
    if RETURN_TYPE_ROLE_RE.match(stripped):
        return True
    if RETURN_TYPE_ROLE_UNION_RE.match(stripped):
        return True
    if RETURN_TYPE_GENERIC_RE.match(stripped):
        return True
    if RETURN_TYPE_GENERIC_UNION_RE.match(stripped):
        return True
    if RETURN_TYPE_BARE_UNION_RE.match(stripped):
        return True
    if RETURN_TYPE_PROSE_RE.match(stripped) and not re.search(
        r"\b(the|a|an)\b", stripped
    ):
        return True
    if RETURN_TYPE_COLON_RE.match(stripped) and not stripped.startswith(
        RETURN_ROLE_PREFIXES
    ):
        return True
    if _BARE_TYPE_RE.match(stripped):
        return stripped in RETURN_TYPE_TOKENS
    return False


# Sections whose entry descriptions must be style-checked.
STYLE_SECTIONS = {
    "Parameters",
    "Other Parameters",
    "Returns",
    "Yields",
    "Receives",
    "Raises",
    "Attributes",
}
# Canonical section order (lower rank = earlier), following numpydoc's
# official order: https://numpydoc.readthedocs.io/en/latest/format.html
# Unknown/custom sections are not checked.
SECTION_ORDER = {
    "Parameters": 0,
    "Other Parameters": 1,
    "Attributes": 2,
    "Methods": 2,
    "Returns": 3,
    "Yields": 3,
    "Receives": 3,
    "Raises": 4,
    "Warns": 5,
    "References": 6,
    "Examples": 7,
}
# Descriptions starting with these prefixes already satisfy the style
# (inline literals, cross-reference roles, type placeholders, bullets,
# directives) or must not be rewritten.
DESC_SKIP_STARTS = ("``", ":", "(", "[", "-", "*", ".. ")
ROLE_STARTS = (":class:", ":func:", ":meth:", ":mod:", ":attr:", ":data:")
ALLOWED_DESC_END = tuple(".?!\u3002,;`\"')]}")
ALLOWED_DOC_END = tuple(".?!\u3002:`\"')]}>*_–—")
# Google-style inline section headers such as ``Returns:``; numpydoc
# sections are a bare header line followed by a ``----------`` underline.
INLINE_SECTION_RE = re.compile(
    r"^(Parameters|Returns|Raises|Yields|Examples|Attributes|Methods|Notes|"
    r"See Also|Warnings|References|Other Parameters|Receives)\s*:(?!:)"
)

# Advisory numpydoc headers that must instead be reST admonition blocks.
ADVISORY_SECTIONS = {
    "Note": "note",
    "Notes": "note",
    "See Also": "seealso",
    "See also": "seealso",
    "Warning": "warning",
    "Warnings": "warning",
    "Tip": "tip",
    "Tips": "tip",
    "Important": "important",
    "Caution": "caution",
    "Danger": "danger",
}
# A reST admonition directive line, e.g. ``.. note::`` / ``.. seealso::``.
ADMONITION_RE = re.compile(
    r"^\.\.\s+(note|seealso|warning|tip|important|caution|danger|"
    r"attention|hint|error)::"
)


def base_root_name(base: ast.expr) -> str:
    """Return the root name of a base-class expression."""
    node = base
    if isinstance(node, ast.Subscript):
        node = node.value
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Call):
        return base_root_name(node.func)
    return ""


def is_mobject_class(node: ast.ClassDef, local_bases: dict) -> bool:
    """Decide whether a class is a (transitive, file-local) mobject subclass."""
    seen = set()
    stack = [base_root_name(b) for b in node.bases]
    while stack:
        name = stack.pop()
        if not name or name in seen:
            continue
        seen.add(name)
        if name in NON_RENDERABLE_BASES:
            return False
        if name in MOBJECT_BASE_NAMES or name.endswith(("Mobject", "Group")):
            return True
        stack.extend(local_bases.get(name, ()))
    return False


def structural_class(node: ast.ClassDef, local_bases: dict) -> bool:
    """Return true for Protocol, TypedDict, Enum, and abstract types."""
    seen = set()
    stack = [base_root_name(b) for b in node.bases]
    while stack:
        name = stack.pop()
        if not name or name in seen:
            continue
        seen.add(name)
        if name in NON_RENDERABLE_BASES:
            return True
        stack.extend(local_bases.get(name, ()))
    return False


def documented_params(doc: str) -> set:
    """Extract parameter names documented in a numpydoc Parameters section.

    A line only counts as a section header when it is followed by a
    ``----------`` underline, so description text like "A Manim color" is
    never mistaken for a header.
    """
    params = set()
    lines = doc.splitlines()
    in_params = False
    item_indent = None
    for idx, line in enumerate(lines):
        stripped = line.strip()
        if not in_params:
            if (
                stripped == "Parameters"
                and idx + 1 < len(lines)
                and SECTION_UNDERLINE_RE.match(lines[idx + 1])
            ):
                in_params = True
                item_indent = None
            continue
        if not stripped:
            continue
        if SECTION_UNDERLINE_RE.match(stripped):
            continue  # section underline itself (first line after the header)
        indent = len(line) - len(line.lstrip(" \t"))
        if item_indent is None:
            item_indent = indent
        if indent < item_indent:
            in_params = False  # dedented past the entries: section ended
            continue
        if indent > item_indent:
            continue  # continuation line of the previous entry
        # An underlined header line (e.g. the next section) ends Parameters.
        if idx + 1 < len(lines) and SECTION_UNDERLINE_RE.match(lines[idx + 1]):
            in_params = False
            continue
        m = PARAM_ENTRY_RE.match(stripped)
        if m:
            params.add(m.group(1).lstrip("*"))
        elif BARE_ENTRY_RE.match(stripped):
            params.add(stripped.lstrip("*"))
    return params


def section_names(doc: str) -> set:
    """Return the numpydoc section headers present in a docstring."""
    return {s.strip() for s in doc.splitlines() if s.strip() in SECTION_NAMES}


def section_positions(doc: str) -> list:
    """Return an ordered list of ``(name, header_line_index)`` numpydoc sections.

    A line only counts as a section header when followed by a ``----------``
    underline.
    """
    sections = []
    lines = doc.splitlines()
    for idx, line in enumerate(lines):
        stripped = line.strip()
        if (
            stripped in SECTION_NAMES
            and idx + 1 < len(lines)
            and SECTION_UNDERLINE_RE.match(lines[idx + 1])
        ):
            sections.append((stripped, idx))
    return sections


def advisory_section_positions(doc: str) -> list:
    """Return ``(name, header_line_index, indent)`` for advisory headers.

    An advisory header is a bare line naming one of ``ADVISORY_SECTIONS``
    followed by a ``----------`` underline.
    """
    positions = []
    lines = doc.splitlines()
    for idx, line in enumerate(lines):
        stripped = line.strip()
        if (
            stripped in ADVISORY_SECTIONS
            and idx + 1 < len(lines)
            and SECTION_UNDERLINE_RE.match(lines[idx + 1])
        ):
            indent = len(line) - len(line.lstrip(" \t"))
            positions.append((stripped, idx, indent))
    return positions


def raises_section_body(doc: str) -> str:
    """Return the body text of the Raises section, or an empty string."""
    lines = doc.splitlines()
    sections = section_positions(doc)
    for pos, (name, idx) in enumerate(sections):
        if name == "Raises":
            end = sections[pos + 1][1] if pos + 1 < len(sections) else len(lines)
            return "\n".join(lines[idx + 2 : end])
    return ""


def raised_exceptions(node: ast.FunctionDef | ast.AsyncFunctionDef) -> list:
    """Return the names of exceptions raised directly by the function body.

    Nested function/class/lambda definitions are not descended into, and bare
    ``raise`` re-raises are ignored.
    """
    names = set()

    def visit(current):
        for child in ast.iter_child_nodes(current):
            if isinstance(
                child,
                (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda),
            ):
                continue  # don't descend into nested scopes
            if isinstance(child, ast.Raise) and child.exc is not None:
                exc = child.exc
                if isinstance(exc, ast.Call):
                    exc = exc.func
                if isinstance(exc, ast.Name):
                    names.add(exc.id)
                elif isinstance(exc, ast.Attribute):
                    names.add(exc.attr)
            visit(child)

    visit(node)
    return sorted(names)


def function_yields(node: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    """Return True when the function body yields values.

    Nested function/class/lambda definitions are not descended into.
    """
    found = False

    def visit(current):
        nonlocal found
        for child in ast.iter_child_nodes(current):
            if isinstance(
                child,
                (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda),
            ):
                continue  # don't descend into nested scopes
            if isinstance(child, (ast.Yield, ast.YieldFrom)):
                found = True
            visit(child)

    visit(node)
    return found


def section_entry_descriptions(doc: str) -> list:
    """Return ``(first_line, last_line)`` of every entry description.

    Scans the numpydoc sections in :data:`STYLE_SECTIONS`. Entry names,
    return types and exception names are not part of the result; only
    the description body of each entry is returned. Scanning stops at
    the next underlined section header and at directives, so example
    blocks are never mistaken for descriptions.
    """
    lines = doc.splitlines()
    n = len(lines)
    headers = [
        i
        for i in range(n - 1)
        if lines[i].strip() in STYLE_SECTIONS
        and SECTION_UNDERLINE_RE.match(lines[i + 1])
    ]
    result = []
    for hpos in headers:
        j = hpos + 2
        item_indent = None
        while j < n:
            if lines[j].strip():
                item_indent = len(lines[j]) - len(lines[j].lstrip(" \t"))
                break
            j += 1
        if item_indent is None:
            continue
        entries = []
        k = j
        while k < n:
            stripped = lines[k].strip()
            indent = len(lines[k]) - len(lines[k].lstrip(" \t"))
            if stripped:
                if (
                    k + 1 < n
                    and SECTION_UNDERLINE_RE.match(lines[k + 1])
                    and indent <= item_indent
                ):
                    break
                if indent == item_indent and stripped.startswith(".. "):
                    break
                if indent < item_indent:
                    break
                if indent == item_indent:
                    entries.append([k, []])
                elif entries:
                    entries[-1][1].append(k)
            k += 1
        for _entry, dlines in entries:
            dlines = [d for d in dlines if lines[d].strip()]
            if dlines:
                result.append((lines[dlines[0]].strip(), lines[dlines[-1]].strip()))
    return result


def first_bare_alpha(text: str) -> int | None:
    """Index of the first alphabetic character outside ``...`` spans."""
    in_lit = False
    i = 0
    while i < len(text):
        if text.startswith("``", i):
            in_lit = not in_lit
            i += 2
            continue
        if text[i].isalpha() and not in_lit:
            return i
        i += 1
    return None


def check_description_style(doc, qualname, lineno, violations):
    """Descriptions start with a capital letter and end with a period."""
    for first, last in section_entry_descriptions(doc):
        if not first.startswith(DESC_SKIP_STARTS):
            idx = first_bare_alpha(first)
            if idx is not None and first[idx].islower():
                violations.append(
                    {
                        "line": lineno,
                        "qualname": qualname,
                        "type": "DESCRIPTION_NOT_CAPITALIZED",
                        "message": f"description '{first[:50]}' should start "
                        f"with a capital letter",
                    }
                )
        if last and not last.endswith((".", "?", "!", "\u3002")):
            if not last.startswith(DESC_SKIP_STARTS + ROLE_STARTS):
                violations.append(
                    {
                        "line": lineno,
                        "qualname": qualname,
                        "type": "DESCRIPTION_MISSING_PERIOD",
                        "message": f"description '{last[:50]}' should end "
                        f"with a period",
                    }
                )


def check_summary_period(doc, qualname, lineno, violations):
    """The summary ends with terminal punctuation.

    The summary may span several lines; it runs until the first blank
    line (or the first section header), so the last line of that
    paragraph is the one that must end with punctuation."""
    lines = doc.splitlines()
    para = []
    for line in lines:
        stripped = line.strip()
        # skip an opening-quotes-only first line (empty summary)
        if not para and not stripped.strip('"'):
            continue
        if not stripped:
            break
        if para and stripped in SECTION_NAMES:
            break
        para.append(stripped)
    if not para:
        return
    summary = para[-1]
    if summary.endswith((".", "?", "!", "\u3002")):
        return
    if summary.startswith(DESC_SKIP_STARTS + ROLE_STARTS):
        return
    if "http://" in summary or "https://" in summary or "TODO" in summary:
        return
    if re.fullmatch(r"[\w()\s·^+*=/.-]+", summary) and (
        "=" in summary or "·" in summary or "^" in summary
    ):
        return  # formula line
    violations.append(
        {
            "line": lineno,
            "qualname": qualname,
            "type": "SUMMARY_MISSING_PERIOD",
            "message": f"summary '{summary[:50]}' should end with a period",
        }
    )


def check_summary_quality(doc, qualname, lineno, violations):
    """Require a real summary sentence before any numpydoc section.

    A docstring that opens directly with ``Parameters`` or ``Returns``
    renders an empty summary in the API index, and a summary that merely
    repeats the member name (``GaussianSurfaceScene.``, ``paint.``) adds no
    information. Both are treated as missing documentation rather than as
    an acceptable short form.
    """
    if qualname.startswith("<"):
        return
    lines = doc.splitlines()
    first = next((line.strip() for line in lines if line.strip()), "")
    if not first:
        return
    if first in SECTION_NAMES or first in (
        "Other Parameters",
        "Receives",
        "Warns",
        "References",
        "Notes",
        "See Also",
    ):
        violations.append(
            {
                "line": lineno,
                "qualname": qualname,
                "type": "DOCSTRING_SECTION_FIRST",
                "message": "docstring starts with a section header; add a "
                "summary sentence before it",
            }
        )
        return
    leaf = qualname.rsplit(".", 1)[-1]
    if leaf.startswith("__") and leaf.endswith("__"):
        return
    normalized_summary = re.sub(r"[^a-z0-9]", "", first.lower().replace("()", ""))
    normalized_name = re.sub(r"[^a-z0-9]", "", leaf.lower())
    if normalized_summary in (normalized_name, normalized_name + "module"):
        violations.append(
            {
                "line": lineno,
                "qualname": qualname,
                "type": "DOCSTRING_SUMMARY_REPEATS_NAME",
                "message": f"summary '{first[:50]}' only repeats the member "
                f"name; describe what it does instead",
            }
        )


PLACEHOLDER_DOC_PHRASES = (
    "The computed result.",
    "The value produced by this method.",
    "To be implemented in every bond subclass.",
)


def check_placeholder_docstrings(doc, qualname, lineno, violations):
    """Reject boilerplate bodies that describe the template, not the member."""
    for phrase in PLACEHOLDER_DOC_PHRASES:
        if phrase in doc:
            violations.append(
                {
                    "line": lineno,
                    "qualname": qualname,
                    "type": "DOCSTRING_PLACEHOLDER",
                    "message": f"placeholder sentence '{phrase}' does not "
                    "describe this member's behaviour",
                }
            )
            return


def check_terminal_punctuation(doc, qualname, lineno, violations):
    """The docstring's last content line ends with terminal punctuation."""
    lines = doc.splitlines()
    # Lines inside directive content blocks (``.. manim::``, ``.. nbcell::``,
    # ``.. code-block::`` ...) are code, not prose; the closing content line
    # must not be judged as the docstring's prose ending.
    directive_re = re.compile(r"^\s*\.\. [\w-]+::")
    candidates = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if re.match(r"^\s*\.\. (?!\w[\w-]*::)", line):
            # RST comments such as ``.. doc-example-covers: ...`` are not
            # prose; skipping them avoids judging the comment as the last
            # content line when the docstring ends in a code block.
            i += 1
            continue
        if directive_re.match(line):
            dind = len(line) - len(line.lstrip())
            i += 1
            while i < len(lines):
                if lines[i].strip() and len(lines[i]) - len(lines[i].lstrip()) <= dind:
                    break
                i += 1
            continue
        candidates.append(line)
        i += 1
    # Drop numpydoc section headers (a header directly followed by its
    # underline) so a docstring ending in a section whose body is only
    # directives does not end on '--------'.
    last = ""
    for idx, line in enumerate(candidates):
        stripped = line.strip()
        if not stripped:
            continue
        if SECTION_UNDERLINE_RE.match(stripped):
            continue
        if idx + 1 < len(candidates) and SECTION_UNDERLINE_RE.match(
            candidates[idx + 1].strip() or ""
        ):
            continue  # this line is a section header
        last = stripped
    if not last or last.endswith(ALLOWED_DOC_END):
        return
    if "http://" in last or "https://" in last or last.startswith("#"):
        return
    if "TODO" in last:
        return
    if last.startswith((">>> ", "... ")):
        return  # doctest prompt/output line
    if re.fullmatch(r"[\w()\s·^+*=/.-]+", last) and (
        "=" in last or "·" in last or "^" in last
    ):
        return  # formula line
    violations.append(
        {
            "line": lineno,
            "qualname": qualname,
            "type": "DOCSTRING_MISSING_PERIOD",
            "message": f"docstring ends without terminal punctuation: "
            f"'{last[:50]}'",
        }
    )


def check_no_manual_types(doc, qualname, lineno, violations):
    """Numpydoc entries must not hand-write a parenthesised type.

    With ``autodoc_typehints = "description"`` every parameter, attribute
    and return type is injected from the code signature at render time, so
    a manual ``name (type) - description`` entry would display the type
    twice.  Only first-level entry lines are checked (continuation
    descriptions legitimately mention types in prose).
    """
    lines = doc.splitlines()
    for name, hpos in section_positions(doc):
        if name not in (
            "Parameters",
            "Other Parameters",
            "Attributes",
            "Returns",
            "Yields",
            "Receives",
            "Raises",
        ):
            continue
        j = hpos + 2
        while j < len(lines) and not lines[j].strip():
            j += 1
        if j >= len(lines):
            continue
        item_indent = len(lines[j]) - len(lines[j].lstrip(" \t"))
        for k in range(j, len(lines)):
            stripped = lines[k].strip()
            if not stripped:
                continue
            indent = len(lines[k]) - len(lines[k].lstrip(" \t"))
            if (
                k + 1 < len(lines)
                and SECTION_UNDERLINE_RE.match(lines[k + 1].strip() or "")
                and indent <= item_indent
            ):
                break
            if indent < item_indent:
                break
            if indent == item_indent:
                m = NUMPYDOC_TYPE_ENTRY_RE.match(stripped)
                if m:
                    violations.append(
                        {
                            "line": lineno,
                            "qualname": qualname,
                            "type": "MANUAL_TYPE_ANNOTATION",
                            "message": f"entry '{stripped[:50]}' hand-writes a "
                            f"parenthesised type; types are injected "
                            f"from the signature "
                            f'(autodoc_typehints = "description"), '
                            f"so it would render twice",
                        }
                    )


LITERAL_RETURN_RE = re.compile(
    r"(?<![A-Za-z0-9_])(?:``)?(?:None|True|False)(?:``)?(?![A-Za-z0-9_])"
)


def _section_body(doc, section):
    """Return the body lines of a numpydoc section as ``(lineno, text)``."""
    lines = doc.splitlines()
    for name, hpos in section_positions(doc):
        if name != section:
            continue
        j = hpos + 2
        while j < len(lines) and not lines[j].strip():
            j += 1
        body = []
        item_indent = None
        for k in range(j, len(lines)):
            stripped = lines[k].strip()
            if not stripped:
                continue
            indent = len(lines[k]) - len(lines[k].lstrip(" \t"))
            if item_indent is None:
                item_indent = indent
            if (
                k + 1 < len(lines)
                and SECTION_UNDERLINE_RE.match(lines[k + 1].strip() or "")
                and indent <= item_indent
            ):
                break
            body.append((lines[k], indent, item_indent))
        return body
    return []


def check_return_literals(doc, qualname, lineno, returns_none, violations):
    """Returns/Yields descriptions must describe a result, not restate it.

    The return type is injected from the signature, so prose such as
    "``None``; the dots are stored ..." or "``True`` if ..." duplicates the
    type and reads as a value assignment.  Describe the produced object or
    the condition instead; for a ``None`` return describe the side effect.
    """
    for section in ("Returns", "Yields"):
        for text, indent, item_indent in _section_body(doc, section):
            if returns_none and re.search(
                r"(?<![A-Za-z0-9_])None(?![A-Za-z0-9_])", text
            ):
                violations.append(
                    {
                        "line": lineno,
                        "qualname": qualname,
                        "type": "LITERAL_RETURN_DESCRIPTION",
                        "message": "Returns section restates None; describe the "
                        "side effect instead because the type is injected",
                    }
                )
                return
            if indent == item_indent:
                match = LITERAL_RETURN_RE.match(text.strip())
                if match and match.group(0).strip("`") in ("True", "False"):
                    violations.append(
                        {
                            "line": lineno,
                            "qualname": qualname,
                            "type": "LITERAL_RETURN_DESCRIPTION",
                            "message": "Returns description starts with a literal "
                            "value; describe the condition (for example "
                            '"Whether ...") instead',
                        }
                    )
                    return


def check_property_return_wrap(doc, qualname, lineno, node, violations):
    """A ``@property`` Returns description must stay on a single line.

    Napoleon splits the body of a nameless Returns section into one entry
    per line when the documented object is a property, so a wrapped
    description renders as a bullet list of fragments (``... vertices A,
    B and`` / ``C.``) instead of one sentence.  Keep it on one line, or
    shorten the wording.
    """
    if "property" not in {
        ast.unparse(dec).rsplit(".", 1)[-1] for dec in node.decorator_list
    }:
        return
    body = [text for text, _indent, _item_indent in _section_body(doc, "Returns")]
    if len(body) > 1:
        violations.append(
            {
                "line": lineno,
                "qualname": qualname,
                "type": "WRAPPED_PROPERTY_RETURNS",
                "message": "property Returns description wraps over "
                f"{len(body)} lines; napoleon turns each line into a "
                "separate bullet, so keep it on one line",
            }
        )


def check_return_type_lines(doc, qualname, lineno, violations):
    """Returns/Yields entries must not hand-write a type line.

    With ``autodoc_typehints = "description"`` every return type is
    injected from the code signature at render time, so an entry line that
    is itself a type (``Any``, ``Tuple[float, float]``,
    ``:class:`~manim.VGroup```, ``int or None``, ``list of int``) would
    display the type twice.  Only entry-level lines are checked;
    continuation description lines legitimately mention types in prose.
    Named multi-return entries (``x`` / ``y`` bare names, not type tokens)
    are left alone.
    """
    lines = doc.splitlines()
    for name, hpos in section_positions(doc):
        if name not in ("Returns", "Yields"):
            continue
        j = hpos + 2
        while j < len(lines) and not lines[j].strip():
            j += 1
        if j >= len(lines):
            continue
        item_indent = len(lines[j]) - len(lines[j].lstrip(" \t"))
        for k in range(j, len(lines)):
            stripped = lines[k].strip()
            if not stripped:
                continue
            indent = len(lines[k]) - len(lines[k].lstrip(" \t"))
            if (
                k + 1 < len(lines)
                and SECTION_UNDERLINE_RE.match(lines[k + 1].strip() or "")
                and indent <= item_indent
            ):
                break
            if indent < item_indent:
                break
            if indent > item_indent:
                continue
            if is_return_type_line(stripped):
                violations.append(
                    {
                        "line": lineno,
                        "qualname": qualname,
                        "type": "MANUAL_TYPE_ANNOTATION",
                        "message": f"entry '{stripped[:50]}' hand-writes a "
                        f"return type; types are injected from the "
                        f"signature (autodoc_typehints = "
                        f'"description"), so it would render twice',
                    }
                )


def check_section_spacing(doc, qualname, lineno, violations):
    """Section headers must have exactly one blank line before them.

    A section header that directly follows a summary line (no blank line)
    is absorbed into the summary paragraph by napoleon, and the typehints
    plugin then injects ``:type:`` into that paragraph so docutils renders
    raw reST text in the reference pages.  Extra blank lines before a
    header are also rejected: the summary and every section must be
    separated from the next section by exactly one blank line.  A blank
    line between the underline and the first entry is likewise rejected:
    numpydoc sections are a header, an underline, and the entries
    immediately after.
    """
    lines = doc.splitlines()
    for name, idx in section_positions(doc):
        header_indent = len(lines[idx]) - len(lines[idx].lstrip(" \t"))
        if header_indent:
            violations.append(
                {
                    "line": lineno,
                    "qualname": qualname,
                    "type": "SECTION_INDENTED",
                    "message": f"section header '{name}' is indented "
                    f"{header_indent} spaces relative to the summary; "
                    f"section headers must start at the docstring margin",
                }
            )
        blank_before = 0
        probe = idx - 1
        while probe >= 0 and not lines[probe].strip():
            blank_before += 1
            probe -= 1
        if idx > 0 and blank_before == 0:
            violations.append(
                {
                    "line": lineno,
                    "qualname": qualname,
                    "type": "SECTION_MISSING_BLANK_BEFORE",
                    "message": f"section header '{name}' directly follows "
                    f"'{lines[idx - 1].strip()[:40]}' without a blank "
                    f"line; napoleon absorbs it into the summary and "
                    f"raw ':param:/:type:' text leaks into the docs",
                }
            )
        elif blank_before > 1:
            violations.append(
                {
                    "line": lineno,
                    "qualname": qualname,
                    "type": "SECTION_EXTRA_BLANK_BEFORE",
                    "message": f"section header '{name}' is preceded by "
                    f"{blank_before} blank lines; use exactly one blank "
                    f"line between the summary or previous section and "
                    f"the header",
                }
            )
        if (
            idx + 2 < len(lines)
            and not lines[idx + 2].strip()
            and not SECTION_UNDERLINE_RE.match(lines[idx + 2])
        ):
            violations.append(
                {
                    "line": lineno,
                    "qualname": qualname,
                    "type": "SECTION_BLANK_AFTER_UNDERLINE",
                    "message": f"section header '{name}' is followed by a blank "
                    f"line after the underline; entries must directly "
                    f"follow the underline",
                }
            )


def _prose_after_colon(line: str) -> bool:
    """True when ``name : ...`` actually starts a prose description.

    ``The :math:`(x, y, z)` center ...`` is a description line, not a
    ``name : type`` entry; treating it as an entry makes flat-description
    checks flag valid return descriptions.  An inline role or a trailing
    period marks prose rather than a type.
    """
    m = PARAM_ENTRY_RE.match(line)
    if not m:
        return False
    typ = m.group(2)
    if typ.startswith(
        (":class:", ":data:", ":obj:", ":func:", ":meth:", ":mod:", ":attr:", ":ref:")
    ):
        return False  # a role-based type is a real entry
    return "`" in typ or typ.endswith((".", "\u3002", "\uff0e"))


def flat_description_lines(doc: str) -> list:
    """Indexes of description lines that sit at the entry indent.

    In a numpydoc section every entry (``name : type``, bare type, or
    exception name) must be followed by its description indented deeper.
    A multi-word line at the same indent as the entry is a mis-formatted
    (flat) description.
    """
    lines = doc.splitlines()
    flagged = []
    for name, hpos in section_positions(doc):
        if name not in STYLE_SECTIONS:
            continue  # prose sections (Examples, Notes, ...) use free rst
        j = hpos + 2
        while j < len(lines) and not lines[j].strip():
            j += 1
        if j >= len(lines):
            continue
        item_indent = len(lines[j]) - len(lines[j].lstrip(" \t"))
        prev_entry = False
        for k in range(j, len(lines)):
            stripped = lines[k].strip()
            indent = (len(lines[k]) - len(lines[k].lstrip(" \t"))) if stripped else None
            if not stripped:
                continue
            if (
                k + 1 < len(lines)
                and SECTION_UNDERLINE_RE.match(lines[k + 1].strip() or "")
                and (indent or 0) <= item_indent
            ):
                break
            if (indent or 0) < item_indent:
                break
            if indent == item_indent:
                if stripped.startswith(".. "):
                    break
                if (
                    stripped in SECTION_NAMES
                    or BARE_ENTRY_RE.match(stripped)
                    or (
                        PARAM_ENTRY_RE.match(stripped)
                        and not _prose_after_colon(stripped)
                    )
                ):
                    prev_entry = True
                elif prev_entry and " " in stripped:
                    flagged.append(k)
    return flagged


def check_description_indent(doc, qualname, lineno, violations):
    """Entry descriptions must be indented deeper than the entry line."""
    lines = doc.splitlines()
    for idx in flat_description_lines(doc):
        violations.append(
            {
                "line": lineno,
                "qualname": qualname,
                "type": "DESCRIPTION_BAD_INDENT",
                "message": f"description '{lines[idx].strip()[:50]}' is not "
                f"indented deeper than its entry",
            }
        )


def check_return_body_indent(doc, qualname, lineno, violations):
    """Returns/Yields descriptions must sit exactly four spaces below the header.

    When the first non-blank line under the underline sits at the same
    indent as the section header and is prose (rather than a named entry),
    napoleon treats it as a loose paragraph instead of the return
    description.  When it sits eight spaces below the header, docutils
    renders the description as an over-indented code block.  The project
    style therefore requires the body to be indented exactly one level
    (four spaces) below the header.
    """
    lines = doc.splitlines()
    for name, hpos in section_positions(doc):
        if name not in ("Returns", "Yields"):
            continue
        header_indent = len(lines[hpos]) - len(lines[hpos].lstrip(" \t"))
        expected_indent = header_indent + 4
        j = hpos + 2
        while j < len(lines) and not lines[j].strip():
            j += 1
        if j >= len(lines):
            continue
        stripped = lines[j].strip()
        if (
            j + 1 < len(lines)
            and SECTION_UNDERLINE_RE.match(lines[j + 1].strip() or "")
            and (len(lines[j]) - len(lines[j].lstrip(" \t")) <= header_indent)
        ):
            continue  # next section header: the section body is empty
        if stripped.startswith(".. "):
            continue
        body_indent = len(lines[j]) - len(lines[j].lstrip(" \t"))
        if body_indent > expected_indent:
            violations.append(
                {
                    "line": lineno,
                    "qualname": qualname,
                    "type": "RETURNS_BODY_OVER_INDENTED",
                    "message": f"'{name}' description '{stripped[:50]}' is "
                    f"indented {body_indent - header_indent} spaces below "
                    f"the section header; use exactly 4 spaces",
                }
            )
            continue
        if body_indent == expected_indent:
            continue
        if (
            (PARAM_ENTRY_RE.match(stripped) and not _prose_after_colon(stripped))
            or BARE_ENTRY_RE.match(stripped)
            or is_return_type_line(stripped)
        ):
            continue  # a legitimate named/entry line at the entry indent
        violations.append(
            {
                "line": lineno,
                "qualname": qualname,
                "type": "RETURNS_BODY_NOT_INDENTED",
                "message": f"'{name}' description '{stripped[:50]}' is not "
                f"indented below the section header",
            }
        )


def annotation_is_none(node: ast.expr | None) -> bool:
    """Return True when the return annotation is None or absent."""
    if node is None:
        return True
    if isinstance(node, ast.Constant) and node.value is None:
        return True
    if isinstance(node, ast.Name) and node.id == "None":
        return True
    return False


def function_params(node: ast.FunctionDef | ast.AsyncFunctionDef) -> list:
    """Return parameter names excluding ``self``/``cls``."""
    params = [
        a.arg
        for a in node.args.posonlyargs + node.args.args + node.args.kwonlyargs
        if a.arg not in ("self", "cls")
    ]
    if node.args.vararg:
        params.append(node.args.vararg.arg)
    if node.args.kwarg:
        params.append(node.args.kwarg.arg)
    return params


def check_raw_docstrings(source: str) -> list:
    """Flag docstrings that need an r-prefix.

    A docstring embedding example code whose string literals contain
    ``\\n`` escapes (e.g. the mol-file blocks in the chemistry examples)
    mangles the example when Python interprets the escapes: Sphinx then
    renders broken code that cannot be parsed or run. Such docstrings
    must be raw. Prose escapes like ``\\n\\n`` paragraph breaks are a
    different (acceptable) case and are not flagged.
    """
    import io
    import tokenize

    bs = chr(92)
    esc_re = re.compile(re.escape(bs) + r"[\s\S]")
    code_n_re = re.compile(re.escape(bs) + r"n[\"']")
    violations = []
    try:
        toks = list(tokenize.generate_tokens(io.StringIO(source).readline))
    except (tokenize.TokenError, IndentationError):
        return violations
    for tok in toks:
        if tok.type != tokenize.STRING:
            continue
        s = tok.string
        m = re.match(r"(?i)^([ubf]*)(\"\"\"|''')", s)
        if not m or "r" in m.group(1).lower():
            continue
        body = s[len(m.group(1)) + 3 :]
        esc = esc_re.findall(body)
        if not esc:
            continue
        code_n = len(code_n_re.findall(body))
        if code_n and code_n == len(esc):
            violations.append(
                {
                    "line": tok.start[0],
                    "qualname": "<docstring>",
                    "type": "DOCSTRING_NEEDS_RAW_PREFIX",
                    "message": "docstring embeds example code with '\\n' "
                    "escapes but is not raw; use an r-prefix or "
                    "Sphinx renders mangled code",
                }
            )
    return violations


def check_file(filepath: Path) -> list:
    """Check a single file; return a list of violation dicts."""
    try:
        source = filepath.read_text(encoding="utf-8")
        tree = ast.parse(source)
    except (SyntaxError, UnicodeDecodeError) as exc:
        # A file that cannot be parsed is a hard failure, not a skip:
        # silently returning [] would let corruption disable every check.
        return [
            {
                "line": 1,
                "qualname": "<file>",
                "type": "SYNTAX_ERROR",
                "message": f"cannot parse file: {exc}",
            }
        ]

    violations = check_raw_docstrings(source)

    local_bases = {
        node.name: [base_root_name(b) for b in node.bases]
        for node in ast.walk(tree)
        if isinstance(node, ast.ClassDef)
    }

    def check_inline_sections(doc, qualname, lineno):
        """Flag Google-style inline headers like ``Returns:``."""
        for offset, line in enumerate(doc.splitlines()):
            stripped = line.strip()
            if INLINE_SECTION_RE.match(stripped):
                name = stripped.split(":", 1)[0].strip()
                if name in ADVISORY_SECTIONS:
                    violations.append(
                        {
                            "line": lineno + offset,
                            "qualname": qualname,
                            "type": "ADVISORY_SECTION_HEADER",
                            "message": f"advisory header '{stripped[:40]}' must be "
                            f"written as a "
                            f"'.. {ADVISORY_SECTIONS[name]}::' block",
                        }
                    )
                    continue
                violations.append(
                    {
                        "line": lineno + offset,
                        "qualname": qualname,
                        "type": "INLINE_SECTION_HEADER",
                        "message": f"uses inline '{stripped[:40]}' instead of a "
                        f"numpydoc section header (bare name followed "
                        f"by a '----------' underline)",
                    }
                )

    def check_markdown_syntax(doc, qualname, lineno):
        """Reject Markdown fences and bare Markdown inline-code backticks."""
        link_pair = re.compile(r"`[^`]*<https?://[^`]*`_?")
        role_pair = re.compile(r":[\w-]+:`[^`]+`")
        code_pair = re.compile(r"``[^`]+``")
        bare_pair = re.compile(r"`([^`]+)`")
        for offset, line in enumerate(doc.splitlines()):
            stripped = line.strip()
            if stripped.startswith("```"):
                violations.append(
                    {
                        "line": lineno + offset,
                        "qualname": qualname,
                        "type": "MARKDOWN_FENCE",
                        "message": "Markdown triple-backtick fence must be "
                        "replaced by a reST code or manim directive",
                    }
                )
                continue
            if "`" not in line:
                continue
            cleaned = role_pair.sub("", line)
            cleaned = link_pair.sub("", cleaned)
            cleaned = code_pair.sub("", cleaned)
            if bare_pair.search(cleaned):
                violations.append(
                    {
                        "line": lineno + offset,
                        "qualname": qualname,
                        "type": "MARKDOWN_INLINE_CODE",
                        "message": "bare single-backtick inline code must use "
                        "double backticks ``like this``",
                    }
                )

    def check_closing_quote(node, qualname):
        """The docstring closing triple-quote must match the opening indent.

        A closing ``\"\"\"`` left flush at column 0 (typically the last line
        of a docstring that ends in a code block) renders as a stray quote
        in the source view; it must be indented to the opening quote's
        column.  Inline closings (``text.\"\"\"``) are accepted.
        """
        body = node.body
        if not body:
            return
        first = body[0]
        if not (
            isinstance(first, ast.Expr)
            and isinstance(first.value, ast.Constant)
            and isinstance(first.value.value, str)
        ):
            return
        end_ln, end_col = first.end_lineno, first.end_col_offset
        if end_ln is None or end_col is None or end_col < 3:
            return
        line = source.splitlines()[end_ln - 1]
        if line[end_col - 3 : end_col] != '"""':
            return
        before = line[: end_col - 3]
        if before.strip():
            return  # inline closing quote is the accepted style
        if len(before) != first.col_offset:
            violations.append(
                {
                    "line": node.lineno,
                    "qualname": qualname,
                    "type": "CLOSING_QUOTE_FLUSH",
                    "message": f"docstring closing triple-quote sits at column "
                    f"{len(before)} while the opening quote is at "
                    f"column {first.col_offset}; indent the closing "
                    f"quote to the opening quote's column",
                }
            )

    def check_advisory_sections(doc, qualname, lineno):
        """Advisory headers must be written as reST admonition blocks."""
        for name, idx, _ in advisory_section_positions(doc):
            directive = ADVISORY_SECTIONS[name]
            violations.append(
                {
                    "line": lineno + idx + 1,
                    "qualname": qualname,
                    "type": "ADVISORY_SECTION_HEADER",
                    "message": f"advisory section '{name}' must be written as a "
                    f"'.. {directive}::' block instead of a numpydoc "
                    f"header",
                }
            )

    def check_placeholder_example_bodies(doc, qualname, lineno):
        """Reject a bare ``pass`` statement inside an Examples section.

        ``class Demo(Base): pass`` documents nothing: it neither exercises
        the class nor produces a visible result. Examples must call the
        documented API (or a concrete implementation) instead.
        """
        lines = doc.splitlines()
        examples = None
        for idx in range(len(lines) - 1):
            if lines[idx].strip() == "Examples" and SECTION_UNDERLINE_RE.match(
                lines[idx + 1].strip() or ""
            ):
                examples = idx
                break
        if examples is None:
            return
        for idx in range(examples + 2, len(lines)):
            line = lines[idx]
            if PLACEHOLDER_PASS_RE.match(line):
                violations.append(
                    {
                        "line": lineno + idx,
                        "qualname": qualname,
                        "type": "PLACEHOLDER_EXAMPLE_PASS",
                        "message": "Examples contain a bare 'pass' statement; "
                        "replace the skeleton with real calls that demonstrate "
                        "the documented class",
                    }
                )
                return

    def check_examples_is_last(doc, qualname, lineno):
        """``Examples`` must be the last section of the docstring."""
        lines = doc.splitlines()
        examples = None
        examples_indent = 0
        for idx, line in enumerate(lines):
            stripped = line.strip()
            if (
                stripped == "Examples"
                and idx + 1 < len(lines)
                and SECTION_UNDERLINE_RE.match(lines[idx + 1])
            ):
                examples = idx
                examples_indent = len(line) - len(line.lstrip(" \t"))
                break
        if examples is None:
            return
        for idx in range(examples + 2, len(lines)):
            stripped = lines[idx].strip()
            if not stripped:
                continue
            indent = len(lines[idx]) - len(lines[idx].lstrip(" \t"))
            is_admonition = indent <= examples_indent and ADMONITION_RE.match(stripped)
            is_section = idx + 1 < len(lines) and SECTION_UNDERLINE_RE.match(
                lines[idx + 1]
            )
            if not (is_admonition or is_section):
                continue
            violations.append(
                {
                    "line": lineno + idx + 1,
                    "qualname": qualname,
                    "type": "EXAMPLES_NOT_LAST",
                    "message": f"'{stripped.split('::')[0]}' follows 'Examples'; "
                    f"'Examples' must be the last section (place "
                    f"'.. note::'/'.. seealso::' blocks before it)",
                }
            )
            return

    module_doc = ast.get_docstring(tree)
    if module_doc:
        check_inline_sections(module_doc, "<module>", 1)
        check_description_style(module_doc, "<module>", 1, violations)
        check_description_indent(module_doc, "<module>", 1, violations)
        check_return_body_indent(module_doc, "<module>", 1, violations)
        check_summary_period(module_doc, "<module>", 1, violations)
        check_terminal_punctuation(module_doc, "<module>", 1, violations)
        check_section_spacing(module_doc, "<module>", 1, violations)
        check_advisory_sections(module_doc, "<module>", 1)
        check_examples_is_last(module_doc, "<module>", 1)
        check_placeholder_example_bodies(module_doc, "<module>", 1)

    def visit_body(body, prefix, in_class):
        for node in body:
            if isinstance(node, ast.ClassDef):
                check_class(node, prefix)
                visit_body(node.body, f"{prefix}{node.name}.", True)
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if in_class:
                    check_function(node, prefix, is_method=True)
                elif not prefix:
                    check_function(node, "", is_method=False)

    def check_function(node, prefix, is_method):
        name = node.name
        doc = ast.get_docstring(node)
        if doc is None:
            return  # missing docstrings are enforced by validate_docstrings.py
        qualname = f"{prefix}{name}"
        check_markdown_syntax(doc, qualname, node.lineno)
        check_inline_sections(doc, qualname, node.lineno)
        check_description_style(doc, qualname, node.lineno, violations)
        check_description_indent(doc, qualname, node.lineno, violations)
        check_return_body_indent(doc, qualname, node.lineno, violations)
        check_summary_period(doc, qualname, node.lineno, violations)
        check_summary_quality(doc, qualname, node.lineno, violations)
        check_placeholder_docstrings(doc, qualname, node.lineno, violations)
        check_terminal_punctuation(doc, qualname, node.lineno, violations)
        check_section_spacing(doc, qualname, node.lineno, violations)
        check_no_manual_types(doc, qualname, node.lineno, violations)
        check_return_type_lines(doc, qualname, node.lineno, violations)
        check_property_return_wrap(doc, qualname, node.lineno, node, violations)
        check_return_literals(
            doc, qualname, node.lineno, annotation_is_none(node.returns), violations
        )
        check_closing_quote(node, qualname)
        secs = section_names(doc)
        params = function_params(node)
        # __init__ parameters are documented in the class docstring instead;
        # that convention is enforced by validate_param_docs.py.
        if name != "__init__" and params:
            if "Parameters" not in secs:
                violations.append(
                    {
                        "line": node.lineno,
                        "qualname": qualname,
                        "type": "MISSING_PARAMETERS_SECTION",
                        "message": "has parameters but no numpydoc 'Parameters' section",
                    }
                )
            else:
                documented = documented_params(doc)
                for param in params:
                    if node.args.vararg and param == node.args.vararg.arg:
                        continue  # bare *args is conventionally undocumented
                    if param not in documented:
                        violations.append(
                            {
                                "line": node.lineno,
                                "qualname": qualname,
                                "type": "MISSING_PARAM_ENTRY",
                                "message": f"parameter '{param}' not documented "
                                f"in 'Parameters' section",
                            }
                        )
        if (
            not annotation_is_none(node.returns)
            and "Returns" not in secs
            and "Yields" not in secs
        ):
            violations.append(
                {
                    "line": node.lineno,
                    "qualname": qualname,
                    "type": "MISSING_RETURNS_SECTION",
                    "message": "has a non-None return annotation but no "
                    "'Returns'/'Yields' section",
                }
            )
        # Functions without a return annotation may still describe their
        # return value somewhere in the docstring. When such a return
        # description appears after the summary line and no numpydoc
        # Returns/Yields section exists, the description must be moved
        # into a proper Returns section (the summary line itself is
        # allowed to open with "Returns a ..." / "Return a ...").
        if "Returns" not in secs and "Yields" not in secs and "Receives" not in secs:
            doc_lines = doc.strip().split("\n")
            for i, ln in enumerate(doc_lines[1:], start=1):
                if re.search(r"\bReturns? (a|an|the)\b", ln, re.I):
                    violations.append(
                        {
                            "line": node.lineno + i,
                            "qualname": qualname,
                            "type": "RETURNS_DESCRIPTION_OUTSIDE_SECTION",
                            "message": "describes its return value in the docstring "
                            "body but has no 'Returns'/'Yields' section",
                        }
                    )
                    break
        check_section_order(doc, qualname, node.lineno)
        check_advisory_sections(doc, qualname, node.lineno)
        check_examples_is_last(doc, qualname, node.lineno)
        check_placeholder_example_bodies(doc, qualname, node.lineno)
        check_manim_examples_in_examples(doc, qualname, node.lineno)
        if function_yields(node) and "Yields" not in secs:
            violations.append(
                {
                    "line": node.lineno,
                    "qualname": qualname,
                    "type": "MISSING_YIELDS_SECTION",
                    "message": "is a generator but has no 'Yields' section",
                }
            )
        # __init__ raises are documented in the class docstring instead,
        # consistent with the parameter documentation convention.
        raised = [] if name == "__init__" else raised_exceptions(node)
        if raised:
            if "Raises" not in secs:
                violations.append(
                    {
                        "line": node.lineno,
                        "qualname": qualname,
                        "type": "MISSING_RAISES_SECTION",
                        "message": f"raises {', '.join(raised)} but has no "
                        f"'Raises' section",
                    }
                )
            else:
                body = raises_section_body(doc)
                # Normalize so that `raise key_error` (a caught KeyError)
                # matches a documented ``KeyError`` entry.
                norm_body = body.lower().replace("_", "")
                for exc in raised:
                    if exc.lower().replace("_", "") not in norm_body:
                        violations.append(
                            {
                                "line": node.lineno,
                                "qualname": qualname,
                                "type": "MISSING_RAISE_ENTRY",
                                "message": f"raised exception '{exc}' not mentioned "
                                f"in 'Raises' section",
                            }
                        )

    def check_section_order(doc, qualname, lineno):
        """Numpydoc sections must appear in the canonical order."""
        names = [n for n, _ in section_positions(doc) if n in SECTION_ORDER]
        ranks = [SECTION_ORDER[n] for n in names]
        for i in range(len(ranks) - 1):
            if ranks[i] > ranks[i + 1]:
                violations.append(
                    {
                        "line": lineno,
                        "qualname": qualname,
                        "type": "SECTION_ORDER_WRONG",
                        "message": f"sections out of order: '{names[i]}' must not "
                        f"follow '{names[i + 1]}'",
                    }
                )
                return

    def check_manim_examples_in_examples(doc, qualname, lineno):
        """A '.. manim::' block must sit under an 'Examples' header.

        When the docstring has no numpydoc section at all, a leading
        '.. manim::' block would otherwise go undetected (napoleon treats
        it as summary text), so it is flagged too."""
        lines = doc.splitlines()
        examples = None
        for i in range(len(lines) - 1):
            stripped = lines[i].strip()
            if stripped == "Examples" and SECTION_UNDERLINE_RE.match(
                lines[i + 1].strip() or ""
            ):
                examples = i
                break
        for i, line in enumerate(lines):
            if line.strip().startswith(".. manim::"):
                if examples is None or i < examples:
                    violations.append(
                        {
                            "line": lineno,
                            "qualname": qualname,
                            "type": "MANIM_BLOCK_OUTSIDE_EXAMPLES",
                            "message": "'.. manim::' block without a preceding "
                            "'Examples' section header",
                        }
                    )
                    return

    def check_class(node, prefix):
        doc = ast.get_docstring(node) or ""
        qualname = f"{prefix}{node.name}"
        check_markdown_syntax(doc, qualname, node.lineno)
        check_manim_examples_in_examples(doc, qualname, node.lineno)
        check_section_order(doc, qualname, node.lineno)
        check_advisory_sections(doc, qualname, node.lineno)
        check_examples_is_last(doc, qualname, node.lineno)
        check_placeholder_example_bodies(doc, qualname, node.lineno)
        check_inline_sections(doc, qualname, node.lineno)
        check_description_style(doc, qualname, node.lineno, violations)
        check_description_indent(doc, qualname, node.lineno, violations)
        check_return_body_indent(doc, qualname, node.lineno, violations)
        check_summary_period(doc, qualname, node.lineno, violations)
        check_summary_quality(doc, qualname, node.lineno, violations)
        check_placeholder_docstrings(doc, qualname, node.lineno, violations)
        check_terminal_punctuation(doc, qualname, node.lineno, violations)
        check_section_spacing(doc, qualname, node.lineno, violations)
        check_no_manual_types(doc, qualname, node.lineno, violations)
        check_return_type_lines(doc, qualname, node.lineno, violations)
        check_closing_quote(node, qualname)
        structural = structural_class(node, local_bases)
        if (
            not node.name.startswith("_")
            and not structural
            and "Examples" not in section_names(doc)
        ):
            violations.append(
                {
                    "line": node.lineno,
                    "qualname": qualname,
                    "type": "MISSING_EXAMPLES_SECTION",
                    "message": "public class without an 'Examples' section",
                }
            )
        if (
            node.name.startswith("_")
            or structural
            or not is_mobject_class(node, local_bases)
            or MANIM_DIRECTIVE_RE.search(doc)
            or "Examples" not in section_names(doc)
        ):
            return
        violations.append(
            {
                "line": node.lineno,
                "qualname": qualname,
                "type": "MISSING_MANIM_EXAMPLE",
                "message": "public class example must be a '.. manim::' scene; "
                "every class is required to demonstrate itself through Manim",
            }
        )

    visit_body(tree.body, "", False)
    return violations


def iter_py_files():
    """Yield all Python files under manim_extensions, skipping caches."""
    for path in sorted(SRC.rglob("*.py")):
        if "__pycache__" in path.parts:
            continue
        yield path


def main() -> int:
    """Main validation function."""
    parser = argparse.ArgumentParser(
        description="Validate numpydoc sections and manim examples."
    )
    args = parser.parse_args()

    all_violations = {}

    for filepath in iter_py_files():
        violations = check_file(filepath)
        if violations:
            all_violations[filepath] = violations

    total = sum(len(v) for v in all_violations.values())
    if total:
        print(f"FAIL  doc-sections  {total} issue(s)\n")
        for filepath, violations in sorted(all_violations.items()):
            rel = filepath.relative_to(ROOT).as_posix()
            for v in violations:
                print(
                    f"  {rel}:{v['line']}  missing-section: {v['qualname']}: {v['message']}"
                )
        print(f"\nTotal: {total} issue(s)")
        return 1

    print("PASS  doc-sections")
    return 0


if __name__ == "__main__":
    sys.exit(main())
