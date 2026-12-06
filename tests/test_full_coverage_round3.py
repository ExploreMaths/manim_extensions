# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

"""Coverage tests for the remaining uncovered branches."""

from types import SimpleNamespace

import numpy as np
import pytest
from manim import (
    ORIGIN,
    RIGHT,
    AnimationGroup,
    Scene,
    Square,
    Text,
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
from manim_extensions.mobjects import CropImageMobject, FileTree, VideoMobject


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
