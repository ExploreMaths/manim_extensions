# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

"""Extra branch coverage for the radar chart input coercion and read-outs."""

import numpy as np
import pytest

from manim_extensions.radar import OverflowRadarChart, RadarChart
from manim_extensions.radar.config import RadarConfig

AXES = ("Speed", "Power", "Range", "Comfort", "Price", "Safety")


def _config(**changes):
    base = RadarConfig(
        radius=1.8,
        levels=4,
        sweep=False,
        grid_glow=False,
        show_level_labels=False,
        legend=True,
        morph_run_time=0.4,
        shockwave=False,
    )
    return base.evolved(**changes)


def _chart(**kwargs):
    kwargs.setdefault("axes", AXES)
    kwargs.setdefault("values", [8, 6, 7, 9, 5, 8])
    kwargs.setdefault("config", _config())
    return RadarChart(**kwargs)


def test_morph_targets_need_a_reference_dataset() -> None:
    chart = _chart()
    chart._series = []
    chart._initial = []

    with pytest.raises(ValueError, match="plain value lists"):
        chart._coerce_item([1, 2, 3])
    with pytest.raises(ValueError, match="plain value lists"):
        chart._coerce_data([1, 2, 3])
    with pytest.raises(ValueError, match="dict datasets"):
        chart._coerce_data({"values": [1, 2, 3]})


def test_mapping_values_must_be_numeric_sequences() -> None:
    with pytest.raises(ValueError, match="numeric"):
        RadarChart._coerce_values({"axes": AXES})
    with pytest.raises(ValueError, match="numeric"):
        RadarChart._coerce_values({"values": "not numbers"})

    assert RadarChart._coerce_values({"values": [1, 2.5]}) == [1.0, 2.5]


def test_left_side_overflow_read_out_rides_the_spike() -> None:
    chart = OverflowRadarChart(
        axes=AXES,
        values=[8, 6, 8, 9, 18, 8],
        max_value=10,
        style="minimal",
        theme="midnight",
        config=_config(overflow=True, numbers="roll"),
        radius=1.5,
        position=(0, 0),
    )

    chart._paint_overflow(
        np.zeros(3), np.array([1.0, 0.0, 0.0]), np.array([0.0, 1.0, 0.0]), 1.0, 1.0
    )

    assert len(chart._overflow_numbers_group) >= 1
