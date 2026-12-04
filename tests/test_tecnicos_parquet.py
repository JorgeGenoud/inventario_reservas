from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from src.cache.tecnicos_parquet import (
    build_tecnicos_parquet_snapshot,
    get_tecnicos_parquet_snapshot_path,
    query_tecnicos_parquet_snapshot,
    resolve_tecnicos_backend,
)

SOURCE_DIGEST = "a" * 32


@pytest.fixture
def technical_dataframe() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "UMR ID": ["A 01", "B-02", "A 01"],
            "__tecnicos_umr_key__": ["A 01", "B-02", "A 01"],
            "FECHA": ["01/02/2024", "01/03/2024", "01/04/2024"],
            "Documento": ["DOC-1", "DOC-2", "DOC-3"],
            "Cat_Actual": ["P1", "P2", "P1"],
            "Primaria [Km3]": ["1.25", "2.5", "3.75"],
            "Condensado [Km3]": [0, 1, 2],
            "NGL [Km3]": [None, "4.5", "5.5"],
            "Gasolina [Km3]": [1, 2, 3],
            "Gas Libre [Mm3]": ["10", "20", "30"],
            "Gas Disuelto [Mm3]": [100, 200, 300],
            "Archivo Tecnico Origen": ["a.xlsx", "b.xlsx", "a.xlsx"],
            "Marco Tecnico": ["PRMS", "PRMS", "PRMS"],
            "Columna no requerida": ["x", "y", "z"],
        }
    )


def test_snapshot_query_filters_umr_and_preserves_source_order(
    tmp_path: Path,
    technical_dataframe: pd.DataFrame,
) -> None:
    snapshot_path = build_tecnicos_parquet_snapshot(
        technical_dataframe,
        tmp_path,
        "PRMS",
        SOURCE_DIGEST,
        chunk_size=2,
    )

    result = query_tecnicos_parquet_snapshot(
        snapshot_path,
        ["A 01"],
        "PRMS",
        SOURCE_DIGEST,
    )

    assert result["Documento"].tolist() == ["DOC-1", "DOC-3"]
    assert result["FECHA"].tolist() == [
        pd.Timestamp("2024-02-01"),
        pd.Timestamp("2024-04-01"),
    ]
    assert result["Primaria [Km3]"].tolist() == [1.25, 3.75]
    assert result["Gas Libre [Mm3]"].tolist() == [10.0, 30.0]
    assert "Columna no requerida" not in result.columns
    assert "__tecnicos_row_order__" not in result.columns


def test_snapshot_query_returns_empty_result_for_no_matching_umr(
    tmp_path: Path,
    technical_dataframe: pd.DataFrame,
) -> None:
    snapshot_path = build_tecnicos_parquet_snapshot(
        technical_dataframe,
        tmp_path,
        "PRMS",
        SOURCE_DIGEST,
    )

    result = query_tecnicos_parquet_snapshot(
        snapshot_path,
        [],
        "PRMS",
        SOURCE_DIGEST,
    )

    assert result.empty
    assert "__tecnicos_umr_key__" in result.columns


def test_snapshot_query_rejects_a_stale_source_digest(
    tmp_path: Path,
    technical_dataframe: pd.DataFrame,
) -> None:
    snapshot_path = build_tecnicos_parquet_snapshot(
        technical_dataframe,
        tmp_path,
        "PRMS",
        SOURCE_DIGEST,
    )

    with pytest.raises(ValueError, match="desactualizado"):
        query_tecnicos_parquet_snapshot(
            snapshot_path,
            ["A 01"],
            "PRMS",
            "b" * 32,
        )


def test_snapshot_query_reports_a_missing_snapshot(tmp_path: Path) -> None:
    snapshot_path = get_tecnicos_parquet_snapshot_path(
        tmp_path,
        "SEC",
        SOURCE_DIGEST,
    )

    with pytest.raises(FileNotFoundError, match="No existe el snapshot"):
        query_tecnicos_parquet_snapshot(
            snapshot_path,
            ["A 01"],
            "SEC",
            SOURCE_DIGEST,
        )


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        pytest.param(None, "pandas", id="default-is-pandas"),
        pytest.param(" PANDAS ", "pandas", id="normalizes-pandas"),
        pytest.param("DuckDB", "duckdb", id="normalizes-duckdb"),
    ],
)
def test_backend_configuration_is_normalized(
    value: str | None,
    expected: str,
) -> None:
    assert resolve_tecnicos_backend(value) == expected


def test_backend_configuration_rejects_unknown_values() -> None:
    with pytest.raises(ValueError, match="MAPEO_TECNICOS_BACKEND"):
        resolve_tecnicos_backend("sqlite")
