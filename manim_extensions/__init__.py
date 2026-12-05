# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

"""Public entry point for the Manim extensions package.

This package bundles small utility functions and reusable Manim mobjects for
common geometry, animation, and visualisation tasks.
"""

from importlib.metadata import version, PackageNotFoundError

try:
    __version__ = version(__name__)
except PackageNotFoundError:  # pragma: no cover - package not installed
    __version__ = "0.0.0"

from .animations import *
from .charts import *
from .geometry import *
from .mobjects import *
from .scenes import *
from . import arabic
from . import chemistry
from . import economics
from . import fontawesome
from . import machine_learning
from . import meshes
from . import mobject_svg
from . import physics
from . import pymunk
from . import qr_codes
from . import rubikscube
from . import svg_animations
from . import table
from . import weighted_line

__all__ = [
    "ChineseMathTex",
    "ColorText",
    "ConstantStrokeWidthScene",
    "CropImageMobject",
    "DEFAULT_CJK_FONT",
    "DEFAULT_MONO_FONT",
    "DEFAULT_PIE_COLORS",
    "ExtendedLine",
    "FadeInRandom",
    "FadeOutRandom",
    "FileTree",
    "GeoAngle",
    "GeoAnnularSector",
    "GeoAnnulus",
    "GeoArc",
    "GeoCircle",
    "GeoEllipse",
    "GeoLine",
    "GeoPolygon",
    "GeoRectangle",
    "GeoRegularPolygon",
    "GeoSector",
    "GeoSquare",
    "GeoTriangle",
    "GrowRandom",
    "HighLightWithLines",
    "LabelDot",
    "LaggedCreation",
    "ObjectBorder",
    "PassingRectangle",
    "PieChart",
    "PieChartSector",
    "PerpendicularLine",
    "PerpendicularSign",
    "ReversedWrite",
    "ShadowAround",
    "ShortenedLine",
    "tangent_point",
    "ThreeDVector",
    "Trail",
    "TreeDiagram",
    "TypeWriter",
    "UnHighLightWithLines",
    "get_vmobject_intersections",
    "vmobject_int",
    "VideoMobject",
    "WriteRandom",
    "arabic",
    "charts",
    "chemistry",
    "ease_in_bounce",
    "ease_in_out_bounce",
    "ease_out_bounce",
    "ease_out_elastic",
    "economics",
    "fontawesome",
    "machine_learning",
    "meshes",
    "mobject_svg",
    "physics",
    "pymunk",
    "qr_codes",
    "rubikscube",
    "svg_animations",
    "table",
    "weighted_line",
]
