.. SPDX-FileCopyrightText: 2026 ExploreMaths
.. SPDX-License-Identifier: MIT

Changelog
=========

v1.0.7 :bdg-success-line:`Latest`
-----------------------------------------

Added (26)
~~~~~~~~~~

* Module docstrings now describe only; ``validate-docstrings`` rejects
  ``.. manim::`` / ``.. code-block::`` blocks, doctest prompts and code
  snippets inside them. ``radar`` and the neural-network module moved their
  usage examples to the reference pages.
* Every reference page renders its module description with
  ``automodule``; the autodoc skip handler drops module-level members so the
  page no longer repeats classes, functions and constants owned by member
  pages and ``autoall`` sections. ``validate-rst`` fails if an ``automodule``
  block asks for members.
* Module and class constants now require a ``#:`` description immediately
  above the assignment; trailing string literals are no longer accepted
  because autodoc cannot render them. All existing constants were converted.
* Type aliases are documented on the module page that defines them
  (``radar.chart``, ``three_d.core``, ``meshes.types``, ...), not on the
  package landing page. Package landing pages no longer use a recursive
  ``:types: typealias`` block, so aliases such as ``RadarInput`` appear once
  on the page that owns them. ``meshes.types`` gains its own module page.
* Every class now owns exactly one reference page. Module pages list classes
  in ``autosummary`` and link to a single-class page through a hidden
  ``toctree``; inline ``autoclass`` blocks and ``autoall :types: class``
  blocks are gone, and ``validate-rst`` now rejects both, along with any page
  that documents more than one class. The FontAwesome
  :class:`~manim_extensions.fontawesome.BrandEnum`,
  :class:`~manim_extensions.fontawesome.RegularEnum` and
  :class:`~manim_extensions.fontawesome.SolidEnum` classes
  and :class:`~manim_extensions.qr_codes.qr.QRCode` gained their own pages.
* Re-exported package constants keep a documented ``#:`` binding at the
  package root, so the landing page shows a readable description instead of
  an empty ``<dd>`` or the built-in ``dict()`` docstring.
* Radar module docstrings no longer carry ``New in 0.1.1`` notes. Both
  ``manim-radar --version`` and the ``manim-rubikscube`` banner report the
  installed Manim Extensions version and label it explicitly.
* ``validate-manim-directives`` now rejects an animated ``.. manim::``
  example that does not end with ``self.wait()`` or longer. Seamless loops
  stay exempt: mark the code with ``# loops seamlessly`` or use
  ``:save_as_gif:``. All existing examples were updated, including the
  gear rotations and fade-out loops.
* ``workflow/validate_deprecations.py`` and the ``validate-deprecations``
  static check reject deprecated APIs across the package, tests, scripts,
  workflow tools and Sphinx extensions. Deprecations are discovered from
  runtime metadata rather than a hard-coded name list: PEP 585-deprecated
  aliases such as ``typing.List``, ``typing.Dict`` and ``typing.Callable``
  are recognised from their origin and parameter count; deprecated
  standard-library symbols are recognised from ``__deprecated__``,
  ``_Deprecated*`` wrappers and import-time ``DeprecationWarning`` messages;
  and project APIs are recognised from the package's ``@deprecated``
  decorators. ``Optional`` and ``Union`` remain legal, while new code prefers
  ``X | None`` and ``X | Y``.
* ``.. manim::`` accepts ``:renderer: opengl``. The media-render workflow
  runs Manim under ``xvfb-run``, and the OpenGL media cache key is
  renderer-specific, so OpenGL examples coexist with Cairo examples without
  colliding in the docs cache.
  :class:`~manim_extensions.chemistry.threeD.utils.OpenGLSphere` gains a
  rendered 3-D preview as the first OpenGL example in the pipeline.
* ``validate-example-coverage`` requires every public function returning a
  visual mobject, animation, scene, or collection of them to document an
  ``Examples`` section with a ``.. manim::`` block. Methods may use the
  example in their class. All existing visual functions now satisfy the rule,
  so the check runs in the ``static`` group without a baseline file.
* ``validate-types`` runs ``mypy`` in strict mode over the whole package,
  including every vendored module.
* ``workflow/validate_english_text.py`` replaces the docstring-only CJK
  check.  It scans every text file in the repository, including tests,
  scripts, workflow files, docs and configuration, and rejects Chinese text
  in Python comments and docstrings as well as the comment syntaxes used by
  RST, Markdown, TOML, YAML, shell, TeX, CSS and JavaScript.  Deliberate
  Chinese content in string literals (for example :class:`~manim_extensions.mobjects.ChineseMathTex`
  examples) remains allowed.
* ``workflow/validate_naming.py`` and the ``validate-naming`` CI job enforce
  PascalCase class names without underscores and lowercase ``snake_case``
  function and method names across the entire package, including vendored
  subpackages.
* ``.. manim::`` and ``.. nbcell::`` examples declare the files they read
  with ``:files:``: the names resolve inside ``examples/``, are copied into
  the example's working directory, and render as download cards (below the
  code for Manim, between the input and output cells for nbcell). The file
  contents join the media cache hash, so editing a sample re-renders its
  example.
* ``workflow/validate_example_files.py`` and its ``validate-example-files``
  CI job reject an example that reads a file without declaring it, builds a
  path instead of a bare name, or names a file missing from ``examples/``.
* ``flake8-syntax`` runs ``E9,F63,F7,F82`` in CI, so syntax errors and
  undefined names fail the build as the contributor guide promises.
* ``workflow/validate_example_spacing.py`` and its
  ``validate-example-spacing`` CI job enforce the example layout: imports
  stay together, exactly one blank line separates them from the scene class,
  ``class`` and ``def construct`` are adjacent, and blank lines inside
  ``construct`` are reserved for stage changes.
* ``workflow/validate_example_names.py`` and its ``validate-example-names``
  CI job reject ``Example``/``DocExample`` suffixes, non-PascalCase names,
  and a ``.. manim::`` name that does not match the class in its block.
* Every public class now carries a ``.. manim::`` example, not only
  subclasses of ``Mobject``.  Data-only classes, enums, protocols, CLI
  helpers and OpenGL-only types render an API card in a Manim scene and
  keep their concrete usage below it; ``validate-doc-sections`` rejects any
  public class whose ``Examples`` section has no Manim block, and rejects a
  bare ``pass`` statement inside an example body so skeleton subclasses
  cannot stand in for a real demonstration.
* The Manim documentation supplement now has separate ``Constants`` and
  ``Classes`` index pages instead of two sibling sections in one document.
  ``Classes`` keeps its own ``_AnimationBuilder`` entry and hidden toctree.
* :class:`~manim_extensions.charts.PieChart` and
  :class:`~manim_extensions.charts.PieChartSector` render proportional data as
  labelled annular sectors, migrated from `ManimExtra
  <https://github.com/Merzlikin-Matvey/ManimExtra>`_ under the MIT licence.
  Labels are pushed clear of the ring using their own bounding boxes, and
  :data:`~manim_extensions.charts.DEFAULT_PIE_COLORS` supplies the default
  palette.
* The ``geometry`` module adds measurement subclasses that wrap Manim's
  built-in mobjects: :class:`~manim_extensions.geometry.GeoLine`,
  :class:`~manim_extensions.geometry.GeoCircle`,
  :class:`~manim_extensions.geometry.GeoEllipse`,
  :class:`~manim_extensions.geometry.GeoArc`,
  :class:`~manim_extensions.geometry.GeoSector`,
  :class:`~manim_extensions.geometry.GeoAnnulus`,
  :class:`~manim_extensions.geometry.GeoAnnularSector`,
  :class:`~manim_extensions.geometry.GeoPolygon`,
  :class:`~manim_extensions.geometry.GeoTriangle`,
  :class:`~manim_extensions.geometry.GeoRegularPolygon`,
  :class:`~manim_extensions.geometry.GeoRectangle`,
  :class:`~manim_extensions.geometry.GeoSquare` and
  :class:`~manim_extensions.geometry.GeoAngle`. They keep the original
  constructors and expose read-only measurements together with construction
  mobjects such as perpendiculars, medians, bisectors, altitudes, the
  circumcircle and the incircle.
* Every top-level package reference page now carries an inheritance diagram
  over its public classes. A generator maintains the blocks and registers a
  ``validate-inheritance-diagrams`` check that fails when a page drifts out of
  sync with the source tree.
* The test suite now reaches 100% statement coverage across 22,738
  statements, and the coverage badges report the exact total (the CI floor
  remains 90%). Edge-case tests were consolidated into named modules such as
  ``tests/test_edge_case_branches.py`` and the ``test_hard_branch_*`` files;
  no ``roundX`` filenames remain.
* ``workflow/validate_pragma_reasons.py`` and a new ``static`` check require
  every ``# pragma: no cover`` to carry a ``- <reason>`` suffix, and the
  contributor guide documents the rule.

Changed (38)
~~~~~~~~~~~~
* :func:`~manim_extensions.geometry.get_vmobject_intersections` spells out the
  former ``vmobject_int``; the abbreviated name is gone rather than kept as
  an alias.
* :class:`~manim_extensions.geometry.PerpendicularLine` and
  :class:`~manim_extensions.geometry.PerpendicularSign` moved from
  ``mobjects`` to the ``geometry`` module; the sign's two legs are chained
  end to start so a stroke animation draws them continuously.
* ``validate-api-coverage`` now recognises re-exported objects by identity
  instead of by name. A constant documented once under its defining module is
  no longer reported as undocumented at the package root that re-exports it,
  so the chemistry ``MC_ELEMENT_DICT`` entry renders on the ``mc_element``
  page only rather than three times on the package landing page.

* Docstring formatting is stricter. The summary and every numpydoc section
  now need exactly one blank line before the next section, and a
  ``Returns``/``Yields`` body must be indented exactly four spaces below its
  header. Bare ``-> Any`` return annotations are rejected: side-effect-only
  functions use ``-> None`` and no ``Returns`` section, while value-returning
  functions declare a concrete type. This removed every placeholder
  ``Returns`` block and replaced every bare ``Any`` return annotation.

* Type checking now includes ``mypy --disallow-any-explicit`` through
  ``workflow/check_explicit_any.py``. There is no baseline file: every
  explicit ``Any`` annotation or cast must be justified on its own line with
  ``# explicit-any-ok: <reason>``. Unexcused occurrences fail the type job,
  and the repository currently has none.

* Font Awesome enum members whose names collide with Python builtins now use
  a trailing underscore: :attr:`~manim_extensions.fontawesome.SolidEnum.list_`,
  ``map_``, ``filter_``, ``print_``, ``copyright_`` and
  :attr:`~manim_extensions.fontawesome.RegularEnum.map_`,
  ``copyright_``.  The old names are not kept as compatibility aliases;
  use ``solid.list_``, ``regular.map_`` and the matching new member names.
  ``list_icons()`` also returns the new names.  This removes the ambiguous
  Sphinx target that made ``list`` in a type alias link to the icon constant.
* The QR code factory is now the :class:`~manim_extensions.qr_codes.qr.QRCode`
  mobject class.  The refactored version no longer exposes a separate
  ``qr_code`` function or compatibility alias.  Each instance is a
  :class:`~manim.mobject.types.vectorized_mobject.VGroup` that directly
  contains the finder-pattern group, the data-module group and the optional
  centre icon.  The parameter list and defaults are unchanged; extra keyword
  arguments are now forwarded to the underlying ``VGroup`` instead of being
  ignored.  The doc examples now instantiate the class.
* Nine visual helper factories are now mobject or animation classes:
  :class:`~manim_extensions.algorithm.utils.debug.ParagraphLineIndices`
  (:class:`~manim.mobject.types.vectorized_mobject.VGroup`),
  :class:`~manim_extensions.chemistry.future_classes.future_classes.DuplicatedAlongLine`,
  :class:`~manim_extensions.chemistry.future_classes.future_classes.ScatteredCopies`
  and :class:`~manim_extensions.chemistry.future_classes.future_classes.ConcatenatedMobjects`
  (also :class:`~manim.mobject.types.vectorized_mobject.VGroup`),
  :class:`~manim_extensions.machine_learning.diffusion.mcmc.SampleDistributionImage`
  and :class:`~manim_extensions.machine_learning.utils.mobjects.plotting.MatplotlibFigureImage`
  (:class:`~manim.mobject.types.image_mobject.ImageMobject`),
  :class:`~manim_extensions.machine_learning.neural_network.animations.dropout.PostDropoutAnimation`
  (:class:`~manim.animation.composition.AnimationGroup`),
  :class:`~manim_extensions.meshes.delaunay.delaunay_criterion.CircumCircle`
  (:class:`~manim.mobject.geometry.arc.Circle`) and
  :class:`~manim_extensions.compass.utils.geometry_method.ArcFromCenter`
  (:class:`~manim.mobject.geometry.arc.Arc`).  The old function names are not
  kept as compatibility aliases.
  :class:`~manim_extensions.meshes.delaunay.delaunay_criterion.CircumCircle`
  keeps its default ``stroke_width=2``, and
  :class:`~manim_extensions.compass.utils.geometry_method.ArcFromCenter`
  keeps ``PURE_YELLOW`` as its
  default colour.
* The deterministic finite automaton class is now
  :class:`~manim_extensions.automata.mobjects.manim_deterministic_finite_state_automaton.ManimDeterministicFiniteAutomaton`.
  The previous ``ManimdeterministicFiniteAutomaton`` spelling was an upstream
  typo and is no longer exported; no compatibility alias is provided.
* The six three-dimensional surface factories
  (``gaussian_surface_scene`` and the other ``*_surface_scene`` helpers)
  are removed.  Each surface scene is now configured directly:
  ``GaussianSurfaceScene(pace="fast")`` for an instance, or
  ``class Demo(GaussianSurfaceScene, pace="fast")`` when subclassing.
  The configuration dataclasses remain available for the ``config``
  argument and for ``style``.
* Reference pages no longer contain empty ``Internal API`` sections.  Public
  helpers that previously appeared there are documented beside their normal
  ``Classes``, ``Functions`` and ``Constants`` sections; private
  implementation names are no longer part of the public API coverage score.
* Type annotations keep ``from __future__ import annotations`` and spell
  class self-references as quoted class names (``"Table"``,
  ``"MCAtom | list[MCAtom]"``); ``typing.Self`` is no longer used.
  ``scripts/check_type_annotations.py`` now checks only that every parameter
  has an annotation, instead of rejecting quoted annotations.
* Documentation builds now run Sphinx on GitHub: the Docs cache workflow
  publishes rendered examples to ``rtd-cache``, builds the HTML and pushes it
  to ``rtd-html``, and Read the Docs only copies that output. The contributor
  guide describes the split and the updated validation jobs.
* The Docs cache workflow no longer sets a shorter timeout for the example
  render job; it uses GitHub's default 360-minute job limit, so a cold rebuild
  can repopulate a stale media cache.
* The docs build no longer auto-links inline code just because its text
  exactly matches a project class name. Plain code spans stay plain; an
  explicit ``:class:`` role is required when a link is intended, so names
  used as ordinary prose no longer acquire unwanted links.
* The ``Vendored Packages`` page now gives each package its own heading,
  followed by a linked upstream repository, sync point, status and one
  bullet per local patch — instead of a five-column table whose long patch
  column was hard to scan. The vendored-status cache parser reads the same
  heading-based list.
* Reorganised the contributor guide into topic pages under
  ``docs/source/contributing/`` — development, code style, documentation,
  testing and licensing, all written in reStructuredText. ``CONTRIBUTING.md``
  is now only a pointer to the hosted guide.
* All ``.. manim::`` examples now follow one code-spacing convention: imports
  are contiguous, the scene class follows one blank line, ``class`` and
  ``def construct`` are adjacent, and blank lines inside ``construct`` mark
  stage changes instead of separating every statement.
* Every documentation example class now has a descriptive name without an
  ``Example`` suffix (``BooleanOperations``-style), and generic names such as
  ``BasicScene``, ``MainScene`` and ``MyQrCodeScene`` were replaced with
  names that describe the scene.
* The SVG animations page renders its usage example with ``.. manim::``
  instead of showing it as a plain code block.
* The chemistry reference page renders its 2-D molecule examples from the
  bundled sample ``.mol`` files, which are now shipped in ``examples/``.
* Every documentation example reads its sample files through ``:files:`` and
  a bare file name; the video example's ``3Blue1Brown.mp4`` moved to
  ``examples/videos/`` for the same reason.
* The contributor guide now matches the jobs in ``validate.yml``: the
  validation checklist covers every job, the coverage floor reads 90%, the
  test matrix is 3.11-3.15, and naming is documented as enforced by
  ``validate-naming`` while ``Literal`` sets and the nbcell rule remain
  review-only.
* Documentation examples print structured parser and coordinate results with
  ``pprint``, so nested dictionaries and lists wrap onto readable lines
  instead of one long line.
* Module references across the changelog and reference pages now use
  explicit ``:mod:`` roles instead of relying on the auto-linker, so they
  stay linked when a module name also names a submodule.
* ``validate.yml`` now runs its 22 checks in five dependency-based jobs
  (static, package, layout, lint and audit), so one job installs the
  environment once for every check that needs it. ``workflow/run_checks.py``
  is the local entry point, and the new ``validate_extras.py`` check rejects
  empty extras or an ``all`` extra that misses a module extra.
* ``workflow/run_checks.py`` now accepts ``--root``, ``--package``,
  ``--package-dir``, ``--docs`` and ``--examples``, or reads the same values
  from ``[tool.manim-doc-checks]`` in the target ``pyproject.toml``.  A
  repository can therefore vendor ``workflow/`` and ``scripts/`` and run the
  checks against its own package and documentation tree without installing a
  separate distribution.
* The whole package, vendored modules included, now passes
  ``mypy --strict``: the baseline of **3,875 errors across 198 of 295 files**
  is down to **0 errors in 295 files**.  ``follow_imports = "silent"`` and the
  four-path ``files`` allowlist are gone; ``files = ["manim_extensions"]``
  makes ``python -m mypy`` check every module, and the ``validate-types`` CI
  job installs the optional extras on Python 3.12 so missing packages cannot
  masquerade as type errors.
* The baseline was dominated by ``arg-type`` (979), ``no-untyped-def`` (676),
  ``assignment`` (396), ``type-arg`` (363), ``union-attr`` (352),
  ``attr-defined`` (326), ``override`` (131), ``operator`` (103),
  ``no-any-return`` (98) and ``return-value`` (89).  The largest package
  shares were ``machine_learning`` (764), ``chemistry`` (729), ``pymunk``
  (408), ``mindmap`` (297), ``three_d`` (246), ``data_structures`` (201),
  ``automata`` (198) and ``meshes`` (161).
* Every public and private callable now carries parameter and return
  annotations, and bare containers were replaced by their concrete forms:
  ``list``/``dict``/``tuple``/``Sequence``/``Callable`` gained type
  parameters, Cairo contexts became ``cairo.Context[Any]``, and the parsers
  share ``dict[int, dict[str, Any]]`` plus the ``ParsedData`` alias instead
  of unparameterised payloads.
* Manim's dynamic mobject attributes are typed at their source.  Properties
  that ``Mobject`` used to expose through ``__getattr__`` as ``MethodType`` are declared
  in the class body (``subscript``, ``node_style``, ``center``), while
  ``.animate`` builders are narrowed with ``cast(Animation, ...)``.  Vector
  attributes such as ``Point3D``, ``Vector3D`` and ``VectorND`` are no longer
  inferred as plain arrays.
* Overrides now match their supertypes without changing runtime behaviour:
  vector parameters use the ``*Like`` aliases, ``move_to`` overrides accept
  ``aligned_edge`` and ``coor_mask``, and deliberately different signatures
  (``apply_function``, :meth:`~manim_extensions.machine_learning.utils.mobjects.list_group.ListGroup.add`/``remove``, the table and row
  ``__getitem__`` overloads) carry narrow ``# type: ignore[override]``
  comments with the list semantics kept intact.
* Optional values are narrowed at the point of use instead of being forced
  into non-optional attributes: geometry and animation targets are declared
  ``VGroup | None``/``Mobject | None`` and checked before use, ``hasattr``
  lookups are followed by ``cast``, and constructor ``**kwargs`` dictionaries
  use ``dict[str, Any]`` rather than ``dict[str, object]``.
* NumPy boundaries were made explicit.  Point-like arguments are passed as
  ``np.array(...)``, arrays returned from Manim helpers are cast to their
  geometry aliases, ``np.ndarray`` index maps use ``dtype=object``, and
  NumPy slices are normalised with ``np.asarray(..., dtype=int)``.
* Dependencies without stubs are isolated: ``scikit-learn`` and
  ``manimpango`` imports use ``# type: ignore[import-untyped]``, the docutils
  Sphinx directive uses a module-level ``# mypy: disable-error-code``
  pragma, and the machine-learning configuration uses a single assignment
  ignore rather than a package-wide suppression.
* Vendored re-exports are explicit.  Star-import packages now re-export with
  ``Name as Name``, ``chemistry`` imports its 118 element symbols from
  ``element.element``, and the ``manim_chemistry_molecule`` package advertises
  :class:`~manim_extensions.chemistry.manim_chemistry_molecule.mc_element.MCElement` and ``MC_ELEMENT_DICT`` in ``__all__``, so ``test_imports``
  sees every advertised name.
* The strict pass also uncovered and fixed real runtime defects:
  ``basic_mesh.add_face`` now returns the ``(face, new_edges)`` pair its
  callers unpack, :meth:`~manim_extensions.chemistry.twoD.atom.MAtomObject.bonds_fulfilled` compares against the minimum
  bond count instead of looking up the atom in it, :class:`~manim_extensions.chemistry.manim_chemistry_molecule.mc_molecule.MCMolecule` no longer
  calls ``copy`` on a ``dict_values`` view, :class:`~manim_extensions.algorithm.array.Array` slices return node
  objects again, and ``manim.utils.polylabel.Polygon`` receives its points as separate arguments.
* Coverage work removed branches that could not be reached:
  ``cad_drawing_utils.dimensions`` lost a redundant stroke-width fallback and
  ``doc_directive`` an unreachable ``elif``/``raise`` pair. Remaining
  defensive branches are annotated with a justified coverage pragma, such as
  the gearbox least-squares fallback.

Removed (2)
~~~~~~~~~~~

* Dropped ``MathTexLine``, ``MathTexBrace`` and ``MathTexDoublearrow``. Each
  only wrapped a primitive (``Line``, ``Brace``, ``DoubleArrow``) in a
  ``VGroup`` next to ``formula.next_to(primitive, direction)``; write that
  with ``VGroup`` and ``next_to`` directly instead. The inconsistently
  spelled ``MathTexDoublearrow`` name disappears with them.
* Removed the 14 empty per-module extras
  (:mod:`~manim_extensions.algorithm`, :mod:`~manim_extensions.arabic`,
  :mod:`~manim_extensions.circuit`, :mod:`~manim_extensions.compass`,
  :mod:`~manim_extensions.data_structures`, :mod:`~manim_extensions.economics`,
  :mod:`~manim_extensions.fontawesome`, :mod:`~manim_extensions.gearbox`,
  :mod:`~manim_extensions.mindmap`, :mod:`~manim_extensions.mobject_svg`,
  :mod:`~manim_extensions.sequence_diagram`, :mod:`~manim_extensions.table`,
  :mod:`~manim_extensions.tikz`, :mod:`~manim_extensions.weighted_line`). Those
  modules need no third-party packages and install with the base package;
  ``all`` now lists only extras that declare dependencies, and the
  installation page documents the reduced set.

Fixed (23)
~~~~~~~~~~

* The docs renderer now fails a static example whose PNG is a single flat
  background instead of caching or publishing a black frame.  Six animated
  surface configuration examples no longer request ``:save_last_frame:``
  because their outro fades every object, and the ``WireScene`` example
  draws its loop face-on so the wire is visible.
* Dropout animations no longer insert an empty nested ``AnimationGroup``
  into the succession when every node in a layer is dropped, so the
  ``DropoutScene`` example plays instead of raising ``ValueError``.
* The :class:`~manim_extensions.animations.FadeInRandom` example now fades in
  a ``Text`` object instead of a formula, so the per-glyph random order is
  visible in the rendered clip.
* Python standard-library type links, including ``None``, now use the
  inherited text colour in parameter descriptions.  ``None`` no longer keeps
  a blue link colour while ``str`` and the other builtins stay plain.
* The QR-code logger reference page now renders the module description
  instead of an empty page.  The QR-code and Nerd Font docstrings link to the
  bundled Icon Gallery, and Python docstrings no longer use Sphinx
  ``:doc:`` roles that editors cannot resolve.
* Image layers and grayscale image mobjects convert floating-point pixel
  arrays to ``uint8`` before handing them to Manim, so examples built from
  ``np.zeros`` no longer fail under Pillow with
  ``Cannot handle this data type: (1, 1, 4), <f8``.  Images normalized to
  ``[0, 1]`` are rescaled to ``[0, 255]`` first.
* ``validate-types`` installs the ``docs`` extra alongside ``all`` because
  mypy analyses the Sphinx directive helper and needs ``sphinx`` and
  ``jinja2`` stubs to import it.
* Type aliases now refer to the configuration classes directly:
  ``SurfaceConfig`` and ``GraphSurfaceConfig`` are defined after their
  classes, so their source no longer needs quoted forward references.  Both
  render as ``GaussianSurface | SaddleSurface | ...`` with each class linked
  to its reference page; ``autoall`` still strips quotes from other aliases
  when the name resolves to a class in the alias module.
* The Manim documentation supplement now documents the private animation
  builder returned by ``.animate`` under its real name, and its page title
  keeps the leading underscore.  A short summary is installed for the class
  when Manim supplies no docstring, so the ``Classes`` autosummary row is no
  longer empty.
* Project type aliases render by name again under postponed annotations:
  ``SurfaceConfig``, ``GraphSurfaceConfig``, ``GeometrySpec``, ``ContourSpec``,
  ``ColorRamp`` and ``SurfaceFunction`` stay aliases in parameter and return
  types instead of expanding to ``Union[...]`` or ``tuple[VGroup, bool]``.
  The Sphinx hook now patches
  ``sphinx_autodoc_typehints._resolve.hints.type_hints`` — the binding the
  installed 3.17.5 release actually calls — and restores aliases parsed from
  the original annotation string, including names nested inside ``list[...]``
  and unions.
* Project aliases are also registered with Sphinx's official
  ``autodoc_type_aliases`` option.  ``autodoc_all`` discovers public alias
  assignments from the package AST and merges them on ``config-inited``, so
  direct annotations such as ``ramp: ColorRamp`` and ``type[SurfaceConfig]``
  render as linked alias names instead of expanded structures.  Sphinx 9
  replaces a ``typehints_formatter`` assigned during ``setup()`` with the
  configured value, so the earlier wrapper never saw parameter annotations.
* Every vendored package that defines type aliases now has a ``Type Aliases``
  section on its reference page.  ``autoall`` gained a ``typealias``
  classification that renders real ``py:type`` targets with the alias source
  from the module AST, so signatures such as
  :type:`~manim_extensions.three_d.core.ContourSpec` link to the definition
  instead of appearing as plain text.  Re-exported aliases are not duplicated.
* Deprecation and runtime warnings no longer flood the pytest and CI logs:
  internal calls to the compatibility rate functions use their unwrapped
  implementations, Manim mobject getters use properties (``width``,
  ``height``, ``points``, ``z_index``, ``axes``, ``states``, ``bonds``),
  stroke updates use ``set_stroke``, and zero-length bonds and pymunk
  constraint lines skip line updates that would divide by zero or warn.
* Constant entries no longer render as empty blocks: re-exported constants
  carry a ``#:`` docstring, and ``autoall`` keeps short values as a normal
  ``= repr`` signature. Values longer than 1,000 characters, such as
  :data:`~manim_extensions.nerdfont.icons_dict.SYMBOLS_UNICODE`, show
  ``= dict with 10,083 entries`` with a ``Show`` button; the button
  replaces the summary with the exact value inline in the signature. Class
  and type names inside every constant value, whether it is folded or shown
  in full, use the same cross-reference pass as signature defaults.
  Fully-qualified ``<class 'module.Class'>`` spellings are replaced by the
  linked short class name, and ``type[module.Class]`` by ``type[Class]``,
  so values such as :data:`~manim_extensions.chemistry.utils.file_handler.SUPPORTED_FORMATS` keep compact links to their parser
  classes.
* Corrected the spelling of the node-state enum to
  :class:`~manim_extensions.mindmap.nodes.node.NodeState`.
* ``validate_docstrings.py`` rejects a docstring that contains a backslash
  without the ``r`` prefix (``non-raw-docstring``), and every existing
  docstring now follows that rule.
* Documentation examples render their real output again: the nbcell
  execution cache is read by the directive, the sample molecule files ship
  with the repository, and the chemistry examples run against them.
* Nerd Font examples render the icon again instead of a
  ``0F0320``-style tofu box: the media-cache renderer now finds the font at
  ``<package>/nerdfont`` and installs it before the worker pool starts.
* ``:output-language: pytb`` examples no longer show CI machine paths or the
  documentation runner's own stack frame.
* The :class:`~manim_extensions.meshes.exceptions.InvalidRequestException`
  example raises again: it projects a five-dimensional mesh, because
  four-dimensional meshes are now supported.
* The installation page no longer tells Python 3.13+ users to install
  ``manim-mobject-svg`` with ``--ignore-requires-python``. Both that plugin
  and ``manim-nerdfont-icons`` are vendored as package submodules and need
  no separate installation.
* :class:`~manim_extensions.machine_learning.decision_tree.decision_tree_embedding.DecisionTreeEmbedding`
  passed ``reverse=True`` to ``FadeIn``, which does not accept that argument;
  the unfade now uses ``FadeOut``.
* :meth:`~manim_extensions.machine_learning.neural_network.layers.convolutional_2d_to_convolutional_2d.Filters.make_pulse_animation`
  passed ``color`` and ``z_index`` to ``ShowPassingFlash``, which rejects
  both; the pulse now colours its mobject with ``set_color`` instead.

v1.0.6
-----------------------------------------

Added (18)
~~~~~~~~~~

* Added :class:`~manim_extensions.nerdfont.icons.NerdFontIcon` (a class
  replacing the earlier ``nerdfont_icon`` function) for rendering Nerd
  Font glyphs as :class:`~manim.mobject.types.image_mobject.ImageMobject` instances.
* Added a searchable Icon Gallery page listing every Nerd Font symbol, with
  a live filter that hides the empty state until the first search.
* Added :class:`~manim_extensions.arabic.text.ArabicTemplate` and
  :class:`~manim_extensions.arabic.text.ArabicText` classes, replacing the
  ``create_arabic_*`` helper functions, for shaping and rendering Arabic
  text.
* Added :class:`~manim_extensions.compass.scene.ruler_scene.SingleRulerScene`
  to :mod:`~manim_extensions.compass` for single-ruler constructions (one ruler, one pencil, with
  a ``draw_line_with_pencil`` method).
* Added :class:`~manim_extensions.scenes.ConstantStrokeWidthScene`, which
  keeps stroke width constant under camera zoom, and accepted
  ``fixed_stroke_width`` as a mobject constructor keyword so the behaviour
  also applies to nested mobjects.
* Added
  :class:`~manim_extensions.machine_learning.decision_tree.decision_tree_embedding.DecisionTreeEmbedding`,
  a :class:`~manim.mobject.types.vectorized_mobject.VGroup` that pairs a
  fitted scikit-learn tree with its training points: dataset axes, one dot
  per sample, and the decision-region rectangles from
  :class:`~manim_extensions.machine_learning.decision_tree.decision_tree_surface.DecisionTreeSurface`,
  with :class:`~manim.animation.creation.Create` / :class:`~manim.animation.creation.Uncreate` overrides and a split-to-animation map.
* Implemented
  :meth:`~manim_extensions.machine_learning.decision_tree.decision_tree.DecisionTreeContainer.make_unfold_tree_animation`,
  which previously halted with ``NotImplementedError``: it unfolds the tree
  in ``bfs``, ``level`` or ``best`` order beside the embedding, accepts a
  fitted classifier or a bare ``tree_`` object, and ships with regression
  tests and a rendered doc example.
* Implemented the remaining ManimML placeholders, since upstream is
  archived: :meth:`~manim_extensions.machine_learning.scene.ManimML3DScene.play` forwards to
  :class:`~manim.scene.three_d_scene.ThreeDScene`,
  :class:`~manim_extensions.machine_learning.neural_network.layers.max_pooling_2d.MaxPooling2DLayer`
  gains a real :class:`~manim.animation.creation.Create` override, three-channel images animate onto
  convolutional feature maps, :meth:`~manim_extensions.machine_learning.neural_network.layers.feed_forward_to_feed_forward.FeedForwardToFeedForward.modify_edge_colors`
  works, the evaluated point is highlighted in activation animations, leaf
  nodes and tree expansion accept text, :meth:`~manim_extensions.machine_learning.neural_network.neural_network.NeuralNetwork.replace_layer` and
  the VAE triplet pass are implemented, and stale TODOs and unreachable
  branches are gone. Every existing public signature keeps its previous
  default behaviour.
* Extended the mesh data model and
  :class:`~manim_extensions.meshes.models.manim_models.basic_mesh.ManimMesh`
  to four dimensions: central projection (:math:`scale = d / (d - w)`), rotations
  in the ``(2, 4)`` plane, flips with 4D semantics, and
  :func:`~manim_extensions.meshes.templates.create_grid` building a tesseract
  (16 vertices, 24 square faces, 32 edges).
* Completed the 3D grid templates and mesh flipping for the vendored mesh
  package, so :func:`~manim_extensions.meshes.templates.create_grid` covers the cube and tetrahedral layouts and
  ``apply_flip`` works on the 3D meshes it produces.
* Implemented the Rubik's Cube facelet state helpers
  (:func:`~manim_extensions.rubikscube.cube_utils.get_cubie_colors_from_state` and :func:`~manim_extensions.rubikscube.cube_utils.get_all_states`), which previously
  returned ``None``: states now round-trip through
  :meth:`~manim_extensions.rubikscube.cube.RubiksCube.set_state` and malformed input raises ``ValueError``.
* Added the ``manim-chemistry`` and ``manim-rubikscube`` console commands.
* Added a ``module-index`` directive that renders the Reference Manual
  Module Index with per-package titles and marks vendored packages that
  are behind their upstream commit with a warning badge.
* Added per-page inheritance diagrams to every reference class page, with
  a single consolidated graph and dark-theme support.
* Added a ``validate-api-coverage`` check (and refreshed the API snapshot)
  so every public name is documented.
* Added a Constants overview page documenting directions, colours, and
  values that the official Manim documentation does not list.
* Added a ``Vendor status`` column to ``VENDORED.md`` and sorted its table
  alphabetically by local module.
* Added a ``setup-manim-env@v1`` shared action to the CI workflows.

Changed (14)
~~~~~~~~~~~~

* ``manim-mobject-svg`` is now vendored as
  :mod:`~manim_extensions.mobject_svg` instead of being a runtime
  dependency, so
  :class:`~manim_extensions.svg_animations.html_parsed_vmobject.HTMLParsedVMobject`
  works on Python 3.13 and later without ``--ignore-requires-python``.
* Re-synced 17 vendored packages to their latest upstream commits
  (:mod:`~manim_extensions.compass` merged
  :class:`~manim_extensions.compass.scene.ruler_scene.SingleRulerScene`);
  each page records its upstream repository, sync commit, and local patches
  in ``VENDORED.md``, and the old sync script is gone in favour of manual,
  reviewed merges.
* Simplified type annotations across the package with Manim's typing
  aliases (``Point3D``, ``Vector3D``, ...) and ``typing.Self`` for
  self-returning methods, replacing local aliases and open generics.
* Raised the supported versions to ``Pillow >= 12.2`` and
  ``manim >= 0.22.1``.
* Reworked the chemistry CLI documentation around the ``manim-chemistry``
  console command instead of ``python -m`` module invocations.
* Made :meth:`~manim_extensions.chemistry.utils.pubchem_api.PubchemAPIManager.from_inchi` resolve the InChI to an InChIKey
  first, and sanitised path characters in the InChI so the SDF lookup no
  longer writes into a non-existent folder.
* Fixed the VAE image forward pass so the decoder receives the latent
  tensor and the architecture figure renders in the network.
* Fixed the 3D depth-order flicker in :class:`~manim_extensions.rubikscube.cube.RubiksCube` rotation by ordering
  the cubie layers correctly.
* Placed the gear on the rack's toothed side in ``mesh_to``.
* Turned bare class names in docstrings into ``:class:`` cross-references
  across the repository, using each class's real module for the target
  (172 first mentions plus 54 repeated ones).
* Fixed the decision-region rectangle offsets in
  :class:`~manim_extensions.machine_learning.decision_tree.decision_tree_surface.DecisionTreeSurface`
  and dropped a stray ``print`` from its polygon builder.
* Stopped :class:`~manim_extensions.machine_learning.decision_tree.decision_tree.SplitNode`
  from appending a bogus ``cm`` unit to its threshold text, and scaled its
  doc example so the figure fills the frame.
* Refined ``Any`` annotations across the package to concrete types.
* Moved the vendored :mod:`~manim_extensions.nerdfont` package from utils to the top level
  and updated the remaining path references.

Fixed (51)
~~~~~~~~~~

* Fixed hydrogen bonds being dropped silently by the 2-D molecule builder:
  :meth:`~manim_extensions.chemistry.twoD.molecule.MMoleculeObject.get_bonds`
  now draws them with
  :class:`~manim_extensions.chemistry.twoD.bond.SimpleBond` when the MOL
  block carries no stereo flag and hydrogens stay implicit.
* Fixed
  :meth:`~manim_extensions.chemistry.twoD.molecule.MMoleculeObject.from_mol_string`
  and :meth:`~manim_extensions.chemistry.threeD.threedmolecule.ThreeDMolecule.from_mol_string`,
  which documented taking the whole MOL block but only accepted its
  pre-split lines.
* Fixed the :mod:`~manim_extensions.chemistry` component mobjects:
  :class:`~manim_extensions.chemistry.future_classes.future_classes.Element`
  no longer crashes when subelectron holes are requested without
  electrons, and
  :meth:`~manim_extensions.chemistry.future_classes.future_classes.BatterySchema.invert_terminals`
  now uses the keyword form of ``rotate`` that current Manim accepts.
* Fixed the dangling :class:`~manim_extensions.meshes.models.manim_models.basic_mesh.ManimMesh` cross-reference in the :func:`~manim_extensions.meshes.templates.create_grid`
  docstring.
* Fixed the type-annotation and doc-example checks that the new ManimML
  surface exposed.
* Fixed the ``m.`` references left behind in the :mod:`~manim_extensions.qr_codes` doc examples.
* Fixed bare direction constants in prose: they now either resolve to
  ``manim.constants`` or stay literal, instead of mis-linking the DOWN constant.
* Fixed generic numpydoc words being auto-linked as types (``Parameters``
  no longer resolves to ``meshes.types.Parameters``).
* Fixed ``Point3D`` / ``Vector3D`` aliases so they resolve to Manim's typing
  inventory instead of local copies.
* Fixed the relative import of ``__version__`` and its use in the Rubik's
  Cube entry point.
* Fixed the resistor label to use proper LaTeX math.
* Fixed the machine-learning example rendering: :class:`~manim_extensions.machine_learning.utils.mobjects.image.GrayscaleImageMobject`
  is built with ``RGB`` instead of ``RBG``, matplotlib figures are converted
  to RGB, and the VAE renders as a :class:`~manim.mobject.mobject.Group` that actually shows the
  network.
* Fixed incomplete cross-references across the reference manual.
* Fixed the Validate workflow failures around doc sections, unused imports,
  and REUSE lint.
* Fixed the gear stroke setter, which raised ``KeyError: 'family'`` whenever
  the ``family`` keyword was absent: it now forwards ``family`` explicitly
  instead of popping a key that was never inserted.
* Fixed :class:`~manim_extensions.physics.rigid_mechanics.pendulum.MultiPendulum`
  joints being added to a non-existent ``space`` attribute, so
  ``start_swinging`` no longer fails with ``AttributeError``.
* Reorganised the reference manual package by package: :mod:`~manim_extensions.chemistry`,
  :mod:`~manim_extensions.automata`, :mod:`~manim_extensions.algorithm`, :mod:`~manim_extensions.data_structures`, :mod:`~manim_extensions.economics`,
  :mod:`~manim_extensions.pymunk`, :mod:`~manim_extensions.mindmap`, :mod:`~manim_extensions.machine_learning`, :mod:`~manim_extensions.table`, and the rest
  now use category pages instead of one flat page per module.
* Folded each vendored package's upstream README and Read the Docs content
  into its Reference Manual page and led with API sections instead of a
  Quick Start.
* Completed every ManimML usage snippet into a standalone :class:`~manim.scene.scene.Scene` and
  rendered it with the ``manim`` directive (image-input example stays a
  runnable script because the upstream repository ships no ``digit.jpeg``).
* Converted every package's ``Usage`` code block into a ``.. manim::``
  directive so examples render inline, with the remaining renderable blocks
  converted as well.
* Rescaled doc examples to the camera frame (``RackExample``,
  ``BasicCircuitComponents``, ``LensScene``, ``WaveScene``, the physics
  scenes), and exempted seven physics examples whose mobjects physically
  fly out of frame.
* Made 41 single-animation examples seamless loops wherever the motion is
  rotation-symmetric or a round trip.
* Rendered ``Attributes`` sections as Parameters-style bulleted lists,
  moved before ``Examples``.
* Removed default-value descriptions from docstrings and added a
  ``CONTRIBUTING`` rule covering docstring conventions.
* Enforced numpydoc section spacing: no blank line after a section
  underline, and summaries separated from section headers.
* Replaced monotone ``note`` admonitions with a varied set
  (``tip`` / ``important`` / ``warning`` / ``todo`` / ``seealso``), with
  unimplemented methods marked ``todo``.
* Removed ``-> None`` return annotations (Sphinx would otherwise inject a
  redundant ``RETURN TYPE: None`` block) and added the corresponding
  ``CONTRIBUTING`` rule.
* Added ``Returns`` sections across the packages, including the economics
  pages, and strengthened the return-section validation.
* Normalised numpydoc docstrings across the package: parameter names are
  wrapped in double backticks, manual type annotations are gone, and
  summaries that only restated the ``Returns`` section were dropped.
* Pruned inherited attributes from class pages so that only redefined ones
  are listed.
* Required a leading ``~`` on module-prefixed cross-references and a bare
  target for builtins, and documented the rule in ``CONTRIBUTING``.
* Self-hosted MathJax 4 in SVG output to fix intermittent formula
  rendering and remove font dependencies.
* Reworked link colouring: Python builtin type links render in body
  colour without an underline; signature default-value links and Manim
  constant references use the cross-reference palette; dark-mode colours
  were tuned for readability.
* Pinned ``sphinx-autodoc-typehints`` to 3.10.3 and patched it so Manim
  typing aliases (``Point3D``, ``Vector3D``, ...) are kept unexpanded
  instead of being unwrapped into ``tuple[float, ...]``.
* Dropped unused bundled code fonts in favour of the system monospace
  stack, and let code font size be tuned per type.
* Documented private members in the API reference and nested class pages
  under their modules, with a per-source-file page granularity.
* Ordered the Module Index alphabetically, used each package's real page
  title, and kept a hidden sidebar toctree so the navigation tree is
  preserved.
* Rewrote ``CODE_OF_CONDUCT`` as the project's own code and removed
  duplicate chemistry overview pages plus stray rendered images.
* Consumed the shared ``ExploreMaths/setup-manim-env@v1`` action across
  workflows.
* Extended the Validate workflow with type-annotation, return-annotation,
  doc-section, cross-reference, API-coverage, docstring, parameter,
  import, relative-import, RST, ``manim``-directive, unused-import,
  REUSE, and dependency-audit jobs, and reached zero Sphinx warnings.
* Added a ``validate-example-layout`` job that renders every doc example and
  fails when the figure overflows the frame or covers less than a quarter of
  it in both dimensions.
* Made the layout probe mirror real rendering: it runs the example's setup
  before ``construct``, patches the manim 0.22 :class:`~manim.mobject.types.image_mobject.ImageMobject` render
  regression, installs a modern ``dvisvgm``, and bounds the render job time.
* Installed every optional extra in the cross-reference job so external
  inventory targets resolve.
* Added intersphinx mappings for the external libraries and a CI guard that
  keeps them in sync.
* Cached apt archives and pip downloads in the package test jobs.
* Backed out the CI auto-refresh of the API snapshot in favour of manual,
  reviewed snapshot updates.
* Made API coverage ignore type aliases and type variables, and blocked
  ambiguous class names in the cross-reference job.
* Loaded the periodic-table fixture from a generated CSV inside the test
  session, so the package job no longer depends on a git-ignored data file
  and stops failing with ``FileNotFoundError``.
* Raised whole-repository coverage to 93.6% (1919 tests) by exercising the
  vendored packages rather than excluding them: light propagation, mesh
  validation, gear and rack meshing, automaton stepping, 2-D molecule
  stereo bonds, sliding-window bounds, file trees, trails and mind-map
  layouts are all covered now.
* Added Python 3.15 to the package test matrix, so the package is now built
  and tested on 3.11 through 3.15.
* Adopted Black for the whole repository (line length 88, ``py311`` target):
  the vendored modules are reformatted as well, a pre-commit hook formats
  staged files inside the commit being made, and a ``black --check`` job in
  the Validate workflow keeps the tree clean.

v1.0.5
---------------------------------

Added (10)
~~~~~~~~~~

* Added ``workflow/sync_vendored.py`` and a manually triggered
  ``sync-vendored`` workflow that pulls upstream updates for vendored
  modules, preserves local patches via a 3-way merge, reports every API
  surface change (added / removed functions, methods, classes, and
  parameters), and opens a pull request for review.
* Bundled 10 additional third-party Manim plugins as subpackages:
  :mod:`~manim_extensions.arabic`, :mod:`~manim_extensions.chemistry`, :mod:`~manim_extensions.economics`, :mod:`~manim_extensions.fontawesome`,
  :mod:`~manim_extensions.machine_learning` (ManimML), :mod:`~manim_extensions.pymunk`, :mod:`~manim_extensions.qr_codes`,
  :mod:`~manim_extensions.svg_animations`, :mod:`~manim_extensions.table`, and :mod:`~manim_extensions.weighted_line` — plus
  ``manim-nerdfont-icons`` 1.0.2, vendored as
  :mod:`~manim_extensions.nerdfont` because its PyPI metadata pins
  ``manim>=0.19,<0.20`` (code and font licensed separately, font shipped
  as package data).
* Added API reference documentation for every bundled package, with a
  single consolidated inheritance graph in the Reference Manual.
* Added a same-named optional extra for every module (``automata``,
  ``chemistry``, ``physics``, ``rubikscube``, ``meshes``, ``video``,
  ``qr``, ``svg``, ``ml``, ...) and an ``all`` extra; the base install
  is now just ``manim`` + ``numpy``, and every heavier dependency is
  lazy-imported via the new :func:`~manim_extensions.utils.deps.require`
  helper whose error names the exact ``pip install manim_extensions[...]``
  command. A subprocess-based test blocks all optional packages via a
  meta-path finder and asserts the base package and all 250+ submodules
  still import.
* Added ``VENDORED.md``: a registry of every vendored package's upstream
  repository, sync version, and local patches (also marked in-file with
  ``# patched:`` header lines).
* Added comprehensive pytest coverage for previously untested modules
  (the suite grows from 331 to 421 tests), including import-resolution
  regressions, optional-dependency guards, and per-module behaviour.
* Added CI: a ``manim-latest`` job that upgrades to the newest manim
  release and runs the full suite (turning ``manim>=0.21.0`` from a
  claim into a tested guarantee); a ``docs-cache`` workflow that
  pre-renders every doc example at high quality into the ``rtd-cache``
  branch (content-hash incremental, pytest-style progress output) so
  Read the Docs reuses the media instead of timing out; and an RTD API
  trigger that also builds tagged versions after syncing them.
* Added ``workflow/check_relative_imports.py`` and
  ``validate-relative-imports`` / ``validate-docstrings`` /
  ``validate-refs`` jobs to the Validate workflow.
* Added full type annotations to every function and method parameter
  across the entire codebase (544+ functions in 128 files, ~1286
  annotations), plus a ``validate-type-annotations`` CI job
  (``scripts/check_type_annotations.py``) to enforce the requirement
  going forward.
* Added rounded-corner static cover images to the README.

Changed (9)
~~~~~~~~~~~

* Changed the default character interval of
  :class:`~manim_extensions.animations.TypeWriter` from ``2`` seconds to
  ``0.1`` seconds. The old default stretched a typical line of text over
  tens of seconds; every documentation example already overrode it.
* :class:`~manim_extensions.mobjects.ChineseMathTex` now defaults
  ``tex_to_color_map`` to ``None`` instead of a shared mutable ``{}``,
  so instances no longer risk mutating each other's colour map.
* Raised the minimum Manim version from ``>=0.19.1`` to ``>=0.21.0`` and
  migrated the :mod:`~manim_extensions.table` module from ``manimlib`` (ManimGL) to Manim
  Community Edition.
* Replaced the type-specific geometry intersection helpers with a single
  generic ``vmobject_int``.
* Converted all intra-package absolute imports to relative imports, and
  banned ``from manim import *`` outside ``__init__.py`` across the whole
  repository (165 files converted to explicit imports; the import-style
  checker was inverted accordingly). This also surfaced and fixed real
  latent bugs that star imports had masked from pyflakes (see Fixed).
* Converted all Google-style ``Args:`` docstring sections to numpydoc
  ``Parameters`` (64 sections across 16 files) and added a ``--fix`` mode
  to the docstring validator to keep it that way.
* Normalised indexed labels in doc examples to LaTeX subscripts
  (``V0`` → ``V_0``, ``ext{A1}`` → ``ext{A}_1``, ``P{i+1}`` →
  ``P_{i+1}``).
* Reworked the docs build: examples are pre-rendered by CI and reused on
  RTD via a media cache; README cover media switched from GIFs to three
  rounded static images; ``conf.py`` version synced to 1.0.5 and the
  changelog gained a sphinx-design ``Latest`` badge.
* :class:`~manim_extensions.rubikscube.cube.RubiksCube` doc examples now
  use the default realistic colour scheme instead of an ad-hoc palette.

Removed (1)
~~~~~~~~~~~

* Removed the ``[tool.flake8]`` section from ``pyproject.toml``. Flake8
  does not read ``pyproject.toml``; the section was dead configuration,
  and CI passes every flake8 option on the command line.

Fixed (12)
~~~~~~~~~~

* Fixed ``qr_codes/__init__.py`` importing a class that did not exist
  and the root ``__init__.py`` importing a nonexistent ``ml``
  module — both broke ``import manim_extensions``.
* Fixed Manim's utils namespace shadowing the package's own utils
  submodules.
* Fixed machine-learning empty-animation groups being unplayable on
  manim >= 0.21, and the pymunk 7 collision-API /
  :class:`~manim_extensions.economics.ad_as.ADASDiagram` ``numbered_eq``
  regressions.
* Fixed :class:`~manim_extensions.rubikscube.cube_animations.CubeMove` face turns being strictly linear: manim 0.21
  expects subclasses to apply ``rate_func`` themselves, so the rotation
  now eases in and out like the original ManimGL version.
* Fixed the Arabic module failing on every non-macOS platform: the
  macOS-only ``Al Bayan`` default is replaced by fontconfig-based
  auto-resolution (Amiri/Scheherazade/Noto Naskh Arabic...).
* Latent undefined-name bugs surfaced by removing star imports:
  :class:`~manim_extensions.machine_learning.neural_network.layers.parent_layers.NeuralNetworkLayer`
  quoted annotations now import the real base
  class; ``leaf_child_index`` typo; dead code after
  ``raise NotImplementedError()``; an undefined ``transition_ids`` in
  the nondeterministic-automata path; missing ``functools.wraps``,
  ``plt``, ``manim_version``, and ``svg2paths`` imports.
* Fixed the wheel silently dropping runtime data files (mesh shaders,
  Font Awesome SVGs, compass assets, the Nerd Font TTF, REUSE sidecars),
  which broke non-editable installs.
* Repaired mojibake characters in ``mesh.py`` and ``manim_directive.py``.
* Fixed CI authentication and incremental seeding for the docs-cache
  workflow, and made tests skip gracefully when optional extras
  (``sklearn``, the ``manim-mobject-svg`` plugin on Python 3.13+) are
  absent.
* Fixed the gearbox module failing to import due to an incorrect
  ``Renderer`` type annotation on the radius parameter of
  :func:`~manim_extensions.gearbox.gear_mobjects.gear_mobject.involute_func`
  and related functions.
* Fixed missing closing parentheses in four docstring manim example
  blocks (MCMCAxes, MultiPendulum, GMAnimationBuilder, vmobject_int)
  that caused the docs-cache render workflow to fail.
* Fixed misplaced type annotations that caused ``NameError`` in five
  files (algorithm/array.py, chemistry/utils/utils.py,
  chemistry/manim_chemistry_molecule/mc_atom.py,
  chemistry/twoD/molecule.py, circuit/mobjects.py).

v1.0.4
------

Added (4)
~~~~~~~~~

* Added ``ArcInt`` to the Basic geometry module
  and its documentation in ``geometry.rst`` for computing arc-arc intersections.
* Added ``reuse-lint`` and ``flake8-unused-imports`` jobs to the GitHub Actions
  workflow for license compliance and unused import detection.
* Added custom Sphinx extension ``inheritance_colors`` that color-codes
  inheritance diagram nodes by module origin — Manim nodes in green
  (#87C2A5), Manim Extensions nodes in teal (#4DB8D4), with dark
  foreground (#1E1E2E) for both, and uncolored Python nodes in gray —
  with a dynamic legend auto-generated above each diagram.
* Added legend display above inheritance diagrams with color swatches for
  Manim, Manim Extensions, and Python (auto-detected when third-party
  nodes appear in a diagram).

Changed (12)
~~~~~~~~~~~~

* Replaced all ``YELLOW`` color references with ``PURE_YELLOW`` (#FFFF00)
  across the entire codebase (58 occurrences, 20 files), matching the original
  bright yellow that Manim's ``YELLOW`` constant used to represent.
* Simplified :class:`~manim_extensions.mobjects.ExtendedLine` by removing the
  ``**kwargs`` parameter — the class now automatically copies the source line's
  style via ``match_style()``; updated the docstring to document this behavior.
* Removed all ``.. inheritance-diagram::`` directives from ``mobjects.py``
  docstrings (previously present for 11 classes).
* Updated documentation logo size to 208px width (matching Manim Community docs).
* Updated documentation: added per-module index pages with individual ``:doc:``
  links in the main index (matching the :class:`~manim_extensions.compass.compass.compass.Compass` style), added inheritance
  diagrams for all bundled modules, and removed references to the deleted
  ``third_party/`` directory and Git submodules.
* Updated Python version requirement to ``>=3.11`` across ``pyproject.toml``,
  GitHub Actions workflow, and documentation.
* Added comprehensive parameter documentation (``Parameters`` sections) to
  all public classes across :mod:`~manim_extensions.algorithm`, :mod:`~manim_extensions.circuit`, :mod:`~manim_extensions.compass`, :mod:`~manim_extensions.meshes`,
  :mod:`~manim_extensions.mindmap`, :mod:`~manim_extensions.physics`, and :mod:`~manim_extensions.rubikscube` modules, documenting every
  ``__init__`` parameter in class-level docstrings.
* Added ``validate.yml`` GitHub Actions workflow with three separate jobs
  (``validate-manim-directives``, ``validate-param-docs``, ``validate-refs``)
  and their corresponding Python validation scripts.
* Removed module-level ``.. manim::`` directive examples from 16 Python files
  (the rendering engine does not display module-level manim examples).
* Converted all absolute ``from manim_extensions.xxx`` imports to relative
  imports across 12 files in ``meshes/`` and ``algorithm/`` subpackages
  (``params.py``, ``templates.py``, ``helpers.py``, ``basic_mesh.py``,
  ``opengl_mesh.py``, ``triangle_mesh.py``, ``mesh.py``, ``voronoi.py``,
  ``divide_and_conquer.py``, ``delaunay_criterion.py``, ``array.py``,
  ``test_numpy_helper.py``) to follow PEP 8 and reduce coupling.
* Added ``package_data`` configuration in ``pyproject.toml`` to ensure
  mesh model data files (``*.ply``, ``*.stl``) are included in
  ``sdist`` and ``wheel`` distributions.
* Added minimum version constraints to all third-party dependencies in
  ``pyproject.toml`` — most importantly ``shapely>=2.0`` (required for
  the new ``from shapely import geometry`` API used in optics),
  plus ``Pillow>=9.0``, ``opencv-python>=4.5``, ``pymunk>=6.0``,
  ``kociemba>=1.2``, ``trimesh>=4.0``, ``scipy>=1.9``,
  and ``moderngl>=5.0``.

Removed (2)
~~~~~~~~~~~

* Deleted :class:`~manim.mobject.text.code_mobject.Code`, ``JavaCode``, ``PythonCode``, and ``CppCode`` classes
  from the :mod:`~manim_extensions.algorithm` module (unused code block classes).
* Removed the ``index_code_labels`` helper from ``algorithm/utils/debug.py``
  (was only used by the deleted :class:`~manim.mobject.text.code_mobject.Code` class).

Fixed (21)
~~~~~~~~~~

* Fixed ``ManimTransitionDocExample`` displaying a full DFA
  instead of demonstrating a single transition.
* Fixed ``KeyError: 'pop'`` and ``KeyError: 'push'`` in
  :class:`~manim_extensions.automata.mobjects.manim_pushdown_automaton.ManimPushDownAutomaton`
  and :class:`~manim_extensions.automata.mobjects.manim_pushdown_automaton.ManimPushDownAutomatonTransition`
  by adding PDA-specific default templates and defensive ``.get()`` lookups.
* Fixed GitHub Actions workflow paths for ``validate_param_docs.py``
  and ``validate_directives.py`` (added ``workflow/`` prefix).
* Fixed Sphinx cross-references in :mod:`~manim_extensions.circuit` and :mod:`~manim_extensions.mindmap` modules
  (LEFT, DOWN, and :attr:`~manim_extensions.mindmap.algorithms.layout_config.LayoutDirection.LeftToRight`
  inline code to proper ``:class:``/``:attr:`` cross-references).
* Fixed CI test failures for missing ``xmltodict``, invalid escape sequences
  in TikZ docstrings, and CJK font detection on Linux.
* Fixed ``TypeError`` for ``str | None`` union syntax in Python 3.10–3.13
  environments by adding ``from __future__ import annotations``.
* Fixed ``ArcInt`` division-by-zero error for
  concentric circles by adding a ``d <= 1e-9`` guard.
* Fixed :class:`~manim_extensions.meshes.models.manim_models.opengl_mesh.FastManimMesh`
  ``AttributeError`` by initialising ``triangle_indices`` before ``super().__init__()``.
* Fixed Example Gallery frame overflow and centering for multiple examples
  (``CircuitExample``, ``GearboxExample``, ``NeuralNetworkExample``, etc.)
  by adjusting scales, shifts, and using ``scale_to_fit_width()``.
* Removed gray text / titles from ``CompassExample``
  and ensured all geometry elements are centered.
* Fixed ``check_redundant_imports.py`` false positives: no longer flags
  explicitly-imported names (e.g. ConvertToOpenGL) when ``from manim import *``
  is absent and those names are not covered by star exports.
* Fixed ``validate_refs.py`` false positives: separated project class map
  (``manim_extensions``) from installed ``manim`` so that manim-internal names
  like :class:`~manim.mobject.text.code_mobject.Code` no longer trigger inline-code suggestions in changelog/docs.
* Fixed ``flake8-unused-imports`` CI job by correcting the ``--exclude``
  glob pattern (``*__init__.py*``) so that all ``__init__.py`` files are
  properly excluded from the F401 check.
* Added SPDX license header to ``CONTRIBUTING.md`` to restore REUSE 3.3
  compliance.
* Fixed ``pyproject.toml`` TOML parse error on Python 3.13 / pip by replacing
  an invalid tuple (``(...)``) with an array (``[...]``) in the
  ``[tool.flake8]`` section.
* Added ``myst-parser`` to the ``docs`` optional dependencies so ReadTheDocs
  can build the documentation with the included ``CONTRIBUTING.md``.
* Fixed :class:`~manim_extensions.mobjects.FileTree` box-drawing characters
  not connecting on Linux / ReadTheDocs by switching the Linux fallback font
  from ``DejaVu Sans Mono`` to ``JetBrains Mono``, and installing
  ``fonts-jetbrains-mono`` in the ReadTheDocs build environment.
* Fixed ``validate_refs.py`` false positives for filenames like
  ``CONTRIBUTING.md`` by skipping tokens ending in common file extensions
  (``.md``, ``.rst``, ``.py``, etc.).
* Fixed inheritance diagram node colors being overwritten / flashing on
  page load by updating ``responsiveSvg.js`` to preserve custom fill colors
  injected by the ``inheritance_colors`` extension.
* Fixed missing module exports in ``automata/__init__.py`` and
  ``automata/mobjects/__init__.py`` — added
  :class:`~manim_extensions.automata.mobjects.manim_turing_machine.ManimTuringMachine`,
  :class:`~manim_extensions.automata.mobjects.manim_state.ManimState`,
  :class:`~manim_extensions.automata.mobjects.manim_transition.ManimTransition`,
  :class:`~manim_extensions.automata.mobjects.manim_transition.ManimPushDownAutomatonTransition`,
  :class:`~manim_extensions.automata.mobjects.manim_automaton_input.ManimAutomataInput`,
  :class:`~manim_extensions.automata.mobjects.manim_automaton_input.Token`, and
  :class:`~manim_extensions.automata.mobjects.manim_pushdown_automaton.PushDownAutomatonRule`
  to ``__all__`` so they are importable via ``from manim_extensions.automata import ...``.
* Fixed Sphinx "Title underline too short" warnings in
  ``docs/source/reference/automata/mobjects.rst`` by extending underlines
  for :class:`~manim_extensions.automata.mobjects.manim_transition.ManimTransition`,
  :class:`~manim_extensions.automata.mobjects.manim_deterministic_finite_state_automaton.ManimDeterministicFiniteAutomaton`,
  and :class:`~manim_extensions.automata.mobjects.manim_non_deterministic_finite_state_automaton.ManimNondeterministicFiniteAutomaton`
  headings.

v1.0.3
------

Added (1)
~~~~~~~~~

* Added bundled subpackages: ``GearBox``, :attr:`~manim_extensions.mindmap.algorithms.layout_config.LayoutType.MindMap`, :class:`~manim_extensions.compass.compass.compass.Compass`, ``Algorithm``,
  ``Automata``, :class:`~manim_extensions.circuit.utils.Circuit`, ``Data Structures``, ``Meshes``, ``Neural Network``,
  ``Physics``, ``Rubik's Cube``, ``Sequence Diagram`` and ``TikZ`` from third-party
  Manim extensions.

Changed (1)
~~~~~~~~~~~

* Documentation rebuilt with Furo theme, inheritance diagrams and interactive Manim examples matching Manim Community's official docs.

Fixed (1)
~~~~~~~~~

* Fixed CJK font fallback for :class:`~manim_extensions.mobjects.ChineseMathTex` on Linux/ReadTheDocs.

v1.0.2
------

Changed (1)
~~~~~~~~~~~

* Documentation theme switched to Furo, matching Manim Community's official documentation style.

v1.0.1
------

Fixed (1)
~~~~~~~~~

* Fixed :class:`~manim_extensions.mobjects.LabelDot` center point calculation.

v1.0.0
------

Added (1)
~~~~~~~~~

* Initial release with :mod:`~manim_extensions.mobjects`, :mod:`~manim_extensions.geometry` and :mod:`~manim_extensions.animations` modules.
