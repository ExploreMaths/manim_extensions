# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

import numpy as np
import pytest

from manim_extensions.charts import (
    DEFAULT_PIE_COLORS,
    PieChart,
    PieChartSector,
)
from manim import BLUE, GREEN, PI, RED


def test_sector_records_inputs() -> None:
    sector = PieChartSector(3.0, 30.0, "Alpha", color=BLUE)
    assert sector.value == 3.0
    assert sector.percent == 30.0
    assert sector.label == "Alpha"
    assert sector.sweep == pytest.approx(0.3 * 2 * PI + 0.0075)


def test_sector_respects_start_angle_and_gap() -> None:
    sector = PieChartSector(1.0, 25.0, "x", start_angle=PI / 2, gap=0.0)
    assert sector.sweep == pytest.approx(0.25 * 2 * PI)
    assert sector.start_angle == pytest.approx(PI / 2)


def test_mapping_data_gives_labels_and_values() -> None:
    chart = PieChart({"a": 1, "b": 3})
    assert chart.labels == ["a", "b"]
    assert chart.values == [1.0, 3.0]
    assert len(chart.sectors) == 2
    assert len(chart.label_texts) == 2


def test_sequence_data_uses_indices_as_labels() -> None:
    chart = PieChart([1, 1, 2])
    assert chart.labels == ["0", "1", "2"]
    assert chart.values == [1.0, 1.0, 2.0]


def test_pairs_data_splits_labels_and_values() -> None:
    chart = PieChart((["x", "y"], [1, 3]))
    assert chart.labels == ["x", "y"]
    assert chart.values == [1.0, 3.0]


def test_explicit_labels_are_used() -> None:
    chart = PieChart([1, 2], labels=["left", "right"])
    assert chart.labels == ["left", "right"]


def test_label_length_mismatch_is_rejected() -> None:
    with pytest.raises(ValueError):
        PieChart([1, 2], labels=["only"])


def test_zero_total_is_rejected() -> None:
    with pytest.raises(ValueError):
        PieChart({"a": 0, "b": 0})


def test_too_many_values_for_palette_is_rejected() -> None:
    with pytest.raises(ValueError):
        PieChart(list(range(len(DEFAULT_PIE_COLORS) + 1)))


def test_custom_palette_is_applied() -> None:
    chart = PieChart({"a": 1, "b": 1}, colors=[RED, GREEN])
    colors = [sector.get_fill_color() for sector in chart.sectors]
    assert colors[0] == RED
    assert colors[1] == GREEN


def test_sectors_tile_the_full_turn() -> None:
    chart = PieChart({"a": 1, "b": 1, "c": 2})
    sweeps = [sector.sweep for sector in chart.sectors]
    assert sum(sweeps) == pytest.approx(2 * PI + 3 * 0.0075)


def test_sector_lookup_by_value_and_label() -> None:
    chart = PieChart({"a": 1, "b": 3})
    assert chart.get_sector(value=3.0).label == "b"
    assert chart.get_sector(label="a").value == 1.0


def test_zero_value_sector_is_found() -> None:
    chart = PieChart({"a": 0, "b": 1, "c": 3})
    assert chart.get_sector(value=0.0).label == "a"


def test_sector_lookup_without_match_raises() -> None:
    chart = PieChart({"a": 1})
    with pytest.raises(ValueError):
        chart.get_sector(value=9.0)
    with pytest.raises(ValueError):
        chart.get_sector(label="missing")
    with pytest.raises(ValueError):
        chart.get_sector()


def test_labels_sit_outside_the_outer_radius() -> None:
    chart = PieChart({"a": 1, "b": 1, "c": 1}, outer_radius=2.0, label_buff=0.2)
    for text in chart.label_texts:
        center = text.get_center()
        direction = center[:2] / np.linalg.norm(center[:2])
        inner_edge = np.dot(center[:2], direction) - np.dot(
            [abs(direction[0]) * text.width / 2, abs(direction[1]) * text.height / 2],
            direction,
        )
        assert inner_edge >= 2.0


def test_groups_are_exposed() -> None:
    chart = PieChart({"a": 1, "b": 1})
    assert chart.get_sectors() is chart.sectors
    assert chart.get_labels() is chart.label_texts
