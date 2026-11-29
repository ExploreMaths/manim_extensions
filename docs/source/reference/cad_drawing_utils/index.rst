.. SPDX-FileCopyrightText: 2020 GarryBGoode
.. SPDX-FileCopyrightText: 2026 ExploreMaths
.. SPDX-License-Identifier: MIT

CAD Drawing Utilities
=====================

.. automodule:: manim_extensions.cad_drawing_utils

.. vendored-status:: GarryBGoode/Manim_CAD_Drawing_utils

**Original author:** `GarryBGoode <https://github.com/GarryBGoode>`_

**Source repository:** `GitHub <https://github.com/GarryBGoode/Manim_CAD_Drawing_utils>`_

**License:** MIT (see the upstream repository for the full license text)

``manim-CAD_Drawing_utils`` adds CAD-style dimension lines, hatching, path
mapping, rounded corners, and Bezier helpers to Manim.

The code is bundled inside ``manim_extensions`` as the
:mod:`~manim_extensions.cad_drawing_utils` subpackage.


.. inheritance-diagram:: manim_extensions.cad_drawing_utils.dimensions.AngleDimension3Point manim_extensions.cad_drawing_utils.dimensions.AngleDimensionMob manim_extensions.cad_drawing_utils.dimensions.CADArrowHead manim_extensions.cad_drawing_utils.dimensions.LinearDimension manim_extensions.cad_drawing_utils.dimensions.PointerLabelFree manim_extensions.cad_drawing_utils.dimensions.PointerToMob manim_extensions.cad_drawing_utils.hatch.HatchLines manim_extensions.cad_drawing_utils.path_mapper.CurveWarp manim_extensions.cad_drawing_utils.path_mapper.DashDotMobject manim_extensions.cad_drawing_utils.path_mapper.DashedLineMobject manim_extensions.cad_drawing_utils.path_mapper.PathMapper manim_extensions.cad_drawing_utils.path_mapper.PathOffsetMobject manim_extensions.cad_drawing_utils.utils.BezierHandlebars
   :parts: 1
   :private-bases:

Features
--------

- :class:`~manim_extensions.cad_drawing_utils.dimensions.LinearDimension` and
  angular dimension mobjects.
- :class:`~manim_extensions.cad_drawing_utils.hatch.HatchLines` hatching.
- :class:`~manim_extensions.cad_drawing_utils.path_mapper.PathMapper` and dashed-path mobjects.
- round and chamfer corner helpers for Bezier paths.
- :class:`~manim_extensions.cad_drawing_utils.utils.BezierHandlebars` for editing control points.

Usage
-----

Add a linear dimension to a line:

.. manim:: LinearDimensionDemo
   :ref_classes: LinearDimension

   from manim import *
   from manim_extensions.cad_drawing_utils import LinearDimension

   class LinearDimensionDemo(Scene):
       def construct(self):
           line = Line(LEFT * 3, RIGHT * 3)
           self.add(line)
           dimension = LinearDimension(LEFT * 3, RIGHT * 3, text="6")
           self.play(Create(dimension))
           self.wait()

Modules
----------

.. autosummary::
   :nosignatures:

   ~dimensions
   ~hatch
   ~path_mapper
   ~round_corners
   ~utils

.. toctree::
   :hidden:
   :maxdepth: 1

   dimensions
   hatch
   path_mapper
   round_corners
   utils
