# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

"""Coverage for remaining mesh validation branches."""

import numpy as np
import pytest
from manim import Scene, tempconfig

from manim_extensions.meshes.exceptions import InvalidMeshException
from manim_extensions.meshes.models.data_models.mesh import Mesh
from manim_extensions.meshes.models.manim_models.basic_mesh import Manim2DMesh
from manim_extensions.meshes.models.manim_models.triangle_mesh import (
    TriangleManim2DMesh,
)

POINTS = [
    [0.0, 0.0, 0.0],
    [1.0, 0.0, 0.0],
    [1.0, 1.0, 0.0],
    [0.0, 1.0, 0.0],
    [2.0, 1.0, 0.0],
]


@pytest.fixture(autouse=True)
def _config():
    with tempconfig({"dry_run": True, "disable_caching": True, "renderer": "cairo"}):
        yield


@pytest.fixture()
def triangle_mesh():
    return TriangleManim2DMesh(Mesh(POINTS, [[0, 1, 2], [0, 2, 3], [1, 4, 2]]))


def test_two_dimensional_mesh_rejects_four_dimensions() -> None:
    mesh = Mesh(
        np.array(
            [[0, 0, 0, 0], [1, 0, 0, 0], [0, 1, 0, 0]],
            dtype=float,
        ),
        [[0, 1, 2]],
    )

    with pytest.raises(InvalidMeshException, match="Dim 2 or 3"):
        Manim2DMesh(mesh)


def test_edge_flip_uses_default_run_time(triangle_mesh) -> None:
    scene = Scene()

    triangle_mesh.edge_flip(scene, 0, 1)

    assert len(triangle_mesh.mesh.faces) == 3


def test_edge_flip_rejects_quad_faces(triangle_mesh) -> None:
    triangle_mesh.mesh.faces[0] = np.array([0, 1, 2, 3])

    with pytest.raises(ValueError, match="must be triangles"):
        triangle_mesh.edge_flip(Scene(), 0, 1)


def test_edge_flip_rejects_faces_without_shared_edge(triangle_mesh) -> None:
    triangle_mesh.mesh.faces[1] = np.array([3, 4, 0])

    with pytest.raises(ValueError, match="share exactly one edge"):
        triangle_mesh.edge_flip(Scene(), 0, 1)
