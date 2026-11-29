# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT
# patched: lazy-import pymunk (physics extra)

""":class:`~manim_extensions.physics.rigid_mechanics.rigid_mechanics.Space` scene for Pymunk physics.

This module provides the :class:`~manim_extensions.pymunk.space.SpaceScene.SpaceScene` class for creating physics simulations with Pymunk.
"""

from __future__ import annotations
from collections.abc import Callable
from typing import Any, TYPE_CHECKING, cast

from manim import Mobject, ZoomedScene

from .VSpace import PymunkMobject, VSpace
from ..constraints.constraint import VConstraint
from ..utils.logger_tool import manim_pymunk_logger

from ...utils.deps import require

if TYPE_CHECKING:
    import pymunk


class SpaceScene(ZoomedScene):
    """A scene that hosts and manages a Pymunk physics simulation.

    When the actual relative angle deviates from the target angle,
    the spring torque pulls it back; the damping torque dampens the oscillation.

    Parameters
    ----------
    gravity
        The gravity acceleration vector :math:`(g_x, g_y)` applied to the physical
        space.
    **kwargs
        Forwarded to the parent :class:`~manim.scene.zoomed_scene.ZoomedScene`.

    Examples
    --------
    .. manim:: SpaceSceneUsage

       from manim import *
       from manim_extensions.pymunk import *

       class SpaceSceneUsage(SpaceScene):
           def construct(self):
               # a floor and three balls driven by the Pymunk physics space
               floor = Line(LEFT * 6, RIGHT * 6, stroke_width=8, color=GREY)
               floor.to_edge(DOWN, buff=0.5)
               wall1 = Line([-6, -3.5, 0], [-6, 3.5, 0], stroke_width=8, color=GREY)
               wall2 = Line([6, -3.5, 0], [6, 3.5, 0], stroke_width=8, color=GREY)
               ceiling = Line([-6, 3.5, 0], [6, 3.5, 0], stroke_width=8, color=GREY)
               walls = VGroup(floor, wall1, wall2, ceiling)
               balls = VGroup(*[
                   Circle(radius=0.3, color=BLUE, fill_opacity=0.8).move_to(
                       UP * 3 + (i - 1) * RIGHT
                   )
                   for i in range(3)
               ])
               self.play(FadeIn(walls), FadeIn(balls))
               self.add_static_body(floor, wall1, wall2, ceiling)
               self.add_dynamic_body(*balls)
               self.add_shapes_filter(*balls, group=1)
               self.apply_impulse_at_world_point(
                   balls[0], impulse=(4, 2, 0), point=tuple(balls[0].get_center())
               )
               self.wait(6)
    """

    def __init__(
        self,
        gravity: tuple[float, float] = (0, -9.81),
        **kwargs: Any,  # explicit-any-ok: forwarded unchanged through Manim's untyped **kwargs boundary
    ) -> None:
        super().__init__(**kwargs)
        self.vspace = VSpace(gravity=gravity)
        manim_pymunk_logger.debug("SpaceScene initional~")

    def setup(self) -> None:
        """Instance initialization configuration.
        Automatically add physical space to the scene and start the physics state updater.
        """
        self.add(self.vspace)
        self.vspace.init_updater()

    def add_shapes_filter(
        self,
        *mobs: Mobject,
        group: int = 0,
        categories: int = 4294967295,
        mask: int = 4294967295,
    ) -> None:
        """Sets the collision filter for the shapes associated with the given Mobjects.
        This determines which shapes can collide with each other based on groups,
        categories, and masks.

        Parameters
        ----------
        mobs
            The Mobjects whose physical shapes will have the filter applied.
        group
            A group ID. Shapes in the same non-zero group do not collide.
            Useful for creating multi-part objects where internal parts ignore each other.
        categories
            A bitmask of the categories this shape belongs to.
        mask
            A bitmask of the categories this shape can collide with.
        """
        for mob in mobs:
            self.vspace._add_shape_filter(
                cast(PymunkMobject, mob), group, categories, mask
            )

    def add_static_body(
        self,
        *mobs: Mobject,
        family_members: bool = False,
        is_solid: bool = True,
        # shapes-related
        elasticity: float = 0.8,
        friction: float = 0.8,
        density: float = 1.0,
        sensor: bool = False,
        surface_velocity: tuple[float, float] = (0.0, 0.0),
        # body-related
        center_of_gravity: tuple[float, float] = (0.0, 0.0),
        velocity: tuple[float, float] = (0.0, 0.0),
        angular_velocity: float = 0.0,
    ) -> None:
        """Adds Mobjects to the physical space as static bodies.
        Static bodies do not move under the influence of gravity or collisions
        and are typically used for environment boundaries like floors and walls.

        Parameters
        ----------
        mobs
            The Mobjects to be treated as static physical objects.
        family_members
            If True, all sub-mobjects (children) will also be added to the physical space.
        is_solid
            Determines if the body is solid. If False, it might be treated as a hollow
            boundary or wireframe depending on the implementation.
        elasticity
            The elasticity (restitution) of the shape. A value of 0.0 means no bounce,
            while 1.0 represents a perfectly elastic collision.
        friction
            The friction coefficient. Determines how much the object resists
            sliding along surfaces.
        density
            The density of the object. For static bodies, this is primarily used
            to calculate mass if the body is ever converted to dynamic.
        sensor
            If True, the shape will detect collisions but will not produce a
            physical collision response (objects will pass through it).
        surface_velocity
            The surface velocity of the shape. Useful for creating conveyor
            belt effects.
        center_of_gravity
            The center of gravity relative to the :class:`~manim.mobject.mobject.Mobject`'s center.
        velocity
            The initial linear velocity of the body. Though static, this can
            affect how objects bounce off it.
        angular_velocity
            The initial angular velocity of the body.
        """
        pymunk = require("physics", "pymunk")
        self.add(*mobs)
        for mob in mobs:
            targets = mob.family_members_with_points() if family_members else [mob]
            for target in targets:
                # Pass every variable explicitly
                self.vspace.set_body_and_shapes(
                    cast(PymunkMobject, target),
                    body_type=pymunk.Body.STATIC,
                    is_solid=is_solid,
                    # shapes mapping
                    elasticity=elasticity,
                    friction=friction,
                    density=density,
                    sensor=sensor,
                    surface_velocity=surface_velocity,
                    # body mapping
                    center_of_gravity=center_of_gravity,
                    velocity=velocity,
                    angular_velocity=angular_velocity,
                )

    def add_dynamic_body(
        self,
        *mobs: Mobject,
        family_members: bool = False,
        is_solid: bool = True,
        # shapes-related
        elasticity: float = 0.8,
        friction: float = 0.8,
        density: float = 1.0,
        sensor: bool = False,
        surface_velocity: tuple[float, float] = (0.0, 0.0),
        # body-related
        center_of_gravity: tuple[float, float] = (0.0, 0.0),
        velocity: tuple[float, float] = (0.0, 0.0),
        angular_velocity: float = 0.0,
    ) -> None:
        """Adds Mobjects to the physical space as static bodies.
        Static bodies do not move under the influence of gravity or collisions
        and are typically used for environment boundaries like floors and walls.

        Parameters
        ----------
        mobs
            The Mobjects to be treated as static physical objects.
        family_members
            If True, all sub-mobjects (children) will also be added to the physical space.
        is_solid
            Determines if the body is solid. If False, it might be treated as a hollow
            boundary or wireframe depending on the implementation.
        elasticity
            The elasticity (restitution) of the shape. A value of 0.0 means no bounce,
            while 1.0 represents a perfectly elastic collision.
        friction
            The friction coefficient. Determines how much the object resists
            sliding along surfaces.
        density
            The density of the object. For static bodies, this is primarily used
            to calculate mass if the body is ever converted to dynamic.
        sensor
            If True, the shape will detect collisions but will not produce a
            physical collision response (objects will pass through it).
        surface_velocity
            The surface velocity of the shape. Useful for creating conveyor
            belt effects.
        center_of_gravity
            The center of gravity relative to the :class:`~manim.mobject.mobject.Mobject`'s center.
        velocity
            The initial linear velocity of the body. Though static, this can
            affect how objects bounce off it.
        angular_velocity
            The initial angular velocity of the body.
        """
        pymunk = require("physics", "pymunk")
        self.add(*mobs)
        for mob in mobs:
            targets = mob.family_members_with_points() if family_members else [mob]
            for target in targets:
                # Pass every variable explicitly
                self.vspace.set_body_and_shapes(
                    cast(PymunkMobject, target),
                    body_type=pymunk.Body.DYNAMIC,
                    is_solid=is_solid,
                    # shapes mapping
                    elasticity=elasticity,
                    friction=friction,
                    density=density,
                    sensor=sensor,
                    surface_velocity=surface_velocity,
                    # body mapping
                    center_of_gravity=center_of_gravity,
                    velocity=velocity,
                    angular_velocity=angular_velocity,
                )

    def add_kinematic_body(
        self,
        *mobs: Mobject,
        family_members: bool = False,
        is_solid: bool = True,
        # shapes-related
        elasticity: float = 0.8,
        friction: float = 0.8,
        density: float = 1.0,
        sensor: bool = False,
        surface_velocity: tuple[float, float] = (0.0, 0.0),
        # body-related
        center_of_gravity: tuple[float, float] = (0.0, 0.0),
        velocity: tuple[float, float] = (0.0, 0.0),
        angular_velocity: float = 0.0,
    ) -> None:
        """Adds Mobjects to the physical space as static bodies.
        Static bodies do not move under the influence of gravity or collisions
        and are typically used for environment boundaries like floors and walls.

        Parameters
        ----------
        mobs
            The Mobjects to be treated as static physical objects.
        family_members
            If True, all sub-mobjects (children) will also be added to the physical space.
        is_solid
            Determines if the body is solid. If False, it might be treated as a hollow
            boundary or wireframe depending on the implementation.
        elasticity
            The elasticity (restitution) of the shape. A value of 0.0 means no bounce,
            while 1.0 represents a perfectly elastic collision.
        friction
            The friction coefficient. Determines how much the object resists
            sliding along surfaces.
        density
            The density of the object. For static bodies, this is primarily used
            to calculate mass if the body is ever converted to dynamic.
        sensor
            If True, the shape will detect collisions but will not produce a
            physical collision response (objects will pass through it).
        surface_velocity
            The surface velocity of the shape. Useful for creating conveyor
            belt effects.
        center_of_gravity
            The center of gravity relative to the :class:`~manim.mobject.mobject.Mobject`'s center.
        velocity
            The initial linear velocity of the body. Though static, this can
            affect how objects bounce off it.
        angular_velocity
            The initial angular velocity of the body.
        """
        pymunk = require("physics", "pymunk")
        self.add(*mobs)
        for mob in mobs:
            targets = mob.family_members_with_points() if family_members else [mob]
            for target in targets:
                # Pass every variable explicitly
                self.vspace.set_body_and_shapes(
                    cast(PymunkMobject, target),
                    body_type=pymunk.Body.KINEMATIC,
                    is_solid=is_solid,
                    # shapes mapping
                    elasticity=elasticity,
                    friction=friction,
                    density=density,
                    sensor=sensor,
                    surface_velocity=surface_velocity,
                    # body mapping
                    center_of_gravity=center_of_gravity,
                    velocity=velocity,
                    angular_velocity=angular_velocity,
                )

    def add_constraints(self, *mobs: VConstraint) -> None:
        """Adds constraint Mobjects to the scene and installs them into the physical space.
                This method ensures that the constraints (such as springs, joints, or motors)
                are both visually rendered in Manim and physically simulated in Pymunk.

        Parameters
        ----------
        mobs
            The :class:`~manim_extensions.pymunk.constraints.constraint.VConstraint` objects to be added. Each must implement an ``install``
            method to link with the physical space.
        """
        self.add(*mobs)
        for mob in mobs:
            mob.install(space=self.vspace.space)

    def active_body(self, *mobs: Mobject) -> None:
        """Activates the physical bodies of the given Mobjects if they are sleeping.
                In physics simulations, bodies that have come to rest are often put to 'sleep'
                to save computation. This method forces those bodies back into an active state.

        Parameters
        ----------
        mobs
            The Mobjects whose associated physical bodies should be activated.
            This includes all sub-mobjects within the family tree of each provided Mobject.
        """
        pymunk = require("physics", "pymunk")
        for mob in mobs:
            family = mob.family_members_with_points()
            for sub_mob in family:
                body = cast(PymunkMobject, sub_mob).body
                if body.body_type is pymunk.Body.DYNAMIC and body.is_sleeping:
                    body.activate()

    def sleep_body(self, *mobs: Mobject) -> None:
        """Forces the physical bodies of the given Mobjects into a sleeping state.
                Sleeping bodies are removed from the physics simulation update loop until
                they are touched by another active body or manually activated, which
                helps reduce CPU usage.

        Parameters
        ----------
        mobs
            The Mobjects whose associated physical bodies should be put to sleep.
            This iterates through all sub-mobjects within the family tree of
            each provided Mobject.
        """
        pymunk = require("physics", "pymunk")
        for mob in mobs:
            # Resolve group issue
            family = mob.family_members_with_points()
            for sub_mob in family:
                body = cast(PymunkMobject, sub_mob).body
                if body.body_type is pymunk.Body.DYNAMIC:
                    body.sleep()

    def draw_debug_img(  # pragma: no cover - requires an interactive TkAgg display
        self,
        option: int | None = None,
        xlim: tuple[float, float] = (-8, 8),
        ylim: tuple[float, float] = (-5, 5),
    ) -> None:
        """Pops up a Matplotlib window to render a debug view of the physical space.
        This is an essential diagnostic tool used to verify if collision shapes,
        constraints, and pivots are correctly aligned when they are not behaving
        as expected in the Manim render.

        .. warning::
           This method will block the execution of the program until the
           pop-up window is manually closed.

        Parameters
        ----------
        option
            Pymunk debug draw options (e.g., :class:`~pymunk.SpaceDebugDrawOptions`).
            Determines what physical elements (shapes, constraints, collision points) are visible.
        xlim
            The display range for the X-axis in the plot.
        ylim
            The display range for the Y-axis in the plot.
        """
        pymunk = require("physics", "pymunk")

        import matplotlib.pyplot as plt
        import pymunk.matplotlib_util
        import matplotlib

        matplotlib.use("TkAgg")

        _, ax = plt.subplots(figsize=(6, 6))
        ax.set_xlim(*xlim)
        ax.set_ylim(*ylim)
        ax.set_aspect("equal")

        draw_options = pymunk.matplotlib_util.DrawOptions(ax)
        if option is not None:
            draw_options.flags = option
        else:
            draw_options.flags = (
                pymunk.SpaceDebugDrawOptions.DRAW_SHAPES
                | pymunk.SpaceDebugDrawOptions.DRAW_COLLISION_POINTS
                # | pymunk.SpaceDebugDrawOptions.DRAW_CONSTRAINTS
            )

        self.vspace.space.debug_draw(draw_options)

        # block=True blocks until the window is closed manually
        plt.show(block=True)

    @staticmethod
    def get_body(mob: Mobject) -> pymunk.Body | None:
        """Extracts the bound Pymunk Body object from a Manim Mobject.

        This method retrieves the physical body associated with the :class:`~manim.mobject.mobject.Mobject`,
        allowing for direct manipulation of physical properties like mass or velocity.

        Parameters
        ----------
        mob
            The target Mobject to extract the body from.

        Returns
        -------
            The bound physical body.

        Raises
        ------
        RuntimeError
            If the :class:`~manim.mobject.mobject.Mobject` has not been added to the physical space yet.
        """
        if hasattr(mob, "body"):
            return cast("pymunk.Body", mob.body)
        else:
            raise RuntimeError("Please add 'mobject' to the space first!")

    @staticmethod
    def get_shapes(mob: Mobject) -> list[pymunk.Shape] | None:
        """Retrieves the list of Pymunk Shape objects associated with a :class:`~manim.mobject.mobject.Mobject`.

        Shapes define the collision boundaries of a body. One Mobject may consist
        of multiple physical shapes.

        Parameters
        ----------
        mob
            The :class:`~manim.mobject.mobject.Mobject` whose physical shapes are to be retrieved.

        Returns
        -------
            A list of Pymunk shapes defining the collision boundaries.

        Raises
        ------
        RuntimeError
            If the :class:`~manim.mobject.mobject.Mobject` has not been added to the physical space yet.
        """
        if hasattr(mob, "shapes"):
            return cast("list[pymunk.Shape]", mob.shapes)
        else:
            raise RuntimeError("Please add 'mobject' to the space first!")

    # collision ID setter
    def set_collision_type(self, *mobs: Mobject, collision_type: int = 4) -> None:
        """Set the collision type integer on the physical shapes of the
        given Mobjects, used by collision handlers to match pairs.

        Parameters
        ----------
        mobs
            The Mobjects whose shapes will have their collision type set.
        collision_type
            Integer identifier for the collision category.
        """
        for mob in mobs:
            self.vspace._set_collision_type(cast(PymunkMobject, mob), collision_type)

    # collision detection handlser setter
    def set_wildcard_collision_handler(
        self,
        collision_type_a: int,
        begin: (  # explicit-any-ok: heterogeneous parsed payload
            Callable[[pymunk.Arbiter, pymunk.Space, dict[str, object]], bool] | None
        ) = None,
        pre_solve: (
            Callable[[pymunk.Arbiter, pymunk.Space, dict[str, object]], bool] | None
        ) = None,
        post_solve: (
            Callable[[pymunk.Arbiter, pymunk.Space, dict[str, object]], None] | None
        ) = None,
        separate: (
            Callable[[pymunk.Arbiter, pymunk.Space, dict[str, object]], None] | None
        ) = None,
        data: dict[str, object] | None = None,
    ) -> None:
        """Register a wildcard collision handler that matches any collision
        involving the given collision type.

        Parameters
        ----------
        collision_type_a
            The collision type to match against all other types.
        begin
            Callback called when two shapes first start touching.
        pre_solve
            Callback called before collision forces are calculated.
        post_solve
            Callback called after collision forces are applied.
        separate
            Callback called when two shapes stop touching.
        data
            Optional user data dictionary passed to the callbacks.
        """
        self.vspace._wildcard_collision_handler(
            collision_type_a, begin, pre_solve, post_solve, separate, data
        )

    def set_collision_detection_handler(
        self,
        collision_type_a: int,
        collision_type_b: int,
        begin: (  # explicit-any-ok: heterogeneous parsed payload
            Callable[[pymunk.Arbiter, pymunk.Space, dict[str, object]], bool] | None
        ) = None,
        pre_solve: (
            Callable[[pymunk.Arbiter, pymunk.Space, dict[str, object]], bool] | None
        ) = None,
        post_solve: (
            Callable[[pymunk.Arbiter, pymunk.Space, dict[str, object]], None] | None
        ) = None,
        separate: (
            Callable[[pymunk.Arbiter, pymunk.Space, dict[str, object]], None] | None
        ) = None,
        data: dict[str, object] | None = None,
    ) -> None:
        """Register a collision handler between two specific collision types.

        Parameters
        ----------
        collision_type_a
            The first collision type identifier.
        collision_type_b
            The second collision type identifier.
        begin
            Callback called when two shapes first start touching.
        pre_solve
            Callback called before collision forces are calculated.
        post_solve
            Callback called after collision forces are applied.
        separate
            Callback called when two shapes stop touching.
        data
            Optional user data dictionary passed to the callbacks.
        """
        self.vspace._collision_detection_handler(
            collision_type_a,
            collision_type_b,
            begin,
            pre_solve,
            post_solve,
            separate,
            data,
        )

    # force setter
    def apply_force_at_local_point(
        self,
        *mobs: Mobject,
        force: tuple[float, float, float],
        point: tuple[float, float, float] = (0, 0, 0),
    ) -> None:
        """Apply a continuous force to each given Mobject at a local point
        relative to the body's center.

        Parameters
        ----------
        mobs
            The Mobjects whose physical bodies will receive the force.
        force
            The force vector (fx, fy, fz) to apply.
        point
            The local point on the body where the force is applied.
            :math:`(0, 0, 0)`.
        """
        for mob in mobs:
            self.vspace.apply_force_at_local_point(
                cast(PymunkMobject, mob), force, point
            )

    def apply_force_at_world_point(
        self,
        *mobs: Mobject,
        force: tuple[float, float, float],
        point: tuple[float, float, float] = (0, 0, 0),
    ) -> None:
        """Apply a continuous force to each given Mobject at a point in
        world (scene) coordinates.

        Parameters
        ----------
        mobs
            The Mobjects whose physical bodies will receive the force.
        force
            The force vector (fx, fy, fz) to apply.
        point
            The world-space point where the force is applied.
        """
        for mob in mobs:
            self.vspace.apply_force_at_world_point(
                cast(PymunkMobject, mob), force, point
            )

    # impulse setter
    def apply_impulse_at_local_point(
        self,
        *mobs: Mobject,
        impulse: tuple[float, float, float],
        point: tuple[float, float, float] = (0, 0, 0),
    ) -> None:
        """Apply an instantaneous impulse to each given Mobject at a local
        point relative to the body's center.

        Parameters
        ----------
        mobs
            The Mobjects whose physical bodies will receive the impulse.
        impulse
            The impulse vector (ix, iy, iz) to apply.
        point
            The local point on the body where the impulse is applied.
            :math:`(0, 0, 0)`.
        """
        for mob in mobs:
            self.vspace.apply_impulse_at_local_point(
                cast(PymunkMobject, mob), impulse, point
            )

    def apply_impulse_at_world_point(
        self,
        *mobs: Mobject,
        impulse: tuple[float, float, float],
        point: tuple[float, float, float] = (0, 0, 0),
    ) -> None:
        """Apply an instantaneous impulse to each given Mobject at a point
        in world (scene) coordinates.

        Parameters
        ----------
        mobs
            The Mobjects whose physical bodies will receive the impulse.
        impulse
            The impulse vector (ix, iy, iz) to apply.
        point
            The world-space point where the impulse is applied.
        """
        for mob in mobs:
            self.vspace.apply_impulse_at_world_point(
                cast(PymunkMobject, mob), impulse, point
            )

    # pos utils
    def local_to_world(
        self, mob: Mobject, point: tuple[float, float, float] = (0, 0, 0)
    ) -> None:
        """Convert a point from the Mobject's local body coordinates to
        world (scene) coordinates.

        Parameters
        ----------
        mob
            The :class:`~manim.mobject.mobject.Mobject` whose body's coordinate system is used.
        point
            The local point (x, y, z) to convert.
        """
        self.vspace.local_to_world(cast(PymunkMobject, mob), point)

    def world_to_local(
        self, mob: Mobject, point: tuple[float, float, float] = (0, 0, 0)
    ) -> None:
        """Convert a point from world (scene) coordinates to the Mobject's
        local body coordinates.

        Parameters
        ----------
        mob
            The :class:`~manim.mobject.mobject.Mobject` whose body's coordinate system is used.
        point
            The world point (x, y, z) to convert.
        """
        self.vspace.world_to_local(cast(PymunkMobject, mob), point)

    # custom position | velocity
    def set_position_func(
        self,
        *mobs: Mobject,
        callback: Callable[[pymunk.Body, float], None] | None = None,
    ) -> None:
        """Assign a custom position update callback to each Mobject's
        physical body, overriding Pymunk's default position integration.

        Parameters
        ----------
        mobs
            The Mobjects whose bodies will use the custom position function.
        callback
            A function with the signature:

            .. code-block::

               def callback(body: pymunk.Body, dt: float)

            If ``None``, the default Pymunk position update is restored.
        """
        for mob in mobs:
            self.vspace.set_position_func(cast(PymunkMobject, mob), callback)

    def set_velocity_func(
        self,
        *mobs: Mobject,
        callback: (
            Callable[[pymunk.Body, tuple[float, float], float, float], None] | None
        ) = None,
    ) -> None:
        """Assign a custom velocity update callback to each Mobject's
        physical body, overriding Pymunk's default velocity integration.

        Parameters
        ----------
        mobs
            The Mobjects whose bodies will use the custom velocity function.
        callback
            A function with the signature:

            .. code-block::

               def callback(body: pymunk.Body, gravity: tuple[float, float], damping: float, dt: float)

            If ``None``, the default Pymunk velocity update is restored.
        """
        for mob in mobs:
            self.vspace.set_velocity_func(cast(PymunkMobject, mob), callback)

    # get velocity info
    def get_velocity_at_local_point(
        self, mob: Mobject, point: tuple[float, float, float] = (0, 0, 0)
    ) -> tuple[float, float, float]:
        """Return the velocity of a point on the :class:`~manim.mobject.mobject.Mobject`'s body expressed
        in local body coordinates.

        Parameters
        ----------
        mob
            The :class:`~manim.mobject.mobject.Mobject` whose body is queried.
        point
            The local point :math:`(x, y, z)` at which to compute velocity.

        Returns
        -------
            The velocity vector (vx, vy, 0) at the given point.
        """
        return self.vspace.velocity_at_local_point(cast(PymunkMobject, mob), point)

    def velocity_at_world_point(
        self, mob: Mobject, point: tuple[float, float, float] = (0, 0, 0)
    ) -> tuple[float, float, float]:
        """Return the velocity of a point on the :class:`~manim.mobject.mobject.Mobject`'s body expressed
        in world (scene) coordinates.

        Parameters
        ----------
        mob
            The :class:`~manim.mobject.mobject.Mobject` whose body is queried.
        point
            The world point :math:`(x, y, z)` at which to compute velocity.

        Returns
        -------
            The velocity vector (vx, vy, 0) at the given point.
        """
        return self.vspace.velocity_at_world_point(cast(PymunkMobject, mob), point)

    # get point info
    def get_point_query_info(  # explicit-any-ok: heterogeneous parsed payload
        self, mob: Mobject, point: tuple[float, float, float] = (0, 0, 0)
    ) -> list[tuple[float, list[float], list[float], object]]:
        """Query which shapes of the :class:`~manim.mobject.mobject.Mobject` contain or are closest to a
        given point in world coordinates.

        Parameters
        ----------
        mob
            The :class:`~manim.mobject.mobject.Mobject` whose shapes will be queried.
        point
            The world point (x, y, z) to test against.

        Returns
        -------
            A list of point query results for each shape of the :class:`~manim.mobject.mobject.Mobject`.
        """
        return self.vspace.get_point_query_info(
            cast(PymunkMobject, mob),
            point,
        )

    def get_line_query(  # explicit-any-ok: heterogeneous parsed payload
        self,
        mob: Mobject,
        start: tuple[float, float, float],
        end: tuple[float, float, float],
        stroke_width: float,
    ) -> list[tuple[float, list[float], list[float], object]]:
        """Perform a segment (line) query against the Mobject's shapes,
        finding the first intersection along the line segment.

        Parameters
        ----------
        mob
            The :class:`~manim.mobject.mobject.Mobject` whose shapes will be queried.
        start
            Start point :math:`(x, y, z)` of the query segment.
        end
            End point :math:`(x, y, z)` of the query segment.
        stroke_width
            Thickness of the query segment (for hit detection).

        Returns
        -------
            A list of segment query hit results.
        """
        return self.vspace.get_line_query(
            cast(PymunkMobject, mob), start, end, stroke_width
        )

    def get_shapea_shapeb_info(  # explicit-any-ok: heterogeneous parsed payload
        self, shape_a: pymunk.Shape, shape_b: pymunk.Shape
    ) -> list[object]:
        """Return collision information between two specific Pymunk shapes,
        such as contact points and normal.

        Parameters
        ----------
        shape_a
            The first Pymunk shape to test.
        shape_b
            The second Pymunk shape to test.

        Returns
        -------
            Collision information between the two shapes.
        """
        return self.vspace.get_shapea_shapeb_info(
            shape_a,
            shape_b,
        )
