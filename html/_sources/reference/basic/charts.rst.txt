.. SPDX-FileCopyrightText: 2024 Merzlikin Matvey
.. SPDX-FileCopyrightText: 2026 ExploreMaths
.. SPDX-License-Identifier: MIT

Pie charts
==========

.. automodule:: manim_extensions.charts

This module renders proportional data as a ring of annular sectors with one
label per segment.  :class:`~manim_extensions.charts.PieChart` accepts a
mapping, a plain sequence of values, or an explicit ``(labels, values)``
pair, and exposes the generated sectors and label texts so a scene can
animate them individually.  :data:`~manim_extensions.charts.DEFAULT_PIE_COLORS`
holds the palette used when no colours are given.

Classes
-------

.. autosummary::
   :nosignatures:

   PieChart
   PieChartSector

Type Aliases
------------

.. autoall:: manim_extensions.charts
   :types: typealias

Constants
---------

.. autoall:: manim_extensions.charts
   :types: data

.. toctree::
   :hidden:
   :maxdepth: 1

   charts.PieChart
   charts.PieChartSector
