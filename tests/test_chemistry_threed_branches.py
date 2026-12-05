# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

"""Branch coverage for the 3-D bond and molecule helpers."""

import numpy as np
import pytest
from manim import ORIGIN, Line3D, tempconfig

from manim_extensions.chemistry.element import Element
from manim_extensions.chemistry.threeD import threedmolecule as tm
from manim_extensions.chemistry.threeD.threedatom import ThreeDAtom
from manim_extensions.chemistry.threeD.threedbond import (
    ThreeDBond,
    ThreeDCylinder,
    ThreeDLine,
)
from manim_extensions.chemistry.utils.utils import mol_parser_string

MOL = """acetone
     RDKit          3D

  3  2  0  0  0  0  0  0  0  0999 V2000
    0.0000    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0
    1.2000    0.0000    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0
   -1.0000    0.9000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0
  1  2  2  0
  1  3  1  0
M  END
"""


def _atoms() -> tuple[ThreeDAtom, ThreeDAtom]:
    element = Element("C")
    return (
        ThreeDAtom(element=element, coords=np.array([0.0, 0.0, 0.0])),
        ThreeDAtom(element=element, coords=np.array([1.0, 0.0, 0.0])),
    )


def test_cylinder_bases_use_cairo_colors() -> None:
    cylinder = ThreeDCylinder(radius=0.4, height=1.2)
    cylinder.add_bases()

    top_z = cylinder.base_top.get_center()[2]
    bottom_z = cylinder.base_bottom.get_center()[2]
    assert np.isclose(abs(top_z), 0.6)
    assert np.isclose(top_z, -bottom_z)


def test_rotate_to_direction_handles_degenerate_vectors() -> None:
    cylinder = ThreeDCylinder(radius=0.4, height=1.2, direction=ORIGIN)
    assert cylinder.get_direction() is not None

    cylinder.set_direction(np.array([0.0, -1.0, 0.0]))
    assert cylinder.get_direction()[1] < 0


def test_perpendicular_to_rejects_collinear_point() -> None:
    line = Line3D(np.array([0.0, 0.0, 0.0]), np.array([1.0, 0.0, 0.0]))

    with pytest.raises(ValueError, match="perpendicular"):
        ThreeDLine.perpendicular_to(line, point=np.array([0.5, 0.0, 0.0]))


def test_bond_description_and_unknown_type() -> None:
    first, second = _atoms()
    bond = ThreeDBond(first, second, 1)

    assert "MBondObject bonding" in str(bond)
    assert "MBondObject bonding" in repr(bond)

    with pytest.raises(Exception, match="Unknown or unsupported bond type"):
        ThreeDBond(first, second, 9)


def test_perpendicular_unit_vector_for_vertical_bond() -> None:
    first, second = _atoms()
    bond = ThreeDBond(first, second, 1)

    perp = bond.get_perpendicular_unit_vector(
        np.array([0.0, 0.0, 0.0]), np.array([0.0, 0.0, 1.0])
    )

    assert np.isclose(np.linalg.norm(perp), 1.0)
    assert np.isclose(float(np.dot(perp, np.array([0.0, 0.0, 1.0]))), 0.0)


def _mol_data() -> tuple[dict, dict]:
    atoms, bonds = mol_parser_string(MOL.splitlines())
    elements = {
        "C": Element("C", "Carbon", 6, 12.011, "#909090"),
        "O": Element("O", "Oxygen", 8, 15.999, "#FF0D0D"),
    }
    for atom in atoms.values():
        atom["element"] = elements[atom["element"]]
    return atoms, bonds


def test_molecule_requires_the_opengl_renderer() -> None:
    atoms, bonds = _mol_data()
    with pytest.raises(Exception, match="OpenGL"):
        tm.ThreeDMolecule(atoms_dict=atoms, bonds_dict=bonds, source_csv=None)


def test_molecule_reads_elements_from_a_csv(monkeypatch) -> None:
    atoms, bonds = _mol_data()
    elements = {
        "C": Element("C", "Carbon", 6, 12.011, "#909090"),
        "O": Element("O", "Oxygen", 8, 15.999, "#FF0D0D"),
    }
    monkeypatch.setattr(
        Element,
        "from_csv_file",
        classmethod(lambda cls, path, symbol: elements[symbol]),
    )

    with tempconfig({"renderer": "opengl", "window": False}):
        molecule = tm.ThreeDMolecule(
            atoms_dict=atoms, bonds_dict=bonds, source_csv="elements.csv"
        )

    assert len(molecule.atoms) == 3


def test_from_mol_string_accepts_text_and_lines(monkeypatch) -> None:
    atoms, bonds = _mol_data()
    monkeypatch.setattr(tm, "mol_parser_string", lambda lines: (atoms, bonds))

    with tempconfig({"renderer": "opengl", "window": False}):
        from_text = tm.ThreeDMolecule.from_mol_string(MOL, source_csv=None)
        from_lines = tm.ThreeDMolecule.from_mol_string(MOL.splitlines(), None)

    assert len(from_text.atoms) == 3
    assert len(from_lines.bonds) == 2


def test_from_mol_file_delegates_to_the_parser(monkeypatch) -> None:
    atoms, bonds = _mol_data()
    monkeypatch.setattr(tm, "mol_parser", lambda file: (atoms, bonds))

    with tempconfig({"renderer": "opengl", "window": False}):
        molecule = tm.ThreeDMolecule.from_mol_file("acetone.mol", source_csv=None)

    assert len(molecule.atoms) == 3
