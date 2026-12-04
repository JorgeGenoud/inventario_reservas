"""Pure Domain Calculation Engines (The 5 Analytical Engines from app.py).

Applies SOLID principles and Design Patterns:
1. QaqcAuditDomainService (Specification + Composite Rule Pattern) -> 7 QA/QC rules.
2. ClassificationSummaryDomainService (Strategy Pattern: SEC vs PRMS) -> 1P/2P/3P & 1C/2C/3C cumulative summaries.
3. LegendAndCategoryBalanceDomainService (Matrix Pivot Builder Pattern) -> Simple/Double-entry legends & Previa x Nueva migration matrix.
4. WellEurAndGorAnalyticsDomainService (Domain Enrichment & Statistical Aggregator) -> Well-level EUR, Fasb/NGL/Gasol by-products & GOR PoTi analytics.
5. VolumetricAggregationDomainService (Aggregator Pattern) -> RES-REC & Volúmenes TÉCNICOS pivot tables by Category, UMR ID and Year.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from collections import Counter, defaultdict
import math
import statistics
from typing import Any, Dict, List, Optional, Set, Tuple

from src.domain.entities.masters import (
    InventoryWellEntity,
    ResRecVolumeRecord,
    TechnicalVolumeRecord,
    TypeWellCurveEntity,
)
from src.domain.ports.validation_ports import IQaqcEnginePort
from src.domain.services.join_engines import (
    CANONICAL_NIVEL_MAP,
    InventoryKpiDomainService,
    normalize_file_key,
    normalize_key,
)


def _clean_cat_token(cat: Optional[str]) -> str:
    """Extrae el código de categoría limpio (ej. 'Oil | PND' -> 'PND')."""
    if not cat:
        return ""
    raw = str(cat).strip().upper()
    if "|" in raw:
        raw = raw.split("|")[-1].strip()
    return raw



class QaqcAuditDomainService:
    """Facade Pattern: Delega en el puerto IQaqcEnginePort (por defecto PolarsQaqcAuditEngine)

    garantizando backward compatibility con la firma original del endpoint.
    """

    def __init__(self, engine: Optional[IQaqcEnginePort] = None) -> None:
        if engine is None:
            from src.domain.services.qaqc_domain_service import PolarsQaqcAuditEngine
            engine = PolarsQaqcAuditEngine()
        self._polars_engine: IQaqcEnginePort = engine

    def run_full_audit(
        self,
        wells: List[InventoryWellEntity],
        marco: str = "SEC",
        type_wells: Optional[List[TypeWellCurveEntity]] = None,
    ) -> Dict[str, Any]:
        if not wells:
            return {
                "marco": marco,
                "total_wells_evaluated": 0,
                "total_anomalies_detected": 0,
                "unique_anomalous_wells_count": 0,
                "completeness_pct": 100.0,
                "rules": [],
            }

        from src.domain.services.polars_vector_engines import PolarsDomainConverter
        df_polars = PolarsDomainConverter.wells_to_polars(
            wells,
            marco=marco,
            category_mode="NUEVA",
            type_wells=type_wells,
        )
        audit_summary = self._polars_engine.audit_inventory(df_polars)

        # Mapeo a la estructura legacy esperada por el frontend
        rules_output = [
            {
                "rule": "Distancia Boca vs Landing Point (> 1000m)",
                "anomaly_count": len(audit_summary.boca_lp_dist_anomalies),
                "items": [a.__dict__ for a in audit_summary.boca_lp_dist_anomalies],
            },
            {
                "rule": "Desviación Norte-Sur Y (> 4000m)",
                "anomaly_count": len(audit_summary.coords_y_anomalies),
                "items": [a.__dict__ for a in audit_summary.coords_y_anomalies],
            },
            {
                "rule": "Desviación Este-Oeste X (> 300m)",
                "anomaly_count": len(audit_summary.coords_x_anomalies),
                "items": [a.__dict__ for a in audit_summary.coords_x_anomalies],
            },
            {
                "rule": "Outliers de Producción EUR (> P99 o < P1)",
                "anomaly_count": len(audit_summary.eur_outlier_anomalies),
                "items": [a.__dict__ for a in audit_summary.eur_outlier_anomalies],
            },
            {
                "rule": "Pozos duplicados por coordenadas espaciales (<= 10m)",
                "anomaly_count": audit_summary.duplicate_groups_count,
                "items": [],
            },
            {
                "rule": "Completitud de campos críticos y ceros",
                "anomaly_count": len(audit_summary.null_and_zero_anomalies),
                "items": [a.__dict__ for a in audit_summary.null_and_zero_anomalies],
            },
        ]

        total_anomalies = sum(r["anomaly_count"] for r in rules_output)
        total_wells = len(wells)
        null_count = len(audit_summary.null_and_zero_anomalies)
        completeness_pct = round(100.0 * (1.0 - (null_count / max(1, total_wells * 6))), 2)

        return {
            "marco": marco,
            "total_wells_evaluated": total_wells,
            "total_anomalies_detected": total_anomalies,
            "unique_anomalous_wells_count": audit_summary.anomalous_wells_count,
            "completeness_pct": max(0.0, min(100.0, completeness_pct)),
            "rules": rules_output,
        }
