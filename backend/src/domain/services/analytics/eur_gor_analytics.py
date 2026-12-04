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



class WellEurAndGorAnalyticsDomainService:
    """Cruza cada pozo del inventario con su curva Pozo Tipo y calcula EUR + subproductos y estadísticas."""

    @staticmethod
    def _stats_summary(values: List[float]) -> Dict[str, float]:
        if not values:
            return {"count": 0, "mean": 0.0, "median": 0.0, "min": 0.0, "max": 0.0, "sum": 0.0}
        return {
            "count": len(values),
            "mean": round(statistics.mean(values), 2),
            "median": round(statistics.median(values), 2),
            "min": round(min(values), 2),
            "max": round(max(values), 2),
            "sum": round(sum(values), 2),
        }

    @classmethod
    def compute_well_eur_and_gor_analytics(
        cls,
        wells: List[InventoryWellEntity],
        curves: List[TypeWellCurveEntity],
        escenario: str = "P50",
        marco: str = "SEC",
    ) -> Dict[str, Any]:
        visible = InventoryKpiDomainService.filter_out_ups(wells, marco)

        curve_by_file_pt: Dict[Tuple[str, str], TypeWellCurveEntity] = {}
        curve_by_pt: Dict[str, TypeWellCurveEntity] = {}
        for c in curves:
            curve_by_file_pt[(c.archivo_key, c.p_tipo_key)] = c
            if c.p_tipo_key not in curve_by_pt:
                curve_by_pt[c.p_tipo_key] = c

        well_eur_items = []
        oil_kbbl_by_fluid: Dict[str, List[float]] = defaultdict(list)
        gas_mm3_by_fluid: Dict[str, List[float]] = defaultdict(list)
        gor_by_poti: Dict[str, List[float]] = defaultdict(list)

        for w in visible:
            f_key = normalize_file_key(w.archivo_origen)
            pt_key = normalize_key(w.p_tipo)
            curve = curve_by_file_pt.get((f_key, pt_key)) or curve_by_pt.get(pt_key)

            if w.gor is not None and pt_key:
                gor_by_poti[w.p_tipo or pt_key].append(float(w.gor))

            if curve is None:
                continue

            totals = curve.compute_eur_totals(escenario)
            gas_mm3 = totals["eur_gas_mm3"]
            fasb_factor = curve.factor_fasb_bdp if curve.factor_fasb_bdp is not None else 1.0
            ngl_factor = curve.factor_ngl_bdp or 0.0
            gasol_factor = curve.factor_gasol_bdp or 0.0

            eur_fasb_mm3 = round(gas_mm3 * fasb_factor, 3)
            eur_ngl_m3 = round(gas_mm3 * ngl_factor, 2)
            eur_gasol_m3 = round(gas_mm3 * gasol_factor, 2)

            fl = "Gas" if "GAS" in (w.fluido_principal or "").upper() else "Oil"
            oil_kbbl_by_fluid[fl].append(totals["eur_oil_kbbl"])
            gas_mm3_by_fluid[fl].append(gas_mm3)

            well_eur_items.append({
                "pozo_dbu": w.pozo_dbu,
                "area": w.area,
                "fluido": fl,
                "nivel": w.nivel,
                "p_tipo": w.p_tipo,
                "gor": w.gor,
                "escenario": escenario,
                "eur_oil_km3": totals["eur_oil_km3"],
                "eur_oil_kbbl": totals["eur_oil_kbbl"],
                "eur_gas_mm3": gas_mm3,
                "eur_gas_kboe": totals["eur_gas_kboe"],
                "eur_fasb_mm3": eur_fasb_mm3,
                "eur_ngl_m3": eur_ngl_m3,
                "eur_gasol_m3": eur_gasol_m3,
            })

        eur_fluid_summary = {
            fl: {
                "eur_oil_kbbl": cls._stats_summary(oil_kbbl_by_fluid[fl]),
                "eur_gas_mm3": cls._stats_summary(gas_mm3_by_fluid[fl]),
            }
            for fl in sorted(set(oil_kbbl_by_fluid.keys()) | set(gas_mm3_by_fluid.keys()))
        }

        gor_poti_summary = [
            {"p_tipo": pt, **cls._stats_summary(vals)}
            for pt, vals in sorted(gor_by_poti.items())
        ]

        return {
            "escenario": escenario,
            "marco": marco,
            "matched_wells_with_curve": len(well_eur_items),
            "eur_by_fluid_analytics": eur_fluid_summary,
            "gor_by_poti_analytics": gor_poti_summary,
            "wells_eur": well_eur_items[:300],
        }
