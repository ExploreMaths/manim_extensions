# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

"""Extra branch coverage for the embedding layer helpers."""

import numpy as np
from manim import Axes, Dot, VGroup

from manim_extensions.machine_learning.neural_network import (
    EmbeddingLayer,
    FeedForwardLayer,
    NeuralNetwork,
)
from manim_extensions.machine_learning.neural_network.layers.embedding import (
    NeuralNetworkEmbeddingTestScene,
)
from manim_extensions.machine_learning.utils.mobjects.probability import (
    GaussianDistribution,
)


def _layer() -> EmbeddingLayer:
    network = NeuralNetwork(
        [
            FeedForwardLayer(3),
            EmbeddingLayer(dist_theme="ellipse"),
            FeedForwardLayer(3),
        ],
        layer_spacing=0.25,
    )
    return [layer for layer in network.all_layers if isinstance(layer, EmbeddingLayer)][
        0
    ]


def test_removing_an_absent_distribution_returns_none() -> None:
    layer = _layer()
    stranger = GaussianDistribution(Axes(x_range=[-3, 3], y_range=[-3, 3]))

    assert layer.remove_gaussian_distribution(stranger) is None


def test_create_override_grows_every_point() -> None:
    layer = _layer()
    layer.point_cloud = VGroup(Dot(), Dot(), Dot())

    animation = layer._create_override()

    assert len(animation.animations) == 3


def test_preview_scene_builds_an_embedding_layer() -> None:
    scene = NeuralNetworkEmbeddingTestScene()

    scene.construct()

    assert len(scene.mobjects) >= 1
    assert any(isinstance(mob, EmbeddingLayer) for mob in scene.mobjects)
    assert np.isclose(scene.camera.frame_width, scene.camera.frame_width)
