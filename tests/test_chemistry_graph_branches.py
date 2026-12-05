# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

"""Branch coverage for the graph-based molecule helpers."""

from types import SimpleNamespace

import numpy as np
import pytest

from manim_extensions.chemistry.twoD.graph_molecule import DoubleLine, GraphMolecule

MOL = """acetone
     RDKit          2D

  6  5  0  0  0  0  0  0  0  0999 V2000
    0.0000    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0
    1.2990    0.7500    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0
   -1.2990    0.7500    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0
    0.0000    1.5000    0.0000 H   0  0  0  0  0  0  0  0  0  0  0  0
   -2.0000    0.0000    0.0000 H   0  0  0  0  0  0  0  0  0  0  0  0
    1.5000    1.5000    0.0000 H   0  0  0  0  0  0  0  0  0  0  0  0
  1  2  2  0
  1  3  1  0
  3  4  1  0
  3  5  1  0
  1  6  1  0
M  END
"""


def _molecule() -> GraphMolecule:
    return GraphMolecule.molecule_from_string(MOL, format="mol")


def test_double_line_moves_both_arcs() -> None:
    line = DoubleLine()
    line.set_points_by_ends(np.array([0.0, 0.0, 0.0]), np.array([2.0, 0.0, 0.0]))

    assert np.allclose(line.get_start(), [0.0, 0.0, 0.0])
    assert np.allclose(line.get_end(), [2.0, 0.0, 0.0])


def test_connected_atoms_walks_past_the_first_neighbour() -> None:
    molecule = _molecule()

    connected = molecule.get_connected_atoms(2, 1)

    assert connected[0] == 1
    assert 3 in connected


def test_unexpected_lookup_errors_are_reraised(monkeypatch) -> None:
    molecule = _molecule()

    class RaisingAtoms(dict):
        def __getitem__(self, key):
            raise RuntimeError("atom lookup exploded")

    class RaisingBonds(dict):
        def __getitem__(self, key):
            raise RuntimeError("bond lookup exploded")

    monkeypatch.setattr(molecule, "atoms", RaisingAtoms())
    monkeypatch.setattr(molecule, "bonds", RaisingBonds())

    with pytest.raises(RuntimeError, match="atom lookup exploded"):
        molecule.find_atom_position_by_index(1)
    with pytest.raises(RuntimeError, match="bond lookup exploded"):
        molecule.find_bond_center_by_index((1, 2))


def test_mc_molecule_conversion_skips_incomplete_bonds() -> None:
    complete = SimpleNamespace(
        from_atom=SimpleNamespace(molecule_index=1),
        to_atom=SimpleNamespace(molecule_index=2),
    )
    missing_atom = SimpleNamespace(
        from_atom=None, to_atom=SimpleNamespace(molecule_index=2)
    )
    missing_index = SimpleNamespace(
        from_atom=SimpleNamespace(molecule_index=None),
        to_atom=SimpleNamespace(molecule_index=2),
    )
    mc_molecule = SimpleNamespace(
        atoms_by_index={1: "a", 2: "b"},
        bonds=[complete, missing_atom, missing_index],
    )

    vertices, edges = GraphMolecule.mc_molecule_to_atoms_and_bonds(mc_molecule)

    assert vertices == {1: "a", 2: "b"}
    assert list(edges) == [(1, 2)]
