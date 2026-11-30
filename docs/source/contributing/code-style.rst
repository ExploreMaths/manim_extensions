.. SPDX-FileCopyrightText: 2026 ExploreMaths
.. SPDX-License-Identifier: MIT

==========
Code style
==========

The tree is formatted with Black and type-checked convention by convention;
most rules below name the checker that rejects a departure, and the
review-only rules are listed at the end of the page.

Formatting and line length
--------------------------

* Follow **PEP 8**. Code is formatted with **Black** (line length **88**), configured under ``[tool.black]`` in ``pyproject.toml``.
* **The whole tree is Black-clean and CI enforces it.** The vendored modules were reformatted together with everything else, so ``manim_extensions``, ``tests``, ``scripts``, ``workflow`` and ``docs`` are checked as a whole by the ``black`` job in ``validate.yml``. Do not add ``# fmt: off`` to keep an upstream file byte-identical — a vendored module reformatted here is accepted, and a later upstream merge is resolved by re-running Black on the merged file rather than by preserving its original spacing.
* **Enable the pre-commit hook once per clone** so Black runs on staged files and the result lands in the same commit, with no follow-up "style" commit:

  .. code-block:: bash

      git config core.hooksPath .githooks

  The hook needs Black on your interpreter (``python3 -m pip install black``); without it the hook warns and lets the commit through, and CI still catches the file. ``git commit --no-verify`` bypasses the hook for one commit.
* flake8 runs as two CI jobs: ``flake8-unused-imports`` fails on ``F401``, and ``flake8-syntax`` fails on ``E9,F63,F7,F82`` (syntax / undefined names) with ``--max-line-length=127``. A local ``flake8 manim_extensions`` also prints the complexity advisory; complexity is not a CI gate.

Language
--------

* **Text is English.** The public reference, code comments, docstrings, log
  messages and documentation prose must not contain Chinese characters.
  Deliberate Chinese sample data, such as
  :class:`~manim_extensions.mobjects.ChineseMathTex` examples, is listed in
  the checker's allowlist.  ``validate-english-text`` scans every text file
  in the tree, including tests, scripts, workflow files, docs and
  configuration, and runs as part of the ``static`` check group.

Type annotations
----------------

* **Every function and method parameter must have a type annotation**, except ``self``, ``cls``, ``*args``, and ``**kwargs``.
* **Keep the existing** ``from __future__ import annotations`` **imports.** They are intentional: annotations stay unevaluated at runtime and Sphinx resolves them when it renders the reference pages.
* **A class that refers to itself writes the whole annotation as a quoted class name.** Use the class name, not ``typing.Self``: ``def clone(self) -> "Table"``, ``def add_atoms(self, atoms: "MCAtom | list[MCAtom]") -> "list[MCAtom]"``, and class attributes such as ``extreme_left: "WrappedTree | None"``. The string may contain the complete annotation expression, including unions, built-in generics such as ``list[MCAtom]``, and ``None``.
* Quoted annotations are accepted generally: ``scripts/check_type_annotations.py`` only verifies that every parameter has an annotation. It does not reject string annotations and does not check the return annotation. ``Literal["a", "b"]`` payloads are string values, not annotations, and are allowed.
* **A parameter or return value that only accepts a closed set of string values must be annotated with** ``typing.Literal[...]``, not ``str``. A closed set means the implementation branches on the value (``if x == "up"``, a dispatch dict keyed by it) or the docstring enumerates every accepted spelling. Import ``Literal`` from ``typing`` and keep it inline at the signature when it fits within 88 columns; when it does not, or the same set is repeated across several signatures, define one module-level alias and reuse it. A ``Literal`` set must match the runtime validation exactly — adding an accepted value means updating the annotation, the docstring, and the ``Literal`` in the same commit.

  .. code-block:: python

      def get_face(self, face: Literal["U", "D", "F", "B", "L", "R"]) -> np.ndarray: ...
      def create_decision_tree(self, traversal_order: Literal["bfs", "level", "best"] = "bfs") -> None: ...

  Values that are genuinely open-ended stay ``str``: file paths, labels and titles, TeX payloads, colour hex strings, and free-form identifiers. Existing ``str`` annotations for closed sets are technical debt; fix them when you touch that signature rather than rewriting a whole module in one pass.
* Return annotations are strongly encouraged where practical. A CI check (``scripts/check_return_annotations.py``) runs as a signal for functions that return a value without an annotation — add one when it points you there, and the maintainer will help refine imperfect annotations. **A class method that returns an instance of its own class writes the class name as a quoted annotation** (``-> "Table"``, ``-> "list[MCAtom]"``), not ``Self``. The project does not use ``typing.Self`` in annotations.
* **Functions with no return value must not write a** ``-> None`` return annotation and must not add a ``Returns`` docstring section. ``sphinx-autodoc-typehints`` renders a redundant ``RETURN TYPE: None`` whenever a signature ends in ``-> None``; omitting the annotation suppresses it.
* A non-``None`` return annotation requires a ``Returns`` (or ``Yields``) docstring section (see the Docstrings section below).
* ``mypy --strict`` is configured in ``pyproject.toml`` for local type checking,
  but it is **not currently enforced in CI**, and the codebase does not pass
  it (mostly ``type-arg`` / ``no-untyped-def`` noise in vendored modules). Run
  it locally as advisory only.

Deprecated APIs
---------------

**Do not use deprecated APIs, whether they come from** ``typing``, another
standard-library module, or this project's own public surface. Deprecations
often still import, so tests alone will not catch them; the
``validate-deprecations`` check runs in the ``static`` group and rejects them
at the AST level.

The checker does not keep a list of deprecated names. It discovers them from
runtime metadata: PEP 585 aliases are identified from their origin and
parameter count, standard-library objects from ``__deprecated__``, private
``_Deprecated*`` wrappers and import-time ``DeprecationWarning`` messages, and
project APIs from the package's ``@deprecated`` decorators. Tests are exempt
from the project-symbol rule because they exercise the deprecation itself.

* Built-in generics replace the capitalised container aliases:
  ``list[T]``, ``dict[K, V]``, ``set[T]``, ``tuple[T, ...]``, ``type[T]``,
  and ``frozenset[T]``.
* ``collections.abc`` replaces the abstract aliases:
  ``collections.abc.Callable``, ``Sequence``, ``Iterable``, ``Iterator``,
  ``Generator``, ``Mapping``, and the rest.
* ``collections.deque[T]``, ``collections.defaultdict[K, V]``,
  ``collections.Counter[T]``, and ``re.Pattern[str]`` replace their
  ``typing`` counterparts.
* Modern ``typing`` names remain valid: ``Any``, ``Literal``, ``Protocol``,
  ``TypedDict``, ``TypeVar``, ``ParamSpec``, ``TYPE_CHECKING``, ``cast``,
  and ``overload``. ``Optional`` and ``Union`` are not deprecated, but new
  code should prefer ``X | None`` and ``X | Y``.
* The checker scans the package, tests, scripts, workflow tools, and Sphinx
  extensions. Comments and docstrings may still discuss the old names.

Imports
-------

Two hard rules, both enforced by dedicated checkers:

1. **No star imports from** ``manim`` outside ``__init__.py``. ``from manim import *`` (and ``from manim.<sub> import *``) is only allowed in ``__init__.py`` files that re-export names. Everywhere else use explicit imports:

   .. code-block:: python

       from manim import Circle, FadeIn, VGroup   # ✓
       from manim import *                         # ✗ (only in __init__.py)

Run ``python workflow/check_redundant_imports.py --fix`` to convert existing star imports automatically.

2. **In-package imports must be relative.** Any import that targets a module inside ``manim_extensions`` must use relative import syntax. This includes vendored subpackages that still import under their upstream names (``manim_chemistry``, ``manim_ml``, ``manim_pymunk``, ``manim_arabic``).

   .. code-block:: python

       from ..utils.deprecation import deprecated   # ✓
       from manim_extensions.utils.deprecation import deprecated  # ✗

Run ``python workflow/check_relative_imports.py --fix`` to convert automatically (some plain ``import`` statements need manual review).

* flake8 also checks for **unused imports** (``F401``) in CI.

Naming
------

* Modules: ``snake_case``.
* Classes: ``PascalCase`` — start with an uppercase letter and contain no
  underscores (``^[A-Z][A-Za-z0-9]*$``).
* Functions and methods: lowercase ``snake_case`` (``^_*[a-z][a-z0-9_]*$``).
  A private name may start with underscores; every other character is
  lowercase or a digit, with underscores between words.
* Variables: ``snake_case``; constants: ``UPPER_SNAKE_CASE``.
* These rules apply to **every** package file, including vendored
  subpackages. There are no upstream-name exemptions:
  ``workflow/validate_naming.py`` checks the whole
  ``manim_extensions`` tree in the ``validate-naming`` CI job.

Docstrings
----------

Docstrings use the **numpydoc** style. The project enforces this with several AST-based validators, so the rules below are not optional.

Module docstrings
~~~~~~~~~~~~~~~~~

Every ``.py`` file must have a module docstring immediately after any SPDX license header (and before any import). The docstring must open with ``"""`` or ``r"""``. A module docstring **describes only**: do not put rendered examples, ``.. manim::`` / ``.. code-block::`` directives, doctest prompts, or code snippets in it. Those belong on the reference page, which already carries a Usage section. ``validate_docstrings.py`` rejects them as ``module-example``.

Raw docstrings and backslashes
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

A docstring containing a backslash must be a **raw** literal (``r"""``), with the backslash written once. That covers LaTeX inside ``:math:`` terms and reST escapes such as the plural trick described in the cross-reference rules:

.. code-block:: python

    r"""Break-even investment: :math:`(\delta + n + g) \cdot k`"""

In a non-raw literal Python either warns about an invalid escape (``\d`` in 3.12) or needs every backslash doubled, and the two are easy to mix up. When converting an existing docstring to raw, collapse each doubled backslash to a single one in the same edit — a leftover pair renders as two literal characters. Module, class, method and function docstrings all follow this rule, and ``validate_docstrings.py`` rejects a docstring that contains a backslash without the ``r`` prefix (``non-raw-docstring``).

Required docstrings
~~~~~~~~~~~~~~~~~~~

Every **public** function, method, and class must have a docstring. ``__init__`` is the opposite case: it must have **no** docstring at all (its parameters and behaviour are documented on the class, see below), and ``validate_docstrings.py`` rejects one. The following dunder methods are exempt: ``__repr__``, ``__str__``, ``__len__``, ``__getitem__``, ``__setitem__``, ``__call__``, ``__eq__``, ``__hash__``, ``__enter__``, ``__exit__``, and the rest of the standard dunder set. Inner functions like ``wrapper`` are also exempt.

numpydoc section format
~~~~~~~~~~~~~~~~~~~~~~~

Sections use a bare header line followed by a ``----------`` underline. **Google-style inline headers like** ``Args:`` or ``Returns:`` are rejected — use ``Parameters`` and ``Returns`` instead.

Spacing is enforced too: a section header must be **separated from the preceding paragraph by a blank line**, and the entry list must **directly follow the underline** (a blank line between the underline and the first entry is rejected). A header that is flush against the summary is absorbed into the summary paragraph by napoleon, and sphinx-autodoc-typehints then injects ``:type:`` lines into that paragraph so docutils renders raw reST text in the reference pages. ``validate_doc_sections.py`` rejects both mistakes (``SECTION_MISSING_BLANK_BEFORE``, ``SECTION_BLANK_AFTER_UNDERLINE``).

.. code-block:: python

    def scale(self, factor: float, about_point: np.ndarray | None = None) -> "Mobject":
        """Scale the mobject by *factor*.
    
        Parameters
        ----------
        factor
            The scaling factor.
        about_point
            The point to scale about. If ``None``, the origin is used.
    
        Returns
        -------
            The scaled mobject.
    
        Raises
        ------
        ValueError
            If *factor* is zero.
    
        Examples
        --------
        .. manim:: Scale
            :save_last_frame:
    
            from manim import *

   class Scale(Scene):
                def construct(self):
                    ...
        """

Required sections
~~~~~~~~~~~~~~~~~

.. list-table::
   :header-rows: 1

   * - Condition
     - Required section
   * - Function/method has parameters (except bare ``*args``)
     - ``Parameters``
   * - Return annotation is not ``None``
     - ``Returns`` or ``Yields``
   * - Function is a generator (``yield``)
     - ``Yields``
   * - Function raises an exception directly
     - ``Raises``

Every parameter listed in the signature must have a corresponding entry in the ``Parameters`` section.

``__init__`` parameters go in the **class** docstring
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Constructor parameters are documented in the **class** docstring, **not** in ``__init__`` — and ``__init__`` must not carry a docstring of its own, not even a one-line summary. A constructor description belongs in the class summary that follows the first line of the class docstring. This is enforced by ``validate_param_docs.py`` (parameters) and ``validate_docstrings.py`` (no ``__init__`` docstring).

.. code-block:: python

    class Circle(VGroup):
        """A circle mobject.
    
        Parameters
        ----------
        radius
            The radius of the circle.
        color
            The stroke color.
        """
    
        def __init__(self, radius: float = 1.0, color: str = WHITE):
            """Create a circle."""
            ...

Section order
~~~~~~~~~~~~~

When multiple sections are present they must follow numpydoc's canonical order:

``Parameters`` → ``Other Parameters`` → ``Attributes`` / ``Methods`` → ``Returns`` / ``Yields`` / ``Receives`` → ``Raises`` → ``Warns`` → ``References`` → ``Examples``

Advisory blocks use admonitions, not sections
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

``Note`` / ``Notes``, ``See Also``, ``Warning`` / ``Warnings``, ``Tip`` / ``Tips``, ``Important``, ``Caution``, and ``Danger`` must **not** be written as numpydoc section headers. Write them as reST admonition blocks — ``.. note::``, ``.. seealso::``, ``.. warning::``, ``.. tip::``, ``.. important::``, ``.. caution::``, ``.. danger::`` — and place them **before** ``Examples``:

.. code-block:: python

    .. note::
    
        The compensation is exact for flat content lying in the plane of the camera.

``Examples`` must be the last section
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

``Examples`` is always the final section of a docstring. No numpydoc section header and no top-level admonition block may follow it; advisory blocks belong before ``Examples``. ``validate_doc_sections.py`` rejects both mistakes (``ADVISORY_SECTION_HEADER``, ``EXAMPLES_NOT_LAST``).

Types come from the signature, not the docstring
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

``sphinx-autodoc-typehints`` (with ``autodoc_typehints = "description"``) injects every parameter, attribute and return type from the code signature into the rendered reference page. Docstrings must **not** hand-write a type anywhere — neither in ``Parameters`` nor in ``Returns``/``Yields``. A handwritten type would render twice (once handwritten, once injected) and, worse, drift out of sync with the signature (e.g. a stale ``Any`` left behind after an annotation was tightened). Write plain ``name`` entries in ``Parameters`` and a bare description under ``Returns``:

.. code-block:: python

    Parameters
    ----------
    factor
        The scaling factor.

.. code-block:: python

    Returns
    -------
        The scaled mobject.

For ``Returns``, put the description **indented one level deeper** than the ``Returns`` header (the same ``+4``-style indent used for parameter descriptions). The indented description is required so napoleon parses it as the return description rather than absorbing it into the header.

This is enforced by ``validate_doc_sections.py`` (``MANUAL_TYPE_ANNOTATION``).

Docstring closing triple-quote indentation
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The closing ``"""`` of a docstring must be **indented to the same level as the opening triple-quote** (i.e. the indentation of the docstring body). A closing quote left flush at column 0 — typically the last line of a docstring that ends in a code block — is a defect. This is enforced by ``validate_doc_sections.py``.

Entry description style
~~~~~~~~~~~~~~~~~~~~~~~

* Parameter / return / raises / attribute entry **descriptions must start with a capital letter and end with a period** (or ``?``, ``!``). Descriptions that start with inline literals, cross-reference roles, or type placeholders are exempt from the capital-letter rule.
* Descriptions must be **indented deeper** than their entry line (``name : type``). Flat descriptions at the same indentation break napoleon's parsing.

Terminal punctuation
~~~~~~~~~~~~~~~~~~~~

* The **summary line** (first paragraph) must end with terminal punctuation (``.``, ``?``, ``!``, or equivalent).
* The **last content line** of the docstring must end with terminal punctuation. URLs, formula lines, doctest prompts (``>>>``, ``...``), and ``TODO`` placeholders are exempt.

No default-value descriptions in docstrings
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Do not describe parameter/attribute **default values** in the docstring. Default values already appear in the rendered signature (injected by ``sphinx-autodoc-typehints``), so any repetition such as ``Defaults to X``, ``by default X``, ``(default X)``, ``defaults to X``, ``Default is X``, ``By default X``, or ``(the default)`` is redundant and must be omitted. Write plain descriptions that state what the parameter *means*, not what it defaults to. (Ordinary uses of the word "default" that are not default-value descriptions — e.g. "the default colour", "reset to its default appearance", "the default DVI path", :func:`~manim_extensions.meshes.params.get_param_or_default` — are fine to keep.)

Raw docstrings for example code
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

If a docstring embeds example code whose string literals contain ``\n`` escapes (e.g. MOL/SDF file blocks), the docstring **must** use an ``r"""`` raw prefix. Without it, Python interprets the escapes and Sphinx renders mangled, unrunnable code.

Property ``Returns`` descriptions stay on one line
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The ``Returns`` description of a ``@property`` must fit on a **single line**. Napoleon splits a nameless Returns section into one entry per line for properties, so a wrapped description renders as a bullet list of fragments (``... opposite vertices A, B and`` / ``C.``) instead of one sentence. Shorten the wording rather than wrapping it. Plain methods may wrap; ``workflow/validate_doc_sections.py`` rejects only the property case (``WRAPPED_PROPERTY_RETURNS``).

Interactive examples use ``.. nbcell::``, not doctest prompts
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

An interactive example (code the reader is meant to run and see output for) must be written as a ``.. nbcell::`` block — the notebook-style cell directive — **not** as ``>>>`` / ``...`` doctest prompts. ``nbcell`` renders ``In [n]:`` / ``Out[n]:`` prompts with input/output areas styled by ``nbcell.css``, keeps an optional ``:output:`` verbatim, and works both in ``.rst`` files and inside docstrings. ``>>>`` prompts in a docstring render as a plain code block, which the docs treat as a defect (no cell chrome, no output area).

Mobject subclasses need a ``.. manim::`` example
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Every class that subclasses a Manim mobject (:class:`~manim.mobject.mobject.Mobject`, :class:`~manim.mobject.types.vectorized_mobject.VMobject`, :class:`~manim.mobject.types.vectorized_mobject.VGroup`, :class:`~manim.mobject.geometry.line.Line`, :class:`~manim.mobject.geometry.arc.Circle`, :class:`~manim.mobject.text.text_mobject.Text`, ...) must include a ``.. manim::`` example block in its **class docstring**. Pure ``Enum``/``ABC`` classes and non-mobject helpers are exempt.

``.. manim::`` blocks must live under ``Examples``
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Any ``.. manim::`` block must appear under a numpydoc ``Examples`` section header. A manim block in the summary or in another section is rejected.

Rules reviewed rather than automated
------------------------------------

Two conventions above are checked by a human at review time, not by CI:
the ``Literal[...]`` closed-set rule and the "interactive examples use
``.. nbcell::``, not ``>>>``" rule. Naming is enforced by
``workflow/validate_naming.py``. Every other rule in this page names the job
or script that fails on a violation, and the full list of jobs is in
:ref:`validation-checklist`.
