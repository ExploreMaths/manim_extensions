# SPDX-FileCopyrightText: 2021 KingWampy
# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

"""Individual cubie used by the Rubik's Cube mobject."""

from typing import Literal

from manim.constants import DOWN, IN, LEFT, OUT, RIGHT, UP
from manim.utils.color import BLACK
from manim import ManimColor, Square, VGroup, z_to_vector
from .cube_utils import get_faces_of_cubie

import numpy as np
from manim.typing import Point3D


class Cubie(VGroup):
    """One small cube element composing a larger Rubik's Cube.

    .. doc-example-covers: get_face


    Each cubie carries the six face tiles used to represent the cube state and
    owns its own 3D orientation within the parent :class:`~manim_extensions.rubikscube.cube.RubiksCube`.

    Parameters
    ----------
    x
        X coordinate of the cubie within the cube grid.
    y
        Y coordinate of the cubie within the cube grid.
    z
        Z coordinate of the cubie within the cube grid.
    dim
        Dimension of the parent cube (e.g. 3 for a 3x3x3 cube).
    colors
        Face colours in the order Up, Right, Front, Down, Left, Back.

    Examples
    --------
    .. manim:: Cubie

       from manim import *
       from manim_extensions.rubikscube import RubiksCube

       class Cubie(ThreeDScene):
           def construct(self):
               cube = RubiksCube().scale(0.6)
               self.move_camera(phi=50 * DEGREES, theta=160 * DEGREES,
                                frame_center=cube.get_center())
               self.play(FadeIn(cube))
               corner = cube.cubies[0, 0, 2]
               self.play(Indicate(corner))
               self.play(Indicate(corner.get_face("U")))
               self.wait()
    """

    def __init__(
        self, x: int, y: int, z: int, dim: int, colors: list[ManimColor | str]
    ) -> None:
        self.dimensions = dim
        self.colors = colors
        self.position = np.array([x, y, z])
        self.faces: dict[tuple[float, ...], Square] = {}
        super().__init__()

    def get_position(self) -> Point3D:
        """Return the cubie's current position in 3-D space.

        Returns
        -------
            The :math:`(x, y, z)` position of the cubie.
        """
        return self.position

    def get_rounded_center(self) -> tuple[float, float, float]:
        """Return the cubie's position with coordinates rounded to 3 decimal places.

        Returns
        -------
            The rounded :math:`(x, y, z)` coordinates.
        """
        return (
            round(self.get_x(), 3),
            round(self.get_y(), 3),
            round(self.get_z(), 3),
        )

    def generate_points(self) -> "Cubie":
        """Construct the six square faces that correspond to this cubie.

        Returns
        -------
            The constructed object itself.
        """
        faces = np.array(
            get_faces_of_cubie(
                self.dimensions, (self.position[0], self.position[1], self.position[2])
            )
        ).tolist()
        i = 0
        for vect in OUT, DOWN, LEFT, IN, UP, RIGHT:
            face = Square(side_length=2, shade_in_3d=True, stroke_width=3)
            if vect.tolist() in faces:
                face.set_fill(self.colors[i], 1)
            else:
                face.set_fill(BLACK, 1)

            face.flip()
            face.shift(2 * OUT / 2.0)
            face.apply_matrix(z_to_vector(vect))

            # Group the six faces under this cubie for 3D depth sorting: with
            # ThreeDCamera's grouped z-key, the sorting key becomes the cubie
            # centre (primary) plus each face's own depth (secondary). This
            # keeps all faces of one cubie moving together during rotation,
            # avoiding the depth-order flicker that comes from sorting the
            # 162 individual faces independently.
            setattr(face, "z_index_group", self)

            self.faces[tuple(vect)] = face
            self.add(face)
            i += 1
        return self

    def get_face(self, face: Literal["F", "B", "U", "D", "L", "R"]) -> Square:
        """Return the face tile corresponding to a cube label.

        Parameters
        ----------
        face
            Single-character face label: ``'F'`` (front), ``'B'`` (back),
            ``'R'`` (right), ``'L'`` (left), ``'U'`` (up), ``'D'`` (down).

        Returns
        -------
            The face tile mobject for the given label.
        """
        if face == "F":
            return self.faces[tuple(LEFT)]
        elif face == "B":
            return self.faces[tuple(RIGHT)]
        elif face == "R":
            return self.faces[tuple(DOWN)]
        elif face == "L":
            return self.faces[tuple(UP)]
        elif face == "U":
            return self.faces[tuple(OUT)]
        elif face == "D":
            return self.faces[tuple(IN)]

    def init_colors(
        self, *args: object, **kwargs: object
    ) -> (
        "Cubie"
    ):  # explicit-any-ok: forwarded unchanged through Manim's untyped *args/**kwargs boundary
        """Apply fill, stroke, and background-stroke colours to the cubie.

        Parameters
        ----------
        *args
            Positional arguments forwarded to the colour helpers.
        **kwargs
            Keyword arguments forwarded to the colour helpers.

        Returns
        -------
            The resulting value.
        """
        self.set_fill(
            color=self.fill_color or self.color, opacity=self.fill_opacity, family=False
        )
        self.set_stroke(
            color=self.stroke_color or self.color,
            width=self.stroke_width,
            opacity=self.stroke_opacity,
            family=False,
        )
        self.set_background_stroke(
            color=self.background_stroke_color,
            width=self.background_stroke_width,
            opacity=self.background_stroke_opacity,
            family=False,
        )
        return self
