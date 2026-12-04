import warnings

import pandas as pd

from src.loaders.inventario_loader import (
    _normalize_dataframe,
    build_view_dataframe,
    load_inventory_data,
)


def _write_inventory_workbook(path, inventory: pd.DataFrame) -> None:
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        inventory.to_excel(
            writer,
            sheet_name="Inventario-Crono",
            index=False,
            startrow=1,
        )


def test_load_inventory_data_normalizes_and_drops_incomplete_wells(tmp_path) -> None:
    workbook = tmp_path / "Inventario.xlsx"
    inventory = pd.DataFrame(
        {
            "Pozo DBU": ["W-1", "W-2"],
            "Pad": ["PAD-1", "PAD-2"],
            "Nivel": ["BerrS", "COC"],
            "Zona": ["N", "S"],
            "CatRes_Previa": ["C1", "C2"],
            "CatRes_Nueva": ["C2", "C3"],
            "CatRes_PRMS_Previa": ["P1", "P2"],
            "CatRes_PRMS_Nueva": ["P2", "P3"],
            "Año": [2024, 2025],
            "Coord_E-O_Boca": [100.0, 200.0],
            "Coord_N-S_Boca": [300.0, 400.0],
            "Coord_E-O_LP": [110.0, 210.0],
            "Coord_N-S_LP": [310.0, None],
            "Coord_E-O_EP": [120.0, 220.0],
            "Coord_N-S_EP": [320.0, 420.0],
        }
    )
    _write_inventory_workbook(workbook, inventory)

    wells, polygons = load_inventory_data(workbook)

    assert wells["Pozo DBU"].tolist() == ["W-1"]
    assert wells.loc[0, "CambioDetalle"] == "C1 > C2"
    assert bool(wells.loc[0, "CambioFlag"])
    assert polygons.empty
    assert polygons.columns.tolist() == ["X", "Y"]


def test_build_view_dataframe_uses_selected_reserves_framework() -> None:
    wells = pd.DataFrame(
        {
            "CatRes_Previa": ["SEC-old"],
            "CatRes_Nueva": ["SEC-new"],
            "CatRes_PRMS_Previa": ["PRMS-old"],
            "CatRes_PRMS_Nueva": ["PRMS-new"],
            "Nivel": ["BerrS"],
            "Pad": ["PAD-1"],
            "Pozo DBU": ["W-1"],
        }
    )

    sec_view = build_view_dataframe(wells, "NUEVA", "CAT_RES", "POZO", "SEC")
    prms_view = build_view_dataframe(wells, "PREVIA", "CAT_RES", "PAD", "PRMS")

    assert sec_view.loc[0, "Categoria_Activa"] == "SEC-new"
    assert sec_view.loc[0, "TextoEtiqueta"] == "W-1"
    assert prms_view.loc[0, "Categoria_Activa"] == "PRMS-old"
    assert prms_view.loc[0, "TextoEtiqueta"] == "PAD-1"


def test_concession_date_fallback_preserves_datetime_dtype_without_warning() -> None:
    inventory = pd.DataFrame(
        {
            "Pozo DBU": ["W-1"],
            "Pad": ["PAD-1"],
            "Nivel": ["BerrS"],
            "Zona": ["N"],
            "CatRes_Previa": ["C1"],
            "CatRes_Nueva": ["C2"],
            "Año": [2024],
            "Coord_E-O_Boca": [100.0],
            "Coord_N-S_Boca": [200.0],
            "Coord_E-O_LP": [110.0],
            "Coord_N-S_LP": [210.0],
            "Coord_E-O_EP": [120.0],
            "Coord_N-S_EP": [220.0],
            "Fin de Concesión": [None],
        }
    )

    with warnings.catch_warnings(record=True) as captured:
        warnings.simplefilter("always", FutureWarning)
        normalized = _normalize_dataframe(
            inventory,
            source_file="fixture.xlsx",
            fin_concesion_value=pd.Timestamp("2030-12-31"),
        )

    future_warnings = [
        warning
        for warning in captured
        if issubclass(warning.category, FutureWarning)
    ]
    assert not future_warnings
    assert normalized.loc[0, "Fin de Concesión"] == pd.Timestamp("2030-12-31")
