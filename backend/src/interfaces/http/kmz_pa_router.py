"""Endpoints HTTP de polígonos KMZ y Plan Anual (UC-07, UC-08)."""
from __future__ import annotations

from dataclasses import asdict
from typing import Any, Dict, List, Optional, Tuple

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from starlette.concurrency import run_in_threadpool

from src.bootstrap.container import MastersDependencyContainer, get_container
from src.config.app_config import App_config
from src.domain.entities.masters import InventarioPozo
from src.domain.services.join_engines import (
    AnnualPlanMatchingDomainService,
    SpatialKmzDomainService,
    normalize_key,
)
from src.domain.services.polars_vector_engines import (
    PolarsDomainConverter,
    PolarsVectorizedCalculationService,
)
from src.domain.services.tecnicos_domain_service import TecnicosQueryCriteria
from src.interfaces.http.masters_schemas import (
    DomainVersionSelectionDto,
    MultiFilterInventoryRequest,
    SourceVersionsContextDto,
    TecnicosQueryRequest,
    _apply_multi_filters,
    _parse_version_tuple,
)
from src.interfaces.http.rate_limiter import limiter

router = APIRouter(tags=["masters-pipeline"])


def _serialize_placemark(pm: Any) -> Dict[str, Any]:
    """Serialización directa de PoligonoKmz evitando copy.deepcopy de dataclasses.asdict."""
    return {
        "source_kmz": pm.source_kmz,
        "name": pm.name,
        "geometry_type": pm.geometry_type,
        "coordinates_xy": pm.coordinates_xy,
        "holes_xy": pm.holes_xy,
        "line_color": pm.line_color,
        "fill_color": pm.fill_color,
        "line_width": pm.line_width,
        "predominant_adr": pm.predominant_adr,
    }


@router.get("/masters/kmz", summary="UC-07: Maestro Polígonos 04-Poligonos KMZ con huecos (innerBoundaryIs), estilos KML y AdR vecina")
async def uc07_get_kmz_layers(
    kmz_file: str = Query(default="AREAS.kmz"),
    attach_neighbor_adr: bool = Query(default=True),
    simplify: bool = Query(default=True),
    max_points: int = Query(default=1000, ge=100, le=20000),
    target_epsg: str = Query(default="EPSG:22182"),
    container: MastersDependencyContainer = Depends(get_container),
):
    def _compute():
        placemarks = container.load_kmz(
            kmz_file,
            simplify=simplify,
            max_points=max_points,
            target_epsg=target_epsg,
        )
        if attach_neighbor_adr and placemarks and not any(pm.predominant_adr for pm in placemarks):
            all_wells = container.load_enriched_inventory()
            placemarks = SpatialKmzDomainService.attach_predominant_adr(placemarks, all_wells)
        avail = container.kmz_repo.list_kmz_layer_names()
        return [_serialize_placemark(pm) for pm in placemarks], avail

    try:
        placemarks_payload, avail = await run_in_threadpool(_compute)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {
        "status": "ok",
        "kmz_file": kmz_file,
        "target_epsg": target_epsg,
        "max_points": max_points if simplify else None,
        "available_kmz_files": avail,
        "count": len(placemarks_payload),
        "placemarks": placemarks_payload,
    }


@router.post("/masters/pa-compare", summary="UC-08: Maestro 05-PA y Cruce Reservas vs Plan Anual (UMR||DBU)")
def uc08_compare_reservas_vs_pa(
    req: MultiFilterInventoryRequest,
    container: MastersDependencyContainer = Depends(get_container),
):
    inv_mode, inv_anio, inv_q = _parse_version_tuple(req.versions.inventario if req.versions else None)
    all_wells = container.load_enriched_inventory(
        release_id=req.release_id, mode=inv_mode, ejercicio_anio=inv_anio, quarter_code=inv_q
    )
    filtered = _apply_multi_filters(all_wells, req)
    pa_wells = container.load_pa()
    comparison = AnnualPlanMatchingDomainService.compare_pa_vs_inventory(pa_wells, filtered)
    return {
        "status": "ok",
        **comparison,
    }

