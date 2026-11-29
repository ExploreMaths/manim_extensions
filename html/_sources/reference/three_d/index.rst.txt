.. SPDX-FileCopyrightText: 2026 FTZ-OPUS
.. SPDX-FileCopyrightText: 2026 ExploreMaths
.. SPDX-License-Identifier: MIT

Three-Dimensional Surface Scenes
================================

.. automodule:: manim_extensions.three_d

.. vendored-status:: FTZ-OPUS/manim-3d

**Original author:** `FTZ-OPUS <https://github.com/FTZ-OPUS>`_

**Source repository:** `GitHub <https://github.com/FTZ-OPUS/manim-3d>`_

**License:** MIT (see the upstream repository for the full license text)

``manim-3d`` supplies ready-made three-dimensional surface scenes, including
Gaussian, saddle, paraboloid, ellipsoid, torus, and hyperboloid presets.

The code is bundled inside ``manim_extensions`` as the
:mod:`~manim_extensions.three_d` subpackage.


.. inheritance-diagram:: manim_extensions.three_d.core.EllipsoidSurface manim_extensions.three_d.core.EllipsoidSurfaceScene manim_extensions.three_d.core.GaussianSurface manim_extensions.three_d.core.GaussianSurfaceScene manim_extensions.three_d.core.GraphSurfaceScene manim_extensions.three_d.core.HyperboloidOneSheet manim_extensions.three_d.core.HyperboloidOneSheetScene manim_extensions.three_d.core.ParaboloidSurface manim_extensions.three_d.core.ParaboloidSurfaceScene manim_extensions.three_d.core.SaddleSurface manim_extensions.three_d.core.SaddleSurfaceScene manim_extensions.three_d.core.TorusSurface manim_extensions.three_d.core.TorusSurfaceScene
   :parts: 1
   :private-bases:

Features
--------

- surface configuration classes such as
  :class:`~manim_extensions.three_d.core.GaussianSurface` and
  :class:`~manim_extensions.three_d.core.SaddleSurface`.
- ready-to-render scene classes for each preset surface.
- :func:`~manim_extensions.three_d.core.plan_timeline` beat planning.
- camera, axes, contour, flip, and annotation choreography.

Usage
-----

Create a complete Gaussian-surface scene with the fast pace:

.. manim:: ThreeDDemo
   :ref_classes: GaussianSurfaceScene

   from manim import *
   from manim_extensions.three_d import GaussianSurfaceScene

   class ThreeDDemo(GaussianSurfaceScene, pace="fast"):
       def construct(self):
           # The inherited presentation runs every enabled beat.
           super().construct()

Modules
-------

.. autosummary::
   :nosignatures:

   ~core

.. toctree::
   :hidden:
   :maxdepth: 1

   core

Constants
---------

.. autoall:: manim_extensions.three_d
   :types: data
