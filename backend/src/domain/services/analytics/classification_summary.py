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



class ClassificationSummaryDomainService:
    """Implementa _render_classification_summary de app.py (L21400-L21636)."""

    PROVED_DEVELOPED = {"PD", "CDEP", "PDNP", "PDP"}
    PROVED_UNDEVELOPED = {"PND", "CND", "PUD"}
    PROBABLE = {"PRO", "PROB"}
    POSSIBLE = {"POS", "POSS"}
    CONTINGENT_1C = {"C1", "C1-P", "C1_P", "1C", "C1DP-S"}
    CONTINGENT_2C = {"C2", "C2-P", "C2_P", "2C"}
    CONTINGENT_3C = {"C3", "C3-P", "C3_P", "3C"}
    PROSPECTIVE_U1 = {"U1"}
    PROSPECTIVE_U2 = {"U2"}
    PROSPECTIVE_U3 = {"U3"}
    OUTSIDE_PROJECT = {"C1-SD", "C2-SD", "C3-SD"}

    @staticmethod
    def _normalize_fluid(raw_fluid: Optional[str]) -> str:
        f = (raw_fluid or "").strip().upper()
        if "GAS" in f:
            return "Gas"
        return "Oil"

    @classmethod
    def _count_unique_pozos(
        cls,
        wells: List[InventoryWellEntity],
        target_cats: Set[str],
        marco: str,
        category_mode: str,
        fluid_filter: Optional[str] = None,
    ) -> int:
        pozos: Set[str] = set()
        for w in wells:
            if fluid_filter and cls._normalize_fluid(w.fluido_principal) != fluid_filter:
                continue
            cat = _clean_cat_token(w.active_category(marco, category_mode))
            if cat in target_cats:
                pozos.add(normalize_key(w.pozo_dbu))
        return len(pozos)

    @classmethod
    def compute_summary(
        cls,
        wells: List[InventoryWellEntity],
        marco: str = "SEC",
        category_mode: str = "NUEVA",
        include_proved_developed: bool = True,
    ) -> Dict[str, Any]:
        marco_norm = (marco or "SEC").strip().upper()
        visible = InventoryKpiDomainService.filter_out_ups(wells, marco_norm)

        p_dev = cls.PROVED_DEVELOPED if include_proved_developed else set()
        p_total = p_dev | cls.PROVED_UNDEVELOPED
        c_1p = p_total
        c_2p = c_1p | cls.PROBABLE
        c_3p = c_2p | cls.POSSIBLE

        def build_rows(groups: List[Tuple[str, Set[str]]]) -> List[Dict[str, Any]]:
            rows = []
            for label, cat_set in groups:
                rows.append({
                    "categoria": label,
                    "total": cls._count_unique_pozos(visible, cat_set, marco_norm, category_mode),
                    "oil": cls._count_unique_pozos(visible, cat_set, marco_norm, category_mode, "Oil"),
                    "gas": cls._count_unique_pozos(visible, cat_set, marco_norm, category_mode, "Gas"),
                })
            return rows

        reserves_detail = build_rows([
            ("Probadas Desarrolladas (PD)", p_dev),
            ("Probadas No Desarrolladas (PND)", cls.PROVED_UNDEVELOPED),
            ("Probadas Totales", p_total),
            ("Probables (PRO)", cls.PROBABLE),
            ("Posibles (POS)", cls.POSSIBLE),
        ])
        reserves_cumulative = build_rows([
            ("1P", c_1p),
            ("2P", c_2p),
            ("3P", c_3p),
        ])

        classified = set(c_3p)
        prms_blocks: Dict[str, Any] = {}
        if marco_norm == "PRMS":
            c12 = cls.CONTINGENT_1C | cls.CONTINGENT_2C
            c123 = c12 | cls.CONTINGENT_3C
            prms_blocks = {
                "contingent_detail": build_rows([
                    ("C1-P", cls.CONTINGENT_1C),
                    ("C2-P", cls.CONTINGENT_2C),
                    ("C3-P", cls.CONTINGENT_3C),
                ]),
                "contingent_cumulative": build_rows([
                    ("1C", cls.CONTINGENT_1C),
                    ("2C", c12),
                    ("3C", c123),
                ]),
                "prospective": build_rows([
                    ("U1", cls.PROSPECTIVE_U1),
                    ("U2", cls.PROSPECTIVE_U2),
                    ("U3", cls.PROSPECTIVE_U3),
                ]),
                "outside_project": build_rows([
                    ("Fuera de Proyecto (SD)", cls.OUTSIDE_PROJECT),
                ]),
            }
            classified |= c123 | cls.PROSPECTIVE_U1 | cls.PROSPECTIVE_U2 | cls.PROSPECTIVE_U3 | cls.OUTSIDE_PROJECT

        unclassified_counter: Counter[str] = Counter()
        for w in visible:
            cat = _clean_cat_token(w.active_category(marco_norm, category_mode))
            if cat and cat not in classified:
                unclassified_counter[cat] += 1

        return {
            "marco": marco_norm,
            "category_mode": category_mode,
            "include_proved_developed": include_proved_developed,
            "reserves_detail": reserves_detail,
            "reserves_cumulative": reserves_cumulative,
            "prms_resources": prms_blocks,
            "unclassified_categories": [
                {"categoria": k, "count": v} for k, v in unclassified_counter.most_common()
            ],
        }
