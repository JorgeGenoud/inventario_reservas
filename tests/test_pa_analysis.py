import pandas as pd
import pytest
from pandas.testing import assert_frame_equal

from src.pa.analysis import build_pa_universe


@pytest.fixture
def matched_pa_rows() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "__pa_dbu__": ["D1", "D1", "D2", "", ""],
            "POZO PA": [
                "Well 1",
                "Well 1",
                "Well 2",
                "Unmatched Well",
                "",
            ],
            "FECHA_PEM_PA": pd.to_datetime(
                ["2025-01-15", "2024-01-15", "2025-06-01", "2026-01-01", None]
            ),
            "Año PEM": pd.Series([2025, 2024, 2025, 2026, pd.NA], dtype="Int64"),
            "Estado cruce": [
                "UMR ID + Pozo DBU",
                "UMR ID + Pozo DBU",
                "Pozo DBU",
                "No encontrado",
                "No encontrado",
            ],
            "INV_Pozo DBU": [" d1 ", "D1", "D2", pd.NA, pd.NA],
            "INV_CatRes_Nueva": ["Probables", "Probadas", "UPS", "", ""],
            "INV_CatRes_PRMS_Nueva": ["2P", "1P", "UPS", "", ""],
            "INV_Fluido Principal": ["Oil", "Oil", "Gas", "Oil", "Oil"],
            "INV_Nivel": ["N1", "N1", pd.NA, pd.NA, pd.NA],
        }
    )


@pytest.mark.parametrize(
    ("marco", "expected_category"),
    [
        pytest.param("SEC", "Probadas", id="sec"),
        pytest.param("PRMS", "1P", id="prms"),
    ],
)
def test_build_pa_universe_preserves_deduplication_and_missing_match_rules(
    matched_pa_rows: pd.DataFrame,
    marco: str,
    expected_category: str,
) -> None:
    info = {"loaded": True, "message": "OK", "rows": len(matched_pa_rows)}
    pa_copy = matched_pa_rows.copy(deep=True)

    unique, rows, returned_info, stats = build_pa_universe(
        matched_pa_rows,
        info,
        marco,
    )

    assert returned_info == info
    assert stats == {"rows": 4, "duplicates": 1, "not_found": 1}
    assert unique["__dbu_key__"].tolist() == [
        "D1",
        "D2",
        "SIN_CRUCE::UNMATCHED WELL",
    ]
    d1 = unique.loc[unique["__dbu_key__"].eq("D1")].iloc[0]
    assert d1["FECHA_PEM_PA"] == pd.Timestamp("2024-01-15")
    assert d1["Categoría"] == expected_category
    assert d1["Serie categoría"] == f"Oil | {expected_category}"

    ups = unique.loc[unique["__dbu_key__"].eq("D2")].iloc[0]
    assert ups["Es UPS"]
    assert not ups["Con categoría"]

    unmatched = unique.loc[
        unique["__dbu_key__"].eq("SIN_CRUCE::UNMATCHED WELL")
    ].iloc[0]
    assert not unmatched["En inventario"]
    assert unmatched["Categoría"] == "Sin categoría"
    assert unmatched["Fluido"] == "Sin dato"
    assert unmatched["Serie categoría"] == "Sin categoría"
    assert rows["En inventario"].tolist() == [True, True, True, False]
    assert_frame_equal(matched_pa_rows, pa_copy)


def test_build_pa_universe_filters_years_before_deduplicating(
    matched_pa_rows: pd.DataFrame,
) -> None:
    unique, rows, _info, stats = build_pa_universe(
        matched_pa_rows,
        {"loaded": True},
        "SEC",
        years=[2025],
    )

    assert unique["__dbu_key__"].tolist() == ["D1", "D2"]
    assert unique.loc[unique["__dbu_key__"].eq("D1"), "Categoría"].item() == "Probables"
    assert len(rows) == 2
    assert stats == {"rows": 2, "duplicates": 0, "not_found": 0}


@pytest.mark.parametrize(
    "pa_view",
    [
        pytest.param(None, id="none"),
        pytest.param(pd.DataFrame(), id="empty-dataframe"),
    ],
)
def test_build_pa_universe_returns_empty_results_without_changing_info(
    pa_view: pd.DataFrame | None,
) -> None:
    info = {"loaded": False, "message": "No se encontró el archivo."}

    unique, rows, returned_info, stats = build_pa_universe(pa_view, info, "SEC")

    assert unique.empty
    assert rows.empty
    assert returned_info == info
    assert stats == {"rows": 0, "duplicates": 0, "not_found": 0}
