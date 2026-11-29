# SPDX-FileCopyrightText: 2022 bmmtstb, 99Vicky
# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

"""2D triangle manim mesh with functionality useful for delaunay meshes."""

from typing import Any

from manim.mobject.opengl.opengl_compatibility import ConvertToOpenGL

# python imports
# third-party imports
from manim import Scene
import numpy as np

# local imports
from ...exceptions import InvalidMeshException
from ..data_models.mesh import Mesh
from .basic_mesh import Manim2DMesh


class TriangleManim2DMesh(Manim2DMesh, metaclass=ConvertToOpenGL):
    """2D :class:`~manim_extensions.meshes.models.data_models.mesh.Mesh` implementation that has additional methods especially for triangles.

    Parameters
    ----------
    mesh
        The mesh data model. Must consist only of triangles.
    args
        Positional arguments forwarded to the parent :class:`~manim_extensions.meshes.models.manim_models.basic_mesh.Manim2DMesh`.
    **kwargs
        Additional keyword arguments forwarded to the parent class.

        Possible keyword arguments (see :data:`~manim_extensions.meshes.params.BM2DM`):

        * ``display_vertices``: whether to display the vertices
        * ``display_edges``: whether to display the edges
        * ``display_faces``: whether to display the faces
        * ``clear_vertices``: whether to clear the vertices after WHAT?
        * ``clear_edges``: whether to clear the edges after WHAT?
        * ``clear_faces``: whether to clear the faces after WHAT?
        * ``edges_color``: color of the edges
        * ``edges_width``: width of the lines of the edges
        * ``faces_color``: color of the faces
        * ``faces_opacity``: opacity of the faces
        * ``verts_color``: color of the vertices.

    Examples
    --------
    .. manim:: TriangleManim2DMeshScene

       from manim import *
       from manim_extensions.meshes.models.data_models.mesh import Mesh
       from manim_extensions.meshes.models.manim_models.triangle_mesh import TriangleManim2DMesh

       class TriangleManim2DMeshScene(Scene):
           def construct(self):
               vertices = [[0, 0, 0], [2, 0, 0], [2, 2, 0], [0, 2, 0]]
               faces = [[0, 1, 2], [0, 2, 3]]
               mesh_data = Mesh(vertices, faces)
               tm = TriangleManim2DMesh(mesh_data)
               self.play(FadeIn(tm.faces), FadeIn(tm.edges))
               # flip the diagonal shared by the two triangles
               self.wait(0.5)
               tm.edge_flip(self, 0, 1)
               self.wait()
    """

    # pylint:disable=abstract-method
    def __init__(
        self, mesh: Mesh, *args: Any, **kwargs: Any
    ) -> (
        None
    ):  # explicit-any-ok: forwarded unchanged to a dynamically dispatched callable
        if any(len(face) != 3 for face in mesh.faces):
            raise InvalidMeshException("Mesh must only consist of triangles!")
        # init Manim2DMesh
        super().__init__(mesh, *args, **kwargs)

    def edge_flip(
        self,
        scene: Scene,
        face_idx_1: int,
        face_idx_2: int,
        **kwargs: object,  # explicit-any-ok: forwarded unchanged through Manim's untyped *args/**kwargs boundary
    ) -> None:
        """Flip the shared edge between two adjacent triangle faces.

        The edge connecting the two non-shared vertices of the original
        triangles becomes the new shared edge.  Raises an error if the
        faces are not both triangles or do not share exactly one edge.

        Parameters
        ----------
        scene
            The scene in which the animation is played.
        face_idx_1
            Index of the first triangle face.
        face_idx_2
            Index of the second triangle face (must share an edge with the first).
        **kwargs
            Forwarded to :meth:`~manim.scene.scene.Scene.play` / ``animate`` (e.g. ``run_time``).

        Raises
        ------
        ValueError
            If either face is not a triangle or the faces do not share
            exactly one edge.
        """
        face_arr_1 = self.mesh.faces[face_idx_1]
        face_arr_2 = self.mesh.faces[face_idx_2]
        if len(face_arr_1) != 3 or len(face_arr_2) != 3:
            raise ValueError("Faces must be triangles!")
        mask_1, mask_2 = np.isin(face_arr_1, face_arr_2), np.isin(
            face_arr_2, face_arr_1
        )
        if mask_1.sum() != 2:
            raise ValueError("Faces must share exactly one edge!")
        # currently ignores resulting winding order (should this be fixed?)
        v_1, v_2 = face_arr_1[~mask_1][0], face_arr_2[~mask_2][0]  # new shared edge
        v_3_a, v_3_b = (
            face_arr_1[mask_1][0],
            face_arr_1[mask_1][1],
        )  # new unshared vertices
        old_edge = self.get_edge(
            self.mesh.get_edge_index(tuple(sorted([v_3_a, v_3_b])))
        )
        self.mesh.update_face(face_idx_1, np.array([v_1, v_2, v_3_a]))
        self.mesh.update_face(face_idx_2, np.array([v_1, v_2, v_3_b]))
        anims = []
        if "run_time" not in kwargs:
            kwargs["run_time"] = 1
        if self.display_faces:
            for face_idx in [face_idx_1, face_idx_2]:
                face_indices = self.mesh.faces[face_idx]
                triangle = [self.mesh.get_3d_vertices()[i] for i in face_indices]
                face_mob = self.get_face(face_idx)
                new_face = face_mob.copy()
                new_face.set_points_as_corners(
                    [triangle[0], triangle[1], triangle[2], triangle[0]],
                )
                anims.append(face_mob.animate.become(new_face))
        if self.display_edges:
            self.edges.remove(old_edge)
            self.edges.insert(
                self.mesh.get_edge_index(tuple(sorted([v_1, v_2]))), old_edge
            )
            new_edge = old_edge.copy()
            new_edge.set_points_as_corners(
                [self.mesh.get_3d_vertices()[v_1], self.mesh.get_3d_vertices()[v_2]]
            )
            anims.append(old_edge.animate.become(new_edge))
        if len(anims) > 0:
            scene.play(*anims)
