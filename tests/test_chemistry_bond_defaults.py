# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

"""Tests for the bond helpers' default-direction and add-lines branches."""

import numpy as np
import pytest
from manim import Line, VGroup

from manim_extensions.chemistry.twoD.atom import MAtomObject
from manim_extensions.chemistry.twoD.bond import DoubleBond, TripleBond


@pytest.fixture()
def atoms():
    """Two carbon atoms one unit apart on the x axis."""
    return (
        MAtomObject(coords=np.array([0.0, 0.0, 0.0]), element="C", index=1),
        MAtomObject(coords=np.array([1.0, 0.0, 0.0]), element="C", index=2),
    )


@pytest.mark.parametrize("method", ["shorter_from_subtype", "shorter_to_subtype"])
def test_double_bond_default_direction(atoms, method) -> None:
    """A missing direction is derived from the two atoms."""
    bond = DoubleBond(*atoms)
    group = getattr(bond, method)()
    assert isinstance(group, VGroup)


@pytest.mark.parametrize(
    "method",
    [
        "longer_subtype",
        "shorter_from_subtype",
        "shorter_to_subtype",
    ],
)
def test_triple_bond_default_direction(atoms, method) -> None:
    """Triple-bond helpers derive the direction when it is omitted."""
    bond = TripleBond(*atoms)
    assert isinstance(getattr(bond, method)(), VGroup)


def test_longer_subtype_reports_missing_inputs(atoms) -> None:
    """Without a bond and a base line the helper returns an empty group."""
    bond = TripleBond(*atoms)
    assert len(bond.longer_subtype()) == 0
    assert len(bond.longer_subtype(bond=VGroup())) == 0


def test_longer_subtype_adds_three_lines(atoms) -> None:
    """A base line and a bond receive the two offset copies in place."""
    bond = TripleBond(*atoms)
    target = VGroup()
    base_line = Line(np.array([0.0, 0.0, 0.0]), np.array([1.0, 0.0, 0.0]))

    assert bond.longer_subtype(bond=target, base_line=base_line) is None
    assert len(target) == 3
    # The copies are offset perpendicular to the bond axis.
    assert target[1].get_center()[1] != 0 or target[2].get_center()[1] != 0
