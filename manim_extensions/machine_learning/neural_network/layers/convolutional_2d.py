# SPDX-FileCopyrightText: 2026 MathItYT
# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

"""Convolutional 2D layer for neural network visualizations.

This module provides the convolutional 2D layer class for neural network visualizations.
"""

from __future__ import annotations
from typing import Any, cast

import numpy as np

from ..activation_functions import get_activation_function_by_name
from ..activation_functions.activation_function import ActivationFunction
from manim import (
    Animation,
    AnimationGroup,
    ApplyMethod,
    BLUE,
    Create,
    Dot,
    FadeIn,
    ManimColor,
    Mobject,
    ORANGE,
    ORIGIN,
    Succession,
    VGroup,
    override_animation,
)

from ...config import config

from .parent_layers import NeuralNetworkLayer, ThreeDLayer, VGroupNeuralNetworkLayer
from ...utils.mobjects.gridded_rectangle import GriddedRectangle
from manim.typing import Point3D


class FeatureMap(VGroup):
    """Class for making a feature map.

    Parameters
    ----------
    color
        Color of the feature map border.
    feature_map_size
        Size of the feature map as (width, height) in cells.
    fill_color
        Fill color of the feature map.
    fill_opacity
        Fill opacity of the feature map.
    cell_width
        Width of a single cell.
    padding
        Padding around the feature map as :math:`(x, y)`.
    stroke_width
        Stroke width of the border.
    show_grid_lines
        Whether to show the grid lines.
    padding_dashed
        Whether the padding region is drawn with dashed lines.

    Examples
    --------
    .. manim:: FeatureMapScene
       :save_last_frame:

       from manim import *
       from manim_extensions.machine_learning.neural_network.layers.convolutional_2d import FeatureMap

       class FeatureMapScene(Scene):
           def construct(self):
               feature_map = FeatureMap(feature_map_size=(4, 4), show_grid_lines=True)
               feature_map.scale_to_fit_height(5).move_to(ORIGIN)
               self.add(feature_map)
    """

    def __init__(
        self,
        color: ManimColor = ORANGE,
        feature_map_size: tuple[int, int] | None = None,
        fill_color: ManimColor = ORANGE,
        fill_opacity: float = 0.2,
        cell_width: float = 0.2,
        padding: tuple[Any, ...] = (
            0,
            0,
        ),  # explicit-any-ok: accepts either scalar or per-axis padding values
        stroke_width: float = 2.0,
        show_grid_lines: bool = False,
        padding_dashed: bool = False,
    ) -> None:
        super().__init__()
        self.color = color
        self.feature_map_size: tuple[int, int] = (
            feature_map_size if feature_map_size is not None else (0, 0)
        )
        self.fill_color = fill_color
        self.fill_opacity = fill_opacity
        self.cell_width = cell_width
        self.padding = padding
        self.stroke_width = stroke_width
        self.show_grid_lines = show_grid_lines
        self.padding_dashed = padding_dashed
        # Check if we have non-zero padding
        if padding[0] > 0 or padding[1] > 0:
            # Make the exterior rectangle dashed
            width_with_padding = (
                self.feature_map_size[0] + self.padding[0] * 2
            ) * self.cell_width
            height_with_padding = (
                self.feature_map_size[1] + self.padding[1] * 2
            ) * self.cell_width
            self.untransformed_width = width_with_padding
            self.untransformed_height = height_with_padding

            self.exterior_rectangle = GriddedRectangle(
                color=self.color,
                width=width_with_padding,
                height=height_with_padding,
                fill_color=self.color,
                fill_opacity=self.fill_opacity,
                stroke_color=self.color,
                stroke_width=self.stroke_width,
                grid_xstep=self.cell_width,
                grid_ystep=self.cell_width,
                grid_stroke_width=self.stroke_width / 2,
                grid_stroke_color=self.color,
                show_grid_lines=self.show_grid_lines,
                dotted_lines=self.padding_dashed,
            )
            self.add(self.exterior_rectangle)
            # Add an interior rectangle with no fill color
            self.interior_rectangle = GriddedRectangle(
                color=self.color,
                fill_opacity=0.0,
                width=self.feature_map_size[0] * self.cell_width,
                height=self.feature_map_size[1] * self.cell_width,
                stroke_width=self.stroke_width,
            )
            self.add(self.interior_rectangle)
        else:
            # Just make an exterior rectangle with no dashes.
            self.untransformed_height = (self.feature_map_size[1] * self.cell_width,)
            self.untransformed_width = (self.feature_map_size[0] * self.cell_width,)
            # Make the exterior rectangle
            self.exterior_rectangle = GriddedRectangle(
                color=self.color,
                height=self.feature_map_size[1] * self.cell_width,
                width=self.feature_map_size[0] * self.cell_width,
                fill_color=self.color,
                fill_opacity=self.fill_opacity,
                stroke_color=self.color,
                stroke_width=self.stroke_width,
                grid_xstep=self.cell_width,
                grid_ystep=self.cell_width,
                grid_stroke_width=self.stroke_width / 2,
                grid_stroke_color=self.color,
                show_grid_lines=self.show_grid_lines,
            )
            self.add(self.exterior_rectangle)

    def get_corners_dict(self) -> dict[str, Dot]:
        """Returns a dictionary of the corners.

        Returns
        -------
            A mapping from corner names to their dots.
        """
        # Sort points through clockwise rotation of a vector in the xy plane
        return self.exterior_rectangle.get_corners_dict()


class Convolutional2DLayer(VGroupNeuralNetworkLayer, ThreeDLayer):
    """Handles rendering a convolutional layer for a nn.

    .. doc-example-covers: construct_feature_maps, make_forward_pass_animation

    Parameters
    ----------
    num_feature_maps
        Number of feature maps in the layer.
    feature_map_size
        Size of each feature map in cells; an int makes a square feature map.
    filter_size
        Size of the filter in cells; an int makes a square filter.
    cell_width
        Width of a single cell.
    filter_spacing
        Spacing between feature maps.
    color
        Color of the feature map borders.
    active_color
        Color used when highlighting the layer.
    filter_color
        Color of the filter rectangle.
    show_grid_lines
        Whether to show the grid lines.
    fill_opacity
        Fill opacity of the feature maps.
    stride
        Stride of the convolution.
    stroke_width
        Stroke width of the borders.
    activation_function
        Activation function displayed above the layer; a string is looked up
        by name.
    padding
        Padding around the feature maps; an int applies to both axes.
    padding_dashed
        Whether the padding region is drawn with dashed lines.
    **kwargs
        Forwarded to the parent layer classes.

    Examples
    --------
    .. manim:: Convolutional2DLayerScene

       from manim import *
       from manim_extensions.machine_learning.neural_network import (
           Convolutional2DLayer,
           FeedForwardLayer,
           NeuralNetwork,
       )
       # Widescreen layout used by the upstream ManimML examples
       config.pixel_height = 1200
       config.pixel_width = 1900
       config.frame_height = 6.0
       config.frame_width = 6.0

       class Convolutional2DLayerScene(ThreeDScene):
           def construct(self):
               nn = NeuralNetwork(
                   [
                       Convolutional2DLayer(1, 7, filter_spacing=0.32),
                       Convolutional2DLayer(
                           3, 5, 3, filter_spacing=0.32, activation_function="ReLU"
                       ),
                       FeedForwardLayer(3, activation_function="Sigmoid"),
                   ],
                   layer_spacing=0.25,
               )
               nn.move_to(ORIGIN)
               self.add(nn)
               # Animate the forward pass
               forward_pass = nn.make_forward_pass_animation()
               self.play(ChangeSpeed(forward_pass, speedinfo={}), run_time=10)
               self.wait(1)
    """

    untransformed_width: float | tuple[float, ...]

    def __init__(
        self,
        num_feature_maps: int,
        feature_map_size: int | tuple[int, int] | None = None,
        filter_size: int | tuple[int, int] | None = None,
        cell_width: float = 0.2,
        filter_spacing: float = 0.1,
        color: ManimColor = BLUE,
        active_color: ManimColor = ORANGE,
        filter_color: ManimColor = ORANGE,
        show_grid_lines: bool = False,
        fill_opacity: float = 0.3,
        stride: int = 1,
        stroke_width: float = 2.0,
        activation_function: ActivationFunction | str | None = None,
        padding: int | tuple[int, int] = 0,
        padding_dashed: bool = True,
        **kwargs: Any,  # explicit-any-ok: forwarded unchanged through Manim's untyped **kwargs boundary
    ) -> None:
        super().__init__(**kwargs)
        self.num_feature_maps = num_feature_maps
        self.filter_color = filter_color
        self.padding: tuple[int, int]
        if isinstance(padding, tuple):
            assert len(padding) == 2
            self.padding = padding
        elif isinstance(padding, int):
            self.padding = (padding, padding)
        else:
            raise Exception(f"Unrecognized type for padding: {type(padding)}")

        self.feature_map_size: tuple[int, int]
        if isinstance(feature_map_size, int):
            self.feature_map_size = (feature_map_size, feature_map_size)
        elif feature_map_size is not None:
            self.feature_map_size = feature_map_size
        else:
            self.feature_map_size = (0, 0)

        self.filter_size: tuple[int, int]
        if isinstance(filter_size, int):
            self.filter_size = (filter_size, filter_size)
        elif filter_size is not None:
            self.filter_size = filter_size
        else:
            self.filter_size = (0, 0)

        self.cell_width = cell_width
        self.filter_spacing = filter_spacing
        self.color = color
        self.active_color = active_color
        self.stride = stride
        self.stroke_width = stroke_width
        self.show_grid_lines = show_grid_lines
        self.activation_function = activation_function
        self.fill_opacity = fill_opacity
        self.padding_dashed = padding_dashed

    def construct_layer(
        self,
        input_layer: NeuralNetworkLayer,
        output_layer: NeuralNetworkLayer,
        **kwargs: Any,  # explicit-any-ok: forwarded unchanged through Manim's untyped **kwargs boundary
    ) -> None:
        """Build the feature maps and apply the 3D rotation to the layer.

        Parameters
        ----------
        input_layer
            The layer preceding this layer in the network.
        output_layer
            The layer following this layer in the network.
        **kwargs
            Forwarded to the parent layer classes.
        """
        # Make the feature maps
        self.feature_maps = self.construct_feature_maps()
        self.add(self.feature_maps)
        # Rotate stuff properly
        # normal_vector = self.feature_maps[0].get_normal_vector()
        self.rotate(
            config.three_d_config.rotation_angle,
            about_point=self.get_center(),
            axis=config.three_d_config.rotation_axis,
        )

        self.construct_activation_function()
        super().construct_layer(input_layer, output_layer, **kwargs)

    def construct_activation_function(self) -> None:
        """Build the activation-function plot for this convolutional layer."""
        # Add the activation function
        if not self.activation_function is None:
            # Check if it is a string
            if isinstance(self.activation_function, str):
                activation_function = get_activation_function_by_name(
                    self.activation_function
                )()
            else:
                assert isinstance(self.activation_function, ActivationFunction)
                activation_function = self.activation_function
            # Plot the function above the rest of the layer
            self.activation_function = activation_function
            self.add(self.activation_function)

    def construct_feature_maps(self) -> VGroup:
        """Creates the neural network layer.

        Returns
        -------
            A :class:`~manim.mobject.types.vectorized_mobject.VGroup` instance representing the result.
        """
        # Draw rectangles that are filled in with opacity
        feature_maps = []
        for filter_index in range(self.num_feature_maps):
            # Check if we need to add padding
            """
            feature_map = GriddedRectangle(
                color=self.color,
                height=self.feature_map_size[1] * self.cell_width,
                width=self.feature_map_size[0] * self.cell_width,
                fill_color=cast(ManimColor, self.color),
                fill_opacity=self.fill_opacity,
                stroke_color=self.color,
                stroke_width=self.stroke_width,
                grid_xstep=self.cell_width,
                grid_ystep=self.cell_width,
                grid_stroke_width=self.stroke_width / 2,
                grid_stroke_color=self.color,
                show_grid_lines=self.show_grid_lines,
            )
            """
            # feature_map = GriddedRectangle()
            feature_map = FeatureMap(
                color=cast(ManimColor, self.color),
                feature_map_size=self.feature_map_size,
                cell_width=self.cell_width,
                fill_color=cast(ManimColor, self.color),
                fill_opacity=self.fill_opacity,
                padding=self.padding,
                padding_dashed=self.padding_dashed,
            )
            # Move the feature map
            feature_map.move_to((0.0, 0.0, filter_index * self.filter_spacing))
            # rectangle.set_z_index(4)
            feature_maps.append(feature_map)

        return VGroup(*feature_maps)

    def highlight_and_unhighlight_feature_maps(self) -> Succession:
        """Highlights then unhighlights feature maps.

        Returns
        -------
            A :class:`~manim.animation.composition.Succession` instance representing the result.
        """
        return Succession(
            ApplyMethod(self.feature_maps.set_color, self.active_color),
            ApplyMethod(self.feature_maps.set_color, self.color),
        )

    def make_forward_pass_animation(
        self,
        run_time: float = 5,
        layer_args: dict[str, object] = {},
        **kwargs: object,  # explicit-any-ok: heterogeneous parsed payload
    ) -> AnimationGroup:
        """Convolution forward pass animation.

        Parameters
        ----------
        run_time
            Run time of the forward pass animation.
        layer_args
            Additional arguments passed to the layers when making their
            forward pass animations.
        **kwargs
            Forwarded to the parent layer classes.

        Returns
        -------
            A :class:`~manim.animation.composition.AnimationGroup` instance representing the result.
        """
        # Note: most of this animation is done in the Convolution3DToConvolution3D layer
        if not self.activation_function is None:
            animation_group = AnimationGroup(
                cast(
                    ActivationFunction, self.activation_function
                ).make_evaluate_animation(),
                self.highlight_and_unhighlight_feature_maps(),
                lag_ratio=0.0,
            )
        else:
            animation_group = AnimationGroup()

        return animation_group

    def scale(
        self, scale_factor: float, **kwargs: Any
    ) -> (
        "Convolutional2DLayer"
    ):  # explicit-any-ok: forwarded unchanged through Manim's untyped **kwargs boundary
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

    def get_center(self) -> Point3D:
        """Overrides function for getting center.

        The reason for this is so that the center calculation
        does not include the activation function.

        Returns
        -------
            The center point of the surrounding shape.
        """
        return self.feature_maps.get_center()

    def get_width(self) -> float:
        """Overrides get width function.

        Returns
        -------
            The width of the surrounding shape.
        """
        return self.feature_maps.length_over_dim(0)

    def get_height(self) -> float:
        """Overrides get height function.

        Returns
        -------
            The height of the surrounding shape.
        """
        return self.feature_maps.length_over_dim(1)

    def move_to(
        self,
        point_or_mobject: Point3D | tuple[float, float, float] | Mobject,
        aligned_edge: Point3D | tuple[float, float, float] = ORIGIN,
        coor_mask: Point3D | tuple[float, float, float] = np.array([1, 1, 1]),
    ) -> "Convolutional2DLayer":
        """Moves the center of the layer to the given mobject or point.

        Parameters
        ----------
        point_or_mobject
            The mobject or point whose center the layer is moved to.
        aligned_edge
            Unused; kept for interface compatibility with
            :meth:`~manim.mobject.mobject.Mobject.move_to`.
        coor_mask
            Unused; kept for interface compatibility with
            :meth:`~manim.mobject.mobject.Mobject.move_to`.

        Returns
        -------
            The layer itself, after moving.
        """
        layer_center = self.feature_maps.get_center()
        if isinstance(point_or_mobject, Mobject):
            target_center = point_or_mobject.get_center()
        else:
            target_center = np.array(point_or_mobject, dtype=float)

        self.shift(target_center - layer_center)
        return self

    @override_animation(Create)
    def _create_override(
        self, **kwargs: object
    ) -> (
        Animation
    ):  # explicit-any-ok: forwarded unchanged through Manim's untyped *args/**kwargs boundary
        """Fade in the feature maps.

        Parameters
        ----------
        **kwargs
            Ignored extra animation options.

        Returns
        -------
            The fade-in animation.
        """
        return FadeIn(self.feature_maps)
