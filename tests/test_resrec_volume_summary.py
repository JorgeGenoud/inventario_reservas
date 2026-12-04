import pandas as pd
import pytest
from pandas.testing import assert_frame_equal

from src.resrec.volume_summary import (
    build_resrec_volume_summary,
    find_resrec_column,
    normalize_resrec_group,
)


@pytest.fixture
def valid_resrec_rows() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Área de Reservas": ["Norte", "Norte", "Norte", "Sur", "Sur"],
            "ResRec": ["RES", "Reservas", "Recursos", "RES", "RES"],
            "Cat. RES": ["Probadas", "Probadas", "Probables", "S/C", "S/C"],
            "Fluido": ["Oil", "Oil", "Gas", "Gas", "Oil"],
            "BOE Gross": [2.0, 3.0, 7.0, 0.005, 0.004],
        }
    )


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        pytest.param("RESERVAS", "Res", id="reserva"),
        pytest.param("RECURSOS", "Rec", id="recurso"),
        pytest.param("Otro", "Otro", id="other"),
    ],
)
def test_normalize_resrec_group(value: str, expected: str) -> None:
    assert normalize_resrec_group(value) == expected


def test_find_resrec_column_matches_accents_and_punctuation() -> None:
    dataframe = pd.DataFrame({"Código de Fluido": [10194]})

    assert find_resrec_column(dataframe, ["Codigo de Fluido"]) == "Código de Fluido"


def test_find_resrec_column_returns_none_for_empty_dataframe() -> None:
    assert find_resrec_column(pd.DataFrame(), ["Fluido"]) is None


def test_build_summary_aggregates_normalizes_filters_and_preserves_input(
    valid_resrec_rows: pd.DataFrame,
) -> None:
    original = valid_resrec_rows.copy(deep=True)

    grouped, info = build_resrec_volume_summary(valid_resrec_rows, "BOE Gross")

    expected = pd.DataFrame(
        [
            {
                "__adr__": "Norte",
                "__resrec__": "Rec",
                "__cat__": "Probables",
                "__product__": "Gas",
                "__volume__": 7.0,
            },
            {
                "__adr__": "Norte",
                "__resrec__": "Res",
                "__cat__": "Probadas",
                "__product__": "Oil",
                "__volume__": 5.0,
            },
            {
                "__adr__": "Sur",
                "__resrec__": "Res",
                "__cat__": "S/C",
                "__product__": "Gas",
                "__volume__": 0.005,
            },
        ]
    )

    assert_frame_equal(grouped, expected)
    assert info == {
        "error": None,
        "warning": None,
        "adr_col": "Área de Reservas",
        "resrec_col": "ResRec",
        "cat_col": "Cat. RES",
        "product_col": "Fluido",
        "volume_col": "BOE Gross",
    }
    assert_frame_equal(valid_resrec_rows, original)


def test_build_summary_warns_when_category_values_are_generic() -> None:
    dataframe = pd.DataFrame(
        {
            "Área de Reservas": ["Norte"],
            "ResRec": ["RES"],
            "Cat. RES": ["S/C"],
            "Fluido": ["Oil"],
            "BOE Gross": [10.0],
        }
    )

    _grouped, info = build_resrec_volume_summary(dataframe, "BOE Gross")

    assert info["warning"] == (
        "La columna detectada como categoría fue 'Cat. RES', "
        "pero sus valores parecen genéricos. Revisar si existe otra columna "
        "tipo 'Cat. RES' o 'Categoría RES'."
    )


@pytest.mark.parametrize(
    ("dataframe", "volume_column", "expected_error"),
    [
        pytest.param(
            None,
            "BOE Gross",
            "Sin datos RES-REC para resumir.",
            id="none-input",
        ),
        pytest.param(
            pd.DataFrame(),
            "BOE Gross",
            "Sin datos RES-REC para resumir.",
            id="empty-input",
        ),
        pytest.param(
            pd.DataFrame(
                {
                    "Área de Reservas": ["Norte"],
                    "ResRec": ["RES"],
                    "Cat. RES": ["Probadas"],
                    "BOE Gross": [1.0],
                }
            ),
            "BOE Gross",
            "No se encontró una columna de producto/fluido. Columnas esperadas: "
            "Código de Fluido, Fluido, Producto o similar.",
            id="missing-product",
        ),
        pytest.param(
            pd.DataFrame(
                {
                    "Área de Reservas": ["Norte"],
                    "ResRec": ["RES"],
                    "Cat. RES": ["Probadas"],
                    "Fluido": ["Oil"],
                    "BOE Gross": [1.0],
                }
            ),
            "BOE Net",
            "No existe la columna de volumen seleccionada: BOE Net",
            id="missing-volume",
        ),
        pytest.param(
            pd.DataFrame(
                {
                    "ResRec": ["RES"],
                    "Cat. RES": ["Probadas"],
                    "Fluido": ["Oil"],
                    "BOE Gross": [1.0],
                }
            ),
            "BOE Gross",
            "No se encontró columna de AdR / Área para agrupar.",
            id="missing-area",
        ),
        pytest.param(
            pd.DataFrame(
                {
                    "Área de Reservas": ["Norte"],
                    "Cat. RES": ["Probadas"],
                    "Fluido": ["Oil"],
                    "BOE Gross": [1.0],
                }
            ),
            "BOE Gross",
            "No se encontró columna ResRec.",
            id="missing-resrec",
        ),
        pytest.param(
            pd.DataFrame(
                {
                    "Área de Reservas": ["Norte"],
                    "ResRec": ["RES"],
                    "Fluido": ["Oil"],
                    "BOE Gross": [1.0],
                }
            ),
            "BOE Gross",
            "No se encontró columna de categoría RES. Columnas esperadas: "
            "Cat. RES, Categoría RES, CatRes, Tipo_res o similar.",
            id="missing-category",
        ),
    ],
)
def test_build_summary_returns_diagnostic_for_invalid_input(
    dataframe: pd.DataFrame | None,
    volume_column: str,
    expected_error: str,
) -> None:
    grouped, info = build_resrec_volume_summary(dataframe, volume_column)

    assert grouped.empty
    assert info == {"error": expected_error}
