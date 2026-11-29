# SPDX-FileCopyrightText: 2024 Merzlikin Matvey
# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

"""Pie-chart mobjects for Manim scenes.

This module renders proportional data as a ring of
:class:`~manim.mobject.geometry.arc.AnnularSector` mobjects with one label
per segment.  :class:`~manim_extensions.charts.PieChart` accepts a mapping,
a plain sequence of values, or an explicit ``(labels, values)`` pair, and
exposes the generated sectors and label texts so a scene can animate them
individually.
"""

from collections.abc import Mapping, Sequence
from typing import (
    Any,
    cast,
)  # explicit-any-ok: forwarded through Manim's untyped **kwargs

import numpy as np
from manim import (
    BLUE,
    GREEN,
    MAROON,
    PI,
    RED,
    TEAL,
    YELLOW,
    AnnularSector,
    ManimColor,
    Tex,
    VGroup,
)

#: Default palette used by :class:`~manim_extensions.charts.PieChart` when the
#: caller does not pass ``colors``.
DEFAULT_PIE_COLORS: tuple[ManimColor, ...] = (RED, GREEN, BLUE, MAROON, YELLOW, TEAL)

PieData = Mapping[str, float] | Sequence[float] | tuple[Sequence[str], Sequence[float]]
"""Accepted payload for :class:`~manim_extensions.charts.PieChart`."""


def _resolve_data(
    data: PieData,
    labels: Sequence[str] | None,
) -> tuple[list[str], list[float]]:
    """Split ``data`` into a label list and a value list.

    Parameters
    ----------
    data
        The payload passed to :class:`~manim_extensions.charts.PieChart`.
    labels
        Explicit labels used when ``data`` carries values only.

    Returns
    -------
        The labels, one per value, and the raw values.

    Raises
    ------
    ValueError
        If ``labels`` is given and its length differs from the value count.
    """
    if isinstance(data, Mapping):
        return list(data.keys()), [float(value) for value in data.values()]
    if isinstance(data, tuple) and len(data) == 2:
        pair = cast(tuple[Sequence[str], Sequence[float]], data)
        return list(pair[0]), [float(value) for value in pair[1]]
    values = [float(value) for value in data]
    if labels is None:
        return [str(index) for index in range(len(values))], values
    if len(labels) != len(values):
        raise ValueError("labels and values must have the same length")
    return list(labels), values


class PieChartSector(AnnularSector):
    """One slice of a :class:`~manim_extensions.charts.PieChart`.

    The sector spans ``percent`` of a full turn starting at ``start_angle``,
    widened by ``gap`` so neighbouring sectors do not share an edge.

    Parameters
    ----------
    value
        The raw value this sector represents.
    percent
        The share of the whole, in percent.
    label
        The text drawn next to the sector.
    start_angle
        Angle, in radians, at which the sector begins.  ``0`` points right.
    gap
        Extra angle, in radians, added to the sector's sweep.
    **kwargs
        Additional keyword arguments forwarded to
        :class:`~manim.mobject.geometry.arc.AnnularSector`.

    Attributes
    ----------
    value : float
        The raw value this sector represents.
    percent : float
        The share of the whole, in percent.
    label : str
        The text drawn next to the sector.
    sweep : float
        The angle, in radians, the sector covers.

    Examples
    --------
    .. manim:: PieChartSectorScene
       :save_last_frame:

       from manim import *
       from manim_extensions import PieChartSector

       class PieChartSectorScene(Scene):
           def construct(self):
               sector = PieChartSector(
                   value=3,
                   percent=30,
                   label="Alpha",
                   start_angle=0,
                   color=BLUE,
                   inner_radius=0.8,
                   outer_radius=2,
               )
               self.add(sector)
    """

    def __init__(
        self,
        value: float,
        percent: float,
        label: str,
        start_angle: float = 0.0,
        gap: float = 0.0075,
        **kwargs: Any,  # explicit-any-ok: forwarded unchanged through Manim's untyped **kwargs boundary
    ) -> None:
        self.value = value
        self.percent = percent
        self.label = label
        self.sweep = percent / 100.0 * 2.0 * PI + gap
        super().__init__(angle=self.sweep, start_angle=start_angle, **kwargs)


class PieChart(VGroup):
    """A pie chart built from proportional values.

    .. doc-example-covers: get_sectors, get_labels, get_sector

    Parameters
    ----------
    data
        Either a mapping from label to value, a ``(labels, values)`` pair, or
        a plain sequence of values.  Plain sequences are labelled with their
        index unless ``labels`` is given.
    labels
        Labels used when ``data`` carries values only.
    label_buff
        Distance, in scene units, between the outer radius and each label.
    colors
        One colour per sector.  Defaults to
        :data:`~manim_extensions.charts.DEFAULT_PIE_COLORS`.
    inner_radius
        Inner radius of the ring.
    outer_radius
        Outer radius of the ring.
    gap
        Extra angle, in radians, added to each sector's sweep.
    **kwargs
        Additional keyword arguments forwarded to
        :class:`~manim.mobject.types.vectorized_mobject.VGroup`.

    Attributes
    ----------
    values : list[float]
        The raw values, in input order.
    labels : list[str]
        The label of each sector, in input order.
    sectors : :class:`~manim.mobject.types.vectorized_mobject.VGroup`
        The :class:`~manim_extensions.charts.PieChartSector` instances.
    label_texts : :class:`~manim.mobject.types.vectorized_mobject.VGroup`
        The rendered labels.

    Raises
    ------
    ValueError
        If ``data`` and ``labels`` disagree in length, if the values are all
        zero, or if there are more values than colours.

    Examples
    --------
    .. manim:: PieChartScene
       :save_last_frame:

       from manim import *
       from manim_extensions import PieChart

       class PieChartScene(Scene):
           def construct(self):
               chart = PieChart(
                   {"Alpha": 3, "Beta": 5, "Gamma": 2},
                   colors=[RED, GREEN, BLUE],
               )
               self.add(chart)
    """

    values: list[float]
    labels: list[str]
    sectors: VGroup
    label_texts: VGroup

    def __init__(
        self,
        data: PieData,
        labels: Sequence[str] | None = None,
        label_buff: float = 0.15,
        colors: Sequence[ManimColor] | None = None,
        inner_radius: float = 1.0,
        outer_radius: float = 2.0,
        gap: float = 0.0075,
        **kwargs: Any,  # explicit-any-ok: forwarded unchanged through Manim's untyped **kwargs boundary
    ) -> None:
        self.labels, self.values = _resolve_data(data, labels)
        total = sum(self.values)
        if total <= 0:
            raise ValueError("pie chart values must sum to a positive number")
        palette = list(colors) if colors is not None else list(DEFAULT_PIE_COLORS)
        if len(self.values) > len(palette):
            raise ValueError(
                f"too many values for a pie chart: {len(self.values)} given, "
                f"{len(palette)} colours available"
            )

        self.sectors = VGroup()
        self.label_texts = VGroup()
        start_angle = 0.0
        for index, (value, label) in enumerate(
            zip(self.values, self.labels, strict=True)
        ):
            color = palette[index]
            percent = 100.0 * value / total
            sweep = percent / 100.0 * 2.0 * PI
            sector = PieChartSector(
                value=value,
                percent=percent,
                label=label,
                start_angle=start_angle,
                gap=gap,
                color=color,
                inner_radius=inner_radius,
                outer_radius=outer_radius,
            )
            mid_angle = start_angle + sweep / 2.0
            direction = np.array([np.cos(mid_angle), np.sin(mid_angle), 0.0])
            text = Tex(label, color=color)
            extent = (
                abs(direction[0]) * text.width / 2.0
                + abs(direction[1]) * text.height / 2.0
            )
            text.move_to(direction * (outer_radius + label_buff + extent))
            self.sectors.add(sector)
            self.label_texts.add(text)
            start_angle += sweep

        super().__init__(self.sectors, self.label_texts, **kwargs)

    def get_sectors(self) -> VGroup:
        """Return the group holding every sector.

        Returns
        -------
            The sector group.
        """
        return self.sectors

    def get_labels(self) -> VGroup:
        """Return the group holding every label text.

        Returns
        -------
            The label group.
        """
        return self.label_texts

    def get_sector(
        self,
        value: float | None = None,
        label: str | None = None,
    ) -> PieChartSector:
        """Look up a sector by its value or its label.

        Parameters
        ----------
        value
            The raw value of the wanted sector.
        label
            The label of the wanted sector, used when ``value`` is not given.

        Returns
        -------
            The first sector matching ``value`` or ``label``.

        Raises
        ------
        ValueError
            If neither argument is given or nothing matches.
        """
        for sector in self.sectors:
            if isinstance(sector, PieChartSector):
                if value is not None and sector.value == value:
                    return sector
                if value is None and label is not None and sector.label == label:
                    return sector
        raise ValueError("no sector matches the given value or label")
