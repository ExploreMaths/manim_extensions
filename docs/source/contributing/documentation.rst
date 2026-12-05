.. SPDX-FileCopyrightText: 2026 ExploreMaths
.. SPDX-License-Identifier: MIT

=============
Documentation
=============

Reference pages under ``docs/source/reference/`` are generated from docstrings,
so most of the writing happens in Python rather than in ``.rst`` files. The
conventions below apply to both places.

Building the documentation
--------------------------

Install the documentation extra and build with the bundled Makefile:

.. code-block:: bash

    pip install -e ".[docs]"
    cd docs
    make html          # macOS / Linux; use make.bat html on Windows

The generated site lands in ``docs/build/html``. A first build imports every
module through autodoc and renders the examples that are not present in the
CI media cache, so expect it to take a while; later builds only redo what
changed.

RST Formatting
--------------

RST is used both in ``.rst`` files under ``docs/source/`` and inside Python docstrings. The ``validate_rst.py`` checker enforces three things:

It also parses every file and docstring with docutils and reports whatever docutils
calls malformed. The one exemption is inline markup: a bare ``**kwargs`` or ``*args``
parameter name reads as an unclosed emphasis to docutils but is correct numpydoc, so
those lines pass while a genuinely unbalanced ``**bold`` is still reported.

Blank lines before block elements
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Every block-level element (bullet list, enumeration, directive, line block, field list, transition, table) must be separated from the preceding paragraph by a **blank line**. Without it, docutils silently renders the list as prose.

Indentation
~~~~~~~~~~~

* Normal directive body (``note``, ``warning``, ``admonition``, ...): **+3** spaces relative to the directive.
* Code-producing directives (``code-block``, ``raw``, ``math``): first body line **+4**; subsequent lines are code and not checked.
* Manim-like directives (``manim``, ``nbcell``): first body line **+3**.
* Literal block after ``::``: first line **+4**.
* List-item continuation: aligned with the text after the marker.
* Definition-list descriptions (numpydoc ``name : type`` descriptions): **+4**.

A reST sample is reST. A ``.. code-block:: rst`` body is dedented and checked as a
document of its own — lists, options and nested directives all have to line up with
the rules above. Inside a sample written in another language (a docstring example
containing ``.. manim::``, say) only the directive lines are checked, since the rest
is code in that language. An example that teaches +4 where the rule is +3 is a defect
even though the page renders.

For intentional non-standard layouts (ASCII art, etc.) put a
``.. rst-check: skip-indent`` comment directive immediately before the block. It
is a comment, not a directive option, so the block still builds; there is no
``:skip-indent:`` option and adding one makes docutils reject the directive.

Trailing whitespace
~~~~~~~~~~~~~~~~~~~

No line may end in spaces or tabs. Hard line breaks in RST use ``|`` or a backslash, never trailing spaces, so every occurrence is removable; inside an indented block the stray spaces also hide blank lines that are easy to mis-edit.

Manim Examples (``.. manim::``)
-------------------------------

**Renderable examples MUST use** ``.. manim::`` **.** A standalone example —
any snippet that defines a scene, or that could be dropped into one and
rendered by itself — belongs in a ``.. manim::`` block, never in
``.. code-block:: python``. This covers the opening example of every
``Usage`` section and the examples in a guide.

Code blocks are reserved for snippets that cannot be rendered on their own:
pure imports, data records, parser calls, namespace maps, decorators and
other non-visual API surfaces. A short fragment inside a longer walkthrough
may also stay a code block when it continues the scene defined by the
preceding example; the walkthrough as a whole must still open with a
renderable example. Examples that need the OpenGL renderer are supported:
add ``:renderer: opengl`` to the ``.. manim::`` block. The media-render
workflow runs Manim inside ``xvfb-run``, so OpenGL examples render without a
physical display; a local build that renders an uncached OpenGL example also
needs an X server (``xvfb-run`` on Linux). Only examples that cannot be
rendered by either pipeline stay code blocks, and the prose must say why.

The ``.. manim::`` directive renders a live example in the docs. Every example **MUST** start with an explicit ``from manim import *``; the directive does not inject imports, and ``validate_manim_directives.py`` fails the build when the line is missing.

``:renderer:`` accepts ``cairo`` (the default) and ``opengl``. Use OpenGL
only when the mobjects or scene require it, and keep the example renderable
with ``:save_last_frame:`` where possible so the docs cache carries a still
image instead of a video.

Every public function whose return annotation is visual — a mobject,
animation, scene, or a collection of them — **MUST** have an ``Examples``
section with at least one ``.. manim::`` directive. A method may rely on the
example in its enclosing class, since that example normally exercises the
method. ``validate-example-coverage`` enforces this rule in the ``static``
group; new visual functions cannot land without a rendered example.

The manim-directive checker also enforces the ``:save_last_frame:`` usage rules:

.. list-table::
   :header-rows: 1

   * - Scene type
     - Rule
   * - **Static** (no ``self.play``, ``self.animate``, etc.)
     - **MUST** have ``:save_last_frame:``
   * - **Animated** (has ``self.play`` / ``self.animate``)
     - **MUST NOT** have ``:save_last_frame:``
   * - Static with ``:save_last_frame:``
     - Must **not** use ``self.wait()`` (redundant)

Animated examples that are **not** seamless loops **MUST** end their
``construct`` method with ``self.wait()`` or a longer wait, so the final
frame stays on screen for at least one second.  A seamless loop is exempt:
mark it with a ``# loops seamlessly`` comment in the example code (the gear
and fade-out loops do this), or add ``:save_as_gif:`` to the directive.
``workflow/validate_manim_directives.py`` fails the package group with
``animated-missing-final-wait`` or ``animated-short-final-wait`` when either
rule is broken.

Gallery sections
~~~~~~~~~~~~~~~~

Section index pages such as ``docs/source/examples/index.rst`` **MUST NOT**
contain hand-written headings for individual examples. Add the ``:section:``
option to the ``.. manim::`` block instead; the directive then emits a section
named after the scene, so every example appears in the right-hand
``On this page`` sidebar and links straight to its block. Keep the
admonition caption as well: it gives each example a visible block title and
anchor, while the section heading supplies the sidebar entry.

.. code-block:: rst

   .. manim:: BooleanOperations
      :save_last_frame:
      :section:

      from manim import *

Do not add ``.. _example-*:`` labels or titles above the directive: the scene
name is the single source of truth, and changing the class name updates the
sidebar automatically.

Sample files read by an example
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Every executable example that reads a file — both ``.. manim::`` and ``.. nbcell::`` — **MUST** declare it with the ``:files:`` option and use the bare file name in the code:

.. code-block:: rst

   .. manim:: MoleculeScene
      :files: morphine_2d.mol

      from manim import *

   molecule = MMoleculeObject.molecule_from_file("morphine_2d.mol")

.. code-block:: rst

   .. nbcell::
      :files: acetone_2d.mol

      molecule = GraphMolecule.molecule_from_file("acetone_2d.mol")

Rules:

* File names are resolved inside the repository's ``examples/`` tree and copied into the example's working directory, so the code only needs the bare name. Each file is listed as a card under the block, and its contents take part in the media cache hash — editing a sample file re-renders the example.
* Never build a path in example code: no ``"examples/..."``, ``"../examples/..."``, ``"_static/..."`` and no ``Path(__file__)``. Those break as soon as the working directory changes.
* Files the example writes itself (``to_csv``, ``imsave``, ``savefig``, ``open(..., "w")``) are generated at run time, need no ``:files:`` entry and are not sample files.
* Keep new samples inside ``examples/``; the download card links to the file on the ``main`` branch.
* ``workflow/validate_example_files.py`` enforces all of the above in CI and reports ``missing-files``, ``path-instead-of-files``, ``undeclared-file`` and ``unknown-asset``.

Example layout
~~~~~~~~~~~~~~

``check_example_layout.py`` runs every example with ``skip_animations=True`` and checks:

* **OUT_OF_FRAME**: content must not extend beyond the frame by more than 5% of the frame size on any side.
* **TOO_SMALL**: content must cover at least 25% of the frame in both dimensions.

Exceptions for intentional cases can be added to ``workflow/example_layout_exemptions.json``.

Code spacing
~~~~~~~~~~~~

Example code follows the visual rhythm of Manim's own examples (for instance,
the official ``BooleanOperations`` example): one compact block of imports, the
scene class immediately below it, and blank lines inside ``construct`` only
where a new stage begins.

.. code-block:: python

   from manim import *
   from manim_extensions import ThreeDVector

   class ThreeDVectorOverview(ThreeDScene):
       def construct(self):
           self.set_camera_orientation(phi=65 * DEGREES, theta=-50 * DEGREES)
           axes = ThreeDAxes()
           self.add(axes)

           v1 = ThreeDVector([2, 1, 1.5], color=PURE_YELLOW)
           v2 = ThreeDVector([-1, 2, 2], color=RED)
           self.add(v1, v2)

Rules:

* Imports form a single block. Do **not** put blank lines between ``import``
  or ``from ... import ...`` statements, including lines inside a
  parenthesised import.
* Use exactly **one** blank line between the last top-level statement (the
  import block, or a top-level ``config`` assignment) and the ``class`` line.
  Elsewhere at top level, never use more than one blank line.
* No blank line between ``class ...`` and ``def construct`` when ``construct``
  is the first class member.
* Inside ``construct``, a blank line is a stage separator, not a per-statement
  separator. Use one only when the next line starts a comment, or after a
  ``self.play`` / ``self.wait`` / ``self.add`` / ``self.remove`` call before a
  new group of objects or animations. Do not put a blank line between every
  assignment, between tightly coupled calls such as ``self.play(...)`` and
  ``self.wait()``, or directly after ``def construct``.
* Keep at most one consecutive blank line.

``workflow/validate_example_spacing.py`` enforces this layout for every
``.. manim::`` block in CI (``validate-example-spacing``).

Example names
~~~~~~~~~~~~~

Name every example scene after what it shows, following Manim's own examples
such as ``BooleanOperations`` and ``SquareToCircle``. The class name is the
caption readers see, so it should identify the object or action in the video,
not its role in the documentation.

* Do **not** use an ``Example`` or ``DocExample`` suffix. Prefer
  :class:`~manim_extensions.nerdfont.icons.NerdFontIcon`, ``CubeState`` or
  ``MArrayUsage`` over ``NerdfontIconExample``, ``StateExample`` or
  ``MainScene``.
* Avoid generic names such as ``Scene``, ``Simple``, ``Basic`` or ``Main``;
  include the subject instead: ``InteractiveHTMLScene``, ``WeightedLineBasic``
  or ``NeuralNetworkForwardPass``.
* The name in ``.. manim::`` must exactly match the class defined in the
  block. Renaming one without the other leaves the directive pointing at a
  missing scene.
* Use PascalCase, with acronyms kept together: ``SVGAnimationUsage``,
  ``MArrayUsage``, ``RGBImageToConvolution``.

``workflow/validate_example_names.py`` enforces the suffix, PascalCase and
directive/class match in CI (``validate-example-names``).

Cross-References
----------------

Docstrings and ``.rst`` files use Sphinx cross-reference roles to link to other APIs. The conventions below are advisory except where they name a checker: the tilde rules and intersphinx mappings are enforced by ``validate_intersphinx.py``, and short, ambiguous or unlinked names by ``validate_refs.py``. The rest are cleaned up by the maintainers on merge.

* **Module-prefixed targets use a leading** ``~``. Every cross-reference to a fully-qualified object — whether in this project (``manim``, ``manim_extensions``) or a third-party API (``scipy``, ``numpy``, ``pymunk``, ``sklearn``, ...) — is written with a leading ``~`` so Sphinx shows only the last component while the link stays fully qualified:

  .. code-block:: rst

      :meth:`~manim.mobject.mobject.Mobject.scale`
      :class:`~manim_extensions.table.table.Table`

Short targets such as ``__mob_index`` or the short name ``scale`` are best
avoided (``validate_refs.py`` flags them).

* **Point the role at the module that defines the object.** ``validate_refs.py``
  imports the longest importable module prefix and then requires the next name
  to exist there, so a class that moved to another module fails the check
  instead of rendering as an unlinked code span in the published docs. Given
  :class:`~manim_extensions.geometry.PerpendicularLine` in
  :mod:`~manim_extensions.geometry`, write
  :class:`~manim_extensions.geometry.PerpendicularLine`, not
  ``~manim_extensions.mobjects.PerpendicularLine``. The one exception is
  history: an entry in ``changelog.rst`` that names a class which no longer
  exists anywhere should keep the old name as inline code rather than as a
  role, because the entry describes the past, not the current API.

* **Module names in prose are cross-references.** Write
  :mod:`~manim_extensions.chemistry` rather than ``chemistry``; an explicit
  role keeps the link independent of the auto-linker's ambiguity rules. The
  same applies to module names that collide with a same-named submodule
  (:mod:`~manim_extensions.compass`, :mod:`~manim_extensions.mindmap`,
  :mod:`~manim_extensions.table`, :mod:`~manim_extensions.tikz`,
  :mod:`~manim_extensions.weighted_line`): point
  the role at the top-level module.

* **Python builtins are written bare.** A single-identifier target with no module prefix (e.g. the builtin exception ``NotImplementedError``) gets no ``~``: it has no prefix to abbreviate, and the python intersphinx inventory registers builtins by their bare name, so a ``~`` in front of the target resolves to nothing. Write the role without the tilde instead. The ``validate_intersphinx.py`` checker enforces both tilde rules in CI (``validate-intersphinx``).

* **API names should be cross-references, not inline code.** Back-ticked names that look like APIs (e.g. ``add_row``) are better written as proper roles. Built-in types (``int``, ``str``, ``list``, ...) and common exceptions are exempt.

* **Broken references should be avoided.** A ``~package.module.Class.attr`` target whose module cannot be imported or whose class does not exist fails the check — prefer double-checking the target resolves.

* **External-library references need an intersphinx mapping.** A ``scipy.spatial.Voronoi``-style reference to a third-party package only becomes a link when that package is registered in ``intersphinx_mapping`` in ``docs/source/conf.py``. A reference to an unmapped external package renders as plain text with no link — a silent defect. When you reference an API from an external library that is not yet mapped, add it to ``intersphinx_mapping`` (base URL of the library's docs; ``None`` lets Sphinx auto-detect ``objects.inv``). The ``validate_intersphinx.py`` checker (enforced in CI as ``validate-intersphinx``) reports any explicit reference whose top-level package is neither part of this project, a mapped intersphinx library, nor a Python standard-library module.

  Currently mapped external libraries: ``python``, ``numpy``, ``manim``, ``pillow``, ``pymunk``, ``scikit-learn``, ``scipy``, ``segno``, ``typing_extensions``. Note the ``scikit-learn`` mapping key corresponds to the ``sklearn`` import name.

* **Ambiguous names shouldn't appear bare.** If a back-ticked name matches several project classes (e.g. the class *Gear* exists both as :class:`~manim_extensions.gearbox.gear_mobjects.gear_mobject.Gear` and :class:`~manim_extensions.pymunk.custom_mobjects.gear.Gear`), the docs extension cannot auto-link it — it stays a plain code span and the reader cannot tell which object is meant. Where convenient, disambiguate by writing an explicit role with the full module path:

  .. code-block:: rst

      :class:`~manim_extensions.gearbox.gear_mobjects.gear_mobject.Gear`

  ``validate_refs.py`` reports bare back-ticked ambiguous class names. Same-name classes *are* allowed in the codebase; references to them just need to be explicit, and the maintainers will fix any that slip through.

* **Classes mentioned in prose are cross-references.** A class name written as a plain word (including its plural, e.g. ``MCAtoms``) leaves the reader with no link. Write it as a ``:class:`` role instead:

  .. code-block:: rst

      :class:`~manim_extensions.chemistry.manim_chemistry_molecule.mc_atom.MCAtom`

  ``validate_refs.py`` reports these as ``unlinked-class``. Every spelling counts, including names that are also ordinary English words. Code samples, directives, section titles, doctests and back-ticked inline code are skipped, since those are code or already handled by the inline-code check. A plural noun puts an escaped space between the role and the ``s``, since a closing backtick may not be followed directly by a letter:

  .. code-block:: rst

      :class:`~manim_extensions.rubikscube.cubie.Cubie`\ s

  The escaped space disappears when rendered, so the page reads *Cubies* with the link on *Cubie*. In a docstring the containing literal must be raw (``r"""``) so Python keeps the backslash, and converting one means collapsing any doubled backslash to a single one.

  When the word really is an ordinary English word and not the class (``Array of shape (4, 3)``, a ``Source:`` citation, ``Ground-truth``), say so with a comment instead of forcing a link. The comment accepts a comma-separated list, and it covers **only the paragraph that follows it** — every other paragraph in the same file still needs a real cross-reference:

  .. code-block:: rst

      .. unlinked-class-ok Array, Arrays

      Arrays of shape (4, 3) hold the control points.

  A page where every mention of a word is the plain noun can opt out of the whole file by adding the ``-file`` suffix to the marker (same comma-separated list, see the code block above). The same two lines work inside a docstring; in a ``.py`` file the ``#`` comment form with the same list is the equivalent file-wide marker.

You can run ``python workflow/fix_refs.py`` to auto-fix fixable issues if you like.

API Documentation Coverage
--------------------------

Every **public** name (class, function, constant) exported by the package must appear in the documentation under ``docs/source/reference/``. This is enforced by ``validate_api_coverage.py``.

Every public class and function must have a docstring. Every public module-level constant and all-uppercase class constant must carry a ``#:`` description immediately above its assignment; a bare string literal after the assignment is invisible to autodoc and is **not** accepted. These rules are enforced by ``validate_docstrings.py`` and ``validate_constant_docstrings.py``.

Module pages render their description with ``.. automodule::``. The autodoc skip handler in ``docs/source/conf.py`` drops every module-level member, so the page shows only the module docstring; classes, functions, constants and type aliases belong to the member pages and ``autoall`` sections. Do not add ``:members:``, ``:undoc-members:`` or ``:private-members:`` to an ``automodule`` block: ``validate_rst.py`` rejects those options.

The docs use a custom ``.. autoall::`` directive that automatically expands into autodoc directives for all public names of a module. When adding a new public module or name, make sure it is reachable from an ``autoall`` block (or an explicit ``autoclass`` / ``autofunction`` / ``autodata``).

A public type alias is not a constant.  Document it on the page of the module that defines it, in a ``Type Aliases`` section with ``:types: typealias``; ``autoall`` emits a ``py:type`` entry whose target signatures can link to:

.. code-block:: rst

    Type Aliases
    ------------

    .. autoall:: manim_extensions.three_d.core
       :types: typealias

Do not add a recursive type-alias block to a package landing page.  Aliases belong to their defining module page, next to that module's classes, functions and constants; imported re-exports are skipped so the page keeps one canonical target.  A ``#:`` comment immediately above the assignment becomes its description, matching module-level constants.

Every class gets **exactly one page of its own**: one ``.. autoclass::`` block in a single ``<module>.<ClassName>.rst`` file, listed from the module page's ``Classes`` ``autosummary`` table and hidden ``toctree``.  A module or package page must never contain an inline ``.. autoclass::`` block or an ``.. autoall::`` block with ``:types: class``; either one would document the class on the module page as well.  A page must never document more than one class.  ``validate_rst.py`` rejects module pages with inline class blocks and any page containing multiple classes.

After adding new public names, refresh the coverage snapshot:

.. code-block:: bash

    python workflow/validate_api_coverage.py --write-snapshot

The public-name rules:

* A module defines ``__all__`` → those are the public names.
* No ``__all__`` → names defined at module level (not imported) that do not start with ``_``.

Docstring Formatting
--------------------

``validate_doc_sections.py`` enforces the paragraph and section layout:

* The summary and every numpydoc section are separated from the next section by **exactly one blank line**. Two blank lines before ``Returns``, ``Parameters`` or any other header are rejected.
* A section header starts at the docstring margin, exactly like the summary; an indented header is rejected because docutils treats it as a nested section title.
* A section header is followed immediately by its ``----------`` underline and its first entry; a blank line between the underline and the first entry is rejected.
* The body of ``Returns`` and ``Yields`` is indented exactly **four spaces** below the header. An eight-space description is rejected because docutils would render it as an over-indented code block.
* A ``Returns`` section documents a value. Functions that only perform side effects are annotated ``-> None`` and do not carry a ``Returns`` section.

``scripts/check_return_annotations.py`` enforces return annotations: a function with a value-returning ``return`` must declare one, and a bare ``-> Any`` is always rejected. Use the concrete type, or ``-> None`` for a side-effect-only function.

Explicit ``Any`` is also checked by ``workflow/check_explicit_any.py``, which runs ``mypy --disallow-any-explicit``. There is no baseline: prefer a concrete type, ``TypedDict`` with ``Unpack`` for bounded keyword sets, or ``ParamSpec`` for decorators and pass-through callables. Keep ``Any`` only where the type system cannot express the value, and justify it on the same line:

.. code-block:: bash

    python workflow/check_explicit_any.py

An accepted exception uses ``# explicit-any-ok: <reason>`` on the annotated line. A finding without that marker fails the type job.
