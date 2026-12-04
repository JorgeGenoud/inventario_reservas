import numpy as np
import pandas as pd
import pytest
from pandas.testing import assert_frame_equal

from src.pa.matching import normalize_pa_key, prepare_pa_inventory_match


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        pytest.param(None, "", id="none"),
        pytest.param(pd.NA, "", id="pandas-na"),
        pytest.param(np.nan, "", id="nan"),
        pytest.param("  well\t  01  ", "WELL 01", id="trim-and-collapse-spaces"),
        pytest.param(123.0, "123", id="integer-like-number"),
        pytest.param(" well-a_1 ", "WELL-A_1", id="preserves-technical-suffix"),
    ],
)
def test_normalize_pa_key_preserves_existing_rules(
    value: object,
    expected: str,
) -> None:
    result = normalize_pa_key(value)

    assert result == expected


def test_prepare_pa_inventory_match_uses_full_key_and_safe_dbu_fallback() -> None:
    pa_df = pd.DataFrame(
        {
            "__pa_comp__": [
                "U1||D1",
                "PA-UMR||D2",
                "PA-UMR||D3",
                "PA-UMR||D4",
            ],
            "__pa_dbu__": ["D1", "D2", "D3", "D4"],
            "__pa_row__": [1, 2, 3, 4],
            "POZO PA": ["Full", "Fallback", "Ambiguous", "Missing"],
        }
    )
    inventory_df = pd.DataFrame(
        {
            "UMR ID": ["U1", "U1", "U2", "U3", "U4"],
            "Pozo DBU": ["D1", "D1", "D2", "D3", "D3"],
            "AdR": ["Full match", "Duplicate row", "Unique fallback", "Conflict A", "Conflict B"],
        }
    )
    pa_copy = pa_df.copy(deep=True)
    inventory_copy = inventory_df.copy(deep=True)

    result, diagnostics = prepare_pa_inventory_match(pa_df, inventory_df)

    assert len(result) == len(pa_df)
    assert result["Estado cruce"].tolist() == [
        "UMR ID + Pozo DBU",
        "Pozo DBU",
        "No encontrado",
        "No encontrado",
    ]
    assert "INV_CatRes_Nueva" not in result.columns
    assert result.loc[0, "INV_AdR"] in {"Full match", "Duplicate row"}
    assert result.loc[1, "INV_AdR"] == "Unique fallback"
    assert diagnostics == {
        "matched": 2,
        "unmatched": 2,
        "conflicts": 0,
        "pa_duplicates": 0,
    }
    assert_frame_equal(pa_df, pa_copy)
    assert_frame_equal(inventory_df, inventory_copy)


def test_prepare_pa_inventory_match_counts_duplicate_pa_dbus() -> None:
    pa_df = pd.DataFrame(
        {
            "__pa_comp__": ["U1||D1", "U2||D1"],
            "__pa_dbu__": ["D1", "D1"],
            "__pa_row__": [1, 2],
        }
    )
    inventory_df = pd.DataFrame(
        {
            "UMR ID": ["U1", "U2"],
            "Pozo DBU": ["D1", "D1"],
        }
    )

    _result, diagnostics = prepare_pa_inventory_match(pa_df, inventory_df)

    assert diagnostics["pa_duplicates"] == 2
    assert diagnostics["matched"] == 2


@pytest.mark.parametrize(
    "pa_df",
    [
        pytest.param(None, id="none"),
        pytest.param(pd.DataFrame(), id="empty-dataframe"),
    ],
)
def test_prepare_pa_inventory_match_preserves_empty_pa_return(
    pa_df: pd.DataFrame | None,
) -> None:
    result, diagnostics = prepare_pa_inventory_match(pa_df, pd.DataFrame())

    assert result.empty
    assert result.columns.tolist() == []
    assert diagnostics == {}


def test_prepare_pa_inventory_match_marks_empty_inventory() -> None:
    pa_df = pd.DataFrame(
        {
            "__pa_comp__": ["U1||D1", "U2||D1"],
            "__pa_dbu__": ["D1", "D1"],
            "__pa_row__": [1, 2],
        }
    )
    pa_copy = pa_df.copy(deep=True)

    result, diagnostics = prepare_pa_inventory_match(pa_df, None)

    assert result["Estado cruce"].tolist() == ["Inventario vacío", "Inventario vacío"]
    assert diagnostics == {
        "matched": 0,
        "unmatched": 2,
        "conflicts": 0,
        "pa_duplicates": 0,
    }
    assert_frame_equal(pa_df, pa_copy)
