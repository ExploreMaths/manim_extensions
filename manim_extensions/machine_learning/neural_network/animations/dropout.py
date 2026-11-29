# SPDX-FileCopyrightText: 2026 MathItYT
# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

"""Code for making a dropout animation for the
feed forward layers of a neural network.
"""

from __future__ import annotations

import numpy as np
from typing import TYPE_CHECKING, cast

from manim import (
    Mobject,
    Animation,
    AnimationGroup,
    Create,
    FadeIn,
    FadeOut,
    GRAY,
    Line,
    ManimColor,
    Succession,
    Uncreate,
    VGroup,
)

import random

from ..layers.feed_forward import FeedForwardLayer
from ..layers.parent_layers import NeuralNetworkLayer
from ..layers.feed_forward_to_feed_forward import FeedForwardToFeedForward

if TYPE_CHECKING:
    from ..neural_network import NeuralNetwork


class XMark(VGroup):
    """X-shaped mark used to indicate dropped-out nodes.

    Parameters
    ----------
    stroke_width
        Stroke width of the two lines.
    color
        Color of the mark.

    Examples
    --------
    .. manim:: XMarkScene
       :save_last_frame:

       from manim import *
       from manim_extensions.machine_learning.neural_network.animations.dropout import XMark

       class XMarkScene(Scene):
           def construct(self):
               self.add(XMark().scale(15))
    """

    def __init__(self, stroke_width: float = 1.0, color: ManimColor = GRAY) -> None:
        super().__init__()
        line_one = Line(
            np.array([-0.1, 0.1, 0]),
            np.array([0.1, -0.1, 0]),
            stroke_width=1.0,
            stroke_color=color,
            z_index=4,
        )
        self.add(line_one)
        line_two = Line(
            np.array([-0.1, -0.1, 0]),
            np.array([0.1, 0.1, 0]),
            stroke_width=1.0,
            stroke_color=color,
            z_index=4,
        )
        self.add(line_two)


def get_edges_to_drop_out(
    layer: FeedForwardToFeedForward,
    layers_to_nodes_to_drop_out: dict[NeuralNetworkLayer, list[int]],
) -> tuple[list[Line], list[int]]:
    """Returns edges to drop out for a given :class:`~manim_extensions.machine_learning.neural_network.layers.feed_forward_to_feed_forward.FeedForwardToFeedForward` layer.

    Parameters
    ----------
    layer
        The connective layer whose edges are considered for dropout.
    layers_to_nodes_to_drop_out
        Mapping from layers to the indices of the nodes that are
        dropped out in each layer.

    Returns
    -------
        A tuple of the results.

    Examples
    --------
    .. manim:: DropOutEdges
       :save_last_frame:

       from manim import *
       from manim_extensions.machine_learning.neural_network import (
           FeedForwardLayer,
           NeuralNetwork,
       )
       from manim_extensions.machine_learning.neural_network.animations.dropout import (
           get_edges_to_drop_out,
       )
       from manim_extensions.machine_learning.neural_network.layers.feed_forward_to_feed_forward import (
           FeedForwardToFeedForward,
       )

       class DropOutEdges(Scene):
           def construct(self):
               network = NeuralNetwork([FeedForwardLayer(3), FeedForwardLayer(2)])
               layers = network.filter_layers(
                   lambda layer: isinstance(layer, FeedForwardLayer)
               )
               mapping = {layers[0]: [0], layers[1]: [1]}
               connective = network.filter_layers(
                   lambda layer: isinstance(layer, FeedForwardToFeedForward)
               )[0]
               edges, _ = get_edges_to_drop_out(connective, mapping)
               network.scale(3)
               for edge in edges:
                   edge.set_color(RED)
               self.add(network)
    """
    prev_layer = cast(FeedForwardLayer, layer.input_layer)
    next_layer = cast(FeedForwardLayer, layer.output_layer)
    # Get the nodes to dropout in previous layer
    prev_layer_nodes_to_dropout = layers_to_nodes_to_drop_out[prev_layer]
    next_layer_nodes_to_dropout = layers_to_nodes_to_drop_out[next_layer]
    # Compute the edges to dropout
    edges_to_dropout: list[Line] = []
    edge_indices_to_dropout: list[int] = []
    for edge_index, edge in enumerate(layer.edges):
        prev_node_index = int(edge_index / next_layer.num_nodes)
        next_node_index = edge_index % next_layer.num_nodes
        # Check if the edges should be dropped out
        if (
            prev_node_index in prev_layer_nodes_to_dropout
            or next_node_index in next_layer_nodes_to_dropout
        ):
            edges_to_dropout.append(cast(Line, edge))
            edge_indices_to_dropout.append(edge_index)

    return edges_to_dropout, edge_indices_to_dropout


def make_pre_dropout_animation(
    neural_network: NeuralNetwork,
    layers_to_nodes_to_drop_out: dict[NeuralNetworkLayer, list[int]],
    dropped_out_color: ManimColor = GRAY,
    dropped_out_opacity: float = 0.2,
) -> tuple[AnimationGroup, list[XMark]]:
    """Makes an animation that sets up the NN layer for dropout.

    Parameters
    ----------
    neural_network
        The neural network the dropout animation is applied to.
    layers_to_nodes_to_drop_out
        Mapping from feed forward layers to the indices of the nodes
        that are dropped out in each layer.
    dropped_out_color
        Color used to indicate dropped-out edges.
    dropped_out_opacity
        Opacity used to indicate dropped-out edges.

    Returns
    -------
        A tuple of the results.

    Examples
    --------
    .. manim:: BeforeDropout

       from manim import *
       from manim_extensions.machine_learning.neural_network import (
           FeedForwardLayer,
           NeuralNetwork,
       )
       from manim_extensions.machine_learning.neural_network.animations.dropout import (
           make_pre_dropout_animation,
       )

       class BeforeDropout(Scene):
           def construct(self):
               network = NeuralNetwork([FeedForwardLayer(3), FeedForwardLayer(2)])
               layers = network.filter_layers(
                   lambda layer: isinstance(layer, FeedForwardLayer)
               )
               mapping = {layers[0]: [0], layers[1]: [1]}
               network.scale(3)
               self.add(network)
               animation, _ = make_pre_dropout_animation(network, mapping)
               self.play(animation)
               self.wait()
    """
    animations: list[Animation] = []
    # Go through the network and get the FeedForwardLayer instances
    feed_forward_layers = cast(
        list[FeedForwardLayer],
        neural_network.filter_layers(lambda layer: isinstance(layer, FeedForwardLayer)),
    )
    # Go through the network and get the FeedForwardToFeedForwardLayer instances
    feed_forward_to_feed_forward_layers = cast(
        list[FeedForwardToFeedForward],
        neural_network.filter_layers(
            lambda layer: isinstance(layer, FeedForwardToFeedForward)
        ),
    )
    # Get the edges to drop out
    layers_to_edges_to_dropout: dict[NeuralNetworkLayer, list[Line]] = {}
    for layer in feed_forward_to_feed_forward_layers:
        layers_to_edges_to_dropout[layer], _ = get_edges_to_drop_out(
            layer, layers_to_nodes_to_drop_out
        )
    # Dim the colors of the edges
    dim_edge_colors_animations: list[Animation] = []
    for edge_layer in layers_to_edges_to_dropout.keys():
        edges_to_drop_out = layers_to_edges_to_dropout[edge_layer]
        # Make color dimming animation
        for edge_index, edge in enumerate(edges_to_drop_out):
            """
            def modify_edge(edge):
                edge.set_stroke(dropped_out_color)
                edge.set_stroke_width(0.6)
                edge.set_stroke_opacity(dropped_out_opacity)
                return edge

            dim_edge = ApplyFunction(
                modify_edge,
                edge
            )
            """

            dim_edge_colors_animations.append(FadeOut(edge))
    dim_edge_colors_animation = AnimationGroup(
        *dim_edge_colors_animations, lag_ratio=0.0
    )
    # Dim the colors of the nodes
    dim_nodes_animations: list[Animation] = []
    x_marks: list[XMark] = []
    for node_layer in layers_to_nodes_to_drop_out.keys():
        nodes_to_dropout = layers_to_nodes_to_drop_out[node_layer]
        # Make an X over each node
        for node_index, node in enumerate(
            cast(FeedForwardLayer, node_layer).node_group
        ):
            if node_index in nodes_to_dropout:
                x_mark = XMark()
                x_marks.append(x_mark)
                x_mark.move_to(node.get_center())
                create_x = Create(x_mark)
                dim_nodes_animations.append(create_x)

    dim_nodes_animation = AnimationGroup(*dim_nodes_animations, lag_ratio=0.0)

    animation_group = AnimationGroup(
        dim_edge_colors_animation,
        dim_nodes_animation,
    )

    return animation_group, x_marks


class PostDropoutAnimation(AnimationGroup):
    """Animation that restores a neural network after dropout.

    Parameters
    ----------
    neural_network
        The neural network the dropout animation is applied to.
    layers_to_nodes_to_drop_out
        Mapping from feed forward layers to the indices of the nodes
        that are dropped out in each layer.
    x_marks
        The X-shaped marks placed on dropped-out nodes during the
        pre-dropout animation.

    Examples
    --------
    .. manim:: AfterDropout

       from manim import *
       from manim_extensions.machine_learning.neural_network import (
           FeedForwardLayer,
           NeuralNetwork,
       )
       from manim_extensions.machine_learning.neural_network.animations.dropout import (
           PostDropoutAnimation,
           make_pre_dropout_animation,
       )

       class AfterDropout(Scene):
           def construct(self):
               network = NeuralNetwork([FeedForwardLayer(3), FeedForwardLayer(2)])
               layers = network.filter_layers(
                   lambda layer: isinstance(layer, FeedForwardLayer)
               )
               mapping = {layers[0]: [0], layers[1]: [1]}
               network.scale(3)
               self.add(network)
               pre, marks = make_pre_dropout_animation(network, mapping)
               self.play(pre)
               self.play(PostDropoutAnimation(network, mapping, marks))
               self.wait()
    """

    def __init__(
        self,
        neural_network: NeuralNetwork,
        layers_to_nodes_to_drop_out: dict[NeuralNetworkLayer, list[int]],
        x_marks: list[XMark],
    ) -> None:
        # Go through the network and get the FeedForwardLayer instances
        feed_forward_layers = (
            cast(
                list[FeedForwardLayer],
                neural_network.filter_layers(
                    lambda layer: isinstance(layer, FeedForwardLayer)
                ),
            ),
        )

        # Go through the network and get the FeedForwardToFeedForwardLayer instances
        feed_forward_to_feed_forward_layers = cast(
            list[FeedForwardToFeedForward],
            neural_network.filter_layers(
                lambda layer: isinstance(layer, FeedForwardToFeedForward)
            ),
        )

        # Get the edges to drop out
        layers_to_edges_to_dropout: dict[NeuralNetworkLayer, list[Line]] = {}
        for layer in feed_forward_to_feed_forward_layers:
            layers_to_edges_to_dropout[layer], _ = get_edges_to_drop_out(
                layer, layers_to_nodes_to_drop_out
            )
        # Remove the x marks
        uncreate_animations: list[Animation] = []
        for x_mark in x_marks:
            uncreate_x_mark = Uncreate(x_mark)
            uncreate_animations.append(uncreate_x_mark)

        uncreate_x_marks = AnimationGroup(*uncreate_animations, lag_ratio=0.0)
        # Add the edges back
        create_edge_animations: list[Animation] = []
        for edge_layer in layers_to_edges_to_dropout.keys():
            edges_to_drop_out = layers_to_edges_to_dropout[edge_layer]
            # Make color dimming animation
            for edge_index, edge in enumerate(edges_to_drop_out):
                edge_copy = edge.copy()
                edges_to_drop_out[edge_index] = edge_copy
                create_edge_animations.append(FadeIn(edge_copy))

        create_edge_animation = AnimationGroup(*create_edge_animations, lag_ratio=0.0)

        super().__init__(uncreate_x_marks, create_edge_animation, lag_ratio=0.0)


def make_forward_pass_with_dropout_animation(
    neural_network: NeuralNetwork,
    layers_to_nodes_to_drop_out: dict[NeuralNetworkLayer, list[int]],
) -> Succession:
    """Makes forward pass animation with dropout.

    Parameters
    ----------
    neural_network
        The neural network the forward pass animation is applied to.
    layers_to_nodes_to_drop_out
        Mapping from feed forward layers to the indices of the nodes
        that are dropped out in each layer.

    Returns
    -------
        The forward pass animation with dropout.
    """
    layer_args: dict[Mobject, dict[str, object]] = (
        {}
    )  # explicit-any-ok: heterogeneous parsed payload
    # Go through the network and get the FeedForwardLayer instances
    feed_forward_layers = cast(
        list[FeedForwardLayer],
        neural_network.filter_layers(lambda layer: isinstance(layer, FeedForwardLayer)),
    )
    # Go through the network and get the FeedForwardToFeedForwardLayer instances
    feed_forward_to_feed_forward_layers = cast(
        list[FeedForwardToFeedForward],
        neural_network.filter_layers(
            lambda layer: isinstance(layer, FeedForwardToFeedForward)
        ),
    )
    # Iterate through network and get feed forward layers
    for layer in feed_forward_layers:
        layer_args[layer] = {"dropout_node_indices": layers_to_nodes_to_drop_out[layer]}
    for connective_layer in feed_forward_to_feed_forward_layers:
        _, edge_indices = get_edges_to_drop_out(
            connective_layer, layers_to_nodes_to_drop_out
        )
        layer_args[connective_layer] = {"edge_indices_to_dropout": edge_indices}

    return cast(
        Succession, neural_network.make_forward_pass_animation(layer_args=layer_args)
    )


def _prune_empty_animations(animation: Animation) -> bool:
    """Drop empty nested animation groups in place and report if any remain.

    Parameters
    ----------
    animation
        The animation tree to prune.

    Returns
    -------
        Whether the animation still contains at least one child animation.
    """
    children = getattr(animation, "animations", None)
    if children is None:
        return True
    children[:] = [child for child in children if _prune_empty_animations(child)]
    return bool(children)


def make_neural_network_dropout_animation(
    neural_network: NeuralNetwork,
    dropout_rate: float = 0.5,
    do_forward_pass: bool = True,
    last_layer_stable: bool = False,
    first_layer_stable: bool = False,
    seed: int | None = None,
) -> Succession:
    """Makes a dropout animation for a given neural network.

    NOTE Does dropout only on feed forward layers.

    1. Does dropout
    2. If ``do_forward_pass`` then do forward pass animation
    3. Revert network to pre-dropout appearance

    Parameters
    ----------
    neural_network
        The neural network the dropout animation is applied to.
    dropout_rate
        Probability that each node is dropped out.
    do_forward_pass
        Whether to run a forward pass animation after dropout.
    last_layer_stable
        Whether to keep the last feed forward layer stable (no dropout).
    first_layer_stable
        Whether to keep the first feed forward layer stable (no dropout).
    seed
        Seed for the random number generator.

    Returns
    -------
        A :class:`~manim.animation.composition.Succession` instance representing the result.
    """
    # Go through the network and get the FeedForwardLayer instances
    if seed is not None:
        random.seed(seed)
    feed_forward_layers = cast(
        list[FeedForwardLayer],
        neural_network.filter_layers(lambda layer: isinstance(layer, FeedForwardLayer)),
    )
    # Go through the network and get the FeedForwardToFeedForwardLayer instances
    feed_forward_to_feed_forward_layers = cast(
        list[FeedForwardToFeedForward],
        neural_network.filter_layers(
            lambda layer: isinstance(layer, FeedForwardToFeedForward)
        ),
    )
    # Get random nodes to drop out for each FeedForward Layer
    layers_to_nodes_to_drop_out: dict[NeuralNetworkLayer, list[int]] = {}
    for idx, feed_forward_layer in enumerate(feed_forward_layers):
        num_nodes = feed_forward_layer.num_nodes
        nodes_to_drop_out = []
        # Compute random probability that each node is dropped out
        for node_index in range(num_nodes):
            dropout_prob = random.random()
            if last_layer_stable and idx == len(feed_forward_layers) - 1:
                continue
            if first_layer_stable and idx == 0:
                continue
            if dropout_prob < dropout_rate:
                nodes_to_drop_out.append(node_index)
        # Add the mapping to the dict
        layers_to_nodes_to_drop_out[feed_forward_layer] = nodes_to_drop_out
    # Make the animation
    pre_dropout_animation, x_marks = make_pre_dropout_animation(
        neural_network, layers_to_nodes_to_drop_out
    )
    forward_pass_animation: Animation
    if do_forward_pass:
        forward_pass_animation = make_forward_pass_with_dropout_animation(
            neural_network, layers_to_nodes_to_drop_out
        )
    else:
        forward_pass_animation = AnimationGroup()

    post_dropout_animation = PostDropoutAnimation(
        neural_network, layers_to_nodes_to_drop_out, x_marks
    )
    # Combine the animations into one. A layer where every node is dropped
    # can leave an empty AnimationGroup nested inside the forward pass; prune
    # those empty groups so Scene.play never receives one.
    sequence = [pre_dropout_animation, forward_pass_animation, post_dropout_animation]
    sequence = [
        animation for animation in sequence if _prune_empty_animations(animation)
    ]
    return Succession(*sequence)
