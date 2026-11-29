.. SPDX-FileCopyrightText: 2020 manim-kindergarten
.. SPDX-FileCopyrightText: 2026 ExploreMaths
.. SPDX-License-Identifier: MIT

Geometry
========

.. automodule:: manim_extensions.geometry

This module contains geometric helpers that operate directly on Manim
mobjects.  :class:`~manim_extensions.geometry.PerpendicularLine` and
:class:`~manim_extensions.geometry.PerpendicularSign` build construction
mobjects from analytic geometry, :func:`~manim_extensions.geometry.tangent_point`
finds the tangent point of a circle through two points, and
:func:`~manim_extensions.geometry.vmobject_int` works with *any* two
:class:`~manim.mobject.types.vectorized_mobject.VMobject` instances — circles,
lines, arcs, polygons, parametric curves, text, groups, and so on — by
intersecting their cubic Bézier outlines, so it needs no special cases for
particular mobject types.  They are useful for analytic geometry tasks inside
a :class:`~manim.scene.scene.Scene`.

Classes
-------

.. autosummary::
   :nosignatures:

   PerpendicularLine
   PerpendicularSign

Functions
---------

.. autoall:: manim_extensions.geometry
   :types: function

.. toctree::
   :hidden:
   :maxdepth: 1

   geometry.PerpendicularLine
   geometry.PerpendicularSign
