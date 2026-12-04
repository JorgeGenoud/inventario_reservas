"""Pruebas unitarias y de integración para QA/QC Nivel 2 (Área 2 · REM-P0-03).

Valida:
  - Proyección de `eur_oil` y `eur_gas` en `PolarsDomainConverter.wells_to_polars()`.
  - Detección de outliers de EUR tanto `> P99` (`HIGH_P99`) como `< P1` (`LOW_P1`).
  - Inyección de reglas `Sequence[IQaqcSpecification]` en `PolarsQaqcAuditEngine`.
  - Inyección de `IQaqcEnginePort` en `QaqcAuditDomainService`.
  - Endpoint `GET /api/v1/validation/qaqc/audit` devuelve HTTP 200 sin `AttributeError`.
"""
from __future__ import annotations

from typing import List
from unittest.mock import MagicMock, patch

import polars as pl
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.interfaces.http import validation_router
from src.domain.entities.masters import (
    AgrupaPozosCurvaTipo,
    AgrupaPozosMesCurva,
    InventarioPozo,
    InventarioTrayectoriaPozo,
)
from src.domain.entities.validation_results import (
    QaqcAnomalyItem,
    QaqcAuditSummary,
    ValidationSeverity,
)
from src.domain.services.calculation_engines import QaqcAuditDomainService
from src.domain.services.polars_vector_engines import PolarsDomainConverter
from src.domain.services.qaqc_domain_service import PolarsQaqcAuditEngine


def _make_well(idx: int, p_tipo: str = "PT_BASE", cat_sec_nueva: str = "PND") -> InventarioPozo:
    base_x = 2500000.0 + idx * 50.0
    base_y = 5750000.0 + idx * 50.0
    return InventarioPozo(
        pozo_dbu=f"POZO_{idx:03d}",
        trajectory=InventarioTrayectoriaPozo(
            boca_x=base_x,
            boca_y=base_y,
            lp_x=base_x + 100.0,
            lp_y=base_y + 100.0,
            ep_x=base_x + 120.0,
            ep_y=base_y + 1600.0,
        ),
        pad=f"PAD_{idx // 4}",
        nivel="La Cocina",
        area="Loma Campana",
        fluido_principal="Oil",
        cat_sec_nueva=cat_sec_nueva,
        p_tipo=p_tipo,
        archivo_origen="INV_LC.xlsx",
    )


def _make_curve(p_tipo: str, oil_m3_d: float, gas_km3_d: float, archivo: str = "INV_LC.xlsx") -> AgrupaPozosCurvaTipo:
    return AgrupaPozosCurvaTipo(
        archivo=archivo,
        p_tipo=p_tipo,
        points=[AgrupaPozosMesCurva(periodo=m, oil_m3_d=oil_m3_d, gas_km3_d=gas_km3_d) for m in range(1, 13)],
    )


def test_wells_to_polars_projects_eur_from_type_wells():
    wells = [_make_well(1, p_tipo="PT_A"), _make_well(2, p_tipo="PT_SIN_CURVA")]
    curves = [_make_curve("PT_A", oil_m3_d=100.0, gas_km3_d=20.0)]

    df = PolarsDomainConverter.wells_to_polars(wells, marco="SEC", category_mode="NUEVA", type_wells=curves)

    assert "eur_oil" in df.columns
    assert "eur_gas" in df.columns
    assert df.schema["eur_oil"] == pl.Float64
    assert df.schema["eur_gas"] == pl.Float64

    row_a = df.filter(pl.col("pozo_dbu") == "POZO_001").to_dicts()[0]
    row_b = df.filter(pl.col("pozo_dbu") == "POZO_002").to_dicts()[0]
    assert row_a["eur_oil"] is not None and row_a["eur_oil"] > 0
    assert row_a["eur_gas"] is not None and row_a["eur_gas"] > 0
    assert row_b["eur_oil"] is None
    assert row_b["eur_gas"] is None


def test_polars_qaqc_detects_both_p99_and_p1_eur_outliers():
    rows = []
    for i in range(120):
        base_x = 2500000.0 + i * 50.0
        base_y = 5750000.0 + i * 50.0
        eur_oil = 150.0 + (i % 10)
        eur_gas = 60.0 + (i % 10)
        if i == 0:
            eur_oil = 5000.0  # > P99
        elif i == 1:
            eur_oil = 1.0  # < P1
        elif i == 2:
            eur_gas = 2000.0  # > P99
        elif i == 3:
            eur_gas = 0.5  # < P1
        rows.append({
            "pozo_dbu": f"POZO_{i:03d}",
            "pad": f"PAD_{i // 4}",
            "area": "Loma Campana",
            "fluido": "Oil",
            "nivel": "La Cocina",
            "cat_nueva": "PND",
            "archivo_origen": "INV_LC.xlsx",
            "boca_x": base_x,
            "boca_y": base_y,
            "lp_x": base_x + 100.0,
            "lp_y": base_y + 100.0,
            "ep_x": base_x + 120.0,
            "ep_y": base_y + 1600.0,
            "eur_oil": eur_oil,
            "eur_gas": eur_gas,
        })

    df = pl.DataFrame(rows)
    engine = PolarsQaqcAuditEngine()
    summary = engine.audit_inventory(df)

    codes_by_well = {(a.pozo_dbu, a.rule_code) for a in summary.eur_outlier_anomalies}
    assert ("POZO_000", "QAQC_EUR_OIL_HIGH_P99") in codes_by_well
    assert ("POZO_001", "QAQC_EUR_OIL_LOW_P1") in codes_by_well
    assert ("POZO_002", "QAQC_EUR_GAS_HIGH_P99") in codes_by_well
    assert ("POZO_003", "QAQC_EUR_GAS_LOW_P1") in codes_by_well
    assert {"POZO_000", "POZO_001", "POZO_002", "POZO_003"}.issubset(set(summary.anomalous_well_ids))


def test_polars_qaqc_accepts_injected_specifications():
    class _CustomSpec:
        @property
        def rule_code(self) -> str:
            return "QAQC_GEOM_DX"

        def evaluate_polars(self, df: pl.DataFrame) -> List[QaqcAnomalyItem]:
            return [
                QaqcAnomalyItem(
                    pozo_dbu="POZO_CUSTOM",
                    pad="PAD_1",
                    area="LC",
                    fluido_principal="Oil",
                    categoria_nueva="PND",
                    rule_code=self.rule_code,
                    descripcion="Custom injected rule hit",
                    severidad=ValidationSeverity.MEDIO,
                    variable_evaluada="Custom",
                    valor_observado=999.0,
                )
            ]

    df = PolarsDomainConverter.wells_to_polars([_make_well(1)])
    engine = PolarsQaqcAuditEngine(rules=[_CustomSpec()])
    summary = engine.audit_inventory(df)
    assert len(summary.coords_x_anomalies) == 1
    assert summary.coords_x_anomalies[0].pozo_dbu == "POZO_CUSTOM"


def test_qaqc_domain_service_accepts_injected_engine_port():
    fake_engine = MagicMock()
    fake_engine.audit_inventory.return_value = QaqcAuditSummary(
        total_wells_evaluated=1,
        anomalous_wells_count=0,
        anomalous_well_ids=[],
    )
    svc = QaqcAuditDomainService(engine=fake_engine)
    result = svc.run_full_audit([_make_well(1)], marco="SEC")
    assert result["total_wells_evaluated"] == 1
    fake_engine.audit_inventory.assert_called_once()


def test_get_qaqc_audit_endpoint_returns_200():
    wells = [_make_well(i, p_tipo=f"PT_{i % 3}") for i in range(15)]
    curves = [
        _make_curve("PT_0", oil_m3_d=100.0, gas_km3_d=20.0),
        _make_curve("PT_1", oil_m3_d=110.0, gas_km3_d=22.0),
        _make_curve("PT_2", oil_m3_d=120.0, gas_km3_d=24.0),
    ]
    fake_container = MagicMock()
    fake_container.load_enriched_inventory.return_value = wells
    fake_container.load_type_wells.return_value = curves

    test_app = FastAPI()
    test_app.include_router(validation_router.router, prefix="/api/v1")

    with patch.object(validation_router, "get_container", return_value=fake_container):
        client = TestClient(test_app)
        resp = client.get("/api/v1/validation/qaqc/audit?marco=SEC&category_mode=NUEVA")

    assert resp.status_code == 200
    payload = resp.json()
    assert payload["total_wells_evaluated"] == 15
    assert "anomalies" in payload
    assert "eur_outliers" in payload["anomalies"]
    assert "duplicate_groups_count" in payload
    fake_container.load_enriched_inventory.assert_called_once()
    fake_container.load_type_wells.assert_called_once()
