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
:func:`~manim_extensions.geometry.get_vmobject_intersections` works with *any* two
:class:`~manim.mobject.types.vectorized_mobject.VMobject` instances — circles,
lines, arcs, polygons, parametric curves, text, groups, and so on — by
intersecting their cubic Bézier outlines, so it needs no special cases for
particular mobject types.

The ``Geo`` subclasses extend Manim's built-in geometry classes with read-only
measurement properties and construction methods: :class:`~manim_extensions.geometry.GeoLine`,
:class:`~manim_extensions.geometry.GeoCircle`, :class:`~manim_extensions.geometry.GeoEllipse`,
:class:`~manim_extensions.geometry.GeoArc`, :class:`~manim_extensions.geometry.GeoSector`,
:class:`~manim_extensions.geometry.GeoAnnulus`, :class:`~manim_extensions.geometry.GeoAnnularSector`,
:class:`~manim_extensions.geometry.GeoPolygon`, :class:`~manim_extensions.geometry.GeoTriangle`,
:class:`~manim_extensions.geometry.GeoRegularPolygon`, :class:`~manim_extensions.geometry.GeoRectangle`,
:class:`~manim_extensions.geometry.GeoSquare`, and :class:`~manim_extensions.geometry.GeoAngle`.
They keep the original constructors and expose computed centres, lengths, areas,
centres, and construction mobjects for use inside a
:class:`~manim.scene.scene.Scene`.

Classes
-------

.. autosummary::
   :nosignatures:

   GeoAngle
   GeoAnnularSector
   GeoAnnulus
   GeoArc
   GeoCircle
   GeoEllipse
   GeoLine
   GeoPolygon
   GeoRectangle
   GeoRegularPolygon
   GeoSector
   GeoSquare
   GeoTriangle
   PerpendicularLine
   PerpendicularSign

Functions
---------

.. autoall:: manim_extensions.geometry
   :types: function

.. toctree::
   :hidden:
   :maxdepth: 1

   geometry.GeoAngle
   geometry.GeoAnnularSector
   geometry.GeoAnnulus
   geometry.GeoArc
   geometry.GeoCircle
   geometry.GeoEllipse
   geometry.GeoLine
   geometry.GeoPolygon
   geometry.GeoRectangle
   geometry.GeoRegularPolygon
   geometry.GeoSector
   geometry.GeoSquare
   geometry.GeoTriangle
   geometry.PerpendicularLine
   geometry.PerpendicularSign
