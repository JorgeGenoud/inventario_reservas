"""Pruebas unitarias de parseo y persistencia real de curvas PozosTipo (01-Inventarios)."""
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
from src.infrastructure.loaders.agrupa_pozos_excel_loader import ExcelAgrupaPozosLoaderAdapter
from src.infrastructure.persistence.models import DatasetReleaseModel
from src.infrastructure.persistence.sqlalchemy_repositories.type_well_repository import (
    SqlAlchemyTypeWellRepository,
)


def _create_listas_pozos_only_xlsx(path: Path) -> None:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Listas_Pozos x Mov"
    ws.append(["Básica"])
    ws.append(["LAJEX1CDEP", "OK"])
    ws.append(["LAJE10HCDEP", "OK"])
    wb.save(path)


def _create_real_pozos_tipo_xlsx(path: Path) -> None:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "PozosTipo"
    # Fila 1: tabla P_Tipo_list (cols A..E) + nombre de curva en col J (índice 9)
    ws.cell(row=1, column=1, value="P_Tipo_list")
    ws.cell(row=1, column=2, value="INCR P50 P90")
    ws.cell(row=1, column=3, value="FASB BDP")
    ws.cell(row=1, column=4, value="NGL BDP")
    ws.cell(row=1, column=5, value="GASOL BDP")
    ws.cell(row=1, column=10, value="PT_LOMA_3000")

    # Fila 2: parámetros de PT_LOMA_3000 + Arps Qi/Qmax
    ws.cell(row=2, column=1, value="PT_LOMA_3000")
    ws.cell(row=2, column=2, value=0.25)
    ws.cell(row=2, column=3, value=0.95)
    ws.cell(row=2, column=4, value=0.05)
    ws.cell(row=2, column=5, value=0.02)
    ws.cell(row=2, column=10, value="Qi/Qmáx")
    ws.cell(row=2, column=11, value=120.5)

    # Fila 4: cabecera de serie mensual (col I = Mes, col J = Gas, col K = Oil)
    ws.cell(row=4, column=9, value="Mes")
    ws.cell(row=4, column=10, value="Gas km3/d")
    ws.cell(row=4, column=11, value="Oil m3/d")

    for mes in range(1, 13):
        ws.cell(row=4 + mes, column=9, value=mes)
        ws.cell(row=4 + mes, column=10, value=50.0 / mes)
        ws.cell(row=4 + mes, column=11, value=120.0 / mes)

    wb.save(path)


def test_listas_pozos_sheet_never_generates_fake_zero_curves(tmp_path: Path) -> None:
    f = tmp_path / "Plantilla_agrupa_pozos_Q3_26.xlsx"
    _create_listas_pozos_only_xlsx(f)

    loader = ExcelAgrupaPozosLoaderAdapter()
    curves = loader.load_type_well_curves(f)
    assert curves == []


def test_pozos_tipo_real_sheet_and_repository_roundtrip(tmp_path: Path) -> None:
    staged = tmp_path / "staged_uuid_Inventario_LC_Q3_26.xlsx"
    _create_real_pozos_tipo_xlsx(staged)

    loader = ExcelAgrupaPozosLoaderAdapter()
    curves = loader.load_type_well_curves(staged)
    assert len(curves) == 1
    c = curves[0]
    assert c.p_tipo == "PT_LOMA_3000"
    assert c.incr_p50_p90 == 0.25
    assert c.factor_fasb_bdp == 0.95
    assert len(c.points) == 12
    assert c.compute_eur_totals("P50")["eur_oil_kbbl"] > 0
    assert c.compute_eur_totals("P50")["eur_gas_mm3"] > 0

    # Round-trip SQLite preservando el nombre original del archivo (sin prefijo staged_)
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    with SessionLocal() as db:
        rel = DatasetReleaseModel(
            domain_code="POZOS_TIPO",
            marco_code="AMBOS",
            ejercicio_anio=2026,
            quarter_code="Q3",
            revision_label="Test_PT",
            status_code="ACTIVE",
            sha256_manifest="b" * 64,
        )
        db.add(rel)
        db.commit()
        release_id = rel.release_id

    repo = SqlAlchemyTypeWellRepository(SessionLocal)
    saved = repo.save_type_well_curves(release_id, curves, nombre_archivo="Inventario_LC_Q3_26.xlsm")
    assert saved == 1

    loaded = repo.load_type_well_curves_for_releases([release_id])
    assert len(loaded) == 1
    assert loaded[0].archivo == "INVENTARIO_LC_Q3_26.XLSM"
    assert loaded[0].p_tipo == "PT_LOMA_3000"
    assert loaded[0].incr_p50_p90 == 0.25
    assert len(loaded[0].points) == 12
    assert loaded[0].compute_eur_totals("P50")["eur_oil_kbbl"] > 0
