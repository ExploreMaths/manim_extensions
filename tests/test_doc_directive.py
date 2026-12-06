# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

"""Tests for the Sphinx ``.. manim::`` directive helpers.

The directive itself only runs during a documentation build, so nothing in
this module is exercised by the package tests without these cases.  The
render path is out of scope here; the helpers, the skip path used for
``skip-manim`` / gettext builds, and the extension ``setup`` are covered.
"""

from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("docutils")
pytest.importorskip("sphinx")

from docutils import nodes  # noqa: E402
from docutils.statemachine import StringList  # noqa: E402

from manim_extensions.machine_learning.utils.testing import (
    doc_directive as dd,
)  # noqa: E402


def test_process_name_list_builds_roles() -> None:
    """Each name becomes one cross-reference of the requested type."""
    assert dd.process_name_list("Tex TexTemplate", "class") == [
        ":class:`~.Tex`",
        ":class:`~.TexTemplate`",
    ]
    assert dd.process_name_list(" Scene.play ", "func") == [":func:`~.Scene.play`"]


def test_visit_inserts_placeholder_title_once() -> None:
    """``visit`` adds a title only when the node has none."""

    class Translator:
        def __init__(self) -> None:
            self.visited: list[tuple[nodes.Node, str]] = []
            self.departed: list[nodes.Node] = []

        def visit_admonition(self, node: nodes.Node, name: str = "") -> None:
            self.visited.append((node, name))

        def depart_admonition(self, node: nodes.Node) -> None:
            self.departed.append(node)

    translator = Translator()
    empty = dd.SkipManimNode()
    empty += nodes.paragraph("", "placeholder")
    dd.visit(translator, empty, "skip-manim")
    assert isinstance(empty[0], nodes.title)
    assert empty[0].astext() == "Example Placeholder"
    assert translator.visited == [(empty, "skip-manim")]

    titled = dd.SkipManimNode()
    titled += nodes.title("skip-manim", "Already named")
    dd.visit(translator, titled, "skip-manim")
    assert len(titled) == 1
    assert titled[0].astext() == "Already named"

    dd.depart(translator, titled)
    assert translator.departed == [titled]


def _directive(state: object) -> dd.ManimDirective:
    """Build a directive instance bound to ``state``."""
    return dd.ManimDirective(
        "manim",
        ["DemoScene"],
        {},
        StringList(["class DemoScene(Scene):", "    pass"]),
        1,
        0,
        ".. manim:: DemoScene",
        state,
        SimpleNamespace(reporter=None),
    )


def test_run_skips_rendering_when_tag_is_present() -> None:
    """A ``skip-manim`` build returns a placeholder node instead of rendering."""
    captured: dict[str, object] = {}

    class State:
        document = SimpleNamespace(
            settings=SimpleNamespace(
                env=SimpleNamespace(
                    app=SimpleNamespace(
                        builder=SimpleNamespace(
                            tags=SimpleNamespace(tags={"skip-manim"}),
                            name="html",
                        )
                    )
                )
            )
        )

        def nested_parse(self, content, offset, node) -> None:
            captured["content"] = list(content)
            captured["offset"] = offset
            captured["node"] = node

    state = State()
    result = dd.ManimDirective.run(_directive(state))

    assert len(result) == 1
    placeholder = result[0]
    assert isinstance(placeholder, dd.SkipManimNode)
    lines = captured["content"]
    assert lines[0] == "Placeholder block for ``DemoScene``."
    assert lines[2] == ".. code-block:: python"
    assert lines[4] == "    class DemoScene(Scene):"
    assert captured["offset"] == 0


def test_run_skips_rendering_for_gettext_builder() -> None:
    """The gettext builder gets placeholders too, without any tag."""

    class State:
        document = SimpleNamespace(
            settings=SimpleNamespace(
                env=SimpleNamespace(
                    app=SimpleNamespace(
                        builder=SimpleNamespace(
                            tags=SimpleNamespace(tags=set()),
                            name="gettext",
                        )
                    )
                )
            )
        )

        def nested_parse(self, content, offset, node) -> None:
            return None

    directive = _directive(State())
    assert len(dd.ManimDirective.run(directive)) == 1


def test_rendering_stats_roundtrip(tmp_path: Path, monkeypatch, capsys) -> None:
    """Rows are appended, summarised per file, then removed."""
    stats = tmp_path / "rendering_times.csv"
    monkeypatch.setattr(dd, "rendering_times_file_path", stats)
    monkeypatch.setattr(dd.sys, "argv", ["pytest"])

    # A missing file logs nothing and deletes nothing.
    dd._delete_rendering_times()
    dd._log_rendering_times()
    assert capsys.readouterr().out == ""

    dd._write_rendering_stats("First", 1.5, "reference/manim.foo.bar")
    dd._write_rendering_stats("Second", 2.0, "reference/manim.foo.bar")
    dd._write_rendering_stats("Other", 0.25, "tutorials/intro")

    dd._log_rendering_times()
    out = capsys.readouterr().out
    assert "Rendering Summary" in out
    assert "=> 2 EXAMPLES" in out
    assert "foo.bar" in out and "intro" in out

    dd._delete_rendering_times()
    assert not stats.exists()


def test_empty_stats_file_exits(tmp_path: Path, monkeypatch) -> None:
    """An empty CSV ends the build silently rather than printing a header."""
    stats = tmp_path / "rendering_times.csv"
    stats.write_text("")
    monkeypatch.setattr(dd, "rendering_times_file_path", stats)
    with pytest.raises(SystemExit):
        dd._log_rendering_times()


def test_setup_registers_directive_and_events() -> None:
    """``setup`` wires the node, directive, events and returns the metadata."""
    calls: dict[str, list[object]] = {"node": [], "directive": [], "events": []}

    app = SimpleNamespace(
        config=object(),
        confdir="/conf",
        add_node=lambda cls, **kwargs: calls["node"].append((cls, kwargs)),
        add_directive=lambda name, cls: calls["directive"].append((name, cls)),
        connect=lambda event, handler: calls["events"].append(event),
    )

    metadata = dd.setup(app)

    assert metadata == {"parallel_read_safe": False, "parallel_write_safe": True}
    assert calls["node"] == [(dd.SkipManimNode, {"html": (dd.visit, dd.depart)})]
    assert calls["directive"] == [("manim", dd.ManimDirective)]
    assert calls["events"] == ["builder-inited", "build-finished"]
    assert dd.setup.app is app  # type: ignore[attr-defined]
    assert dd.setup.confdir == "/conf"  # type: ignore[attr-defined]


def test_run_renders_one_frame_and_emits_block(tmp_path: Path, monkeypatch) -> None:
    """The normal path renders the example and inserts the generated block."""
    stats = tmp_path / "rendering_times.csv"
    monkeypatch.setattr(dd, "rendering_times_file_path", stats)
    (tmp_path / "index.rst").write_text("")

    inserted: dict[str, object] = {}

    class StateMachine:
        reporter = None
        document = SimpleNamespace(attributes={"source": str(tmp_path / "index.rst")})

        def insert_input(self, lines, source: str) -> None:
            inserted["lines"] = list(lines)
            inserted["source"] = source

    class State:
        document = SimpleNamespace(
            settings=SimpleNamespace(
                env=SimpleNamespace(
                    docname="reference/demo",
                    app=SimpleNamespace(
                        builder=SimpleNamespace(
                            tags=SimpleNamespace(tags=set()),
                            name="html",
                            outdir=str(tmp_path / "out"),
                        )
                    ),
                )
            )
        )

    monkeypatch.setattr(dd.setup, "confdir", str(tmp_path), raising=False)
    monkeypatch.setattr(
        dd.setup,
        "app",
        SimpleNamespace(builder=SimpleNamespace(outdir=str(tmp_path / "out"))),
        raising=False,
    )

    directive = dd.ManimDirective(
        "manim",
        ["DocDirectiveSmoke"],
        {"save_last_frame": True, "quality": "low"},
        StringList(
            [
                "class DocDirectiveSmoke(Scene):",
                "    def construct(self):",
                "        self.add(Dot())",
            ]
        ),
        1,
        0,
        ".. manim:: DocDirectiveSmoke",
        State(),
        StateMachine(),
    )

    assert dd.ManimDirective.run(directive) == []
    lines = inserted["lines"]
    assert any("DocDirectiveSmoke" in line for line in lines)
    rendered = stats.read_text()
    # ``reference/`` is stripped from the recorded file name.
    assert rendered.startswith("demo,DocDirectiveSmoke,")


@pytest.mark.parametrize(
    ("options", "suffix"),
    [
        ({"save_as_gif": True, "quality": "low"}, ".gif"),
        ({"quality": "low"}, ".mp4"),
    ],
)
def test_run_renders_animation_formats(
    tmp_path: Path, monkeypatch, options: dict[str, object], suffix: str
) -> None:
    """Animated blocks render a gif or an mp4 and embed that file."""
    stats = tmp_path / "rendering_times.csv"
    monkeypatch.setattr(dd, "rendering_times_file_path", stats)
    (tmp_path / "index.rst").write_text("")

    inserted: dict[str, object] = {}

    class StateMachine:
        reporter = None
        document = SimpleNamespace(attributes={"source": str(tmp_path / "index.rst")})

        def insert_input(self, lines, source: str) -> None:
            inserted["lines"] = list(lines)

    class State:
        document = SimpleNamespace(
            settings=SimpleNamespace(
                env=SimpleNamespace(
                    docname="reference/demo",
                    app=SimpleNamespace(
                        builder=SimpleNamespace(
                            tags=SimpleNamespace(tags=set()),
                            name="html",
                            outdir=str(tmp_path / "out"),
                        )
                    ),
                )
            )
        )

    monkeypatch.setattr(dd.setup, "confdir", str(tmp_path), raising=False)
    monkeypatch.setattr(
        dd.setup,
        "app",
        SimpleNamespace(builder=SimpleNamespace(outdir=str(tmp_path / "out"))),
        raising=False,
    )
    # Output directory already present: the directive must not try to re-create it.
    (tmp_path / "out").mkdir()

    directive = dd.ManimDirective(
        "manim",
        ["DocDirectiveAnimation"],
        options,
        StringList(
            [
                "class DocDirectiveAnimation(Scene):",
                "    def construct(self):",
                "        self.add(Dot())",
                "        self.wait(0.1)",
            ]
        ),
        1,
        0,
        ".. manim:: DocDirectiveAnimation",
        State(),
        StateMachine(),
    )

    assert dd.ManimDirective.run(directive) == []
    lines = inserted["lines"]
    assert any(line.strip().endswith(suffix) or suffix in line for line in lines)


def test_run_accepts_doctest_blocks_and_reference_options(
    tmp_path: Path, monkeypatch
) -> None:
    """Doctest prompts are stripped and references render without a quality."""
    stats = tmp_path / "rendering_times.csv"
    monkeypatch.setattr(dd, "rendering_times_file_path", stats)
    (tmp_path / "index.rst").write_text("")

    inserted: dict[str, object] = {}

    class StateMachine:
        reporter = None
        document = SimpleNamespace(attributes={"source": str(tmp_path / "index.rst")})

        def insert_input(self, lines, source: str) -> None:
            inserted["lines"] = list(lines)

    class State:
        document = SimpleNamespace(
            settings=SimpleNamespace(
                env=SimpleNamespace(
                    docname="reference/demo",
                    app=SimpleNamespace(
                        builder=SimpleNamespace(
                            tags=SimpleNamespace(tags=set()),
                            name="html",
                            outdir=str(tmp_path / "out"),
                        )
                    ),
                )
            )
        )

    monkeypatch.setattr(dd.setup, "confdir", str(tmp_path), raising=False)
    monkeypatch.setattr(
        dd.setup,
        "app",
        SimpleNamespace(builder=SimpleNamespace(outdir=str(tmp_path / "out"))),
        raising=False,
    )

    directive = dd.ManimDirective(
        "manim",
        ["DocDirectiveDoctest"],
        {"save_last_frame": True, "ref_classes": [":class:`~.Dot`"]},
        StringList(
            [
                ">>> class DocDirectiveDoctest(Scene):",
                "...     def construct(self):",
                "...         self.add(Dot())",
            ]
        ),
        1,
        0,
        ".. manim:: DocDirectiveDoctest",
        State(),
        StateMachine(),
    )

    assert dd.ManimDirective.run(directive) == []
    joined = "\n".join(inserted["lines"])
    assert "References: :class:`~.Dot`" in joined
    assert "DocDirectiveDoctest-1.png" in joined
