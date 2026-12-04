import copy

import numpy as np
import pandas as pd
import pytest
from numpy.testing import assert_array_equal
from pandas.testing import assert_frame_equal

from src.visualization.spatial_labels import (
    identify_adr_labels_spatially,
    points_inside_polygon,
)


@pytest.mark.parametrize(
    ("x_points", "expected"),
    [
        pytest.param([2.0, 5.0], [True, False], id="inside-and-outside"),
        pytest.param([0.0, 4.0], [True, False], id="preserves-vertical-edge-rule"),
    ],
)
def test_points_inside_polygon_preserves_ray_casting_results(
    x_points: list[float],
    expected: list[bool],
) -> None:
    result = points_inside_polygon(
        x_points,
        [2.0, 2.0],
        [0.0, 4.0, 4.0, 0.0],
        [0.0, 0.0, 4.0, 4.0],
    )

    assert_array_equal(result, expected)


def test_points_inside_polygon_ignores_invalid_vertices_and_rejects_short_rings() -> None:
    result = points_inside_polygon(
        [2.0, 5.0],
        [2.0, 2.0],
        [0.0, np.nan, 4.0, 4.0, 0.0],
        [0.0, 0.0, 0.0, 4.0, 4.0],
    )
    short_ring_result = points_inside_polygon(
        [2.0],
        [2.0],
        [0.0, 1.0, np.nan],
        [0.0, 1.0, 2.0],
    )

    assert_array_equal(result, [True, False])
    assert_array_equal(short_ring_result, [False])


def test_identify_adr_labels_excludes_points_inside_polygon_holes() -> None:
    polygons = [
        {
            "geometry_type": "polygon",
            "x": [0.0, 10.0, 10.0, 0.0],
            "y": [0.0, 0.0, 10.0, 10.0],
            "holes_xy": [
                {"x": [4.0, 6.0, 6.0, 4.0], "y": [4.0, 4.0, 6.0, 6.0]}
            ],
        }
    ]
    points = pd.DataFrame(
        {
            "AdR": ["North", "North", "Hole", "Outside"],
            "X": [2.0, 3.0, 5.0, 12.0],
            "Y": [2.0, 3.0, 5.0, 12.0],
        }
    )
    polygons_copy = copy.deepcopy(polygons)
    points_copy = points.copy(deep=True)

    result = identify_adr_labels_spatially(polygons, points)

    assert result == [
        {
            "adr": "North",
            "x": 2.5,
            "y": 2.5,
            "wells": 2,
            "total_wells": 2,
            "confidence": 1.0,
            "polygon_index": 0,
        }
    ]
    assert polygons == polygons_copy
    assert_frame_equal(points, points_copy)


def test_identify_adr_labels_keeps_exact_half_confidence() -> None:
    polygon = {
        "geometry_type": "polygon",
        "x": [0.0, 10.0, 10.0, 0.0],
        "y": [0.0, 0.0, 10.0, 10.0],
    }
    points = pd.DataFrame(
        {
            "AdR": ["A", "A", "B", "B"],
            "X": [1.0, 2.0, 8.0, 9.0],
            "Y": [1.0, 2.0, 8.0, 9.0],
        }
    )

    result = identify_adr_labels_spatially([polygon], points)

    assert len(result) == 1
    assert result[0]["wells"] == 2
    assert result[0]["total_wells"] == 4
    assert result[0]["confidence"] == 0.5


def test_identify_adr_labels_drops_ambiguous_polygons_and_non_polygon_geometry() -> None:
    polygons = [
        {
            "geometry_type": "line",
            "x": [0.0, 10.0],
            "y": [0.0, 10.0],
        },
        {
            "geometry_type": "polygon",
            "x": [0.0, 10.0, 10.0, 0.0],
            "y": [0.0, 0.0, 10.0, 10.0],
        },
    ]
    points = pd.DataFrame(
        {
            "AdR": ["A", "A", "B", "B", "C", "C", "C"],
            "X": [1.0, 2.0, 3.0, 4.0, 7.0, 8.0, 9.0],
            "Y": [1.0, 2.0, 3.0, 4.0, 7.0, 8.0, 9.0],
        }
    )

    result = identify_adr_labels_spatially(polygons, points)

    assert result == []


def test_identify_adr_labels_returns_one_best_supported_polygon_per_adr() -> None:
    polygons = [
        {
            "geometry_type": "polygon",
            "x": [0.0, 4.0, 4.0, 0.0],
            "y": [0.0, 0.0, 4.0, 4.0],
        },
        {
            "geometry_type": "polygon",
            "x": [5.0, 10.0, 10.0, 5.0],
            "y": [0.0, 0.0, 5.0, 5.0],
        },
    ]
    points = pd.DataFrame(
        {
            "AdR": ["Area", "Area", "Area", "Area", "Area"],
            "X": [1.0, 2.0, 6.0, 7.0, 8.0],
            "Y": [1.0, 2.0, 1.0, 2.0, 3.0],
        }
    )

    result = identify_adr_labels_spatially(polygons, points)

    assert len(result) == 1
    assert result[0]["polygon_index"] == 1
    assert result[0]["wells"] == 3
    assert result[0]["confidence"] == 1.0


def test_identify_adr_labels_sorts_names_and_drops_invalid_rows() -> None:
    polygons = [
        {
            "geometry_type": "polygon",
            "x": [0.0, 10.0, 10.0, 0.0],
            "y": [0.0, 0.0, 10.0, 10.0],
        },
        {
            "geometry_type": "polygon",
            "x": [11.0, 20.0, 20.0, 11.0],
            "y": [0.0, 0.0, 10.0, 10.0],
        },
    ]
    points = pd.DataFrame(
        {
            "AdR": ["Zeta", "Alpha", "Alpha", "Alpha", "", "NAN", "<NA>"],
            "X": [12.0, 2.0, 3.0, "invalid", 4.0, 5.0, 6.0],
            "Y": [1.0, 2.0, 3.0, 4.0, 4.0, 5.0, 6.0],
        }
    )

    result = identify_adr_labels_spatially(polygons, points)

    assert [label["adr"] for label in result] == ["Alpha", "Zeta"]
    assert result[0]["wells"] == 2
    assert result[0]["total_wells"] == 2


@pytest.mark.parametrize(
    ("polygons", "points"),
    [
        pytest.param([], pd.DataFrame(columns=["AdR", "X", "Y"]), id="no-polygons"),
        pytest.param(
            [{"geometry_type": "polygon", "x": [0, 1, 1], "y": [0, 0, 1]}],
            pd.DataFrame(columns=["AdR", "X"]),
            id="missing-required-column",
        ),
    ],
)
def test_identify_adr_labels_returns_empty_for_unusable_inputs(
    polygons: list[dict[str, object]],
    points: pd.DataFrame,
) -> None:
    assert identify_adr_labels_spatially(polygons, points) == []
