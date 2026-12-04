import numpy as np
import pandas as pd
import pytest
from pandas.testing import assert_frame_equal

from src.visualization.classification_summary import (
    build_summary_table,
    classification_source_column,
    normalize_reserve_resource_category,
    prepare_classification_summary_data,
    summary_unique_count,
)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        pytest.param(None, "", id="none"),
        pytest.param(pd.NA, "", id="pandas-na"),
        pytest.param(np.nan, "", id="nan"),
        pytest.param("Oil | c1p", "C1-P", id="fluid-prefix-and-alias"),
        pytest.param(" gas | c2_sd ", "C2-SD", id="underscore-alias"),
        pytest.param("Oil | custom", "CUSTOM", id="unknown-category"),
    ],
)
def test_normalize_reserve_resource_category_preserves_current_aliases(
    value: object,
    expected: str,
) -> None:
    result = normalize_reserve_resource_category(value)

    assert result == expected


@pytest.mark.parametrize(
    ("classification_mode", "category_mode", "expected"),
    [
        pytest.param("SEC", "NUEVA", "CatRes_Nueva", id="sec-new"),
        pytest.param("SEC", "PREVIA", "CatRes_Previa", id="sec-previous"),
        pytest.param("PRMS", "NUEVA", "CatRes_PRMS_Nueva", id="prms-new"),
        pytest.param("PRMS", "PREVIA", "CatRes_PRMS_Previa", id="prms-previous"),
    ],
)
def test_classification_source_column_selects_framework_and_moment(
    classification_mode: str,
    category_mode: str,
    expected: str,
) -> None:
    result = classification_source_column(classification_mode, category_mode)

    assert result == expected


def test_classification_source_column_keeps_sec_new_defaults() -> None:
    assert classification_source_column(None, None) == "CatRes_Nueva"
    assert classification_source_column("unknown", "unknown") == "CatRes_Nueva"


def test_summary_unique_count_counts_distinct_nonblank_wells_by_fluid() -> None:
    frame = pd.DataFrame(
        {
            "__summary_category__": ["PD", "PD", "PD", "PRO", "PD", "PD"],
            "__summary_fluid__": ["Oil", "Oil", "Gas", "Oil", "Oil", "Oil"],
            "Pozo DBU": ["W-1", "W-1", "W-1", "W-2", None, "  "],
        }
    )

    assert summary_unique_count(frame, {"PD"}) == 1
    assert summary_unique_count(frame, {"PD"}, fluid="Oil") == 1
    assert summary_unique_count(frame, {"PD"}, fluid="Gas") == 1
    assert summary_unique_count(frame, {"PRO"}) == 1


def test_summary_unique_count_returns_zero_for_missing_or_empty_data() -> None:
    assert summary_unique_count(None, {"PD"}) == 0
    assert summary_unique_count(pd.DataFrame(), {"PD"}) == 0


def test_summary_unique_count_falls_back_to_row_count_without_well_id() -> None:
    frame = pd.DataFrame(
        {
            "__summary_category__": ["PD", "PD", "PRO"],
            "__summary_fluid__": ["Oil", "Oil", "Gas"],
        }
    )

    assert summary_unique_count(frame, {"PD"}) == 2
    assert summary_unique_count(frame, {"PD"}, fluid="Oil") == 2


def test_summary_table_preserves_definition_and_fluid_order() -> None:
    frame = pd.DataFrame(
        {
            "__summary_category__": ["PD", "PD", "PRO"],
            "__summary_fluid__": ["Oil", "Gas", "Oil"],
            "Pozo DBU": ["W-1", "W-2", "W-3"],
        }
    )
    definitions = [
        ("Probadas", {"PD"}, "PD"),
        ("Probables", {"PRO"}, "PRO"),
    ]
    source_copy = frame.copy(deep=True)

    result = build_summary_table(frame, definitions, ["Oil", "Gas"])

    assert_frame_equal(
        result,
        pd.DataFrame(
            {
                "Clasificación": ["Probadas", "Probables"],
                "N° de Pozos": [2, 1],
                "Oil · N° de Pozos": [1, 1],
                "Gas · N° de Pozos": [1, 0],
            }
        ),
    )
    assert_frame_equal(frame, source_copy)


def test_summary_table_returns_columnless_dataframe_for_empty_definitions() -> None:
    result = build_summary_table(pd.DataFrame(), [], [])

    assert result.empty
    assert result.columns.tolist() == []


def test_prepare_classification_summary_data_normalizes_and_excludes_ups() -> None:
    source = pd.DataFrame(
        {
            "CatRes_Nueva": ["C1P", "UPS", "C2", None, "C3"],
            "Fluido Principal": ["Gas", "Oil", None, "Petróleo", ""],
            "Pozo DBU": ["W-1", "W-UPS", "W-1", "  ", None],
        }
    )
    source_copy = source.copy(deep=True)

    result = prepare_classification_summary_data(source, "CatRes_Nueva")

    assert result["ups_rows"] == 1
    assert result["visible_fluids"] == ["Oil", "Gas"]
    assert result["total_unique"] == 1
    assert result["work"]["__summary_category__"].tolist() == [
        "C1-P",
        "C2",
        "",
        "C3",
    ]
    assert result["work"]["__summary_fluid__"].tolist() == [
        "Gas",
        "Oil",
        "Oil",
        "Oil",
    ]
    assert_frame_equal(source, source_copy)


def test_prepare_classification_summary_data_uses_other_fluid_and_row_count_fallback() -> None:
    source = pd.DataFrame(
        {
            "CatRes_PRMS_Previa": ["C1-P", "C2-P"],
        }
    )

    result = prepare_classification_summary_data(
        source,
        "CatRes_PRMS_Previa",
    )

    assert result["visible_fluids"] == ["Otros"]
    assert result["total_unique"] == 2
    assert result["work"]["__summary_fluid__"].tolist() == ["Otros", "Otros"]


def test_prepare_classification_summary_data_rejects_missing_source_column() -> None:
    with pytest.raises(ValueError, match="Source column"):
        prepare_classification_summary_data(pd.DataFrame({"A": [1]}), "B")
