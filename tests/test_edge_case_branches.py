# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

"""Edge-case branch tests across animations, automata, chemistry, mind-map,
mesh, machine-learning and pymunk modules."""

from types import SimpleNamespace

import numpy as np
import pytest
from manim import (
    ORIGIN,
    RIGHT,
    AnimationGroup,
    Dot,
    FadeIn,
    Group,
    LEFT,
    Line,
    RED,
    WHITE,
    NumberPlane,
    Rectangle,
    Scene,
    Square,
    Text,
    VGroup,
    VMobject,
    Wait,
    tempconfig,
)

from manim_extensions.animations import ease_out_elastic
from manim_extensions.economics.solow import SolowDiagram
from manim_extensions.machine_learning.neural_network.activation_functions import (
    ReLUFunction,
)
from manim_extensions.machine_learning.neural_network.layers.image_to_convolutional_2d import (
    ImageToConvolutional2DLayer,
)
from manim_extensions.machine_learning.neural_network.layers.math_operation_layer import (
    MathOperationLayer,
)
from manim_extensions.meshes.exceptions import InvalidMeshException
from manim_extensions.meshes.models.data_models.mesh import Mesh
from manim_extensions.meshes.models.manim_models.basic_mesh import Manim2DMesh
from manim_extensions.meshes.models.manim_models.triangle_mesh import (
    TriangleManim2DMesh,
)
from manim_extensions.mobjects import CropImageMobject, FileTree, VideoMobject


from types import SimpleNamespace

import cairo
import numpy as np
import pytest
from manim import (
    Arc,
    DOWN,
    LEFT,
    Line,
    PI,
    RED,
    RIGHT,
    Scene,
    UP,
    VMobject,
    tempconfig,
)

from manim_extensions.automata.mobjects.manim_state import ManimState
from manim_extensions.automata.mobjects.manim_transition import ManimTransition
from manim_extensions.chemistry.threeD.threedbond import ThreeDBond
from manim_extensions.compass.animations.animation_compass import (
    PutCompassAway,
    SplitCompass,
)
from manim_extensions.compass.animations.animation_ruler import PutRulerAway
from manim_extensions.compass.compass import Compass, Ruler
from manim_extensions.compass.scene.compass_scene import CompassScene
from manim_extensions.machine_learning.neural_network.layers.parent_layers import (
    NeuralNetworkLayer,
)
from manim_extensions.machine_learning.neural_network.layers.feed_forward import (
    FeedForwardLayer,
)
from manim_extensions.meshes.exceptions import (
    InvalidMeshDimensionsException,
    InvalidMeshException,
    InvalidShapeException,
)
from manim_extensions.meshes.models.data_models.mesh import Mesh
from manim_extensions.meshes.models.manim_models.basic_mesh import (
    Manim2DMesh,
    ManimMesh,
)
from manim_extensions.mindmap.algorithms.alg_time_line import TimeLineLayout
from manim_extensions.mindmap.algorithms.alg_time_line import walk
from manim_extensions.mobject_svg.svg import (
    _create_svg_from_vmobject_internal,
    _set_cairo_context_color,
    create_svg_from_vmobject,
)
from manim_extensions.physics.electromagnetism.electrostatics import (
    Charge,
    ElectricField,
)
from manim_extensions.table import Table


@pytest.fixture(autouse=True)
def _config():
    with tempconfig({"dry_run": True, "disable_caching": True, "renderer": "cairo"}):
        yield


@pytest.fixture()
def triangle_mesh():
    points = [
        [0.0, 0.0, 0.0],
        [1.0, 0.0, 0.0],
        [1.0, 1.0, 0.0],
        [0.0, 1.0, 0.0],
        [2.0, 1.0, 0.0],
    ]
    return TriangleManim2DMesh(Mesh(points, [[0, 1, 2], [0, 2, 3], [1, 4, 2]]))


def test_ease_out_elastic_midpoint_branch() -> None:
    value = ease_out_elastic(0.5)

    assert isinstance(value, float)


def test_crop_image_passes_unknown_sources_to_parent() -> None:
    with pytest.raises(IndexError):
        CropImageMobject(object())  # type: ignore[arg-type]


def _video(tmp_path):
    cv2 = pytest.importorskip("cv2")
    path = str(tmp_path / "clip.mp4")
    writer = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), 10, (64, 64))
    for i in range(10):
        frame = np.zeros((64, 64, 3), dtype=np.uint8)
        frame[:, :, i % 3] = 255
        writer.write(frame)
    writer.release()
    return VideoMobject(path)


def test_video_play_restarts_finished_clip(tmp_path) -> None:
    video = _video(tmp_path)
    video._finished = True  # type: ignore[attr-defined]

    assert video.play() is video


def test_video_play_waits_when_given_a_scene(tmp_path) -> None:
    video = _video(tmp_path)

    assert video.play(Scene()) is video


def test_video_seek_without_open_capture(tmp_path) -> None:
    video = _video(tmp_path)
    video._cap.release()  # type: ignore[attr-defined]

    assert video.seek(0.5) is video


def test_solow_shift_updates_visible_shares() -> None:
    diagram = SolowDiagram()
    diagram.show_shares()

    animation = diagram.shift_savings(0.3)

    assert isinstance(animation, AnimationGroup)


def test_multiple_molecules_from_string_builds_group(monkeypatch) -> None:
    from manim_extensions.chemistry.manim_chemistry_molecule.mc_molecule import (
        MCMolecule,
    )
    from manim_extensions.chemistry.threeD.threedmolecule import ThreeDMolecule

    monkeypatch.setattr(
        ThreeDMolecule,
        "mc_molecule_to_atoms_and_bonds",
        classmethod(lambda cls, mc_molecule: ({}, {})),
    )
    monkeypatch.setattr(
        MCMolecule,
        "construct_multiples_from_string",
        classmethod(lambda cls, **kwargs: [object()]),
    )

    with tempconfig({"renderer": "opengl"}):
        group = ThreeDMolecule.multiple_molecules_from_string("fake")

    assert len(group.submobjects) == 1


def test_math_operation_layer_accepts_activation_instance() -> None:
    activation = ReLUFunction()
    layer = MathOperationLayer("+", activation_function=activation)
    layer.construct_layer(None, None)  # type: ignore[arg-type]

    assert layer.activation_function is activation
    assert layer.get_right()[0] > layer.get_center()[0]


def test_math_operation_layer_forward_pass_with_activation() -> None:
    layer = MathOperationLayer("+", activation_function=ReLUFunction())
    layer.construct_layer(None, None)  # type: ignore[arg-type]

    animation = layer.make_forward_pass_animation()

    assert isinstance(animation, AnimationGroup)


def test_math_operation_layer_without_activation_returns_succession() -> None:
    layer = MathOperationLayer("+")
    layer.construct_layer(None, None)  # type: ignore[arg-type]

    animation = layer.make_forward_pass_animation()

    assert (
        not hasattr(animation, "animations")
        or animation.__class__.__name__ == "Succession"
    )


def test_math_operation_layer_accepts_string_activation() -> None:
    layer = MathOperationLayer("+", activation_function="ReLU")
    layer.construct_layer(None, None)  # type: ignore[arg-type]

    assert layer.activation_function is not None


def test_math_operation_layer_left_accessor() -> None:
    layer = MathOperationLayer("+")
    layer.construct_layer(None, None)  # type: ignore[arg-type]

    assert layer.get_left()[0] < layer.get_center()[0]


def test_math_operation_layer_moves_to_mobject() -> None:
    layer = MathOperationLayer("+")
    layer.construct_layer(None, None)  # type: ignore[arg-type]

    assert layer.move_to(Square().shift([1.0, 2.0, 0.0])) is layer


def test_multiple_molecules_rejects_non_list(monkeypatch) -> None:
    from manim_extensions.chemistry.manim_chemistry_molecule.mc_molecule import (
        MCMolecule,
    )
    from manim_extensions.chemistry.threeD.threedmolecule import ThreeDMolecule

    monkeypatch.setattr(
        MCMolecule,
        "construct_multiples_from_string",
        classmethod(lambda cls, **kwargs: object()),
    )

    with tempconfig({"renderer": "opengl"}):
        with pytest.raises(Exception, match="Expected a list of molecules"):
            ThreeDMolecule.multiple_molecules_from_string("fake")


def test_math_operation_layer_moves_to_plain_point() -> None:
    layer = MathOperationLayer("+")
    layer.construct_layer(None, None)  # type: ignore[arg-type]

    assert layer.move_to([2.0, 1.0, 0.0]) is layer


class _FeatureMap(Square):
    @property
    def untransformed_width(self):
        return (2.0, 3.0)


def _image_layer(num_channels: int):
    class _Input:
        pass

    layer = _Input()
    layer.num_channels = num_channels
    layer.image_mobject = Square()
    layer.numpy_image = np.zeros((8, 8, 3), dtype=np.uint8)
    return layer


def test_image_to_convolutional_rejects_unknown_channel_count() -> None:
    connector = ImageToConvolutional2DLayer(
        _image_layer(2), SimpleNamespace(feature_maps=[])
    )

    with pytest.raises(Exception, match="Unrecognized number of image channels"):
        connector.make_forward_pass_animation()


def test_image_to_convolutional_rejects_too_few_feature_maps() -> None:
    connector = ImageToConvolutional2DLayer(
        _image_layer(3), SimpleNamespace(feature_maps=[])
    )

    with pytest.raises(ValueError, match="needs at least as many feature maps"):
        connector.rbg_image_forward_pass_animation()


def test_image_to_feature_map_scales_tuple_width() -> None:
    connector = ImageToConvolutional2DLayer(
        _image_layer(1), SimpleNamespace(feature_maps=[_FeatureMap()])
    )

    animation = connector._image_to_feature_map_animation(Square(), _FeatureMap())
    scaled = animation.animations[1].function(Square())

    assert len(animation.animations) == 4
    assert scaled.width == pytest.approx(3.0)


def test_image_to_convolutional_scale_returns_self() -> None:
    connector = ImageToConvolutional2DLayer(
        _image_layer(1), SimpleNamespace(feature_maps=[])
    )

    assert connector.scale(0.5) is connector


def test_image_to_convolutional_create_override_is_empty_wait() -> None:
    connector = ImageToConvolutional2DLayer(
        _image_layer(1), SimpleNamespace(feature_maps=[])
    )

    assert isinstance(connector._create_override(), Wait)


def test_pda_skips_transitions_with_missing_states() -> None:
    from manim_extensions.automata.mobjects.manim_pushdown_automaton import (
        ManimPushDownAutomaton,
    )

    template = {
        "structure": {
            "automaton": {
                "state": [
                    {"@id": "0", "@name": "q0", "initial": "", "x": "0", "y": "0"}
                ],
                "transition": [
                    {"from": "0", "to": "99", "read": "a", "pop": "X", "push": "Y"}
                ],
            }
        }
    }

    pda = ManimPushDownAutomaton(json_template=template)

    assert pda.transitions == []


def test_pda_step_without_matching_rule_reports_rejection() -> None:
    from manim_extensions.automata.mobjects.manim_pushdown_automaton import (
        ManimPushDownAutomaton,
    )

    pda = ManimPushDownAutomaton()
    initial = pda.get_initial_state()

    accepted, next_states, transitions = pda.automaton_step("z", initial)

    assert accepted is False
    assert next_states == []
    assert transitions == []


def test_pushdown_rule_without_read_symbol_uses_epsilon() -> None:
    from manim_extensions.automata.mobjects.manim_pushdown_automaton import (
        PushDownAutomatonRule,
    )

    rule = PushDownAutomatonRule(None, "X", "Y")

    assert rule.read_symbol == r"\epsilon"


def test_process_xml_delegates_to_json_construction(monkeypatch, tmp_path) -> None:
    from manim_extensions.automata.mobjects.automata_dependencies import (
        automata as module,
    )

    template = {
        "structure": {
            "automaton": {
                "state": [
                    {"@id": "0", "@name": "q0", "initial": "", "x": "0", "y": "0"}
                ],
                "transition": [],
            }
        }
    }
    monkeypatch.setattr(module, "parse_xml_file", lambda path: template)
    automaton = module.FiniteStateAutomaton()

    automaton.process_xml(str(tmp_path / "graph.xml"))

    assert automaton.get_state("q0") is not None


def test_play_string_requires_initial_state() -> None:
    from manim_extensions.automata.mobjects.manim_deterministic_finite_state_automaton import (
        ManimDeterministicFiniteAutomaton,
    )

    template = {
        "structure": {
            "automaton": {
                "state": [{"@id": "0", "@name": "q0", "x": "0", "y": "0"}],
                "transition": [],
            }
        }
    }
    automaton = ManimDeterministicFiniteAutomaton(json_template=template)

    with pytest.raises(ValueError, match="no initial state"):
        automaton.play_string("a")


def test_dfa_accepts_explicit_animation_style() -> None:
    from manim_extensions.automata.mobjects.manim_automaton import (
        default_animation_style,
    )
    from manim_extensions.automata.mobjects.manim_deterministic_finite_state_automaton import (
        ManimDeterministicFiniteAutomaton,
    )

    automaton = ManimDeterministicFiniteAutomaton(
        animation_style=default_animation_style
    )

    assert automaton.animation_style is default_animation_style


def test_node_rejects_unknown_box_type() -> None:
    from manim_extensions.algorithm.node import Node

    with pytest.raises(ValueError, match="box_type must be Square or Circle"):
        Node("A", box_type="Triangle")


def test_node_slot_rejects_unsupported_box() -> None:
    from manim_extensions.algorithm.node import Node

    node = Node("A")
    node.box = Text("A")

    with pytest.raises(ValueError, match="box_type must be Square or Circle"):
        node.get_slot(RIGHT, 0)


def test_stroke_scaling_skips_fixed_and_non_vmobjects() -> None:
    from manim import Mobject
    from manim_extensions.scenes import ConstantStrokeWidthScene

    fixed_frame = Square()
    fixed_frame.is_fixed_in_frame = True
    fixed_width = Square()
    fixed_width.fixed_stroke_width = True

    ConstantStrokeWidthScene._scale_stroke_width(fixed_frame, 2.0)
    ConstantStrokeWidthScene._scale_stroke_width(fixed_width, 2.0)
    ConstantStrokeWidthScene._scale_stroke_width(Mobject(), 2.0)

    assert fixed_frame.stroke_width == Square().stroke_width
    assert fixed_width.stroke_width == Square().stroke_width


def test_node_slot_wraps_negative_proportion() -> None:
    from manim_extensions.algorithm.node import Node

    point = Node("A").get_slot(RIGHT, 60)

    assert len(point) == 3


def test_constant_stroke_scene_skips_objects_without_stroke() -> None:
    from manim_extensions.scenes import ConstantStrokeWidthScene

    scene = ConstantStrokeWidthScene()
    square = Square()
    square.stroke_width = None  # type: ignore[assignment]

    ConstantStrokeWidthScene._scale_stroke_width(square, 2.0)

    assert square.stroke_width is None


def test_ray_segment_intersection_rejects_parallel_ray() -> None:
    from manim_extensions.geometry import _ray_segment_intersection

    hit = _ray_segment_intersection(
        ORIGIN, RIGHT, np.array([1.0, 1.0, 0.0]), np.array([1.0, 2.0, 0.0])
    )

    assert hit is None


def test_mesh_rejects_non_numeric_vertex_updates() -> None:
    from manim_extensions.meshes.models.data_models.mesh import (
        InvalidMeshException,
        Mesh,
    )

    mesh = Mesh([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]], [[0, 1, 2]])

    with pytest.raises(InvalidMeshException, match="Could not update Vertex"):
        mesh.update_vertex(0, np.array(["a", "b", "c"]))


def test_get_element_rejects_unknown_language() -> None:
    from manim_extensions.chemistry.utils.utils import get_element

    with pytest.raises(ValueError, match="unsupported language"):
        get_element("H", language="FRA")


def test_periodic_table_scales_long_element_names() -> None:
    from manim_extensions.chemistry.periodic_table.table_objects import MElementObject

    holder = MElementObject.__new__(MElementObject)
    label = Text("VeryLongElementName", font_size=100)

    scaled = holder.max_height_ratio(label)

    assert scaled.height == pytest.approx(0.3)


def test_orbital_accepts_explicit_principal_number() -> None:
    from manim_extensions.chemistry.orbitals.orbitals import Orbital

    orbital = Orbital(n=2, l=1, m=0, size=1)

    assert orbital.n == 2


def test_orbital_positive_clamps_negative_psi(monkeypatch) -> None:
    from manim_extensions.chemistry.orbitals.orbitals import OrbitalPositive

    orbital = OrbitalPositive()
    monkeypatch.setattr(orbital, "psi_ang", lambda *args, **kwargs: -1.0)

    point = orbital.uv_func(np.array([0.5]), np.array([0.5]))

    assert len(point) > 0


def test_multiple_molecules_wraps_single_tuple(monkeypatch) -> None:
    from manim_extensions.chemistry.manim_chemistry_molecule.mc_molecule import (
        MCMolecule,
    )
    from manim_extensions.chemistry.utils.file_handler import FileHandler

    monkeypatch.setattr(
        FileHandler, "parse_from_string", staticmethod(lambda **kwargs: ({}, {}))
    )

    molecules = MCMolecule.construct_multiples_from_string(string="fake")

    assert len(molecules) == 1


def test_layout_base_raises_not_implemented() -> None:
    from manim_extensions.mindmap.algorithms.layout import Layout

    with pytest.raises(NotImplementedError):
        Layout.layout(object.__new__(Layout))


def test_layout_config_rejects_unknown_direction() -> None:
    from manim_extensions.mindmap.algorithms.layout_config import LayoutConfig

    config = LayoutConfig.__new__(LayoutConfig)

    with pytest.raises(ValueError, match="direction must be one of"):
        config.get_layout_direction(np.array([0.0, 0.0, 1.0]))


def test_mindmap_node_builds_default_vmobject() -> None:
    from manim_extensions.mindmap.nodes.node import Node

    node = Node()

    assert node.vmobject is not None


def test_find_in_vararray_without_rolling() -> None:
    from manim_extensions.meshes.helpers import find_in_vararray

    array = [np.array([0, 0, 0]), np.array([1, 0, 0])]

    assert find_in_vararray(array, np.array([1, 0, 0]), rolling=False) == [1]


def test_voronoi_circle_rejects_orphan_vertex() -> None:
    from manim_extensions.meshes.delaunay.voronoi import VoronoiDelaunay

    mesh = VoronoiDelaunay.__new__(VoronoiDelaunay)
    mesh.voronoi = type(
        "V",
        (),
        {
            "ridge_points": np.array([[0, 1]]),
            "ridge_vertices": [[0, 1]],
            "vertices": np.array([[0.0, 0.0], [1.0, 0.0], [2.0, 2.0]]),
        },
    )()
    mesh.triangle_mesh = type(
        "T",
        (),
        {"mesh": type("M", (), {"get_3d_vertices": lambda self: np.zeros((3, 3))})()},
    )()

    with pytest.raises(ValueError, match="not part of any triangle ridge"):
        mesh.get_circum_circle(2)


def test_constraint_bodies_require_pymunk_bodies() -> None:
    from manim_extensions.pymunk.constraints.constraint import VConstraint

    from manim import Mobject

    constraint = VConstraint.__new__(VConstraint)
    constraint.a_mob = Mobject()
    constraint.b_mob = Mobject()

    with pytest.raises(ValueError, match="must have Pymunk bodies"):
        constraint._get_bodies()


def test_constraint_base_updater_is_noop() -> None:
    from manim import Mobject

    from manim_extensions.pymunk.constraints.constraint import VConstraint

    assert VConstraint.mob_updater(object.__new__(VConstraint), Mobject(), 0.1) is None


def test_constraint_validators_accept_valid_state() -> None:
    from manim_extensions.pymunk.constraints.VRotaryLimitJoint import VRotaryLimitJoint
    from manim_extensions.pymunk.constraints.VSimpleMotor import VSimpleMotor
    from manim_extensions.pymunk.constraints.VSlideJoint import VSlideJoint

    VSimpleMotor.__new__(VSimpleMotor)._VSimpleMotor__check_data()
    VRotaryLimitJoint.__new__(VRotaryLimitJoint)._VRotaryLimitJoint__check_data()
    VSlideJoint.__new__(VSlideJoint)._VSlideJoint__check_data()


def test_parser_molecule_data_falls_back_to_raw_data() -> None:
    from manim_extensions.chemistry.utils.parsers.base_parser import BaseParser

    class DummyParser(BaseParser):
        def read_file(self, file_path: str) -> str:
            return ""

        def data_parser(self, file_data: str) -> tuple[dict, dict]:
            return ({}, {})

    parser = DummyParser.__new__(DummyParser)
    parser.atoms_data = None
    parser.bonds_data = None
    parser.molecular_data = [({"a": 1}, {"b": 2})]

    assert BaseParser.molecule_data.fget(parser) == parser.molecular_data


def test_molecule_conversion_skips_bonds_without_atoms() -> None:
    from types import SimpleNamespace

    from manim_extensions.chemistry.twoD.molecule import MMoleculeObject

    bond = SimpleNamespace(from_atom=None, to_atom=None)
    atom = SimpleNamespace(
        coords=[0.0, 0.0, 0.0],
        element=SimpleNamespace(symbol="C"),
        bonds=[bond],
    )
    molecule = SimpleNamespace(atoms_by_index={0: atom}, bonds=[bond])

    atoms, bonds = MMoleculeObject.mc_molecule_to_atoms_and_bonds(molecule)

    assert atoms[0]["bond_to"] == {}
    assert bonds == {}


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


def test_generate_tree_rejects_missing_map() -> None:
    from manim_extensions.mindmap.mindmap.base import generate_tree

    with pytest.raises(ValueError, match="Map must be a dictionary"):
        generate_tree(None)


def test_generate_tree_rejects_missing_child_map() -> None:
    from manim import MathTex

    from manim_extensions.mindmap.mindmap.base import generate_tree

    with pytest.raises(ValueError, match="current_map must be a dictionary"):
        generate_tree({"node": MathTex("x"), "child": [None]})


def test_generate_tree_builds_tex_from_string_node(monkeypatch) -> None:
    from manim_extensions.mindmap.mindmap import base

    monkeypatch.setattr(base, "Tex", lambda *args, **kwargs: VMobject())

    tree = base.generate_tree({"node": "Limits"})

    assert tree.vmobject is not None


def test_standard_layout_flips_vertical_directions() -> None:
    from manim_extensions.mindmap.algorithms.alg_standard import StandardLayout
    from manim_extensions.mindmap.algorithms.layout_config import LayoutDirection

    layout = StandardLayout.__new__(StandardLayout)

    assert (
        layout._flip_direction(LayoutDirection.TopToBottom)
        is LayoutDirection.BottomToTop
    )
    assert (
        layout._flip_direction(LayoutDirection.BottomToTop)
        is LayoutDirection.TopToBottom
    )
    assert (
        layout._flip_direction(LayoutDirection.RightToLeft)
        is LayoutDirection.LeftToRight
    )


def test_standard_layout_merges_right_subtree() -> None:
    from manim_extensions.mindmap.algorithms.alg_standard import (
        StandardLayout,
        TreeNode,
    )

    root = TreeNode(1.0, 2.0)
    for _ in range(3):
        root.add_child(TreeNode(0.5, 1.0))

    layout = StandardLayout(root)
    layout.layout()

    assert len(layout.left.children) == 3


def test_tidy_layout_distributes_extra_shift() -> None:
    from manim_extensions.mindmap.algorithms.alg_tidy_tree import TidyTreeLayout

    children = [SimpleNamespace(shift=0.0, change=0.0) for _ in range(3)]
    parent = SimpleNamespace(children=children)
    layout = TidyTreeLayout.__new__(TidyTreeLayout)

    layout.distribute_extra(parent, 2, 0, 1.0)

    assert children[1].shift == pytest.approx(0.5)
    assert children[2].shift == pytest.approx(-0.5)


def test_sync_copy_bfs_skips_paired_missing_children() -> None:
    from manim_extensions.mindmap.algorithms.alg_standard import TreeNode, sync_copy_bfs

    source = TreeNode(1.0, 1.0)
    destination = TreeNode(1.0, 1.0)
    source.children = [None]
    destination.children = [None]

    sync_copy_bfs(source, destination)


def test_standard_layout_single_child_has_no_right_tree() -> None:
    from manim_extensions.mindmap.algorithms.alg_standard import (
        StandardLayout,
        TreeNode,
    )

    root = TreeNode(1.0, 2.0)
    root.add_child(TreeNode(0.5, 1.0))

    layout = StandardLayout(root)
    layout._split()
    layout._merge()

    assert layout.right is None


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


def test_negative_charge_without_glow_and_field_probe():
    charge = Charge(-1, LEFT, add_glow=False)
    field = ElectricField(charge)

    assert charge.magnitude == -1
    assert field.charges == (charge,)
    assert np.allclose(field._field_func(RIGHT, [LEFT], [-1]), [-0.25, 0, 0])
    assert np.allclose(field._field_func(LEFT, [LEFT], [-1]), np.zeros(3))


@pytest.fixture()
def compass_scene():
    with tempconfig({"dry_run": True, "disable_caching": True, "renderer": "cairo"}):
        instance = CompassScene()
        instance.setup()
        yield instance


def test_compass_scene_remaining_methods(compass_scene):
    compass_scene.compass_move_niddle_tip_to(RIGHT, run_time=0.1)
    compass_scene.rotate_compass_about_niddle_tip(0.2, added_anims=[], run_time=0.1)
    compass_scene.rotate_compass_about_niddle_tip(Arc(angle=PI / 2), run_time=0.1)
    compass_scene.compass_split_span(span=1.0, run_time=0.1)
    compass_scene.split_cmpass_span(span=0.8, run_time=0.1)
    compass_scene.flip_compass(run_time=0.1)
    compass_scene.set_ruler(LEFT, RIGHT, run_time=0.1, with_pencil=False)
    compass_scene.draw_line(LEFT, RIGHT, run_time=0.1, with_pencil=False)
    compass_scene.set_pencil(RIGHT, run_time=0.1)
    compass_scene.put_pencil_away(run_time=0.1)

    assert compass_scene.pencil is not None


def test_compass_animation_constructors():
    compass = Compass()
    ruler = Ruler()

    split = SplitCompass(compass, span=1.0)
    away = PutCompassAway(compass, 3 * RIGHT)
    ruler_away = PutRulerAway(ruler, UP, is_flat=False)

    assert split is not None and away is not None and ruler_away is not None


@pytest.fixture()
def transition_states():
    first = ManimState("q1", 0.0, 0.0, "Straight")
    second = ManimState("q2", 3.0, 0.0, "Straight")
    return first, second


def test_opposite_transition_conversion(transition_states):
    first, second = transition_states
    forward = ManimTransition(first, second, ["a"], Scene(), animation_style={})
    first.add_transition_to_state(forward)

    backward = ManimTransition(second, first, ["b"], Scene(), animation_style={})

    assert backward.arrow is not None


def test_transition_position_text_with_list_source(transition_states):
    first, _ = transition_states
    fake = SimpleNamespace(
        transition_from=[0.0, 0.0],
        transition_to=SimpleNamespace(get_x=lambda: 2.0, get_y=lambda: 2.0),
        read_symbols=[],
        calculate_direction_of_arrow_label=lambda: [0.0, 1.0, 0.0],
    )

    ManimTransition.position_text(fake, 1.0)


def test_transition_degenerate_slope():
    fake = SimpleNamespace(
        arrow=SimpleNamespace(
            get_start=lambda: np.array([0.0, 0.0, 0.0]),
            get_end=lambda: np.array([0.0, 0.0, 0.0]),
        )
    )

    assert ManimTransition.calculate_slope_of_line(fake) == 0


def test_svg_gradient_empty_and_default_path(tmp_path):
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, 10, 10)
    ctx = cairo.Context(surface)
    gradient_line = Line(LEFT, RIGHT).set_color_by_gradient(RED, RED)
    _set_cairo_context_color(ctx, gradient_line.get_stroke_rgbas(), gradient_line)

    _create_svg_from_vmobject_internal(VMobject(), ctx)
    written = create_svg_from_vmobject(Line(LEFT, RIGHT))

    assert written is not None


def test_table_extra_columns_scale_and_column_positions():
    table = Table(data=[["A", "B"], ["long", "x"], ["another", "y"]])
    table.row_values.append(["extra", "ignored", "too-many"])
    assert len(table.calculate_column_widths()) == 2
    table.row_values.pop()

    table.scale(2.0)
    _, animations = table.add_row(["A", "B"])
    assert animations

    forward = table.add_column("C", ["1", "2", "3"], index=0)
    backward = table.add_column("D", ["4", "5", "6"], index=-1)

    assert forward[0] is not None and backward[0] is not None


def test_mindmap_walk_and_area_height():
    class Node:
        def __init__(self, width=1.0, height=1.0):
            self.width = width
            self.height = height
            self.children = []

    root = Node()
    child = Node(0.5, 0.5)
    leaf = Node(0.2, 0.2)
    child.children.append(leaf)
    root.children.append(child)
    visited = []

    walk(
        root,
        None,
        lambda *args: visited.append(args[0]) or True,
        None,
        True,
        0,
        0,
    )

    layout = TimeLineLayout(root)
    assert layout._get_node_area_height(root) > 0
    assert layout._get_node_act_children_length(root) == 1


def test_parent_layer_title_debug_and_abstract_bodies():
    layer = FeedForwardLayer(3, title="Layer", debug_mode=True)
    layer.construct_layer(None, None, debug_mode=True)

    assert layer.title is not None
    assert NeuralNetworkLayer.make_forward_pass_animation(layer) is None


def test_mesh_error_branches_and_display_vertices():
    mesh = Mesh([[0, 0, 0], [1, 0, 0], [0, 1, 0]], [[0, 1, 2]])
    manim_mesh = ManimMesh(mesh, display_vertices=True)
    played = []
    manim_mesh.add_vertices(
        np.array([[1.0, 1.0, 0.0]]),
        SimpleNamespace(play=lambda *a, **k: played.append(a)),
    )

    with pytest.raises(LookupError):
        manim_mesh.stretch(2.0, dim=3)
    with pytest.raises(InvalidShapeException):
        manim_mesh.move_vertices_to(SimpleNamespace(), np.zeros((1, 3)))
    with pytest.raises(InvalidMeshDimensionsException):
        manim_mesh.move_vertex_to(SimpleNamespace(), 0, np.zeros(2))

    with pytest.raises(InvalidMeshException):
        Manim2DMesh(Mesh([[0, 0, 1], [1, 0, 0], [0, 1, 0]], [[0, 1, 2]]))

    assert played


def test_svg_public_paths_and_gradient():
    gradient = VMobject().set_stroke(color=[RED, RED])
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, 10, 10)
    ctx = cairo.Context(surface)
    _set_cairo_context_color(ctx, gradient.get_stroke_rgbas(), gradient)

    from manim import VGroup

    from manim_extensions.mobject_svg.svg import create_svg_from_vgroup

    assert create_svg_from_vgroup(VGroup()) is not None


def test_molecule_wrapper_delegates():
    from manim_extensions.chemistry.molecule.molecule import Molecule

    class FakeMolecule:
        @staticmethod
        def molecule_from_file(*args, **kwargs):
            return ("file", args, kwargs)

        @staticmethod
        def multiple_molecules_from_file(*args, **kwargs):
            return ("files", args, kwargs)

        @staticmethod
        def molecule_from_string(*args, **kwargs):
            return ("string", args, kwargs)

        @staticmethod
        def multiple_molecules_from_string(*args, **kwargs):
            return ("strings", args, kwargs)

        @staticmethod
        def molecule_from_pubchem(*args, **kwargs):
            return ("pubchem", args, kwargs)

        @staticmethod
        def mc_molecule_to_atoms_and_bonds(*args, **kwargs):
            return ("atoms", args, kwargs)

    wrapper = Molecule(FakeMolecule)
    assert wrapper.molecule_from_file("a")[0] == "file"
    assert wrapper.multiple_molecules_from_file("a")[0] == "files"
    assert wrapper.molecule_from_string("a")[0] == "string"
    assert wrapper.multiple_molecules_from_string("a")[0] == "strings"
    assert wrapper.molecule_from_pubchem("a")[0] == "pubchem"
    assert wrapper.mc_molecule_to_atoms_and_bonds("a")[0] == "atoms"


def test_sequence_action_self_target_branch():
    from manim_extensions.sequence_diagram.seq_action import SeqAction
    from manim_extensions.sequence_diagram.seq_actor import SeqActor
    from manim_extensions.sequence_diagram.seq_object import SeqObject

    alice = SeqActor("Alice")
    gift = SeqObject("Gift")
    animations = list(SeqAction.subject_gives_gift_to_target(alice, gift, alice))

    assert animations


def test_rubikscube_grouped_sorting_install_and_idempotence():
    import manim_extensions.rubikscube as rubik
    from manim.camera.three_d_camera import ThreeDCamera

    original = ThreeDCamera.get_mobjects_to_display
    had_flag = getattr(ThreeDCamera, "_manim_extensions_grouped_z_key", False)
    try:
        ThreeDCamera._manim_extensions_grouped_z_key = False
        ThreeDCamera.get_mobjects_to_display = lambda self, *a, **k: []
        rubik._install_grouped_depth_sorting()
        rubik._install_grouped_depth_sorting()
        assert ThreeDCamera._manim_extensions_grouped_z_key is True
    finally:
        ThreeDCamera.get_mobjects_to_display = original
        if not had_flag:
            ThreeDCamera._manim_extensions_grouped_z_key = had_flag


def test_wave_updaters_advance_time() -> None:
    from manim_extensions.physics.wave import RadialWave, StandingWave

    wave = RadialWave()
    RadialWave._update_wave(wave, Square(), 0.05)

    standing = StandingWave(1)
    standing.start_wave()
    StandingWave._update_wave(standing, Square(), 0.05)

    assert wave.time == pytest.approx(0.05)
    assert standing.time == pytest.approx(0.05)


def test_multi_pendulum_redraws_rods_from_bodies() -> None:
    from types import SimpleNamespace

    from manim_extensions.physics.rigid_mechanics.pendulum import MultiPendulum

    first = SimpleNamespace(body=SimpleNamespace(position=(1.0, 2.0)))
    second = SimpleNamespace(body=SimpleNamespace(position=(3.0, 4.0)))
    rod = Line(ORIGIN, ORIGIN)

    MultiPendulum._redraw_rods(object.__new__(MultiPendulum), rod, [first, second], 0)

    assert rod.get_start() == pytest.approx(np.array([1.0, 2.0, 0.0]))


def test_econ_diagram_appends_long_run_animations() -> None:
    from manim_extensions.economics.ad_as import ADASDiagram

    diagram = object.__new__(ADASDiagram)
    diagram.clear_arrows = lambda: Square()
    diagram.long_run_adjust = lambda **kwargs: [Square()]
    animations: list = []

    ADASDiagram._append_long_run(diagram, animations, 1.0, True)

    assert len(animations) == 2


def test_deprecated_decorator_survives_unsettable_attribute() -> None:
    from manim_extensions.utils.deprecation import deprecated

    class Rejecting:
        def __setattr__(self, name: str, value: object) -> None:
            raise TypeError("attributes are read-only")

    decorated = deprecated("old API")(Rejecting)

    assert decorated is Rejecting


def test_rolling_number_handles_near_integer_values() -> None:
    from manim_extensions.radar.numbers import RollingNumber

    number = RollingNumber(mode="roll")
    number.render(1.9999999999, ORIGIN)

    assert number is not None


def test_rubikscube_center_of_empty_cube_is_origin() -> None:
    from manim_extensions.rubikscube.cube import RubiksCube

    cube = object.__new__(RubiksCube)
    cube.get_all_points = lambda: []

    assert np.array_equal(RubiksCube.get_center(cube), np.zeros(3))


def test_cube_state_rejects_unknown_sticker_colour() -> None:
    from manim_extensions.rubikscube.cube_utils import get_all_states

    class Face:
        def get_fill_color(self) -> object:
            return RED

    class Cubie:
        def get_face(self, letter: str) -> Face:
            return Face()

    cube = SimpleNamespace(
        get_face=lambda face, group: np.array([[Cubie()]]),
        colors=[WHITE],
    )

    with pytest.raises(ValueError, match="does not match any cube colour"):
        get_all_states(cube)


def test_graph_surface_scene_requires_config_cls() -> None:
    from manim_extensions.three_d.core import GraphSurfaceScene

    with pytest.raises(TypeError, match="mapping config requires"):
        GraphSurfaceScene(config={"pace": 1.0})
    with pytest.raises(TypeError, match="configuration keywords require"):
        GraphSurfaceScene(pace=1.0)


def test_graph_surface_subclass_rejects_config_kwargs() -> None:
    from manim_extensions.three_d.core import GraphSurfaceScene

    with pytest.raises(TypeError, match="configuration keywords require"):

        class InvalidScene(GraphSurfaceScene, config_kwargs={"pace": 1.0}):
            pass


def test_put_ruler_away_accepts_flat_point() -> None:
    from manim import ORIGIN

    from manim_extensions.compass import Ruler
    from manim_extensions.compass.animations.animation_ruler import PutRulerAway

    animation = PutRulerAway(Ruler(), ORIGIN, is_flat=True)

    assert animation is not None


def test_stereo_bond_with_unknown_stereo_is_skipped() -> None:
    from manim_extensions.chemistry.twoD.molecule import MMoleculeObject

    mol = """stereo
     RDKit          2D

  2  1  0  0  0  0  0  0  0  0999 V2000
    0.0000    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0
    1.2990    0.7500    0.0000 H   0  0  0  0  0  0  0  0  0  0  0  0
  1  2  1  3
M  END
"""

    molecule = MMoleculeObject.molecule_from_string(mol, format="mol")

    assert len(molecule.get_bonds()) == 0


def test_xml_parser_delegates_to_molecule_data(monkeypatch) -> None:
    from manim_extensions.chemistry.utils.parsers import xml_parser

    payload = {
        "PC-Compound_atoms": {
            "PC-Atoms": {
                "PC-Atoms_aid": {"PC-Atoms_aid_E": ["1", "2"]},
                "PC-Atoms_element": {"PC-Element": [{"@value": "C"}, {"@value": "O"}]},
            }
        },
        "PC-Compound_coords": {
            "PC-Coordinates": {
                "PC-Coordinates_conformers": {
                    "PC-Conformer": {
                        "PC-Conformer_x": {"PC-Conformer_x_E": ["0.0", "1.2"]},
                        "PC-Conformer_y": {"PC-Conformer_y_E": ["0.0", "0.4"]},
                        "PC-Conformer_z": {"PC-Conformer_z_E": ["0.0", "0.3"]},
                    }
                }
            }
        },
        "PC-Compound_bonds": {
            "PC-Bonds": {
                "PC-Bonds_aid1": {"PC-Bonds_aid1_E": ["1"]},
                "PC-Bonds_aid2": {"PC-Bonds_aid2_E": ["2"]},
                "PC-Bonds_order": {"PC-BondType": [{"#text": "1"}]},
            }
        },
    }

    class FakeXmltodict:
        @staticmethod
        def parse(data: str) -> dict:
            return {"PC-Compounds": {"PC-Compound": payload}}

    monkeypatch.setattr(xml_parser, "require", lambda *args, **kwargs: FakeXmltodict)

    atoms, bonds = xml_parser.XMLParser.data_parser("<PC-Compounds/>")

    assert set(atoms) == {1, 2}
    assert bonds


def test_parser_molecule_data_raises_when_everything_missing() -> None:
    from manim_extensions.chemistry.utils.parsers.base_parser import BaseParser

    class DummyParser(BaseParser):
        def read_file(self, file_path: str) -> str:
            return ""

        def data_parser(self, file_data: str) -> tuple[dict, dict]:
            return ({}, {})

    parser = DummyParser.__new__(DummyParser)
    parser.atoms_data = None
    parser.bonds_data = None
    parser.molecular_data = None

    with pytest.raises(Exception, match="not correct"):
        BaseParser.molecule_data.fget(parser)


def test_catalog_layout_leaf_root_has_no_children_width() -> None:
    from manim import Text

    from manim_extensions.mindmap.algorithms.alg_catalog import CatalogLayout
    from manim_extensions.mindmap.nodes import Node

    root = Node(Text("leaf"))

    layout = CatalogLayout(root)
    layout._compute_base_value()

    assert layout.root.children_area_width == 0


def test_timeline_shift_ignores_orphan_node() -> None:
    from types import SimpleNamespace

    from manim_extensions.mindmap.algorithms.alg_time_line import TimeLineLayout

    node = SimpleNamespace(_parent=SimpleNamespace(_is_root=False, children=[object()]))

    layout = object.__new__(TimeLineLayout)
    TimeLineLayout._update_brothers_top(layout, node, 1.0)


def test_scale_node_rejects_nodes_from_different_trees() -> None:
    from manim import Scene, Text

    from manim_extensions.mindmap.animations.animations import ScaleNode
    from manim_extensions.mindmap.nodes import Node

    scene = Scene()
    first, second = Node(Text("a")), Node(Text("b"))

    with pytest.raises(Exception, match="same tree"):
        ScaleNode(scene, {first: 2.0, second: 2.0})


def test_alter_node_rejects_nodes_from_different_trees() -> None:
    from manim import Scene, Text

    from manim_extensions.mindmap.animations.animations import AlterNode
    from manim_extensions.mindmap.nodes import Node

    scene = Scene()
    first, second = Node(Text("a")), Node(Text("b"))

    with pytest.raises(Exception, match="same tree"):
        AlterNode(scene, {first: Text("x"), second: Text("y")})


def test_put_pencil_away_defaults_to_no_point() -> None:
    from manim import ORIGIN

    from manim_extensions.compass import Pencil, PutPencilAway

    animation = PutPencilAway(Pencil(), ORIGIN)

    assert animation is not None


def test_ruler_scene_accepts_extra_animations() -> None:
    from manim import Circle, FadeIn, RIGHT, Square, UP

    from manim_extensions.compass import SingleRulerScene

    scene = SingleRulerScene()
    scene.setup()

    scene.put_ruler_back(added_anims=[FadeIn(Square())], run_time=0.1)
    scene.draw_line_with_pencil(
        RIGHT, RIGHT + UP, added_anims=[FadeIn(Circle())], run_time=0.1
    )


def test_nerdfont_install_survives_unwritable_font_dir(monkeypatch) -> None:
    import os

    from manim_extensions.nerdfont import icons

    def fail(*args, **kwargs):
        raise OSError("read-only")

    monkeypatch.setattr(icons, "_font_installed", False)
    monkeypatch.setattr(icons.platform, "system", lambda: "Linux")
    monkeypatch.setattr(os, "makedirs", fail)

    icons._install_font_linux()


def test_network_layer_replacement_drops_stale_activation() -> None:
    from manim_extensions.machine_learning.neural_network import (
        FeedForwardLayer,
        NeuralNetwork,
    )

    old_layer = FeedForwardLayer(3, activation_function="ReLU")
    network = NeuralNetwork([old_layer, FeedForwardLayer(2)])
    new_layer = FeedForwardLayer(3)

    animation = network.replace_layer(old_layer, new_layer)
    animation.animations[1].update_function(network)

    assert new_layer in network.input_layers


def test_mesh_duplicate_face_removal_rewrites_parts() -> None:
    from manim_extensions.meshes.models.data_models.mesh import Mesh

    mesh = Mesh([[0, 0, 0], [1, 0, 0], [0, 1, 0]], [[0, 1, 2], [0, 1, 2]])
    mesh.add_parts([[0, 1]])

    mesh.remove_duplicate_faces()

    assert len(mesh.faces) == 1


def test_fontawesome_brand_lookup_loads_bundled_svg() -> None:
    from manim_extensions.fontawesome import Brand

    icon = Brand().github

    assert icon.width > 0


def test_fontawesome_regular_lookup_loads_bundled_svg() -> None:
    from manim_extensions.fontawesome import Regular, RegularEnum

    name = next(iter(RegularEnum.__members__))

    icon = getattr(Regular(), name)

    assert icon.width > 0


def test_create_model_loads_each_bundled_format() -> None:
    from manim_extensions.meshes.templates import create_model

    ply_model = create_model(name="suzanne")
    stl_model = create_model(name="tail_topper")

    assert len(ply_model.faces) > 0
    assert len(stl_model.faces) > 0


def test_supply_shock_includes_long_run_animations() -> None:
    from manim_extensions.economics.ad_as import ADASDiagram

    calls = []
    diagram = ADASDiagram.__new__(ADASDiagram)
    diagram.shift_sras = lambda **kwargs: []
    diagram._append_long_run = lambda *args: calls.append(args)

    animations = ADASDiagram.adverse_supply_shock(diagram, 1.0, long_run=True)

    assert animations == []
    assert calls


def test_bond_numbering_skips_explicit_hydrogen_bonds() -> None:
    from manim_extensions.chemistry.twoD.molecule import MMoleculeObject

    mol = """h
     RDKit          2D

  2  1  0  0  0  0  0  0  0  0999 V2000
    0.0000    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0
    1.2990    0.7500    0.0000 H   0  0  0  0  0  0  0  0  0  0  0  0
  1  2  1  0
M  END
"""
    molecule = MMoleculeObject.molecule_from_string(mol, format="mol")

    molecule.add_bond_numbering()


def test_mol_parser_string_reuses_existing_bond_maps() -> None:
    from manim_extensions.chemistry.utils.utils import mol_parser_string

    lines = """abc
     RDKit          2D

  3  2  0  0  0  0  0  0  0  0999 V2000
    0.0000    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0
    1.2990    0.7500    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0
   -1.2990    0.7500    0.0000 N   0  0  0  0  0  0  0  0  0  0  0  0
  1  2  1  0
  1  3  1  0
M  END
""".split("\n")

    atoms, bonds = mol_parser_string(lines)

    assert len(atoms) == 3
    assert bonds


def test_delaunay_violation_lists_points_inside_circumcircle() -> None:
    import numpy as np
    from types import SimpleNamespace

    from manim_extensions.meshes.delaunay.delaunay_criterion import (
        get_point_indices_violating_delaunay,
    )

    vertices = np.array(
        [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.4, 0.4, 0.0]]
    )
    triangle_mesh = SimpleNamespace(
        mesh=SimpleNamespace(faces=[[0, 1, 2]], get_3d_vertices=lambda: vertices)
    )

    violating = get_point_indices_violating_delaunay(triangle_mesh, 0)

    assert violating == [3]


def test_backdrop_star_wraps_at_right_edge() -> None:
    from manim import RIGHT

    from manim_extensions.radar.backdrop import DeepSpace

    class Dot:
        def set_color(self, color) -> None:
            pass

        def set_opacity(self, opacity: float) -> None:
            pass

    class Star:
        def __init__(self) -> None:
            self.vel = RIGHT
            self.op = 1.0
            self.freq = 1.0
            self.phase = 0.0
            self.accent = None
            self._dots = [Dot(), Dot(), Dot()]

        def __getitem__(self, index: int):
            return self._dots[index]

        def shift(self, vector) -> None:
            pass

        def get_x(self) -> float:
            return 10.0

        def set_x(self, value: float) -> None:
            self.x = value

        def get_y(self) -> float:
            return 0.0

        def set_y(self, value: float) -> None:
            pass

    field = DeepSpace.__new__(DeepSpace)
    field._time = 0.0
    field._fade = 1.0
    field._tint = None
    field._glow = []
    field._nebula = []
    field._stars = [Star()]
    field._star_bounds = (0.0, 5.0, 0.0, 5.0)

    field._refresh(None, 0.1)

    assert field._stars[0].x == 0.0


def test_transform_cubie_handles_negative_position() -> None:
    from manim_extensions.rubikscube.cube import RubiksCube

    calls = []

    def translate(tile, vector) -> None:
        calls.append(tuple(vector))

    tile = object()
    offsets = [[translate, [0, 1, 0]]]

    RubiksCube.transform_cubie(object.__new__(RubiksCube), -1, offsets, tile)

    assert calls


def test_vslide_joint_updater_moves_indicator_line() -> None:
    import numpy as np
    from types import SimpleNamespace

    from manim import Dot, Line

    from manim_extensions.pymunk.constraints.VSlideJoint import VSlideJoint

    class Point:
        def __init__(self, x: float, y: float) -> None:
            self.x = x
            self.y = y

    constraint = SimpleNamespace(
        a=SimpleNamespace(local_to_world=lambda p: Point(0.0, 0.0)),
        b=SimpleNamespace(local_to_world=lambda p: Point(1.0, 1.0)),
        anchor_a=(0.0, 0.0),
        anchor_b=(1.0, 1.0),
    )
    joint = VSlideJoint.__new__(VSlideJoint)
    joint.constraint = constraint
    joint.anchor_a_appearance = Dot()
    joint.anchor_b_appearance = Dot()
    joint.indicator_line = Line([0, 0, 0], [0.5, 0.5, 0])

    joint.mob_updater(joint, 0.1)

    assert np.allclose(joint.indicator_line.get_start(), [0, 0, 0])


def test_polygon_extraction_skips_failed_decomposition(monkeypatch) -> None:
    import numpy as np

    import pymunk.autogeometry

    from manim_extensions.pymunk.utils import img_tools

    def fail(*args, **kwargs):
        raise RuntimeError("decomposition failed")

    monkeypatch.setattr(pymunk.autogeometry, "convex_decomposition", fail)
    image = np.zeros((64, 64, 3), dtype=np.uint8)
    image[16:48, 16:48] = 255

    assert img_tools.get_normalized_convex_polygons(image) == []


def test_bond_numbering_skips_bonds_with_explicit_hydrogens() -> None:
    from manim_extensions.chemistry.twoD.molecule import MMoleculeObject

    mol = """h
     RDKit          2D

  2  1  0  0  0  0  0  0  0  0999 V2000
    0.0000    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0
    1.2990    0.7500    0.0000 H   0  0  0  0  0  0  0  0  0  0  0  0
  1  2  1  0
M  END
"""
    molecule = MMoleculeObject.molecule_from_string(mol, format="mol")
    for bond in molecule.bonds:
        bond.from_atom.explicit_hydrogens = True

    molecule.add_bond_numbering()


def test_round_corners_skips_collinear_vertices() -> None:
    import numpy as np

    from manim import VMobject

    from manim_extensions.cad_drawing_utils.round_corners import (
        chamfer_corners,
        round_corners,
    )

    outline = VMobject().set_points_as_corners(
        [
            np.array([0.0, 0.0, 0.0]),
            np.array([1.0, 0.0, 0.0]),
            np.array([2.0, 0.0, 0.0]),
            np.array([2.0, 2.0, 0.0]),
        ]
    )

    assert round_corners(outline.copy(), 0.1).get_num_curves() > 1
    assert chamfer_corners(outline.copy(), 0.1).get_num_curves() > 1


def test_backdrop_stars_wrap_on_all_edges() -> None:
    from manim import RIGHT

    from manim_extensions.radar.backdrop import DeepSpace

    class Dot:
        def set_color(self, color) -> None:
            pass

        def set_opacity(self, opacity: float) -> None:
            pass

    class Star:
        def __init__(self, x: float, y: float) -> None:
            self.vel = RIGHT
            self.op = 1.0
            self.freq = 1.0
            self.phase = 0.0
            self.accent = None
            self._x = x
            self._y = y
            self._dots = [Dot(), Dot(), Dot()]

        def __getitem__(self, index: int):
            return self._dots[index]

        def shift(self, vector) -> None:
            pass

        def get_x(self) -> float:
            return self._x

        def set_x(self, value: float) -> None:
            self._x = value

        def get_y(self) -> float:
            return self._y

        def set_y(self, value: float) -> None:
            self._y = value

    stars = [Star(10.0, 0.0), Star(-10.0, 10.0), Star(0.0, -10.0)]
    field = DeepSpace.__new__(DeepSpace)
    field._time = 0.0
    field._fade = 1.0
    field._tint = None
    field._glow = []
    field._nebula = []
    field._stars = stars
    field._star_bounds = (0.0, 5.0, 0.0, 5.0)

    field._refresh(None, 0.1)

    assert stars[0]._x == 0.0
    assert stars[1]._x == 5.0
    assert stars[1]._y == 0.0
    assert stars[2]._y == 5.0


def test_bond_numbering_labels_plain_carbon_bond() -> None:
    from manim_extensions.chemistry.twoD.molecule import MMoleculeObject

    mol = """cc
     RDKit          2D

  2  1  0  0  0  0  0  0  0  0999 V2000
    0.0000    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0
    1.2990    0.7500    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0
  1  2  1  0
M  END
"""
    molecule = MMoleculeObject.molecule_from_string(mol, format="mol")

    molecule.add_bond_numbering()

    assert molecule is not None


def test_chamfer_corners_accepts_per_curve_offsets() -> None:
    import numpy as np

    from manim import VMobject

    from manim_extensions.cad_drawing_utils.round_corners import chamfer_corners

    outline = VMobject().set_points_as_corners(
        [
            np.array([0.0, 0.0, 0.0]),
            np.array([2.0, 0.0, 0.0]),
            np.array([2.0, 2.0, 0.0]),
        ]
    )

    assert chamfer_corners(outline, offset=[0.1, 0.2]).get_num_curves() > 0


def test_sras_shift_updates_slope() -> None:
    from manim_extensions.economics.ad_as import ADASDiagram

    diagram = ADASDiagram.__new__(ADASDiagram)
    diagram._sras_price = 0.0
    diagram._sras_slope = 0.0
    diagram._lras_y = 1.0
    diagram._make_sras_func = lambda *args: None
    diagram.get_shift_animation = lambda *args, **kwargs: "animation"

    assert ADASDiagram.shift_sras(diagram, sras_slope=0.5) == "animation"
    assert diagram._sras_slope == 0.5


def test_hydrogen_bond_with_unknown_stereo_is_skipped() -> None:
    import copy

    from manim_extensions.chemistry.twoD.molecule import MMoleculeObject

    mol = """cc
     RDKit          2D

  2  1  0  0  0  0  0  0  0  0999 V2000
    0.0000    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0
    1.2990    0.7500    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0
  1  2  1  0
M  END
"""
    molecule = MMoleculeObject.molecule_from_string(mol, format="mol")
    hydrogen = copy.deepcopy(molecule.atoms_by_index[1])
    hydrogen.element = "H"
    hydrogen.index = 2
    hydrogen.coords = [1.3, 0.75, 0.0]
    molecule.atoms_by_index[2] = hydrogen
    molecule.bonds_dict = {1: [{"to": 2, "type": 1, "stereo": 3}]}

    assert len(molecule.get_bonds()) == 0


def test_polygon_sampler_clamps_out_of_bounds_points(monkeypatch) -> None:
    import numpy as np
    import pymunk.autogeometry

    from manim_extensions.pymunk.utils import img_tools

    captured = []

    def march_soft(bb, x_samples, y_samples, threshold, sample_func):
        captured.append(sample_func((-5.0, -5.0)))
        return []

    monkeypatch.setattr(pymunk.autogeometry, "march_soft", march_soft)
    image = np.zeros((32, 32, 3), dtype=np.uint8)

    img_tools.get_normalized_convex_polygons(image)

    assert captured == [0.0]


def test_two_dimensional_mesh_rotates_about_out_axis() -> None:
    from manim import OUT, PI

    from manim_extensions.meshes.models.data_models.mesh import Mesh
    from manim_extensions.meshes.models.manim_models.basic_mesh import ManimMesh

    mesh = Mesh([[0.0, 0.0], [1.0, 0.0], [0.0, 1.0]], [[0, 1, 2]])

    rotated = ManimMesh(mesh).rotate(PI / 4, OUT)

    assert rotated is not None
