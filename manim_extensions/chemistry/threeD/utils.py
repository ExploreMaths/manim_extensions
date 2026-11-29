# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

"""3D utilities for Manim chemistry.

This module provides OpenGL-based 3D geometry classes for chemistry visualizations.
"""

from typing import Any, cast

from manim import ORIGIN, PI, TAU
from manim.mobject.opengl.opengl_surface import OpenGLSurface
import numpy as np
from manim.typing import Point3D, VectorND, MatrixMN


class OpenGLSphere(OpenGLSurface):
    """A sphere rendered as an OpenGL surface.

    Parameters
    ----------
    center
        Center point of the sphere.
    **kwargs
        Additional keyword arguments passed to OpenGLSurface.

    Examples
    --------
    .. manim:: OpenGLSpherePreview
       :renderer: opengl
       :save_last_frame:

       from manim import *
       from manim_extensions.chemistry.threeD.utils import OpenGLSphere

       class OpenGLSpherePreview(ThreeDScene):
           def construct(self):
               self.set_camera_orientation(phi=70 * DEGREES, theta=30 * DEGREES)
               self.add(OpenGLSphere(radius=1.2, color=BLUE))

    .. code-block:: python

        from manim_extensions.chemistry.threeD.utils import OpenGLSphere

        sphere = OpenGLSphere(center=[0, 0, 0], radius=0.5)
    """

    def __init__(
        self,
        center: Point3D = ORIGIN,
        **kwargs: Any,  # explicit-any-ok: forwarded unchanged through Manim's untyped **kwargs boundary
    ) -> None:
        super().__init__(
            self.uv_func,
            u_range=(0, TAU),
            v_range=(0, PI),
            **kwargs,
        )

        self.shift(center)

    def uv_func(self, u: VectorND | None, v: VectorND) -> MatrixMN:
        """Compute sphere surface coordinates from azimuthal u and polar v angles.

        Parameters
        ----------
        u
            Azimuthal angle.
        v
            Polar angle.

        Returns
        -------
            The computed array.
        """
        u_arr = cast(VectorND, u)
        return np.array(
            [np.cos(u_arr) * np.sin(v), np.sin(u_arr) * np.sin(v), -np.cos(v)],
        )
