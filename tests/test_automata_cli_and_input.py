# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

"""Tests for the interactive automata CLI and the input-string highlight."""

import pytest
from manim import Indicate, RED

from manim_extensions.automata.mobjects.manim_automaton import default_animation_style
from manim_extensions.automata.mobjects.manim_automaton_input import (
    ManimAutomataInput,
    Token,
)
from manim_extensions.automata.mobjects.manim_cli import ManimAutomataCLI
from manim_extensions.automata.mobjects.manim_non_deterministic_finite_state_automaton import (
    ManimNondeterministicFiniteAutomaton,
)


def test_creation_menu_reads_choice_and_path(monkeypatch, capsys) -> None:
    """The creation menu prints its options, then stores choice and path."""
    answers = iter(["1", "schema.json"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(answers))

    cli = ManimAutomataCLI()
    cli.creation_menu()

    printed = capsys.readouterr().out
    for option in ("Deterministic", "Non-deterministic", "Pushdown"):
        assert option in printed
    assert cli.creation_option == 1
    assert cli.file_path == "schema.json"


def test_dictionary_options_read_choice(monkeypatch, capsys) -> None:
    """A mapping of options is printed by key and its choice returned."""
    monkeypatch.setattr("builtins.input", lambda prompt="": "3")
    cli = ManimAutomataCLI()

    choice = cli.display_dictionary_options(
        {3: ("Third", object()), 7: ("Seventh", object())}
    )

    printed = capsys.readouterr().out
    assert "3: Third" in printed and "7: Seventh" in printed
    assert choice == 3


def test_highlight_token_builds_styled_animation() -> None:
    """A token is highlighted with the animation function from the style."""
    style = {"token_highlight": {"animation_function": Indicate, "color": RED}}
    token = Token("a", 0, 100)

    animation = ManimAutomataInput.highlight_token(token, style)

    assert isinstance(animation, Indicate)
    assert animation.mobject is token


def test_nda_accepts_an_animation_style() -> None:
    """Passing a style takes the branch that forwards it to the parent."""
    style = dict(default_animation_style)
    automaton = ManimNondeterministicFiniteAutomaton(animation_style=style)
    assert automaton.animation_style is style


def test_nda_cli_activates_path_builder(monkeypatch, capsys) -> None:
    """With ``cli=True`` and option 0, the path builder is switched on."""
    monkeypatch.setattr("builtins.input", lambda prompt="": "0")
    automaton = ManimNondeterministicFiniteAutomaton(cli=True)

    assert automaton.nda_builder is True
    assert "Path Builder" in capsys.readouterr().out
    assert automaton.cli is not None
