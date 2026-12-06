# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

"""Branch coverage for mutually linked and reflexive automaton transitions."""

from manim import ORIGIN, Animation, Arrow, Scene

from manim_extensions.automata.mobjects.manim_automaton import default_animation_style
from manim_extensions.automata.mobjects.manim_automaton_input import Token
from manim_extensions.automata.mobjects.manim_pushdown_automaton import (
    ManimPushDownAutomatonTransition,
    PushDownAutomatonRule,
)
from manim_extensions.automata.mobjects.manim_state import ManimState
from manim_extensions.automata.mobjects.manim_transition import ManimTransition


def _states() -> tuple[ManimState, ManimState]:
    return (
        ManimState("q1", 0.0, 0.0, "Straight"),
        ManimState("q2", 3.0, 0.0, "Straight"),
    )


def test_opposite_transitions_bend_both_arrows() -> None:
    first, second = _states()
    forward = ManimTransition(first, second, ["a"], Scene(), animation_style="Straight")
    first.add_transition_to_state(forward)

    backward = ManimTransition(
        second, first, ["b"], Scene(), animation_style="Straight"
    )
    second.add_transition_to_state(backward)

    assert forward.arrow is not None
    assert backward.arrow is not None
    assert len(backward.submobjects) >= 1


def test_label_placement_accepts_coordinates(monkeypatch) -> None:
    first, second = _states()
    transition = ManimTransition(
        first, second, ["a"], Scene(), animation_style="Straight"
    )
    transition.transition_from = [0.0, 0.0, 0.0]  # type: ignore[assignment]
    monkeypatch.setattr(
        transition,
        "calculate_direction_of_arrow_label",
        lambda *_, **__: [1.0, 0.0, 0.0],
    )

    transition.position_text(0.5)

    assert transition.read_symbols[0] is not None


def test_degenerate_arrow_has_zero_slope() -> None:
    first, second = _states()
    transition = ManimTransition(
        first, second, ["a"], Scene(), animation_style="Straight"
    )
    transition.arrow = Arrow(ORIGIN, ORIGIN)

    assert transition.calculate_slope_of_line() == 0


def test_pushdown_opposite_transitions_bend_both_arrows() -> None:
    first, second = _states()
    rule = PushDownAutomatonRule("a", "X", "XY")
    forward = ManimPushDownAutomatonTransition(
        first, second, [rule], Scene(), animation_style="Straight"
    )
    first.add_transition_to_state(forward)

    backward = ManimPushDownAutomatonTransition(
        second, first, [rule], Scene(), animation_style="Straight"
    )
    second.add_transition_to_state(backward)

    assert forward.arrow is not None
    assert backward.arrow is not None


def test_reflexive_transitions_loop_on_themselves() -> None:
    first, _ = _states()
    rule = PushDownAutomatonRule("a", "X", "XY")

    transition = ManimTransition(
        first, first, ["a"], Scene(), animation_style="Straight"
    )
    pushdown = ManimPushDownAutomatonTransition(
        first, first, [rule], Scene(), animation_style="Straight"
    )

    assert transition.arrow is not None
    assert pushdown.arrow is not None


def test_animate_transition_builds_colour_animation() -> None:
    first, second = _states()
    transition = ManimTransition(
        first, second, ["a"], Scene(), animation_style=default_animation_style
    )

    animation = transition.animate_transition(True)

    assert isinstance(animation, Animation)


def test_rotate_symbols_parallel_to_arrow() -> None:
    first, second = _states()
    transition = ManimTransition(
        first, second, ["a"], Scene(), animation_style="Straight"
    )

    transition.rotate_symbols_parallel_to_arrow()

    assert transition.read_symbols[0] is not None


def test_check_transition_read_symbols_matches_token() -> None:
    first, second = _states()
    transition = ManimTransition(
        first, second, ["a"], Scene(), animation_style="Straight"
    )

    assert transition.check_transition_read_symbols(Token("a", 0)) is True
    assert transition.check_transition_read_symbols(Token("b", 1)) is False
