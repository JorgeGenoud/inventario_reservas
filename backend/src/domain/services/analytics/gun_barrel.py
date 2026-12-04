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



class GunBarrelDomainService:
    """Reproduce fielmente el Gun Barrel de app.py (líneas 25064-25796) y gun_barrel_plot.py:
    - Equivalencias t_Nivel (Nivel_Orden y Color_Hexa oficial; Cocina abajo, Berriasiano arriba).
    - Selección espacial manual (Caja/Lazo) o por Línea Guía ('Línea vertical X' / 'Línea horizontal Y') con tolerancia [m].
    - Resolución automática del eje horizontal ('Este-Oeste / X' vs 'Norte-Sur / Y').
    - Cálculo de coordenadas proyectadas (gun_x, gun_y), bandas sombreadas y espaciamiento horizontal entre vecinos.
    """

    NIVEL_ORDER_META: Dict[str, Tuple[int, str]] = {
        "2DACOCINA": (1, "#FF00FF"),
        "BERR SUP": (2, "#7030A0"),
        "BERR INF": (3, "#8C5A00"),
        "BERRIAS": (4, "#7030A0"),
        "BERRIASIANO": (4, "#92D050"),
        "OSUP3": (5, "#B4C7E7"),
        "OSUP2": (6, "#B4C7E7"),
        "OSUP1": (7, "#B4C7E7"),
        "OSUP": (8, "#B4C7E7"),
        "ORGÁNICO SUPERIOR": (8, "#FFD966"),
        "ORGANICO SUPERIOR": (8, "#FFD966"),
        "OMED1": (9, "#FFFF99"),
        "OMED": (10, "#FFFF99"),
        "ORGÁNICO MEDIO": (10, "#9DC3E6"),
        "ORGANICO MEDIO": (10, "#9DC3E6"),
        "OINF": (11, "#FF7C80"),
        "ORGÁNICO INFERIOR": (11, "#A9D18E"),
        "ORGANICO INFERIOR": (11, "#A9D18E"),
        "OINF B": (12, "#B4C7E7"),
        "OSUP A": (13, "#FF7C80"),
        "OMED A": (14, "#FF7C80"),
        "OINF A": (15, "#FF7C80"),
        "COCINA3": (16, "#B5E6A2"),
        "COCINA2": (17, "#B5E6A2"),
        "COCINA1": (18, "#B5E6A2"),
        "COCINA": (19, "#F4B183"),
    }

    @classmethod
    def _nivel_meta(cls, nivel_val: Optional[str]) -> Tuple[int, str]:
        if not nivel_val:
            return (999, "#A5A5A5")
        key = str(nivel_val).strip().upper()
        if key in cls.NIVEL_ORDER_META:
            return cls.NIVEL_ORDER_META[key]
        for k, v in cls.NIVEL_ORDER_META.items():
            if k in key or key in k:
                return v
        return (999, "#A5A5A5")

    @staticmethod
    def _ref_xy_for_well(w: InventoryWellEntity, geometry_mode: str) -> Tuple[float, float]:
        g = (geometry_mode or "Todo completo").strip().upper()
        if "BOCA" in g:
            return (w.trajectory.boca_x, w.trajectory.boca_y)
        return (w.trajectory.lp_x, w.trajectory.lp_y)

    @classmethod
    def _resolve_gun_axis_mode(
        cls,
        selected_subset: List[InventoryWellEntity],
        axis_mode_ui: str,
        guide_mode: str,
        geometry_mode: str,
        has_manual_selection: bool,
    ) -> str:
        mode = (axis_mode_ui or "Automático simple").strip()
        if mode in ("Este-Oeste / X fijo", "Este-Oeste / X"):
            return "Este-Oeste / X"
        if mode in ("Norte-Sur / Y fijo", "Norte-Sur / Y"):
            return "Norte-Sur / Y"
        if guide_mode == "Línea vertical X":
            return "Norte-Sur / Y"
        if guide_mode == "Línea horizontal Y":
            return "Este-Oeste / X"
        if not has_manual_selection or len(selected_subset) < 2:
            return "Este-Oeste / X"
        xs = [cls._ref_xy_for_well(w, geometry_mode)[0] for w in selected_subset]
        ys = [cls._ref_xy_for_well(w, geometry_mode)[1] for w in selected_subset]
        x_span = max(xs) - min(xs)
        y_span = max(ys) - min(ys)
        if y_span > max(x_span * 1.25, 250.0):
            return "Norte-Sur / Y"
        return "Este-Oeste / X"

    @classmethod
    def compute_gun_barrel(
        cls,
        wells: List[InventoryWellEntity],
        marco: str = "SEC",
        category_mode: str = "NUEVA",
        geometry_mode: str = "Todo completo",
        guide_mode: str = "Ninguna",
        axis_mode: str = "Automático simple",
        line_value: Optional[float] = None,
        tolerance_m: float = 250.0,
        selected_wells: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        visible = InventoryKpiDomainService.filter_out_ups(wells, marco)
        if not visible:
            return {
                "kpis": {
                    "pozos_gun_barrel": 0,
                    "pads": 0,
                    "landings": 0,
                    "eje_efectivo": "Este-Oeste / X",
                    "espaciamiento_mediano_m": 0.0,
                },
                "guide_info": {
                    "guide_mode": guide_mode,
                    "line_value": line_value,
                    "tolerance_m": tolerance_m,
                    "fallback_to_all": False,
                },
                "bands": [],
                "wells": [],
            }

        has_manual = bool(selected_wells)
        manual_keys = {normalize_key(p) for p in (selected_wells or []) if normalize_key(p)}

        ref_xs = [cls._ref_xy_for_well(w, geometry_mode)[0] for w in visible]
        ref_ys = [cls._ref_xy_for_well(w, geometry_mode)[1] for w in visible]
        effective_line_val = line_value
        tol = max(0.0, float(tolerance_m or 250.0))

        if has_manual:
            gun_subset = [w for w in visible if normalize_key(w.pozo_dbu) in manual_keys]
        elif guide_mode == "Línea vertical X":
            if effective_line_val is None:
                effective_line_val = round(statistics.median(ref_xs), 1)
            gun_subset = [
                w for w in visible
                if abs(cls._ref_xy_for_well(w, geometry_mode)[0] - float(effective_line_val)) <= tol
            ]
        elif guide_mode == "Línea horizontal Y":
            if effective_line_val is None:
                effective_line_val = round(statistics.median(ref_ys), 1)
            gun_subset = [
                w for w in visible
                if abs(cls._ref_xy_for_well(w, geometry_mode)[1] - float(effective_line_val)) <= tol
            ]
        else:
            gun_subset = list(visible)

        fallback_to_all = False
        if not gun_subset and visible:
            gun_subset = list(visible)
            fallback_to_all = True

        axis_effective = cls._resolve_gun_axis_mode(
            gun_subset, axis_mode, guide_mode, geometry_mode, has_manual
        )
        use_north_south = axis_effective == "Norte-Sur / Y"

        # Ordenar niveles por Nivel_Orden descendente (Cocina abajo, Berriasiano arriba)
        unique_niveles = sorted(
            {w.nivel or "Sin Nivel" for w in gun_subset},
            key=lambda n: (-cls._nivel_meta(n)[0], str(n)),
        )
        band_map: Dict[str, Tuple[int, float, str]] = {}
        for idx, niv in enumerate(unique_niveles, start=1):
            gun_y = float(idx * 15 + 15 * (idx - 1))
            _, col_hex = cls._nivel_meta(niv)
            band_map[niv] = (idx - 1, gun_y, col_hex)

        bands_payload = [
            {
                "band_index": band_map[niv][0],
                "nivel": niv,
                "gun_y": band_map[niv][1],
                "color_hexa": band_map[niv][2],
                "nivel_orden": cls._nivel_meta(niv)[0],
            }
            for niv in unique_niveles
        ]

        # Agrupar por nivel para calcular espaciamiento horizontal entre pozos vecinos
        by_nivel_coords: Dict[str, List[Tuple[float, str]]] = defaultdict(list)
        for w in gun_subset:
            niv = w.nivel or "Sin Nivel"
            gx = w.trajectory.lp_y if use_north_south else w.trajectory.lp_x
            by_nivel_coords[niv].append((gx, normalize_key(w.pozo_dbu)))

        neighbor_spacing: Dict[Tuple[str, str], float] = {}
        all_spacings: List[float] = []
        for niv, pts in by_nivel_coords.items():
            pts_sorted = sorted(pts, key=lambda item: item[0])
            for i, (coord_val, dbu_k) in enumerate(pts_sorted):
                dists = []
                if i > 0:
                    dists.append(abs(coord_val - pts_sorted[i - 1][0]))
                if i + 1 < len(pts_sorted):
                    dists.append(abs(pts_sorted[i + 1][0] - coord_val))
                if dists:
                    min_d = round(min(dists), 1)
                    neighbor_spacing[(niv, dbu_k)] = min_d
                    if min_d > 1.0:
                        all_spacings.append(min_d)

        wells_payload = []
        for w in gun_subset:
            niv = w.nivel or "Sin Nivel"
            b_idx, gun_y, col_hex = band_map.get(niv, (0, 15.0, "#A5A5A5"))
            gx = w.trajectory.lp_y if use_north_south else w.trajectory.lp_x
            cat_act = w.active_category(marco, category_mode)
            sp = neighbor_spacing.get((niv, normalize_key(w.pozo_dbu)))
            wells_payload.append({
                "pozo_dbu": w.pozo_dbu,
                "pad": w.pad,
                "area": w.area,
                "adr": w.adr,
                "fluido": "Gas" if "GAS" in (w.fluido_principal or "").upper() else "Oil",
                "nivel": niv,
                "nivel_original": w.nivel_original,
                "band_index": b_idx,
                "gun_x": round(gx, 2),
                "gun_y": gun_y,
                "color_hexa": col_hex,
                "categoria_activa": cat_act,
                "anio": w.anio,
                "zona": w.zona,
                "cambio_flag": w.cambio_flag_sec,
                "cambio_detalle": w.cambio_detalle_sec,
                "spacing_to_neighbor_m": sp,
                "lp_x": w.trajectory.lp_x,
                "lp_y": w.trajectory.lp_y,
            })

        unique_pozos = {normalize_key(w.pozo_dbu) for w in gun_subset if normalize_key(w.pozo_dbu)}
        unique_pads = {normalize_key(w.pad) for w in gun_subset if normalize_key(w.pad)}
        median_spacing = round(statistics.median(all_spacings), 1) if all_spacings else 0.0

        return {
            "kpis": {
                "pozos_gun_barrel": len(unique_pozos),
                "pads": len(unique_pads),
                "landings": len(unique_niveles),
                "eje_efectivo": axis_effective,
                "espaciamiento_mediano_m": median_spacing,
            },
            "guide_info": {
                "guide_mode": guide_mode,
                "line_value": effective_line_val,
                "tolerance_m": tol,
                "fallback_to_all": fallback_to_all,
            },
            "bands": bands_payload,
            "wells": wells_payload,
        }
