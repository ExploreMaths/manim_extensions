# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

"""Manim chemistry molecule classes.

This module provides core molecule classes for the chemistry extension.
"""

from .mc_element import *  # noqa F841
from .mc_atom import MCAtom  # noqa F841
from .mc_bond import MCBond  # noqa F841
from .mc_molecule import MCMolecule  # noqa F841

#: Mapping from element symbol to the corresponding
#: :class:`~manim_extensions.chemistry.manim_chemistry_molecule.mc_element.MCElement`.
MC_ELEMENT_DICT = MC_ELEMENT_DICT

__all__ = ["MCAtom", "MCBond", "MC_ELEMENT_DICT", "MCElement", "MCMolecule"]
