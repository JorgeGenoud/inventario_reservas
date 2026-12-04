import pandas as pd

from src.plots.gun_barrel_plot import (
    DEFAULT_GUN_LANDING_ORDER,
    build_band_map,
    build_gun_barrel_figure,
)


def test_build_band_map_preserves_default_landing_bands() -> None:
    assert build_band_map(DEFAULT_GUN_LANDING_ORDER) == {
        "BerrS": 15,
        "COC": 45,
        "COC_2": 75,
        "OS1": 105,
    }


def test_build_gun_barrel_figure_renders_filtered_well() -> None:
    wells = pd.DataFrame(
        {
            "Nivel": ["BerrS", "OTHER"],
            "Coord_E-O_LP": [100.0, 200.0],
            "Pad": ["PAD-1", "PAD-2"],
            "Pozo DBU": ["W-1", "W-2"],
            "Categoria_Activa": ["C1", "C2"],
            "Zona": ["N", "S"],
            "Año": [2024, 2025],
            "CambioDetalle": ["C1 > C2", "C2 > C3"],
            "CambioFlag": [True, False],
        }
    )

    figure = build_gun_barrel_figure(
        wells,
        ["BerrS"],
        color_mode="LANDING",
        label_mode="PAD",
    )

    assert len(figure.data) == 2
    assert list(figure.data[0].x) == [100.0]
    assert list(figure.data[0].y) == [15]
    assert list(figure.data[1].x) == [100.0]


def test_build_gun_barrel_figure_explains_empty_selection() -> None:
    empty_wells = pd.DataFrame(
        columns=[
            "Nivel",
            "Coord_E-O_LP",
            "Pad",
            "Pozo DBU",
            "Categoria_Activa",
            "Zona",
            "Año",
            "CambioDetalle",
            "CambioFlag",
        ]
    )

    figure = build_gun_barrel_figure(empty_wells, ["BerrS"])

    assert len(figure.data) == 0
    assert "Sin datos para Gun Barrel" in figure.layout.annotations[0].text
