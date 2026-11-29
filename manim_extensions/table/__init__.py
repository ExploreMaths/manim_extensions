# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

"""Manimal - Manim Community Edition Database Animation Extension.

A clean, modular extension for Manim Community Edition (manim CE) to
animate database tables, rows, columns, and cells.

Import :class:`~manim_extensions.table.table.Table` together with
:class:`~manim_extensions.table.row.Row` and
:class:`~manim_extensions.table.cell.Cell` to build and animate a table.
"""

from .table import Table
from .row import Row
from .cell import Cell

__all__ = ["Table", "Row", "Cell"]
__version__ = "0.1.0"
