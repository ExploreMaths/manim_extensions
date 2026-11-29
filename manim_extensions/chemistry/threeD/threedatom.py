# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

"""3D atom representation for Manim chemistry.

This module provides the :class:`~manim_extensions.chemistry.threeD.threedatom.ThreeDAtom` class for rendering atoms in 3D.
"""

from typing import Any

# unlinked-class-ok: Element

import numpy as np

from .utils import OpenGLSphere
from ..element import Element
from manim.typing import Point3D


class ThreeDAtom(OpenGLSphere):
    """Used to draw a sphere which represents an atom.
    Uses an Element to get data.

    Parameters
    ----------
    element
        The element whose data (color) is used to draw the atom.
    coords
        3D coordinates of the atom center.
    **kwargs
        Additional keyword arguments passed to :class:`~manim_extensions.chemistry.threeD.utils.OpenGLSphere`.

    Examples
    --------
    .. code-block:: python

        import numpy as np
        from manim_extensions.chemistry.threeD.threedatom import ThreeDAtom
        from manim_extensions.chemistry.utils.utils import get_element

        atom = ThreeDAtom(get_element("C"), coords=np.array([0.0, 0.0, 0.0]))
    """

    def __init__(
        self,
        element: Element,
        coords: Point3D = np.array([0, 0, 0]),
        **kwargs: Any,  # explicit-any-ok: forwarded unchanged through Manim's untyped **kwargs boundary
    ) -> None:
        setattr(self, "center", coords)
        self.coords = coords
        self.element = element

        element_color = getattr(element, "color", None) or getattr(
            element, "cpk_color", "#ff00ff"
        )
        super().__init__(center=coords, color=element_color, **kwargs)
        self.scale(0.25)
