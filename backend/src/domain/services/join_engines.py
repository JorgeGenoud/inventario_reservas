"""Pure Domain Services: Hierarchical Join Engines (Chain of Responsibility) & Analytics.

Implements:
1. Chain of Responsibility for Inventario <-> 01_Hub y AdR.xlsx (3 priority levels).
2. Chain of Responsibility for Inventario <-> 05-PA/DATOS PA.xlsx (UMR||DBU -> Unique DBU).
3. Strategy / Domain rules for t_Nivel standardization, UPS exclusion, Median-per-DBU Weighted Length, and Point-in-Polygon spatial join for KMZ.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from collections import Counter, defaultdict
from pathlib import Path
import re
import statistics
from typing import Any, Dict, List, Optional, Set, Tuple

from src.domain.entities.masters import (
    AnnualPlanWellEntity,
    GorPotiLookupRecord,
    HubAdrLookupRecord,
    InventoryWellEntity,
    KmzPlacemarkEntity,
)


_RE_MULTISPACE = re.compile(r"\s+")
_RE_EXCEL_FLOAT_INT = re.compile(r"\d+\.0")


def normalize_key(value: Optional[str]) -> str:
    """Normaliza llaves eliminando sufijos .0 de Excel y espacios repetidos."""
    if value is None:
        return ""
    text = _RE_MULTISPACE.sub(" ", str(value).strip()).upper()
    if _RE_EXCEL_FLOAT_INT.fullmatch(text):
        text = text[:-2]
    return text


def normalize_file_key(filename: Optional[str]) -> str:
    if not filename:
        return ""
    return Path(str(filename).strip()).name.upper()


# ============================================================================
# 1. TABLA DE EQUIVALENCIAS ESTRATIGRÁFICAS (t_Nivel)
# ============================================================================
CANONICAL_NIVEL_MAP: Dict[str, str] = {
    "COC": "Cocina",
    "COCINA": "Cocina",
    "COC_2": "Cocina",
    "OINF": "Orgánico Inferior",
    "ORGINF": "Orgánico Inferior",
    "ORG.INF.": "Orgánico Inferior",
    "ORGANICO INFERIOR": "Orgánico Inferior",
    "ORGÁNICO INFERIOR": "Orgánico Inferior",
    "OMED": "Orgánico Medio",
    "ORGMED": "Orgánico Medio",
    "ORG.MED.": "Orgánico Medio",
    "ORGANICO MEDIO": "Orgánico Medio",
    "ORGÁNICO MEDIO": "Orgánico Medio",
    "OSUP": "Orgánico Superior",
    "OS1": "Orgánico Superior",
    "ORGSUP": "Orgánico Superior",
    "ORGANICO SUPERIOR": "Orgánico Superior",
    "ORGÁNICO SUPERIOR": "Orgánico Superior",
    "BERR": "Berriasiano",
    "BERRS": "Berriasiano",
    "BERRISIANO": "Berriasiano",
    "BERRÍASIANO": "Berriasiano",
    "BERRIA": "Berriasiano",
    "BERRISIANO ": "Berriasiano",
    "BERRIASIANO": "Berriasiano",
}


def unify_nivel_value(raw_nivel: Optional[str]) -> str:
    """Traduce Nivel_Original a Nivel_Valido según t_Nivel; si no tiene equivalencia, conserva original."""
    if not raw_nivel:
        return ""
    cleaned = str(raw_nivel).strip()
    key = re.sub(r"[\s_\-]+", " ", cleaned.upper()).strip()
    compact = key.replace(" ", "")
    return CANONICAL_NIVEL_MAP.get(key) or CANONICAL_NIVEL_MAP.get(compact) or cleaned


# ============================================================================
# 2. CHAIN OF RESPONSIBILITY: INVENTARIO <-> 01_Hub y AdR.xlsx
# ============================================================================
class HubAdrMatchHandler(ABC):
    """Eslabón abstracto para el cruce jerárquico con 01_Hub y AdR.xlsx."""

    def __init__(self, next_handler: Optional[HubAdrMatchHandler] = None):
        self._next = next_handler

    def resolve(self, well: InventoryWellEntity) -> Optional[HubAdrLookupRecord]:
        matched = self._try_match(well)
        if matched is not None:
            return matched
        if self._next is not None:
            return self._next.resolve(well)
        return None

    @abstractmethod
    def _try_match(self, well: InventoryWellEntity) -> Optional[HubAdrLookupRecord]:
        ...


class ExactFileAndUmrHubHandler(HubAdrMatchHandler):
    """Prioridad 1: (Archivo_Origen normalizado, UMR ID normalizado)."""

    def __init__(self, records: List[HubAdrLookupRecord], next_handler: Optional[HubAdrMatchHandler] = None):
        super().__init__(next_handler)
        self._index: Dict[Tuple[str, str], HubAdrLookupRecord] = {}
        for r in records:
            if r.archivo_key and r.umr_key and (r.archivo_key, r.umr_key) not in self._index:
                self._index[(r.archivo_key, r.umr_key)] = r

    def _try_match(self, well: InventoryWellEntity) -> Optional[HubAdrLookupRecord]:
        f_key = normalize_file_key(well.archivo_origen)
        u_key = normalize_key(well.umr_id)
        if not f_key or not u_key:
            return None
        return self._index.get((f_key, u_key))


class UmrAndTipoHubHandler(HubAdrMatchHandler):
    """Prioridad 2: (UMR ID normalizado, Tipo Inventario normalizado)."""

    def __init__(self, records: List[HubAdrLookupRecord], next_handler: Optional[HubAdrMatchHandler] = None):
        super().__init__(next_handler)
        self._index: Dict[Tuple[str, str], HubAdrLookupRecord] = {}
        for r in records:
            if r.umr_key and r.tipo_key and (r.umr_key, r.tipo_key) not in self._index:
                self._index[(r.umr_key, r.tipo_key)] = r

    def _try_match(self, well: InventoryWellEntity) -> Optional[HubAdrLookupRecord]:
        u_key = normalize_key(well.umr_id)
        t_key = normalize_key(well.tipo_inventario)
        if not u_key or not t_key:
            return None
        return self._index.get((u_key, t_key))


class UmrOnlyHubHandler(HubAdrMatchHandler):
    """Prioridad 3: UMR ID único."""

    def __init__(self, records: List[HubAdrLookupRecord], next_handler: Optional[HubAdrMatchHandler] = None):
        super().__init__(next_handler)
        self._index: Dict[str, HubAdrLookupRecord] = {}
        for r in records:
            if r.umr_key and r.umr_key not in self._index:
                self._index[r.umr_key] = r

    def _try_match(self, well: InventoryWellEntity) -> Optional[HubAdrLookupRecord]:
        u_key = normalize_key(well.umr_id)
        if not u_key:
            return None
        return self._index.get(u_key)


class PivotEnrichmentService:
    """Servicio de dominio que enriquece el Inventario con Hub/AdR y GOR/PoTi."""

    @staticmethod
    def build_hub_chain(records: List[HubAdrLookupRecord]) -> HubAdrMatchHandler:
        step3 = UmrOnlyHubHandler(records)
        step2 = UmrAndTipoHubHandler(records, next_handler=step3)
        return ExactFileAndUmrHubHandler(records, next_handler=step2)

    @classmethod
    def enrich_wells(
        cls,
        wells: List[InventoryWellEntity],
        hub_records: List[HubAdrLookupRecord],
        gor_records: List[GorPotiLookupRecord],
    ) -> Tuple[List[InventoryWellEntity], int]:
        chain = cls.build_hub_chain(hub_records)
        gor_by_file_pt: Dict[Tuple[str, str], float] = {}
        gor_by_pt: Dict[str, float] = {}
        for g in gor_records:
            if g.archivo_key and g.p_tipo_key:
                gor_by_file_pt[(g.archivo_key, g.p_tipo_key)] = g.gor
            if g.p_tipo_key and g.p_tipo_key not in gor_by_pt:
                gor_by_pt[g.p_tipo_key] = g.gor

        matched_hub_count = 0
        for w in wells:
            hub_match = chain.resolve(w)
            if hub_match is not None:
                matched_hub_count += 1
                w.hub = hub_match.hub or w.hub
                w.tipo_area = hub_match.tipo_area or w.tipo_area
                w.tipo_inventario = hub_match.tipo_inventario or w.tipo_inventario
                w.adr = hub_match.adr or w.adr
                w.area = hub_match.area or w.area

            pt_key = normalize_key(w.p_tipo)
            f_key = normalize_file_key(w.archivo_origen)
            if pt_key:
                w.gor = gor_by_file_pt.get((f_key, pt_key)) or gor_by_pt.get(pt_key) or w.gor

        return wells, matched_hub_count


# ============================================================================
# 3. CÁLCULO DE KPIs EXACTOS (EXCLUSIÓN UPS + MEDIANA DE LONG POR POZO DBU)
# ============================================================================
class InventoryKpiDomainService:
    """Implementa _exclude_ups_from_mapeo y Longitud Promedio Ponderada por mediana de Pozo DBU."""

    @staticmethod
    def filter_out_ups(wells: List[InventoryWellEntity], marco: str = "SEC") -> List[InventoryWellEntity]:
        return [w for w in wells if not w.is_ups_in_framework(marco)]

    @classmethod
    def compute_kpis(cls, wells: List[InventoryWellEntity], marco: str = "SEC") -> Dict[str, Any]:
        visible = cls.filter_out_ups(wells, marco)
        unique_pozos: Set[str] = {normalize_key(w.pozo_dbu) for w in visible if normalize_key(w.pozo_dbu)}
        unique_pads: Set[str] = {normalize_key(w.pad) for w in visible if normalize_key(w.pad)}
        unique_landings: Set[str] = {normalize_key(w.nivel) for w in visible if normalize_key(w.nivel)}

        # Agrupar Long > 0 por Pozo DBU y consolidar repetidos mediante mediana
        longs_by_well: Dict[str, List[float]] = defaultdict(list)
        for w in visible:
            p_key = normalize_key(w.pozo_dbu)
            val = w.long_m if (w.long_m is not None and w.long_m > 0) else w.trajectory.horizontal_branch_length_m
            if p_key and val and val > 0:
                longs_by_well[p_key].append(float(val))

        medians_per_well = [statistics.median(vals) for vals in longs_by_well.values() if vals]
        weighted_avg_length = round(statistics.mean(medians_per_well), 0) if medians_per_well else None

        return {
            "marco": (marco or "SEC").strip().upper(),
            "total_pozos": len(unique_pozos),
            "total_pads": len(unique_pads),
            "total_landings": len(unique_landings),
            "pozos_con_longitud": len(medians_per_well),
            "longitud_promedio_ponderada": weighted_avg_length,
        }


# ============================================================================
# 4. CRUCE RESERVAS vs PLAN ANUAL (05-PA / DATOS PA.xlsx)
# ============================================================================
class AnnualPlanMatchingDomainService:
    """Empareja pozos del Plan Anual contra el Inventario: 1° UMR||DBU, 2° DBU único."""

    @staticmethod
    def compare_pa_vs_inventory(
        pa_wells: List[AnnualPlanWellEntity],
        inventory_wells: List[InventoryWellEntity],
    ) -> Dict[str, Any]:
        by_comp: Dict[str, InventoryWellEntity] = {}
        by_dbu_list: Dict[str, List[InventoryWellEntity]] = defaultdict(list)

        for inv in inventory_wells:
            u_key = normalize_key(inv.umr_id)
            d_key = normalize_key(inv.pozo_dbu)
            if not d_key:
                continue
            comp = f"{u_key}||{d_key}"
            if comp not in by_comp:
                by_comp[comp] = inv
            by_dbu_list[d_key].append(inv)

        matched_items = []
        pa_only_items = []
        matched_dbu_keys: Set[str] = set()
        conflicts = 0

        for pa in pa_wells:
            u_key = normalize_key(pa.umr_id)
            d_key = normalize_key(pa.pozo_dbu)
            comp = f"{u_key}||{d_key}"

            inv_match: Optional[InventoryWellEntity] = None
            match_mode = "Sin match"

            if d_key and comp in by_comp:
                inv_match = by_comp[comp]
                match_mode = "UMR+DBU"
            elif d_key and d_key in by_dbu_list:
                candidates = by_dbu_list[d_key]
                distinct_umrs = {normalize_key(c.umr_id) for c in candidates}
                if len(distinct_umrs) == 1:
                    inv_match = candidates[0]
                    match_mode = "DBU único"
                else:
                    conflicts += 1
                    match_mode = "Conflicto multi-UMR"

            if inv_match is not None:
                matched_dbu_keys.add(normalize_key(inv_match.pozo_dbu))
                matched_items.append({
                    "pozo_pa": pa.pozo_pa,
                    "pozo_dbu": inv_match.pozo_dbu,
                    "umr_id": inv_match.umr_id,
                    "area": inv_match.area,
                    "nivel": inv_match.nivel,
                    "fecha_pem_pa": pa.fecha_pem_pa.isoformat() if pa.fecha_pem_pa else None,
                    "estado_pem": pa.estado_pem(),
                    "dias_a_pem": pa.days_to_pem(),
                    "estado_cruce": "En Reservas y PA",
                    "modo_cruce": match_mode,
                })
            else:
                has_coords = bool(pa.pa_coords and pa.pa_coords.is_valid())
                pa_only_items.append({
                    "pozo_pa": pa.pozo_pa,
                    "pozo_dbu": pa.pozo_dbu,
                    "umr_id": pa.umr_id,
                    "nivel": pa.pa_nivel,
                    "fecha_pem_pa": pa.fecha_pem_pa.isoformat() if pa.fecha_pem_pa else None,
                    "estado_pem": pa.estado_pem(),
                    "estado_cruce": "Solo en PA",
                    "tiene_coordenadas_pa": has_coords,
                    "boca": [pa.pa_coords.boca_x, pa.pa_coords.boca_y] if has_coords else None,
                    "lp": [pa.pa_coords.lp_x, pa.pa_coords.lp_y] if has_coords else None,
                    "ep": [pa.pa_coords.ep_x, pa.pa_coords.ep_y] if has_coords else None,
                })

        solo_reservas_count = sum(
            1 for inv in inventory_wells
            if normalize_key(inv.pozo_dbu) and normalize_key(inv.pozo_dbu) not in matched_dbu_keys
        )

        return {
            "en_reservas_y_pa": len(matched_items),
            "solo_en_reservas": solo_reservas_count,
            "solo_en_pa": len(pa_only_items),
            "conflictos": conflicts,
            "matched": matched_items,
            "pa_only": pa_only_items,
        }


# ============================================================================
# 5. CRUCE ESPACIAL POINT-IN-POLYGON PARA 04-Poligonos KMZ (AdR Vecina)
# ============================================================================
class SpatialKmzDomainService:
    """Determina el AdR predominante en cada polígono KMZ cruzando los Landing Points (X_LP, Y_LP)."""

    @staticmethod
    def point_in_polygon(x: float, y: float, poly: List[Tuple[float, float]]) -> bool:
        n = len(poly)
        if n < 3:
            return False
        inside = False
        p1x, p1y = poly[0]
        for i in range(1, n + 1):
            p2x, p2y = poly[i % n]
            if y > min(p1y, p2y):
                if y <= max(p1y, p2y):
                    if x <= max(p1x, p2x):
                        if p1y != p2y:
                            xinters = (y - p1y) * (p2x - p1x) / (p2y - p1y) + p1x
                        if p1x == p2x or x <= xinters:
                            inside = not inside
            p1x, p1y = p2x, p2y
        return inside

    @classmethod
    def attach_predominant_adr(
        cls,
        placemarks: List[KmzPlacemarkEntity],
        wells: List[InventoryWellEntity],
    ) -> List[KmzPlacemarkEntity]:
        enriched: List[KmzPlacemarkEntity] = []
        for pm in placemarks:
            if pm.geometry_type != "Polygon" or len(pm.coordinates_xy) < 3:
                enriched.append(pm)
                continue
            adr_counter: Counter[str] = Counter()
            for w in wells:
                if w.adr and cls.point_in_polygon(w.trajectory.lp_x, w.trajectory.lp_y, pm.coordinates_xy):
                    in_hole = any(
                        cls.point_in_polygon(w.trajectory.lp_x, w.trajectory.lp_y, hole)
                        for hole in (pm.holes_xy or [])
                        if len(hole) >= 3
                    )
                    if not in_hole:
                        adr_counter[w.adr] += 1
            pred_adr = adr_counter.most_common(1)[0][0] if adr_counter else None
            enriched.append(
                KmzPlacemarkEntity(
                    source_kmz=pm.source_kmz,
                    name=pm.name,
                    geometry_type=pm.geometry_type,
                    coordinates_xy=pm.coordinates_xy,
                    holes_xy=pm.holes_xy,
                    line_color=pm.line_color,
                    fill_color=pm.fill_color,
                    line_width=pm.line_width,
                    predominant_adr=pred_adr,
                )
            )
        return enriched
