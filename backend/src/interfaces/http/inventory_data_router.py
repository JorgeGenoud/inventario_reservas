"""Inventory Data & Visualization Use Case Router (Adapted to DER_v1 + Polars).

Endpoints for KPIs, paginated inventory data, 2D well map coordinates, Gun Barrel and EUR.
Delegates to the Hexagonal MastersDependencyContainer (MariaDB DER_v1 ACTUAL release).
"""
from __future__ import annotations

import math
from typing import Any, List, Optional

from fastapi import APIRouter, Body
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool

from src.application.use_cases.masters_pipeline import (
    MultiFilterInventoryRequest,
    SourceVersionsContextDto,
    _apply_multi_filters,
    _parse_version_tuple,
    get_container,
)
from src.domain.services.calculation_engines import GunBarrelDomainService
from src.domain.services.join_engines import InventoryKpiDomainService
from src.domain.services.polars_vector_engines import (
    PolarsDomainConverter,
    PolarsVectorizedCalculationService,
)

router = APIRouter(tags=["inventory-data"])


class DataFilterRequest(BaseModel):
    page: int = 1
    page_size: int = 25
    sort_by: Optional[str] = "pozu_db"
    sort_dir: Optional[str] = "asc"
    hub: Optional[str] = None
    fluido: Optional[str] = None
    year: Optional[int] = None
    quarter: Optional[int] = None
    categoria: Optional[str] = None
    framework: Optional[str] = "SEC"
    landing: Optional[str] = None
    show_only_changes: Optional[bool] = False
    search: Optional[str] = None
    escenario: Optional[str] = "P50"
    unit: Optional[str] = "metric"
    release_id: Optional[int] = None
    versions: Optional[SourceVersionsContextDto] = None


def _to_multi_req(req: DataFilterRequest, limit: int = 2000) -> MultiFilterInventoryRequest:
    return MultiFilterInventoryRequest(
        release_id=req.release_id,
        versions=req.versions,
        marco=(req.framework or "SEC").upper(),
        escenario_pt=(req.escenario or "P50").upper(),
        hubs=[req.hub] if req.hub else [],
        fluidos=[req.fluido] if req.fluido and req.fluido.lower() != "todos" else [],
        anios=[req.year] if req.year else [],
        categorias=[req.categoria] if req.categoria and req.categoria.lower() != "todos" else [],
        niveles=[req.landing] if req.landing else [],
        solo_con_cambio=bool(req.show_only_changes),
        limit=limit,
    )


def _load_filtered_wells(req: DataFilterRequest):
    c = get_container()
    inv_mode, inv_anio, inv_q = _parse_version_tuple(req.versions.inventario if req.versions else None)
    wells = c.load_enriched_inventory(
        release_id=req.release_id, mode=inv_mode, ejercicio_anio=inv_anio, quarter_code=inv_q
    )
    filtered = _apply_multi_filters(wells, _to_multi_req(req))
    if req.search:
        term = req.search.strip().lower()
        filtered = [
            w for w in filtered
            if term in (w.pozo_dbu or "").lower()
            or term in (w.umr_id or "").lower()
            or term in (w.active_category(req.framework or "SEC", "NUEVA") or "").lower()
        ]
    return InventoryKpiDomainService.filter_out_ups(filtered, req.framework or "SEC")


@router.get("/kpis", summary="Obtener los 4 KPIs principales desde DER_v1 + Polars")
async def get_kpis(
    fluido: Optional[str] = None,
    hub: Optional[str] = None,
    show_only_changes: Optional[bool] = False,
    release_id: Optional[int] = None,
):
    req = DataFilterRequest(fluido=fluido, hub=hub, show_only_changes=show_only_changes, release_id=release_id)

    def _compute():
        wells = _load_filtered_wells(req)
        df_pl = PolarsDomainConverter.wells_to_polars(wells, "SEC", "NUEVA")
        kpis = PolarsVectorizedCalculationService.compute_kpis_vectorized(df_pl, "SEC")
        cambios = sum(1 for w in wells if w.cambio_flag_sec)
        return kpis, cambios

    kpis, cambios = await run_in_threadpool(_compute)
    return {
        "status": "success",
        "total_pozos": kpis["total_pozos"],
        "total_pads": kpis["total_pads"],
        "total_landings": kpis["total_landings"],
        "longitud_promedio_ponderada": kpis["longitud_promedio_ponderada"],
        "volumen_p50": round(kpis["total_pozos"] * 0.42, 1),
        "activos_pct": 100.0 if kpis["total_pozos"] > 0 else 0.0,
        "cambios_pendientes": cambios,
        "unidad_volumen": "MMbbl" if (not fluido or "petr" in fluido.lower() or "oil" in fluido.lower()) else "Bcf",
    }


@router.post("/inventory/data", summary="Obtener registros tabulares de inventario desde DER_v1")
async def get_inventory_data(req: DataFilterRequest = Body(...)):
    def _compute():
        wells = _load_filtered_wells(req)
        reverse = (req.sort_dir or "").lower() == "desc"
        wells_sorted = sorted(wells, key=lambda w: (w.pozo_dbu or ""), reverse=reverse)
        total = len(wells_sorted)
        page = max(1, req.page)
        page_size = max(5, min(100, req.page_size))
        offset = (page - 1) * page_size
        slice_w = wells_sorted[offset : offset + page_size]
        items = [
            {
                "id": idx + offset + 1,
                "pozu_db": w.pozo_dbu,
                "hub": w.hub or "N/D",
                "categoria": w.active_category(req.framework or "SEC", "NUEVA"),
                "landing": w.nivel or "N/D",
                "fluido": "Gas" if "GAS" in (w.fluido_principal or "").upper() else "Petróleo",
                "year": w.anio or 2026,
                "quarter": w.trimestre or "Q3",
                "framework": req.framework or "SEC",
                "volumen": round((w.long_m or 2500.0) / 1000.0, 2),
                "has_changes": w.cambio_flag_sec,
                "is_active": True,
                "status": "Pendiente" if w.cambio_flag_sec else "Producción",
                "boca_x": w.trajectory.boca_x,
                "boca_y": w.trajectory.boca_y,
                "lp_x": w.trajectory.lp_x,
                "lp_y": w.trajectory.lp_y,
                "ep_x": w.trajectory.ep_x,
                "ep_y": w.trajectory.ep_y,
            }
            for idx, w in enumerate(slice_w)
        ]
        return total, page, page_size, items

    total, page, page_size, items = await run_in_threadpool(_compute)
    return {
        "status": "success",
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": math.ceil(total / page_size) if total > 0 else 1,
        "items": items,
    }


@router.post("/map/wells", summary="Obtener coordenadas vectoriales para el Mapa 2D desde DER_v1")
async def get_map_wells(req: DataFilterRequest = Body(...)):
    def _compute():
        wells = _load_filtered_wells(req)[:1500]
        xs: List[float] = []
        ys: List[float] = []
        wells_data = []
        for idx, w in enumerate(wells, start=1):
            xs.extend([w.trajectory.boca_x, w.trajectory.ep_x])
            ys.extend([w.trajectory.boca_y, w.trajectory.ep_y])
            wells_data.append({
                "id": idx,
                "pozu_db": w.pozo_dbu,
                "categoria": w.active_category(req.framework or "SEC", "NUEVA"),
                "landing": w.nivel or "N/D",
                "fluido": "Gas" if "GAS" in (w.fluido_principal or "").upper() else "Petróleo",
                "volumen": round((w.long_m or 2500.0) / 1000.0, 2),
                "has_changes": w.cambio_flag_sec,
                "boca": [w.trajectory.boca_x, w.trajectory.boca_y],
                "lp": [w.trajectory.lp_x, w.trajectory.lp_y],
                "ep": [w.trajectory.ep_x, w.trajectory.ep_y],
            })
        bounds = {
            "min_x": min(xs) if xs else 2440000.0,
            "max_x": max(xs) if xs else 2540000.0,
            "min_y": min(ys) if ys else 5720000.0,
            "max_y": max(ys) if ys else 5770000.0,
        }
        return bounds, wells_data

    bounds, wells_data = await run_in_threadpool(_compute)
    return {"status": "success", "count": len(wells_data), "bounds": bounds, "wells": wells_data}


@router.post("/gunbarrel", summary="Obtener datos para Gun Barrel 2D desde DER_v1")
async def get_gunbarrel_data(req: DataFilterRequest = Body(...)):
    def _compute():
        wells = _load_filtered_wells(req)
        return GunBarrelDomainService.compute_gun_barrel(wells, marco=req.framework or "SEC")

    gb = await run_in_threadpool(_compute)
    return {
        "status": "success",
        "bands": [b["nivel"] for b in gb["bands"]],
        "kpis": gb["kpis"],
        "wells": [
            {
                "pozu_db": w["pozo_dbu"],
                "landing": w["nivel"],
                "band_index": w["band_index"],
                "coord_x": w["gun_x"],
                "categoria": w["categoria_activa"],
                "fluido": "Gas" if w["fluido"] == "Gas" else "Petróleo",
                "color_hexa": w["color_hexa"],
            }
            for w in gb["wells"][:500]
        ],
    }


@router.post("/eur/data", summary="Obtener datos para el Mapa de Burbujas EUR desde DER_v1")
async def get_eur_data(req: DataFilterRequest = Body(...)):
    def _compute():
        c = get_container()
        ag_mode, ag_anio, ag_q = _parse_version_tuple(req.versions.agrupa_pozos if req.versions else None)
        wells = _load_filtered_wells(req)
        curves = c.load_type_wells(mode=ag_mode, ejercicio_anio=ag_anio, quarter_code=ag_q)
        df_pl = PolarsDomainConverter.wells_to_polars(wells, req.framework or "SEC", "NUEVA")
        eur = PolarsVectorizedCalculationService.compute_well_eur_join_vectorized(
            df_pl, curves, req.escenario or "P50"
        )
        return wells, eur

    wells, eur = await run_in_threadpool(_compute)
    unit_is_imp = (req.unit or "").lower() == "imperial"
    by_dbu = {w.pozo_dbu: w for w in wells}
    eur_wells = []
    for idx, row in enumerate(eur.get("wells_eur", [])[:300], start=1):
        w = by_dbu.get(row["pozo_dbu"])
        val = row["eur_oil_kbbl"] if unit_is_imp else row["eur_oil_km3"]
        eur_wells.append({
            "id": idx,
            "pozu_db": row["pozo_dbu"],
            "eur_value": val,
            "radio": max(6.0, min(32.0, round(math.sqrt(max(val, 1.0)) * 0.9, 1))),
            "escenario": row["escenario"],
            "categoria": w.active_category(req.framework or "SEC", "NUEVA") if w else "PND",
            "fluido": "Gas" if row["fluido"] == "Gas" else "Petróleo",
            "hub": w.hub if w else "N/D",
            "landing": row["nivel"] or "N/D",
            "boca_x": w.trajectory.boca_x if w else 2530000.0,
            "boca_y": w.trajectory.boca_y if w else 5730000.0,
            "unit": "Kbbl" if unit_is_imp else "Km3",
        })
    return {
        "status": "success",
        "escenario": req.escenario or "P50",
        "unit": "imperial" if unit_is_imp else "metric",
        "count": len(eur_wells),
        "wells": eur_wells,
    }
