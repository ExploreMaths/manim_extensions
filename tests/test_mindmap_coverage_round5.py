# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

"""Coverage for remaining mind-map branches."""

from types import SimpleNamespace

import pytest
from manim import VMobject, tempconfig


@pytest.fixture(autouse=True)
def _config():
    with tempconfig({"dry_run": True, "disable_caching": True, "renderer": "cairo"}):
        yield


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
