import pandas as pd
import pytest
from pandas.testing import assert_frame_equal

from src.plots.map_plot import DEFAULT_CATEGORY_COLORS
from src.visualization import classifications
from src.visualization.classifications import (
    CAT_RES_COLORS_GAS,
    CAT_RES_COLORS_OIL,
    CAT_RES_ORDER,
    ENHANCED_FALLBACK_COLORS,
    NIVEL_ORDER_GUN_BARREL,
    _aplicar_equivalencia_nivel,
    _build_cat_res_fluid_key_series,
    _cat_res_activity_sort_token,
    _cat_res_sort_token,
    _get_cat_res_color_ref,
    _nivel_color,
    _nivel_display,
    _nivel_order,
    _norm_fluido_principal_for_color,
)


def test_category_order_tokens_preserve_category_and_fluid_order() -> None:
    values = ["CDEP", "Gas | PD", "PD", "Oil | PD"]

    assert sorted(values, key=_cat_res_sort_token) == [
        "Oil | PD",
        "PD",
        "Gas | PD",
        "CDEP",
    ]
    assert sorted(values, key=_cat_res_activity_sort_token) == [
        "Oil | PD",
        "Gas | PD",
        "PD",
        "CDEP",
    ]
    assert CAT_RES_ORDER[0] == "PD"


def test_category_color_keys_normalize_fluid_and_blank_category() -> None:
    frame = pd.DataFrame(
        {
            "Fluido Principal": ["gas natural", "petróleo", None],
            "Categoría": ["PD", "PND", None],
        }
    )

    result = _build_cat_res_fluid_key_series(frame, "Categoría")

    assert result.tolist() == ["Gas | PD", "Oil | PND", "Oil | (vacío)"]
    assert _norm_fluido_principal_for_color("Gas asociado") == "Gas"
    assert _norm_fluido_principal_for_color("Petróleo") == "Oil"
    assert _norm_fluido_principal_for_color(None) == "Oil"


def test_category_color_reference_keeps_oil_and_gas_palettes() -> None:
    color_ref = _get_cat_res_color_ref(
        ["Oil | PD", "Gas | PD", "Oil | desconocida", "PD"]
    )

    assert color_ref["Oil | PD"] == CAT_RES_COLORS_OIL["PD"]
    assert color_ref["Gas | PD"] == CAT_RES_COLORS_GAS["PD"]
    assert color_ref["Oil | desconocida"] == "#A5A5A5"
    assert color_ref["PD"] == CAT_RES_COLORS_OIL["PD"]
    assert DEFAULT_CATEGORY_COLORS["Gas | PD"] == CAT_RES_COLORS_GAS["PD"]


def test_well_level_aliases_keep_display_color_and_order() -> None:
    assert _nivel_display(" 2da-cocina ") == "2DACOCINA"
    assert _nivel_display("Berrias sup") == "BERR SUP"
    assert _nivel_display("unknown level ") == "unknown level"
    assert _nivel_display(pd.NA) == ""
    assert _nivel_color("2da-cocina") == "#FF00FF"
    assert _nivel_order("Cocina") == 19
    assert _nivel_order("unknown level") == 999999


def test_initialize_classification_palettes_updates_plot_defaults(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fallback_colors: list[str] = []
    category_colors: dict[str, str] = {}
    landing_colors: dict[str, str] = {}
    gun_barrel_order: list[str] = []
    landing_color_base = classifications.LANDING_COLORS_BASE.copy()

    monkeypatch.setattr(classifications, "FALLBACK_COLORS", fallback_colors)
    monkeypatch.setattr(classifications, "DEFAULT_CATEGORY_COLORS", category_colors)
    monkeypatch.setattr(classifications, "DEFAULT_LANDING_COLORS", landing_colors)
    monkeypatch.setattr(
        classifications,
        "DEFAULT_GUN_LANDING_ORDER",
        gun_barrel_order,
    )
    monkeypatch.setattr(
        classifications,
        "LANDING_COLORS_BASE",
        landing_color_base,
    )
    monkeypatch.setattr(
        classifications,
        "LANDING_COLORS",
        landing_color_base.copy(),
    )

    classifications.initialize_classification_palettes()

    assert fallback_colors == ENHANCED_FALLBACK_COLORS
    assert category_colors["Gas | PD"] == CAT_RES_COLORS_GAS["PD"]
    assert landing_colors["COCINA"] == "#B5E6A2"
    assert gun_barrel_order == NIVEL_ORDER_GUN_BARREL


def test_applying_well_level_equivalences_preserves_source_and_adds_canonical_values() -> None:
    source = pd.DataFrame(
        {
            "Nivel": ["Berrias sup", " unknown "],
            "Pozo DBU": ["W-1", "W-2"],
        }
    )

    result = _aplicar_equivalencia_nivel(source)

    assert_frame_equal(
        source,
        pd.DataFrame(
            {
                "Nivel": ["Berrias sup", " unknown "],
                "Pozo DBU": ["W-1", "W-2"],
            }
        ),
    )
    assert result["Nivel_Original"].tolist() == ["Berrias sup", " unknown "]
    assert result["Nivel"].tolist() == ["BERR SUP", "unknown"]
    assert result["Nivel_Orden"].tolist() == [2, 999999]
