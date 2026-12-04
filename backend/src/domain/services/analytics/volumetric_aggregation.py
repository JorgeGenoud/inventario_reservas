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



class VolumetricAggregationDomainService:
    """Agrupa y pivotea los maestros 03-RES-REC y 02-Agrupa Pozos (Volúmenes Técnicos)."""

    @staticmethod
    def aggregate_resrec(
        records: List[ResRecVolumeRecord],
        active_umr_ids: Optional[Set[str]] = None,
    ) -> Dict[str, Any]:
        filtered = [
            r for r in records
            if not active_umr_ids or normalize_key(r.umr_id) in active_umr_ids
        ]
        if not filtered:
            filtered = records

        by_cat: Dict[str, Dict[str, float]] = defaultdict(lambda: {"oil_mmbbl": 0.0, "gas_bcf": 0.0, "boe_mmboe": 0.0, "rows": 0})
        by_umr: Dict[str, Dict[str, float]] = defaultdict(lambda: {"oil_mmbbl": 0.0, "gas_bcf": 0.0, "boe_mmboe": 0.0, "rows": 0})

        for r in filtered:
            cat = r.categoria or "N/D"
            by_cat[cat]["oil_mmbbl"] += r.volumen_oil_mmbbl
            by_cat[cat]["gas_bcf"] += r.volumen_gas_bcf
            by_cat[cat]["boe_mmboe"] += r.volumen_boe_mmboe
            by_cat[cat]["rows"] += 1

            by_umr[r.umr_id]["oil_mmbbl"] += r.volumen_oil_mmbbl
            by_umr[r.umr_id]["gas_bcf"] += r.volumen_gas_bcf
            by_umr[r.umr_id]["boe_mmboe"] += r.volumen_boe_mmboe
            by_umr[r.umr_id]["rows"] += 1

        cat_table = [
            {
                "categoria": cat,
                "registros": int(vals["rows"]),
                "oil_mmbbl": round(vals["oil_mmbbl"], 3),
                "gas_bcf": round(vals["gas_bcf"], 3),
                "boe_mmboe": round(vals["boe_mmboe"], 3),
            }
            for cat, vals in sorted(by_cat.items())
        ]
        umr_table = [
            {
                "umr_id": umr,
                "registros": int(vals["rows"]),
                "oil_mmbbl": round(vals["oil_mmbbl"], 3),
                "gas_bcf": round(vals["gas_bcf"], 3),
                "boe_mmboe": round(vals["boe_mmboe"], 3),
            }
            for umr, vals in sorted(by_umr.items())
        ]

        return {
            "total_records_aggregated": len(filtered),
            "by_categoria": cat_table,
            "by_umr_id": umr_table[:100],
        }

    @staticmethod
    def aggregate_tecnicos(
        records: List[TechnicalVolumeRecord],
        active_umr_ids: Optional[Set[str]] = None,
    ) -> Dict[str, Any]:
        filtered = [
            r for r in records
            if not active_umr_ids or normalize_key(r.umr_id) in active_umr_ids
        ]
        if not filtered:
            filtered = records

        by_year_cat: Dict[Tuple[int, str], Dict[str, float]] = defaultdict(
            lambda: {"oil_m3_d": 0.0, "gas_km3_d": 0.0, "rows": 0}
        )
        by_umr: Dict[str, Dict[str, float]] = defaultdict(
            lambda: {"oil_m3_d": 0.0, "gas_km3_d": 0.0, "rows": 0}
        )

        for r in filtered:
            key = (r.anio, r.categoria or "N/D")
            by_year_cat[key]["oil_m3_d"] += r.oil_m3_d
            by_year_cat[key]["gas_km3_d"] += r.gas_km3_d
            by_year_cat[key]["rows"] += 1

            by_umr[r.umr_id]["oil_m3_d"] += r.oil_m3_d
            by_umr[r.umr_id]["gas_km3_d"] += r.gas_km3_d
            by_umr[r.umr_id]["rows"] += 1

        annual_profile = [
            {
                "anio": yr,
                "categoria": cat,
                "registros": int(vals["rows"]),
                "oil_m3_d": round(vals["oil_m3_d"], 2),
                "gas_km3_d": round(vals["gas_km3_d"], 2),
            }
            for (yr, cat), vals in sorted(by_year_cat.items())
        ]
        umr_summary = [
            {
                "umr_id": umr,
                "registros": int(vals["rows"]),
                "oil_m3_d": round(vals["oil_m3_d"], 2),
                "gas_km3_d": round(vals["gas_km3_d"], 2),
            }
            for umr, vals in sorted(by_umr.items())
        ]

        return {
            "total_records_aggregated": len(filtered),
            "annual_profile_by_category": annual_profile[:200],
            "by_umr_id": umr_summary[:100],
        }
