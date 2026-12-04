import pandas as pd
import pytest
from pandas.testing import assert_frame_equal

from src.visualization.category_balance import (
    build_all_categories_balance,
    build_category_position_detail,
    build_category_waterfall_figure,
    category_balance_columns,
    prepare_category_transition_data,
)


@pytest.fixture
def transition_frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "CatRes_Previa": ["CND", "CND", "PRO", "PRO"],
            "CatRes_Nueva": ["CND", "PRO", "CND", "PRO"],
            "Area": ["A", "A", "B", "B"],
            "AdR": ["R1", "R1", "R2", "R2"],
            "Nivel": ["N1", "N2", "N1", "N2"],
            "Pad": ["P1", "P2", "P3", "P4"],
            "Pozo DBU": ["W1", "W2", "W3", "W4"],
            "P Tipo": ["T1", "T2", "T3", "T4"],
            "Archivo_Origen": ["source.xlsx"] * 4,
        }
    )


@pytest.mark.parametrize(
    ("classification_mode", "expected"),
    [
        pytest.param(
            "SEC",
            ("CatRes_Previa", "CatRes_Nueva", "SEC"),
            id="sec-columns",
        ),
        pytest.param(
            "PRMS",
            ("CatRes_PRMS_Previa", "CatRes_PRMS_Nueva", "PRMS"),
            id="prms-columns",
        ),
        pytest.param(
            "unknown",
            ("CatRes_Previa", "CatRes_Nueva", "SEC"),
            id="default-to-sec",
        ),
    ],
)
def test_category_balance_columns_select_framework(
    classification_mode: str,
    expected: tuple[str, str, str],
) -> None:
    assert category_balance_columns(classification_mode) == expected


def test_prepare_category_transition_data_preserves_source_and_tracks_positions(
    transition_frame: pd.DataFrame,
) -> None:
    source_copy = transition_frame.copy(deep=True)

    work, previous, current, framework, error = prepare_category_transition_data(
        transition_frame,
        "SEC",
    )

    assert error is None
    assert (previous, current, framework) == (
        "CatRes_Previa",
        "CatRes_Nueva",
        "SEC",
    )
    assert work["__prev__"].tolist() == ["CND", "CND", "PRO", "PRO"]
    assert work["__new__"].tolist() == ["CND", "PRO", "CND", "PRO"]
    assert work["__position_id__"].tolist() == [0, 1, 2, 3]
    assert_frame_equal(transition_frame, source_copy)


def test_prepare_category_transition_data_reports_empty_and_missing_sources() -> None:
    empty_work, previous, current, framework, error = (
        prepare_category_transition_data(pd.DataFrame(), "PRMS")
    )

    assert empty_work.empty
    assert (previous, current, framework) == (
        "CatRes_PRMS_Previa",
        "CatRes_PRMS_Nueva",
        "PRMS",
    )
    assert error == "Sin datos en la selección actual."

    missing_work, _, _, _, missing_error = prepare_category_transition_data(
        pd.DataFrame({"CatRes_Previa": ["CND"]}),
        "SEC",
    )

    assert missing_work.empty
    assert missing_error == "Faltan columnas requeridas: CatRes_Nueva."


def test_all_categories_balance_reconciles_entries_and_exits(
    transition_frame: pd.DataFrame,
) -> None:
    work, _, _, _, error = prepare_category_transition_data(
        transition_frame,
        "SEC",
    )

    assert error is None
    balance = build_all_categories_balance(work).set_index("Categoría")
    cnd = balance.loc["CND"]

    assert cnd["Total previo"] == 2
    assert cnd["Entradas"] == 1
    assert cnd["Salidas"] == 1
    assert cnd["Sin cambio"] == 1
    assert cnd["Total nuevo"] == 2
    assert cnd["Variación neta"] == 0
    assert cnd["% entradas"] == pytest.approx(50.0)
    assert cnd["% salidas"] == pytest.approx(-50.0)
    assert cnd["Control"] == "OK"
    assert (balance["Total previo"] + balance["Entradas"] - balance["Salidas"]).equals(
        balance["Total nuevo"]
    )


def test_category_position_detail_groups_entries_and_exits(
    transition_frame: pd.DataFrame,
) -> None:
    work, _, _, _, error = prepare_category_transition_data(
        transition_frame,
        "SEC",
    )
    assert error is None

    detail, by_level, by_well = build_category_position_detail(
        work,
        "CND",
        total_prev=2,
    )

    assert detail["Movimiento"].tolist() == ["Entrada", "Salida"]
    assert detail["Aporte"].tolist() == [1, -1]
    assert detail["% aporte"].tolist() == [50.0, -50.0]
    assert len(by_level) == 2
    assert len(by_well) == 2
    assert set(by_level["Nivel"]) == {"N1", "N2"}
    assert by_well["Pozos"].tolist() == [1, 1]


def test_category_waterfall_figure_reports_summary_and_movements(
    transition_frame: pd.DataFrame,
) -> None:
    work, _, _, _, error = prepare_category_transition_data(
        transition_frame,
        "SEC",
    )
    assert error is None

    figure, summary, movements = build_category_waterfall_figure(
        work,
        "CND",
        "SEC",
    )

    assert figure is not None
    assert summary == {
        "total_prev": 2,
        "entries": 1,
        "exits": 1,
        "unchanged": 1,
        "total_new": 2,
        "net": 0,
        "net_pct": 0.0,
        "control_ok": True,
    }
    assert list(figure.data[0].x) == [
        "CND previo",
        "PRO → CND",
        "CND → PRO",
        "CND nuevo",
    ]
    assert list(figure.data[0].y) == [2, 1, -1, 2]
    assert movements["Movimiento"].tolist() == ["Entrada", "Salida"]
    assert movements["% sobre total previo"].tolist() == [50.0, -50.0]


def test_category_waterfall_figure_returns_empty_result_without_data() -> None:
    figure, summary, movements = build_category_waterfall_figure(
        pd.DataFrame(),
        "CND",
        "SEC",
    )

    assert figure is None
    assert summary == {}
    assert movements.empty
