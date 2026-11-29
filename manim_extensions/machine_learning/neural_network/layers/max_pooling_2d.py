# SPDX-FileCopyrightText: 2026 MathItYT
# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT
# patched: return a real Create animation instead of a no-op

"""Max pooling 2D layer visualization for neural networks."""

from __future__ import annotations

import numpy as np
from typing import Any, cast

from manim import (
    Animation,
    AnimationGroup,
    BLUE,
    Create,
    FadeIn,
    ManimColor,
    ORANGE,
    VGroup,
    override_animation,
)
from ...utils.mobjects.gridded_rectangle import GriddedRectangle

from .parent_layers import NeuralNetworkLayer, ThreeDLayer, VGroupNeuralNetworkLayer
from ...config import config


class MaxPooling2DLayer(VGroupNeuralNetworkLayer, ThreeDLayer):
    """Max pooling layer for :class:`~manim_extensions.machine_learning.neural_network.layers.convolutional_2d.Convolutional2DLayer`.

    .. doc-example-covers: make_forward_pass_animation


    .. note::

       This is for a Convolutional2DLayer even though
       it is called MaxPooling2DLayer because the 2D corresponds
       to the 2 spatial dimensions of the convolution.

    Parameters
    ----------
    kernel_size
        Width/Height of max pooling kernel.
    stride
        Stride of the max pooling operation.
    cell_highlight_color
        Color used to highlight the pooled cells.
    cell_width
        Width of a single cell.
    filter_spacing
        Spacing between feature maps.
    color
        Color of the feature map borders.
    show_grid_lines
        Whether to show the grid lines.
    stroke_width
        Stroke width of the borders.
    **kwargs
        Forwarded to the parent layer classes.

    Examples
    --------
    .. manim:: MaxPooling2DLayerScene

       from manim import *
       from manim_extensions.machine_learning.neural_network import (
           Convolutional2DLayer,
           MaxPooling2DLayer,
           NeuralNetwork,
       )
       # Widescreen layout used by the upstream ManimML examples
       config.pixel_height = 1200
       config.pixel_width = 1900
       config.frame_height = 6.0
       config.frame_width = 6.0

       class MaxPooling2DLayerScene(ThreeDScene):
           def construct(self):
               nn = NeuralNetwork(
                   [
                       Convolutional2DLayer(1, 8),
                       Convolutional2DLayer(3, 6, 3),
                       MaxPooling2DLayer(kernel_size=2),
                       Convolutional2DLayer(5, 2, 2),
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

    def __init__(
        self,
        kernel_size: int = 2,
        stride: int = 1,
        cell_highlight_color: ManimColor = ORANGE,
        cell_width: float = 0.2,
        filter_spacing: float = 0.1,
        color: ManimColor = BLUE,
        show_grid_lines: bool = False,
        stroke_width: float = 2.0,
        **kwargs: Any,  # explicit-any-ok: forwarded unchanged through Manim's untyped **kwargs boundary
    ) -> None:
        super().__init__(**kwargs)
        self.kernel_size = kernel_size
        self.stride = stride
        self.cell_highlight_color = cell_highlight_color
        self.cell_width = cell_width
        self.filter_spacing = filter_spacing
        self.color = color
        self.show_grid_lines = show_grid_lines
        self.stroke_width = stroke_width
        self.padding = (0, 0)

    def construct_layer(
        self,
        input_layer: NeuralNetworkLayer,
        output_layer: NeuralNetworkLayer,
        **kwargs: Any,  # explicit-any-ok: forwarded unchanged through Manim's untyped **kwargs boundary
    ) -> None:
        """Build the output feature maps and apply 3D rotation to the layer.

        Parameters
        ----------
        input_layer
            The layer preceding this layer in the network.
        output_layer
            The layer following this layer in the network.
        **kwargs
            Forwarded to the parent layer classes.
        """
        # Make the output feature maps
        input_layer_any = input_layer
        self.feature_maps = self._make_output_feature_maps(
            input_layer_any.num_feature_maps, input_layer_any.feature_map_size
        )
        self.add(self.feature_maps)
        self.rotate(
            config.three_d_config.rotation_angle,
            about_point=self.get_center(),
            axis=config.three_d_config.rotation_axis,
        )
        self.feature_map_size = (
            input_layer_any.feature_map_size[0] / self.kernel_size,
            input_layer_any.feature_map_size[1] / self.kernel_size,
        )
        super().construct_layer(input_layer, output_layer, **kwargs)

    def _make_output_feature_maps(
        self, num_input_feature_maps: int, input_feature_map_size: tuple[float, float]
    ) -> VGroup:
        """Build the output feature map rectangles.

        Parameters
        ----------
        num_input_feature_maps
            Number of feature maps produced.
        input_feature_map_size
            Size of each input feature map.

        Returns
        -------
            The group of output feature map rectangles.
        """
        # Compute the size of the feature maps
        output_feature_map_size = (
            input_feature_map_size[0] / self.kernel_size,
            input_feature_map_size[1] / self.kernel_size,
        )
        # Draw rectangles that are filled in with opacity
        feature_maps = []
        for filter_index in range(num_input_feature_maps):
            rectangle = GriddedRectangle(
                color=cast(ManimColor, self.color),
                height=output_feature_map_size[1] * self.cell_width,
                width=output_feature_map_size[0] * self.cell_width,
                fill_color=cast(ManimColor, self.color),
                fill_opacity=0.2,
                stroke_color=cast(ManimColor, self.color),
                stroke_width=self.stroke_width,
                grid_xstep=self.cell_width,
                grid_ystep=self.cell_width,
                grid_stroke_width=self.stroke_width / 2,
                grid_stroke_color=cast(ManimColor, self.color),
                show_grid_lines=self.show_grid_lines,
            )
            # Move the feature map
            rectangle.move_to(np.array([0, 0, filter_index * self.filter_spacing]))
            # rectangle.set_z_index(4)
            feature_maps.append(rectangle)

        return VGroup(*feature_maps)

    def make_forward_pass_animation(
        self,
        layer_args: dict[str, object] = {},
        **kwargs: object,  # explicit-any-ok: heterogeneous parsed payload
    ) -> AnimationGroup:
        """Makes forward pass of Max Pooling Layer.

        Parameters
        ----------
        layer_args
            Arguments for the layer.
        **kwargs
            Forwarded to the parent layer classes.

        Returns
        -------
            A :class:`~manim.animation.composition.AnimationGroup` instance representing the result.
        """
        return AnimationGroup()

    @override_animation(Create)
    def _create_override(
        self, **kwargs: object
    ) -> (
        Animation
    ):  # explicit-any-ok: forwarded unchanged through Manim's untyped *args/**kwargs boundary
        """Create animation for the MaxPooling operation.

        Parameters
        ----------
        **kwargs
            Keyword arguments forwarded to the animation.

        Returns
        -------
            A fade-in animation of the output feature maps.
        """
        return FadeIn(self.feature_maps)
