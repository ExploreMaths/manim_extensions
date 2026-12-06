# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

"""Coverage for remaining machine-learning branches."""

from types import SimpleNamespace

import numpy as np
import pytest
from manim import (
    AnimationGroup,
    FadeIn,
    Dot,
    Group,
    LEFT,
    NumberPlane,
    RIGHT,
    Line,
    Rectangle,
    Text,
    VGroup,
    Wait,
    tempconfig,
)


@pytest.fixture(autouse=True)
def _config():
    with tempconfig({"dry_run": True, "disable_caching": True, "renderer": "cairo"}):
        yield


def test_input_layers_dict_rejects_other_types() -> None:
    from manim_extensions.machine_learning.neural_network.neural_network import (
        NeuralNetwork,
    )

    network = NeuralNetwork.__new__(NeuralNetwork)

    with pytest.raises(Exception, match="Uncrecognized input layers type"):
        network.make_input_layers_dict(42)


def test_feed_forward_activation_plot_and_height() -> None:
    from manim_extensions.machine_learning.neural_network import FeedForwardLayer
    from manim_extensions.machine_learning.neural_network.activation_functions.activation_function import (
        ActivationFunction,
    )

    layer = FeedForwardLayer(3, activation_function="Sigmoid")
    layer.construct_layer(None, None)

    assert isinstance(layer.activation_function, ActivationFunction)
    assert layer.activation_function in layer.submobjects
    assert layer.get_height() > 0


def test_feed_forward_accepts_activation_instance() -> None:
    from manim_extensions.machine_learning.neural_network import FeedForwardLayer
    from manim_extensions.machine_learning.neural_network.activation_functions.sigmoid import (
        SigmoidFunction,
    )

    activation = SigmoidFunction()
    layer = FeedForwardLayer(3, activation_function=activation)

    layer.construct_layer(None, None)

    assert layer.activation_function is activation


def test_activation_function_base_evaluate_raises() -> None:
    from manim_extensions.machine_learning.neural_network.activation_functions.activation_function import (
        ActivationFunction,
    )

    class ConcreteActivation(ActivationFunction):
        def apply_function(self, value):
            return value

    base = ConcreteActivation()

    with pytest.raises(NotImplementedError):
        ActivationFunction.apply_function(base, None)
    with pytest.raises(NotImplementedError):
        ActivationFunction.apply_function(base, 0.5)


def test_neural_network_create_creates_layer_titles() -> None:
    from manim_extensions.machine_learning.neural_network import (
        FeedForwardLayer,
        NeuralNetwork,
    )

    network = NeuralNetwork(
        [FeedForwardLayer(3, title="Input"), FeedForwardLayer(2, title="Output")]
    )

    animation = network._create_override()

    assert isinstance(animation, AnimationGroup)


def test_image_layer_create_override_respects_flag() -> None:
    from manim_extensions.machine_learning.neural_network.layers.image import ImageLayer

    image = np.zeros((4, 4))

    shown = ImageLayer(image, show_image_on_create=True)
    hidden = ImageLayer(image, show_image_on_create=False)
    shown.construct_layer(None, None)
    hidden.construct_layer(None, None)

    assert isinstance(shown._create_override(), FadeIn)
    assert isinstance(hidden._create_override(), Wait)


def test_max_pooling_create_override_fades_feature_maps() -> None:
    from manim_extensions.machine_learning.neural_network.layers.max_pooling_2d import (
        MaxPooling2DLayer,
    )

    layer = MaxPooling2DLayer(2)
    layer.feature_maps = VGroup(Rectangle())

    assert isinstance(layer._create_override(), FadeIn)


def test_paired_query_create_override_fades_assets() -> None:
    from manim_extensions.machine_learning.neural_network.layers.paired_query import (
        PairedQueryLayer,
    )

    layer = PairedQueryLayer.__new__(PairedQueryLayer)
    layer.assets = VGroup(Rectangle())

    assert isinstance(layer._create_override(), FadeIn)


def test_paired_query_connective_create_is_empty_wait() -> None:
    from manim_extensions.machine_learning.neural_network import FeedForwardLayer
    from manim_extensions.machine_learning.neural_network.layers.paired_query import (
        PairedQueryLayer,
    )
    from manim_extensions.machine_learning.neural_network.layers.paired_query_to_feed_forward import (
        PairedQueryToFeedForward,
    )

    connective = PairedQueryToFeedForward.__new__(PairedQueryToFeedForward)

    assert isinstance(connective._create_override(), Wait)


def test_conv_to_conv_pulse_animation_builds_flash() -> None:
    from manim_extensions.machine_learning.neural_network.layers.convolutional_2d_to_convolutional_2d import (
        Filters,
    )

    connective = Filters.__new__(Filters)
    connective.connective_lines = VGroup(Line(np.zeros(3), np.array([1.0, 0.0, 0.0])))
    connective.stroke_width = 2.0

    animation = connective.make_pulse_animation(np.array([0.1, 0.0, 0.0]))

    assert animation is not None


def test_list_group_remove_at_index_rejects_out_of_range() -> None:
    from manim_extensions.machine_learning.utils.mobjects.list_group import ListGroup

    group = ListGroup()

    with pytest.raises(Exception, match="ListGroup index out of range"):
        group.remove_at_index(1)


def test_grayscale_image_create_scale_and_opacity() -> None:
    from manim_extensions.machine_learning.utils.mobjects.image import (
        GrayscaleImageMobject,
    )

    gradient = np.linspace(0, 255, 64).reshape(8, 8).astype(np.uint8)
    image = GrayscaleImageMobject(gradient)

    assert isinstance(image.create(), FadeIn)
    assert image.scale(1.5) is image
    image.set_opacity(0.5)


def test_decision_tree_embedding_uncreate_override() -> None:
    from manim_extensions.machine_learning.decision_tree.decision_tree_embedding import (
        DecisionTreeEmbedding,
    )

    embedding = DecisionTreeEmbedding.__new__(DecisionTreeEmbedding)
    embedding.surface = SimpleNamespace(surface_rectangles=[Rectangle(), Rectangle()])
    embedding.points_group = VGroup(Text("p"))
    embedding.axes = NumberPlane()

    animation = embedding.uncreate_override()

    assert isinstance(animation, AnimationGroup)


def test_conv_layer_accepts_tuple_sizes() -> None:
    from manim_extensions.machine_learning.neural_network.layers.convolutional_2d import (
        Convolutional2DLayer,
    )

    layer = Convolutional2DLayer(2, feature_map_size=(3, 3), filter_size=(2, 2))

    assert layer.feature_map_size == (3, 3)
    assert layer.filter_size == (2, 2)


def test_network_connection_supports_every_direction() -> None:
    from manim_extensions.machine_learning.utils.mobjects.connections import (
        NetworkConnection,
    )

    for direction in ("straight", "up", "down", "left", "right"):
        connection = NetworkConnection(
            Dot(LEFT * 2), Dot(RIGHT * 2), arc_direction=direction
        )
        assert connection is not None


def test_ml_scene_play_delegates_to_scene() -> None:
    from manim_extensions.machine_learning.scene import ManimML3DScene

    scene = ManimML3DScene()
    scene.play(Wait(0.1))


def test_blank_connective_create_override_is_wait() -> None:
    from manim_extensions.machine_learning.neural_network.layers.parent_layers import (
        BlankConnective,
    )

    animation = BlankConnective.__new__(BlankConnective)._create_override()

    assert isinstance(animation, Wait)
