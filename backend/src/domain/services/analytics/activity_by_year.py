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



class ActivityByYearDomainService:
    """Calcula la Actividad por Año (Oil / Gas x Categoría) y los frames de animación temporal."""

    @classmethod
    def compute_activity_and_animation(
        cls,
        wells: List[InventoryWellEntity],
        marco: str = "SEC",
        category_mode: str = "NUEVA",
        include_existing_no_year: bool = True,
    ) -> Dict[str, Any]:
        visible = InventoryKpiDomainService.filter_out_ups(wells, marco)

        existing_no_year_pozos: Set[str] = set()
        by_year_fluid_cat: Dict[int, Dict[str, Dict[str, Set[str]]]] = defaultdict(
            lambda: defaultdict(lambda: defaultdict(set))
        )
        all_years: Set[int] = set()
        all_categories: Set[str] = set()

        for w in visible:
            dbu = normalize_key(w.pozo_dbu)
            if not dbu:
                continue
            fl = "Gas" if "GAS" in (w.fluido_principal or "").upper() else "Oil"
            cat = _clean_cat_token(w.active_category(marco, category_mode)) or "SIN_CAT"
            all_categories.add(cat)

            if w.anio is None or w.anio <= 0:
                existing_no_year_pozos.add(dbu)
            else:
                yr = int(w.anio)
                all_years.add(yr)
                by_year_fluid_cat[yr][fl][cat].add(dbu)

        sorted_years = sorted(all_years)
        sorted_cats = sorted(all_categories)

        annual_series = []
        cumulative_frames = []
        cum_pozos: Set[str] = set(existing_no_year_pozos) if include_existing_no_year else set()

        for yr in sorted_years:
            oil_map = {c: len(by_year_fluid_cat[yr]["Oil"][c]) for c in sorted_cats if by_year_fluid_cat[yr]["Oil"][c]}
            gas_map = {c: len(by_year_fluid_cat[yr]["Gas"][c]) for c in sorted_cats if by_year_fluid_cat[yr]["Gas"][c]}
            yr_pozos: Set[str] = set()
            for fl_dict in by_year_fluid_cat[yr].values():
                for c_set in fl_dict.values():
                    yr_pozos |= c_set

            cum_pozos |= yr_pozos
            annual_series.append({
                "anio": yr,
                "total_pozos_anio": len(yr_pozos),
                "oil_total": sum(oil_map.values()),
                "gas_total": sum(gas_map.values()),
                "oil_by_category": oil_map,
                "gas_by_category": gas_map,
            })
            cumulative_frames.append({
                "anio": yr,
                "pozos_del_anio": len(yr_pozos),
                "pozos_acumulados": len(cum_pozos),
            })

        return {
            "marco": marco,
            "include_existing_no_year": include_existing_no_year,
            "existing_no_year_wells_count": len(existing_no_year_pozos),
            "years": sorted_years,
            "annual_activity": annual_series,
            "cumulative_animation_frames": cumulative_frames,
        }


# ============================================================================
# PIEZA 3: SPATIAL GROUP CENTROIDS ENGINE (MEDIANA X_LP, Y_LP PARA ADR / ÁREA)
# ============================================================================
class SpatialGroupCentroidsDomainService:
    """Calcula la mediana espacial (X_LP, Y_LP) y conteo de pozos por AdR o Área para etiquetas grupales."""

    @staticmethod
    def compute_group_centroids(
        wells: List[InventoryWellEntity],
        group_by: str = "AdR",
        marco: str = "SEC",
    ) -> Dict[str, Any]:
        visible = InventoryKpiDomainService.filter_out_ups(wells, marco)
        mode_norm = (group_by or "AdR").strip().upper()

        groups_lp: Dict[str, List[Tuple[float, float]]] = defaultdict(list)
        groups_pozos: Dict[str, Set[str]] = defaultdict(set)
        groups_pads: Dict[str, Set[str]] = defaultdict(set)

        for w in visible:
            g_name = (w.area if mode_norm in ("AREA", "ÁREA") else w.adr) or ""
            g_name = g_name.strip()
            if not g_name:
                continue
            groups_lp[g_name].append((w.trajectory.lp_x, w.trajectory.lp_y))
            if w.pozo_dbu:
                groups_pozos[g_name].add(normalize_key(w.pozo_dbu))
            if w.pad:
                groups_pads[g_name].add(normalize_key(w.pad))

        centroids = []
        for g_name in sorted(groups_lp.keys()):
            pts = groups_lp[g_name]
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            centroids.append({
                "group_name": g_name,
                "group_type": "Area" if mode_norm in ("AREA", "ÁREA") else "AdR",
                "median_lp_x": round(statistics.median(xs), 2),
                "median_lp_y": round(statistics.median(ys), 2),
                "pozos_count": len(groups_pozos[g_name]),
                "pads_count": len(groups_pads[g_name]),
            })

        return {
            "group_by": group_by,
            "count": len(centroids),
            "centroids": centroids,
        }
