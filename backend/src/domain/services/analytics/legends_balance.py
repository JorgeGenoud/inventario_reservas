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



class LegendAndCategoryBalanceDomainService:
    """Construye leyendas Simple, Doble Entrada (Año x Color por) y Balance Previa x Nueva."""

    @staticmethod
    def _resolve_color_group(w: InventoryWellEntity, color_mode: str, marco: str, category_mode: str) -> str:
        mode = (color_mode or "CAT_RES").strip().upper()
        if mode == "CAT_RES":
            return _clean_cat_token(w.active_category(marco, category_mode)) or "(Sin categoría)"
        if mode == "LANDING":
            return w.nivel or "(Sin nivel)"
        if mode == "AREA":
            return w.area or "(Sin área)"
        if mode == "POTI":
            return w.p_tipo or "(Sin Pozo Tipo)"
        if mode == "AÑO":
            return str(w.anio) if w.anio is not None else "(Sin año)"
        return _clean_cat_token(w.active_category(marco, category_mode)) or "(Sin dato)"

    @classmethod
    def build_legends_and_balance(
        cls,
        wells: List[InventoryWellEntity],
        color_mode: str = "CAT_RES",
        marco: str = "SEC",
        category_mode: str = "NUEVA",
    ) -> Dict[str, Any]:
        visible = InventoryKpiDomainService.filter_out_ups(wells, marco)

        # 1. Leyenda Simple (agrupada por Fluido y total)
        simple_counts: Dict[str, Set[str]] = defaultdict(set)
        by_fluid_counts: Dict[str, Dict[str, Set[str]]] = defaultdict(lambda: defaultdict(set))
        # 2. Leyenda Doble Entrada (Año x GrupoColor)
        double_entry: Dict[str, Dict[str, Set[str]]] = defaultdict(lambda: defaultdict(set))
        all_groups: Set[str] = set()

        for w in visible:
            dbu = normalize_key(w.pozo_dbu)
            if not dbu:
                continue
            grp = cls._resolve_color_group(w, color_mode, marco, category_mode)
            fl = "Gas" if "GAS" in (w.fluido_principal or "").upper() else "Oil"
            yr = str(w.anio) if w.anio is not None else "Sin año"

            all_groups.add(grp)
            simple_counts[grp].add(dbu)
            by_fluid_counts[fl][grp].add(dbu)
            double_entry[yr][grp].add(dbu)

        sorted_groups = sorted(all_groups)
        simple_rows = [{"grupo": g, "pozos": len(simple_counts[g])} for g in sorted_groups]
        fluid_blocks = {
            fl: [{"grupo": g, "pozos": len(by_fluid_counts[fl][g])} for g in sorted(by_fluid_counts[fl].keys())]
            for fl in sorted(by_fluid_counts.keys())
        }

        double_entry_rows = []
        for yr in sorted(double_entry.keys()):
            row_dict: Dict[str, Any] = {"anio": yr}
            row_pozos: Set[str] = set()
            for g in sorted_groups:
                cnt = len(double_entry[yr][g])
                row_dict[g] = cnt
                row_pozos |= double_entry[yr][g]
            row_dict["Total"] = len(row_pozos)
            double_entry_rows.append(row_dict)

        # 3. Matriz de Balance de Cambios (Previa -> Nueva)
        transitions: Counter[Tuple[str, str]] = Counter()
        changed_wells = 0
        for w in wells:
            prev_c = _clean_cat_token(w.active_category(marco, "PREVIA")) or "(vacío)"
            new_c = _clean_cat_token(w.active_category(marco, "NUEVA")) or "(vacío)"
            transitions[(prev_c, new_c)] += 1
            if prev_c != new_c:
                changed_wells += 1

        migration_rows = [
            {
                "categoria_previa": k[0],
                "categoria_nueva": k[1],
                "es_cambio": k[0] != k[1],
                "pozos": count,
            }
            for k, count in transitions.most_common()
        ]

        return {
            "color_mode": color_mode,
            "marco": marco,
            "simple_legend": simple_rows,
            "fluid_legend": fluid_blocks,
            "double_entry_columns": ["anio"] + sorted_groups + ["Total"],
            "double_entry_rows": double_entry_rows,
            "category_balance": {
                "total_records": len(wells),
                "changed_records": changed_wells,
                "unchanged_records": len(wells) - changed_wells,
                "transitions": migration_rows,
            },
        }
