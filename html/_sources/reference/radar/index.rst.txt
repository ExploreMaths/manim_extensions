.. SPDX-FileCopyrightText: 2026 FTZ-OPUS
.. SPDX-FileCopyrightText: 2026 ExploreMaths
.. SPDX-License-Identifier: MIT

Radar Charts
============

.. automodule:: manim_extensions.radar

.. vendored-status:: FTZ-OPUS/manim-radar

**Original author:** `FTZ-OPUS <https://github.com/FTZ-OPUS>`_

**Source repository:** `GitHub <https://github.com/FTZ-OPUS/manim-radar>`_

**License:** MIT (see the upstream repository for the full license text)

``manim-radar`` provides animated radar (spider) charts, comparison layouts,
reveal and morph animations, and a reusable radar reel.

The code is bundled inside ``manim_extensions`` as the
:mod:`~manim_extensions.radar` subpackage.


.. inheritance-diagram:: manim_extensions.radar.animations.GlitchFlash manim_extensions.radar.animations.RadarBurstIn manim_extensions.radar.animations.RadarFade manim_extensions.radar.animations.RadarMorph manim_extensions.radar.animations.RadarReveal manim_extensions.radar.animations.Ring manim_extensions.radar.animations.Shockwave manim_extensions.radar.backdrop.DeepSpace manim_extensions.radar.camera.CameraRig manim_extensions.radar.chart.RadarChart manim_extensions.radar.chart.Series manim_extensions.radar.config.RadarConfig manim_extensions.radar.config.TextKwargs manim_extensions.radar.data.RadarData manim_extensions.radar.legacy.RadarV1Scene manim_extensions.radar.legacy.RadarV2Scene manim_extensions.radar.numbers.RollingNumber manim_extensions.radar.overflow.OverflowRadarChart manim_extensions.radar.poly.PolyMorph manim_extensions.radar.poly.PolyRadarChart manim_extensions.radar.reel.RadarReel manim_extensions.radar.theme.RadarTheme
   :parts: 1
   :private-bases:

Features
--------

- :class:`~manim_extensions.radar.chart.RadarChart` with reveal and morph animations.
- :class:`~manim_extensions.radar.data.RadarData` snapshots and overflow-aware scaling.
- :class:`~manim_extensions.radar.overflow.OverflowRadarChart` and
  :class:`~manim_extensions.radar.poly.PolyRadarChart` variants.
- :class:`~manim_extensions.radar.reel.RadarReel` for sequenced comparisons.
- built-in themes, styles, rolling numbers, and camera rigs.

Usage
-----

Reveal a radar chart built from four axes:

.. manim:: RadarChartDemo
   :ref_classes: RadarChart

   from manim import *
   from manim_extensions.radar import RadarChart

   class RadarChartDemo(Scene):
       def construct(self):
           chart = RadarChart(
               axes=["Speed", "Power", "Range", "Comfort"],
               values=[8, 6, 7, 9],
               title="Demo",
           )
           self.play(chart.reveal())
           self.wait()

Modules
----------

.. autosummary::
   :nosignatures:

   ~animations
   ~backdrop
   ~camera
   ~chart
   ~cli
   ~config
   ~data
   ~legacy
   ~numbers
   ~overflow
   ~poly
   ~reel
   ~theme
   ~utils

.. toctree::
   :hidden:
   :maxdepth: 1

   animations
   backdrop
   camera
   chart
   cli
   config
   data
   legacy
   numbers
   overflow
   poly
   reel
   theme
   utils

Constants
---------

.. autoall:: manim_extensions.radar
   :types: data
