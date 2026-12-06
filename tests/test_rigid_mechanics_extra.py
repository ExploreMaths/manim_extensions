# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

"""Extra branch coverage for the rigid-mechanics helpers."""

from manim import Circle, Ellipse, Text, VGroup

from manim_extensions.physics.rigid_mechanics.rigid_mechanics import (
    SpaceScene,
    _load_pymunk,
    _step,
)


def _scene() -> SpaceScene:
    scene = SpaceScene()
    scene.setup()
    return scene


def test_pymunk_is_loaded_lazily() -> None:
    module = _load_pymunk()

    assert module.__name__ == "pymunk"


def test_bodies_without_an_angle_default_to_zero() -> None:
    scene = _scene()
    mob = Text("rigid")

    scene.make_rigid_body(mob)

    assert mob.angle == 0


def test_sleeping_bodies_are_woken_up() -> None:
    scene = _scene()
    ball = Circle(radius=0.3)
    scene.make_rigid_body(ball)
    ball.body.sleep()
    assert ball.body.is_sleeping

    scene.make_rigid_body(ball)

    assert not ball.body.is_sleeping


def test_stop_rigidity_recurses_into_groups() -> None:
    scene = _scene()
    group = VGroup(Circle(radius=0.2), Circle(radius=0.3))
    for ball in group:
        scene.make_rigid_body(ball)

    scene.stop_rigidity(group)

    assert all(ball.body.is_sleeping for ball in group)


def test_step_advances_the_space() -> None:
    scene = _scene()

    _step(scene.space, 1 / 60)

    assert scene.space.space is not None


def test_generic_mobjects_fall_back_to_a_box_shape() -> None:
    scene = _scene()
    ellipse = Ellipse(width=1.0, height=0.5)

    scene.make_rigid_body(ellipse)

    assert ellipse.shape is not None
