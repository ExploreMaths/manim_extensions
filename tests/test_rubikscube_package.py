# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

"""Tests for the rubikscube package entry point.

The package installs a painter-sort wrapper on ``ThreeDCamera`` at import
time and falls back through two metadata lookups for its version; both only
run once, so nothing else in the suite touches them.
"""

import importlib
import sys

import numpy as np
from manim import Square
from manim.camera.three_d_camera import ThreeDCamera

import manim_extensions.rubikscube as rubikscube


def test_install_is_idempotent() -> None:
    """A second install leaves the already patched method in place."""
    rubikscube._install_grouped_depth_sorting()
    patched = ThreeDCamera.get_mobjects_to_display
    rubikscube._install_grouped_depth_sorting()
    assert ThreeDCamera.get_mobjects_to_display is patched
    assert getattr(ThreeDCamera, "_manim_extensions_grouped_z_key", False)


def test_grouped_sorting_orders_by_rotated_depth() -> None:
    """3D mobjects sort by projected depth; flat ones keep to the back."""
    rubikscube._install_grouped_depth_sorting()
    near = Square(shade_in_3d=True).move_to(np.array([0.0, 0.0, 1.0]))
    far = Square(shade_in_3d=True).move_to(np.array([0.0, 0.0, -1.0]))
    flat = Square()

    camera = ThreeDCamera()
    camera.get_rotation_matrix = lambda: np.eye(3)  # type: ignore[method-assign]
    ordered = camera.get_mobjects_to_display([near, far, flat])

    assert [mob for mob in ordered if mob is not flat] == [far, near]
    assert ordered[-1] is flat


def test_version_falls_back_to_the_distribution() -> None:
    """A missing sub-distribution falls back to the main one."""
    real = importlib.metadata.version

    def fake(name: str) -> str:
        if name.endswith(".rubikscube"):
            raise importlib.metadata.PackageNotFoundError(name)
        return "9.9.9"

    importlib.metadata.version = fake
    try:
        module = importlib.reload(rubikscube)
        assert module.__version__ == "9.9.9"
    finally:
        importlib.metadata.version = real
        importlib.reload(rubikscube)


def test_version_falls_back_to_unknown() -> None:
    """Two failed lookups yield the placeholder version."""
    real = importlib.metadata.version

    def fake(name: str) -> str:
        raise importlib.metadata.PackageNotFoundError(name)

    importlib.metadata.version = fake
    try:
        module = importlib.reload(rubikscube)
        assert module.__version__ == "unknown"
    finally:
        importlib.metadata.version = real
        importlib.reload(rubikscube)


def test_reload_does_not_double_patch() -> None:
    """Reloading the package keeps a single wrapper on the camera."""
    before = ThreeDCamera.get_mobjects_to_display
    importlib.reload(rubikscube)
    assert ThreeDCamera.get_mobjects_to_display is before
    assert "manim_extensions.rubikscube" in sys.modules
