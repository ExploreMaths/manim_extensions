.. SPDX-FileCopyrightText: 2026 ExploreMaths
.. SPDX-License-Identifier: MIT

Installation
============

Stable release
--------------

Install the latest stable release from PyPI:

.. code-block:: bash

   pip install manim_extensions

This installs Manim Community Edition (>=0.22.1) and numpy, together with
``typing_extensions`` and Pillow. The latter two come with manim as well; they
are declared here so this package's own floors (``Pillow>=12.2``,
``typing_extensions>=4.9``) keep applying if manim relaxes its own. Everything
else ships with manim itself or is split into the per-module extras below and
lazy-imported on use.
The ``manim-mobject-svg`` plugin is not installed: its SVG importer is
vendored as :mod:`~manim_extensions.mobject_svg`.

Optional extras
---------------

Some functionality requires additional packages that are not installed
by default:

.. code-block:: bash

   pip install manim_extensions[all]         # every optional dependency
   pip install manim_extensions[automata]    # xmltodict
   pip install manim_extensions[chemistry]   # pandas, xmltodict, requests
   pip install manim_extensions[code_blocks] # tokenize-all-code
   pip install manim_extensions[dev]         # pytest for running tests
   pip install manim_extensions[docs]        # sphinx + furo for building docs
   pip install manim_extensions[meshes]      # trimesh, moderngl
   pip install manim_extensions[ml]          # matplotlib, scikit-learn, seaborn, tqdm
   pip install manim_extensions[physics]     # pymunk, shapely
   pip install manim_extensions[qr]          # segno
   pip install manim_extensions[rubikscube]  # kociemba
   pip install manim_extensions[svg]         # svgpathtools
   pip install manim_extensions[video]       # opencv (VideoMobject)

If a feature is used without its extra installed, the error message
names the exact ``pip install manim_extensions[...]`` command.

Only modules that need additional packages have a same-named extra.
Modules that work with the base install deliberately have no extra;
requesting an empty extra would only add permanent metadata noise.
``workflow/validate_extras.py`` keeps this list and the metadata in
``pyproject.toml`` in sync in both directions, so a new extra fails CI
until it is documented here.

Some upstream plugins are vendored instead of installed:
``manim-mobject-svg`` ships as :mod:`~manim_extensions.mobject_svg` and
``manim-nerdfont-icons`` as :mod:`~manim_extensions.nerdfont`. They need
no separate install and no ``--ignore-requires-python`` flag.

Verifying the installation
--------------------------

After installation, import the package in Python:

.. code-block:: python

   import manim_extensions
   print(manim_extensions.__version__)

You can also run the test suite locally:

.. code-block:: bash

   pip install manim_extensions[dev]
   pytest tests/ -q

Development install
-------------------

To work on ``manim_extensions`` itself, clone the repository and install
in editable mode:

.. code-block:: bash

   git clone https://github.com/ExploreMaths/manim_extensions.git
   cd manim_extensions
   pip install -e ".[dev]"

The bundled plugins are included directly as Python subpackages.

LaTeX requirements
------------------

If you want to use :class:`~manim_extensions.mobjects.ChineseMathTex`, make
sure ``xelatex`` and the ``xeCJK`` LaTeX package are available on your system.
For English-only formulas, Manim's default :class:`~manim.mobject.text.tex_mobject.MathTex` works
without additional LaTeX packages.

Building the documentation
--------------------------

The documentation uses Sphinx and a custom Manim directive. Build it with:

.. tab-set::

   .. tab-item:: Linux / macOS

      .. code-block:: bash

         cd docs
         make clean
         make html

   .. tab-item:: Windows

      .. code-block:: doscon

         cd docs
         make.bat clean
         make.bat html

The generated HTML will be in ``docs/build/html/``.