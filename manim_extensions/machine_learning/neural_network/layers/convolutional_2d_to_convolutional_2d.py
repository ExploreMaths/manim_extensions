# SPDX-FileCopyrightText: 2026 MathItYT
# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT
# patched: drop a stale TODO and unreachable duplicate return

"""Convolutional 2D to convolutional 2D layer connection visualization."""

from __future__ import annotations
from types import MethodType
from typing import Any, cast

import numpy as np

from manim import (
    Animation,
    AnimationGroup,
    ApplyFunction,
    ApplyMethod,
    Create,
    FadeOut,
    Line,
    ManimColor,
    Mobject,
    ORANGE,
    RED,
    ShowPassingFlash,
    Succession,
    VGroup,
    override_animation,
    rotation_matrix,
)

from .convolutional_2d import Convolutional2DLayer
from .max_pooling_2d import MaxPooling2DLayer
from .parent_layers import ConnectiveLayer, NeuralNetworkLayer, ThreeDLayer
from ...utils.mobjects.gridded_rectangle import GriddedRectangle
from ...config import config
from manim.typing import Vector3D


def get_rotated_shift_vectors(
    input_layer: Convolutional2DLayer, normalized: bool = False
) -> tuple[Vector3D, Vector3D]:
    """Rotates the shift vectors.

    Parameters
    ----------
    input_layer
        The layer whose cell width defines the base shift vectors.
    normalized
        Whether to normalize the rotated vectors to unit length.

    Returns
    -------
        A tuple of the results.
    """
    # Make base shift vectors
    right_shift = np.array([input_layer.cell_width, 0, 0])
    down_shift = np.array([0, -input_layer.cell_width, 0])
    # Make rotation matrix
    rot_mat = rotation_matrix(
        config.three_d_config.rotation_angle,
        config.three_d_config.rotation_axis,
    )
    # Rotate the vectors
    right_shift = np.dot(right_shift, rot_mat.T)
    down_shift = np.dot(down_shift, rot_mat.T)
    # Normalize the vectors
    if normalized:
        right_shift = right_shift / np.linalg.norm(right_shift)
        down_shift = down_shift / np.linalg.norm(down_shift)

    return right_shift, down_shift


class Filters(VGroup):
    """Group for showing a collection of filters connecting two layers.

    .. doc-example-covers: make_connective_lines, make_input_feature_map_rectangles, make_output_feature_map_rectangles

    Parameters
    ----------
    input_layer
        The input convolutional layer.
    output_layer
        The output convolutional layer.
    line_color
        Color of the connective lines.
    cell_width
        Width of a single grid cell.
    stroke_width
        Stroke width of the filter rectangles.
    show_grid_lines
        Whether to show the grid lines.
    output_feature_map_to_connect
        Index of the output feature map to connect; None connects all of them
        at once.

    Examples
    --------
    .. manim:: FiltersScene
       :save_last_frame:

       from manim import *
       from manim_extensions.machine_learning.neural_network.layers.convolutional_2d import Convolutional2DLayer
       from manim_extensions.machine_learning.neural_network.layers.convolutional_2d_to_convolutional_2d import Filters

       class FiltersScene(Scene):
           def construct(self):
               input_layer = Convolutional2DLayer(1, 5, filter_size=(2, 2))
               output_layer = Convolutional2DLayer(2, 4, filter_size=(2, 2))
               # construct_layer is normally called by NeuralNetwork at
               # network construction time.
               input_layer.construct_layer(None, None)
               output_layer.construct_layer(None, None)
               output_layer.next_to(input_layer, RIGHT, buff=1.5)
               content = Group(input_layer, output_layer, Filters(input_layer, output_layer))
               content.scale_to_fit_width(12).move_to(ORIGIN)
               self.add(content)
    """

    def __init__(
        self,
        input_layer: Convolutional2DLayer,
        output_layer: Convolutional2DLayer,
        line_color: ManimColor = ORANGE,
        cell_width: float = 1.0,
        stroke_width: float = 2.0,
        show_grid_lines: bool = False,
        output_feature_map_to_connect: int | None = None,  # None means all at once
    ) -> None:
        super().__init__()
        self.input_layer = input_layer
        self.output_layer = output_layer
        self.line_color = line_color
        self.cell_width = cell_width
        self.stroke_width = stroke_width
        self.show_grid_lines = show_grid_lines
        self.output_feature_map_to_connect = output_feature_map_to_connect
        # Make the filter
        self.input_rectangles = self.make_input_feature_map_rectangles()
        # self.input_rectangles.set_z_index(5)
        # self.add(self.input_rectangles)
        self.output_rectangles = self.make_output_feature_map_rectangles()
        # self.output_rectangles.set_z_index(5)
        # self.add(self.output_rectangles)
        self.connective_lines = self.make_connective_lines()
        # self.connective_lines.set_z_index(5)
        # self.add(self.connective_lines)

    def make_input_feature_map_rectangles(self) -> VGroup:
        """Create filter-sized rectangles over each input feature map.

        Returns
        -------
            A :class:`~manim.mobject.types.vectorized_mobject.VGroup` instance representing the result.
        """
        rectangles: list[GriddedRectangle] = []
        rectangle_width = (
            self.output_layer.filter_size[0] * self.output_layer.cell_width
        )
        rectangle_height = (
            self.output_layer.filter_size[1] * self.output_layer.cell_width
        )
        filter_color = self.output_layer.filter_color

        for index, feature_map in enumerate(self.input_layer.feature_maps):
            rectangle = GriddedRectangle(
                width=rectangle_width,
                height=rectangle_height,
                fill_color=filter_color,
                stroke_color=filter_color,
                fill_opacity=0.2,
                stroke_width=self.stroke_width,
                grid_xstep=self.cell_width,
                grid_ystep=self.cell_width,
                grid_stroke_width=self.stroke_width / 2,
                grid_stroke_color=filter_color,
                show_grid_lines=self.show_grid_lines,
            )
            # normal_vector = rectangle.get_normal_vector()
            rectangle.rotate(
                config.three_d_config.rotation_angle,
                about_point=rectangle.get_center(),
                axis=config.three_d_config.rotation_axis,
            )
            # Move the rectangle to the corner of the feature map
            rectangle.next_to(
                feature_map.get_corners_dict()["top_left"],
                submobject_to_align=rectangle.get_corners_dict()["top_left"],
                buff=0.0,
                # aligned_edge=feature_map.get_corners_dict()["top_left"].get_center()
            )
            rectangle.set_z_index(5)

            rectangles.append(rectangle)

        feature_map_rectangles = VGroup(*rectangles)

        return feature_map_rectangles

    def make_output_feature_map_rectangles(self) -> VGroup:
        """Create single-cell rectangles on each output feature map.

        Returns
        -------
            A :class:`~manim.mobject.types.vectorized_mobject.VGroup` instance representing the result.
        """
        rectangles = []

        rectangle_width = self.output_layer.cell_width
        rectangle_height = self.output_layer.cell_width
        filter_color = self.output_layer.filter_color
        right_shift, down_shift = get_rotated_shift_vectors(self.input_layer)
        left_shift = -1 * right_shift

        for index, feature_map in enumerate(self.output_layer.feature_maps):
            # Make sure current feature map is the right filter
            if not self.output_feature_map_to_connect is None:
                if index != self.output_feature_map_to_connect:
                    continue
            # Make the rectangle
            rectangle = GriddedRectangle(
                width=rectangle_width,
                height=rectangle_height,
                fill_color=filter_color,
                fill_opacity=0.2,
                stroke_color=filter_color,
                stroke_width=self.stroke_width,
                grid_xstep=self.cell_width,
                grid_ystep=self.cell_width,
                grid_stroke_width=self.stroke_width / 2,
                grid_stroke_color=filter_color,
                show_grid_lines=self.show_grid_lines,
            )
            # Rotate the rectangle
            rectangle.rotate(
                config.three_d_config.rotation_angle,
                about_point=rectangle.get_center(),
                axis=config.three_d_config.rotation_axis,
            )
            # Move the rectangle to the corner location
            rectangle.next_to(
                feature_map.get_corners_dict()["top_left"],
                submobject_to_align=rectangle.get_corners_dict()["top_left"],
                buff=0.0,
                # aligned_edge=feature_map.get_corners_dict()["top_left"].get_center()
            )
            # Shift based on the amount of output layer padding
            rectangle.shift(
                self.output_layer.padding[0] * right_shift,
            )
            rectangle.shift(
                self.output_layer.padding[1] * down_shift,
            )
            rectangles.append(rectangle)

        feature_map_rectangles = VGroup(*rectangles)

        return feature_map_rectangles

    def make_connective_lines(self) -> VGroup:
        """Lines connecting input filter with output node.

        Returns
        -------
            A :class:`~manim.mobject.types.vectorized_mobject.VGroup` instance representing the result.
        """

        corner_names = ["top_left", "bottom_left", "top_right", "bottom_right"]

        def make_input_connective_lines() -> VGroup:
            """Makes connective lines between the corners of the input filters.

            Returns
            -------
                A :class:`~manim.mobject.types.vectorized_mobject.VGroup` instance representing the result.
            """
            first_input_rectangle = self.input_rectangles[0]
            last_input_rectangle = self.input_rectangles[-1]
            # Get the corner dots for each rectangle
            first_input_corners = first_input_rectangle.get_corners_dict()
            last_input_corners = last_input_rectangle.get_corners_dict()
            # Iterate through each corner and make the lines
            lines = []
            for corner_name in corner_names:
                line = Line(
                    first_input_corners[corner_name].get_center(),
                    last_input_corners[corner_name].get_center(),
                    color=self.line_color,
                    stroke_width=self.stroke_width,
                )
                lines.append(line)

            return VGroup(*lines)

        def make_output_connective_lines() -> VGroup:
            """Makes connective lines between the corners of the output filters.

            Returns
            -------
                A :class:`~manim.mobject.types.vectorized_mobject.VGroup` instance representing the result.
            """
            first_output_rectangle = self.output_rectangles[0]
            last_output_rectangle = self.output_rectangles[-1]
            # Get the corner dots for each rectangle
            first_output_corners = first_output_rectangle.get_corners_dict()
            last_output_corners = last_output_rectangle.get_corners_dict()
            # Iterate through each corner and make the lines
            lines = []
            for corner_name in corner_names:
                line = Line(
                    first_output_corners[corner_name].get_center(),
                    last_output_corners[corner_name].get_center(),
                    color=self.line_color,
                    stroke_width=self.stroke_width,
                )
                lines.append(line)

            return VGroup(*lines)

        def make_input_to_output_connective_lines() -> VGroup:
            """Make connective lines between last input filter and first output filter.

            Returns
            -------
                A :class:`~manim.mobject.types.vectorized_mobject.VGroup` instance representing the result.
            """
            # Choose the correct feature map to link to
            input_rectangle = self.input_rectangles[-1]
            output_rectangle = self.output_rectangles[0]
            # Get the corner dots for each rectangle
            input_corners = input_rectangle.get_corners_dict()
            output_corners = output_rectangle.get_corners_dict()
            # Iterate through each corner and make the lines
            lines = []
            for corner_name in corner_names:
                line = Line(
                    input_corners[corner_name].get_center(),
                    output_corners[corner_name].get_center(),
                    color=self.line_color,
                    stroke_width=self.stroke_width,
                )
                lines.append(line)

            return VGroup(*lines)

        input_lines = make_input_connective_lines()
        output_lines = make_output_connective_lines()
        input_output_lines = make_input_to_output_connective_lines()

        connective_lines = VGroup(*input_lines, *output_lines, *input_output_lines)

        return connective_lines

    @override_animation(Create)
    def _create_override(
        self, **kwargs: object
    ) -> (
        Animation
    ):  # explicit-any-ok: forwarded unchanged through Manim's untyped *args/**kwargs boundary
        """NOTE This create override animation
                is a workaround to make sure that the filter
                does not show up in the scene before the create animation.

                Without this override the filters were shown at the beginning
                of the neural network forward pass animation
                instead of just when the filters were supposed to appear.
                I think this is a bug with :class:`~manim.animation.composition.Succession` in the core
                Manim Community Library.

        Parameters
        ----------
        **kwargs
            Keyword arguments forwarded to the animation.

        Returns
        -------
            The deferred filter-creation animation.
        """

        def add_content(object: Mobject) -> Mobject:
            """Add the filter rectangles and connective lines to the mobject.

            Returns
            -------
                The mobject with its filter rectangles and connective lines added.
            """
            object.add(self.input_rectangles)
            object.add(self.connective_lines)
            object.add(self.output_rectangles)

            return object

        return ApplyFunction(cast(MethodType, add_content), self)

    def make_pulse_animation(self, shift_amount: Vector3D) -> ShowPassingFlash:
        """Make animation of the filter pulsing.

        Parameters
        ----------
        shift_amount
            Amount by which the connective lines are shifted before the
            flash is shown.

        Returns
        -------
            A :class:`~manim.animation.indication.ShowPassingFlash` instance representing the result.
        """
        passing_flash = ShowPassingFlash(
            self.connective_lines.shift(shift_amount).set_stroke_width(
                self.stroke_width * 1.5
            ),
            time_width=0.2,
            color=RED,
            z_index=10,
        )

        return passing_flash


class Convolutional2DToConvolutional2D(ConnectiveLayer, ThreeDLayer):
    """Connective layer between two convolutional 2D layers.

    Parameters
    ----------
    input_layer
        The input convolutional layer.
    output_layer
        The output convolutional layer.
    color
        Color of the filter rectangles.
    filter_opacity
        Fill opacity of the filter rectangles.
    line_color
        Color of the connective lines.
    active_color
        Color used when highlighting the layer.
    cell_width
        Width of a single grid cell.
    show_grid_lines
        Whether to show the grid lines.
    highlight_color
        Color used to highlight cells during animations.
    **kwargs
        Forwarded to the parent layer classes.

    Examples
    --------
    .. manim:: Convolutional2DToConvolutional2DScene
       :save_last_frame:

       from manim import *
       from manim_extensions.machine_learning.neural_network.layers.convolutional_2d import Convolutional2DLayer
       from manim_extensions.machine_learning.neural_network.layers.convolutional_2d_to_convolutional_2d import Convolutional2DToConvolutional2D
       first = Convolutional2DLayer(4, 6, 3)
       second = Convolutional2DLayer(8, 4, 3)
       first.shift(LEFT * 4)
       second.shift(RIGHT * 4)
       first.construct_layer(None, None)
       second.construct_layer(None, None)
       connection = Convolutional2DToConvolutional2D(first, second)

       class Convolutional2DToConvolutional2DScene(Scene):
           def construct(self):
               content = Group(first, second, connection)
               content.scale_to_fit_height(5.5).move_to(ORIGIN)
               self.add(content)
    """

    input_class: type[Convolutional2DLayer | MaxPooling2DLayer] = Convolutional2DLayer
    output_class: type[Convolutional2DLayer] = Convolutional2DLayer

    def __init__(
        self,
        input_layer: Convolutional2DLayer,
        output_layer: Convolutional2DLayer,
        color: ManimColor = ORANGE,
        filter_opacity: float = 0.3,
        line_color: ManimColor = ORANGE,
        active_color: ManimColor = ORANGE,
        cell_width: float = 0.2,
        show_grid_lines: bool = True,
        highlight_color: ManimColor = ORANGE,
        **kwargs: Any,  # explicit-any-ok: forwarded unchanged through Manim's untyped **kwargs boundary
    ) -> None:
        super().__init__(
            input_layer,
            output_layer,
            **kwargs,
        )
        self.input_layer: Convolutional2DLayer
        self.output_layer: Convolutional2DLayer
        self.color = color
        self.filter_color = self.output_layer.filter_color
        self.filter_size = self.output_layer.filter_size
        self.feature_map_size = self.input_layer.feature_map_size
        self.num_input_feature_maps = self.input_layer.num_feature_maps
        self.num_output_feature_maps = self.output_layer.num_feature_maps
        self.cell_width = self.output_layer.cell_width
        self.stride = self.output_layer.stride
        self.padding = self.input_layer.padding
        self.filter_opacity = filter_opacity
        self.cell_width = cell_width
        self.line_color = line_color
        self.active_color = active_color
        self.show_grid_lines = show_grid_lines
        self.highlight_color = highlight_color

    def construct_layer(
        self,
        input_layer: NeuralNetworkLayer,
        output_layer: NeuralNetworkLayer,
        **kwargs: Any,  # explicit-any-ok: forwarded unchanged through Manim's untyped **kwargs boundary
    ) -> None:
        """Forward to the parent construct_layer method.

        Parameters
        ----------
        input_layer
            The layer preceding this connective layer in the network.
        output_layer
            The layer following this connective layer in the network.
        **kwargs
            Forwarded to the parent layer classes.
        """
        super().construct_layer(input_layer, output_layer, **kwargs)

    def animate_filters_all_at_once(self, filters: Mobject | None = None) -> Succession:
        """Animates each of the filters all at once.

        Parameters
        ----------
        filters
            The filters to animate; currently unused as a new
            :class:`~manim_extensions.machine_learning.neural_network.layers.convolutional_2d_to_convolutional_2d.Filters` group is created internally.

        Returns
        -------
            A :class:`~manim.animation.composition.Succession` instance representing the result.
        """
        animations: list[Animation] = []
        # Make filters
        filters = Filters(
            self.input_layer,
            self.output_layer,
            line_color=cast(ManimColor, self.color),
            cell_width=self.cell_width,
            show_grid_lines=self.show_grid_lines,
            output_feature_map_to_connect=None,  # None means all at once
        )
        animations.append(Create(filters))
        # Get the rotated shift vectors
        right_shift, down_shift = get_rotated_shift_vectors(self.input_layer)
        left_shift = -1 * right_shift
        # Make the animation
        num_y_moves = int(
            (self.feature_map_size[1] - self.filter_size[1]) / self.stride
            + self.padding[1] * 2
        )
        num_x_moves = int(
            (self.feature_map_size[0] - self.filter_size[0]) / self.stride
            + self.padding[0] * 2
        )
        for y_move in range(num_y_moves):
            # Go right num_x_moves
            for x_move in range(num_x_moves):
                # Shift right
                shift_animation = ApplyMethod(filters.shift, self.stride * right_shift)
                # shift_animation = self.animate.shift(right_shift)
                animations.append(shift_animation)
            # Go back left num_x_moves and down one
            shift_amount = (
                self.stride * num_x_moves * left_shift + self.stride * down_shift
            )
            # Make the animation
            shift_animation = ApplyMethod(filters.shift, shift_amount)
            animations.append(shift_animation)
        # Do last row move right
        for x_move in range(num_x_moves):
            # Shift right
            shift_animation = ApplyMethod(filters.shift, self.stride * right_shift)
            # shift_animation = self.animate.shift(right_shift)
            animations.append(shift_animation)
        # Remove the filters
        animations.append(FadeOut(filters))
        return Succession(*animations, lag_ratio=1.0)

    def animate_filters_one_at_a_time(
        self, highlight_active_feature_map: bool = True
    ) -> Succession:
        """Animates each of the filters one at a time.

        Parameters
        ----------
        highlight_active_feature_map
            Whether to highlight the input and output feature maps of the
            filter currently being animated.

        Returns
        -------
            A :class:`~manim.animation.composition.Succession` instance representing the result.
        """
        animations: list[Animation] = []
        output_feature_maps = self.output_layer.feature_maps
        for feature_map_index in range(len(output_feature_maps)):
            # Make filters
            filters = Filters(
                self.input_layer,
                self.output_layer,
                line_color=cast(ManimColor, self.color),
                cell_width=self.cell_width,
                show_grid_lines=self.show_grid_lines,
                output_feature_map_to_connect=feature_map_index,  # None means all at once
            )
            animations.append(Create(filters))
            # Highlight the feature map
            if highlight_active_feature_map:
                feature_map = output_feature_maps[feature_map_index]
                original_feature_map_color = feature_map.color
                # Change the output feature map colors
                change_color_animations: list[Animation] = []
                change_color_animations.append(
                    ApplyMethod(feature_map.set_color, self.highlight_color)
                )
                # Change the input feature map colors
                input_feature_maps = self.input_layer.feature_maps
                for input_feature_map in input_feature_maps:
                    change_color_animations.append(
                        ApplyMethod(input_feature_map.set_color, self.highlight_color)
                    )
                # Combine the animations
                animations.append(
                    AnimationGroup(*change_color_animations, lag_ratio=0.0)
                )
            # Get the rotated shift vectors
            right_shift, down_shift = get_rotated_shift_vectors(self.input_layer)
            left_shift = -1 * right_shift
            # Make the animation
            num_y_moves = int(
                (self.feature_map_size[1] - self.filter_size[1]) / self.stride
                + self.padding[1] * 2
            )
            num_x_moves = int(
                (self.feature_map_size[0] - self.filter_size[0]) / self.stride
                + self.padding[0] * 2
            )
            for y_move in range(num_y_moves):
                # Go right num_x_moves
                for x_move in range(num_x_moves):
                    # Make a pulse animation for the corners
                    """
                    pulse_animation = filters.make_pulse_animation(
                        shift_amount=shift_amount
                    )
                    animations.append(pulse_animation)
                    """
                    z_index_animation = ApplyMethod(filters.set_z_index, 5)
                    animations.append(z_index_animation)
                    # Shift right
                    shift_animation = ApplyMethod(
                        filters.shift, self.stride * right_shift
                    )
                    # shift_animation = self.animate.shift(right_shift)
                    animations.append(shift_animation)

                # Go back left num_x_moves and down one
                shift_amount = (
                    self.stride * num_x_moves * left_shift + self.stride * down_shift
                )
                # Make the animation
                shift_animation = ApplyMethod(filters.shift, shift_amount)
                animations.append(shift_animation)
            # Do last row move right
            for x_move in range(num_x_moves):
                # Shift right
                shift_animation = ApplyMethod(filters.shift, self.stride * right_shift)
                # shift_animation = self.animate.shift(right_shift)
                animations.append(shift_animation)
            # Remove the filters
            animations.append(FadeOut(filters))
            # Un-highlight the feature map
            if highlight_active_feature_map:
                feature_map = output_feature_maps[feature_map_index]
                # Change the output feature map colors
                change_color_animations = []
                change_color_animations.append(
                    ApplyMethod(feature_map.set_color, original_feature_map_color)
                )
                # Change the input feature map colors
                input_feature_maps = self.input_layer.feature_maps
                for input_feature_map in input_feature_maps:
                    change_color_animations.append(
                        ApplyMethod(
                            input_feature_map.set_color, original_feature_map_color
                        )
                    )
                # Combine the animations
                animations.append(
                    AnimationGroup(*change_color_animations, lag_ratio=0.0)
                )

        return Succession(*animations, lag_ratio=1.0)

    def make_forward_pass_animation(
        self,
        layer_args: dict[
            str, object
        ] = {},  # explicit-any-ok: heterogeneous parsed payload
        all_filters_at_once: bool = False,
        highlight_active_feature_map: bool = True,
        run_time: float = 10.5,
        **kwargs: object,
    ) -> Succession:
        """Forward pass animation from conv2d to conv2d.

        Parameters
        ----------
        layer_args
            Additional arguments passed to the connected layers when making
            their forward pass animations.
        all_filters_at_once
            Whether to animate all filters simultaneously instead of one at
            a time.
        highlight_active_feature_map
            Whether to highlight the feature map of the filter currently
            being animated.
        run_time
            Run time of the forward pass animation.
        **kwargs
            Forwarded to the parent layer classes.

        Returns
        -------
            The animation that runs the forward pass.
        """
        print(f"All filters at once: {all_filters_at_once}")
        # Make filter shifting animations
        if all_filters_at_once:
            return self.animate_filters_all_at_once()
        else:
            return self.animate_filters_one_at_a_time(
                highlight_active_feature_map=highlight_active_feature_map
            )

    def scale(
        self,
        scale_factor: float,
        **kwargs: Any,  # explicit-any-ok: forwarded unchanged through Manim's untyped **kwargs boundary
    ) -> "Convolutional2DToConvolutional2D":
        """Scale the layer and adjust cell_width proportionally.

        Parameters
        ----------
        scale_factor
            Factor by which the layer is scaled.
        **kwargs
            Forwarded to :meth:`~manim.mobject.mobject.Mobject.scale`.

        Returns
        -------
            The object itself, allowing method chaining.
        """
        self.cell_width *= scale_factor
        super().scale(scale_factor, **kwargs)
        return self

    @override_animation(Create)
    def _create_override(
        self, **kwargs: object
    ) -> (
        Animation
    ):  # explicit-any-ok: forwarded unchanged through Manim's untyped *args/**kwargs boundary
        """Return an empty succession for the connective layer.

        Parameters
        ----------
        **kwargs
            Ignored extra animation options.

        Returns
        -------
            An empty succession.
        """
        return Succession()
