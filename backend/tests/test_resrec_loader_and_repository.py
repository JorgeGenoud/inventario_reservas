"""Pruebas unitarias de parseo, persistencia y agregación completa de 03-RES-REC."""
from __future__ import annotations

import sys
from pathlib import Path

import openpyxl
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from src.config.database import Base
from src.domain.services.polars_vector_engines import PolarsVectorizedCalculationService
from src.infrastructure.loaders.resrec_excel_loader import ExcelResRecLoaderAdapter
from src.infrastructure.persistence.models import DatasetReleaseModel
from src.infrastructure.persistence.sqlalchemy_repositories.resrec_repository import (
    SqlAlchemyResRecRepository,
)


def _create_sample_resrec_xlsx(path: Path) -> None:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Reservas y Recursos"
    ws.append(["Reservas y Recursos Current Run 20251028"])
    ws.append(["E6m3 Gas", "E6scf Gas"])
    ws.append([None])
    ws.append(
        [
            "PAIS",
            "Área de Reservas",
            "Nombre de Fluido",
            "Categoría Reservas",
            "Operador",
            "Participación",
            "Volumen Métrico Gross",
            "Volumen Métrico Neto",
            "Volumen Imperial Gross",
            "Volumen Imperial Neto",
            "Volumen BOE Gross",
            "Volumen BOE Neto",
            "Liquido Gas",
            "UMR ID",
            "Concesión",
        ]
    )
    ws.append(
        [
            "Argentina",
            "Loma Campana",
            "PetPrim",
            "CDEP",
            "YPF S.A.",
            0.5,
            1000.25,
            500.125,
            6290.5,
            3145.25,
            6290.5,
            3145.25,
            "L",
            "UMR-001",
            "CONC-LC",
        ]
    )
    ws.append(
        [
            "Argentina",
            "La Amarga Chica",
            "Gas Libre",
            "C1-P",
            "YPF S.A.",
            0.75,
            2400.5,
            1800.375,
            84770.0,
            63577.5,
            15095.0,
            11321.25,
            "G",
            "UMR-002",
            "CONC-LAC",
        ]
    )
    ws.append(
        [
            "Argentina",
            "Cañadón Perdido",
            "Gas Disuelto",
            "CND",
            "CAPEX",
            1.0,
            -12.5,
            -12.5,
            -441.4,
            -441.4,
            -78.6,
            -78.6,
            "G",
            "UMR-003",
            "CONC-CP",
        ]
    )
    wb.save(path)


def test_resrec_loader_repository_and_polars_roundtrip(tmp_path: Path) -> None:
    excel_path = tmp_path / "SEC_YPF_ResRec_Test.xlsx"
    _create_sample_resrec_xlsx(excel_path)

    loader = ExcelResRecLoaderAdapter()
    records = loader.load_resrec_balances(tmp_path, "SEC")
    assert len(records) == 3

    by_umr = {r.umr_id: r for r in records}
    assert by_umr["UMR-001"].adr == "Loma Campana"
    assert by_umr["UMR-001"].concesion == "CONC-LC"
    assert by_umr["UMR-001"].operador == "YPF S.A."
    assert by_umr["UMR-001"].participacion == 0.5
    assert by_umr["UMR-001"].resrec == "Res"
    assert by_umr["UMR-001"].vol_metrico_gross == 1000.25
    assert by_umr["UMR-001"].vol_metrico_net == 500.125
    assert by_umr["UMR-001"].vol_imperial_net == 3145.25
    assert by_umr["UMR-001"].vol_boe_net == 3145.25

    assert by_umr["UMR-002"].resrec == "Rec"
    assert by_umr["UMR-003"].vol_metrico_gross == -12.5
    assert by_umr["UMR-003"].vol_metrico_net == -12.5

    # Round-trip de persistencia en SQLite en memoria
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    with SessionLocal() as db:
        rel = DatasetReleaseModel(
            domain_code="RESREC",
            marco_code="SEC",
            ejercicio_anio=2025,
            quarter_code="Q3",
            revision_label="Test_RESREC",
            status_code="ACTIVE",
            sha256_manifest="a" * 64,
        )
        db.add(rel)
        db.commit()
        release_id = rel.release_id

    repo = SqlAlchemyResRecRepository(SessionLocal)
    inserted = repo.save_resrec_balances(release_id, records)
    assert inserted == 3

    loaded = repo.load_resrec_balances_for_releases("SEC", [release_id])
    assert len(loaded) == 3

    agg = PolarsVectorizedCalculationService.aggregate_resrec_vectorized(loaded)
    ambos = agg["scopes_data"]["Ambos"]
    assert ambos["metric_gross"]["PetPrim"] == 1000.25
    assert ambos["metric_net"]["PetPrim"] == 500.125
    assert ambos["metric_gross"]["Gas Libre"] == 2400.5
    assert ambos["metric_net"]["Gas Libre"] == 1800.375
    assert ambos["metric_gross"]["Gas Disuelto"] == -12.5
    assert ambos["boe_net"]["Gas Libre"] == 11321.25
    assert agg["scopes_data"]["Res"]["metric_gross"]["PetPrim"] == 1000.25
    assert agg["scopes_data"]["Rec"]["metric_gross"]["Gas Libre"] == 2400.5
    assert set(agg["operadores"]) == {"CAPEX", "YPF S.A."}
