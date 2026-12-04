"""Endpoints HTTP de QA/QC, leyendas y Gun Barrel (UC-09, UC-11, UC-17)."""
from __future__ import annotations

from dataclasses import asdict
from typing import Any, Dict, List, Optional, Tuple

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import StreamingResponse
from starlette.concurrency import run_in_threadpool

from src.bootstrap.container import MastersDependencyContainer, get_container
from src.config.app_config import App_config
from src.domain.entities.masters import InventarioPozo
from src.domain.services.calculation_engines import (
    GunBarrelDomainService,
    LegendAndCategoryBalanceDomainService,
    QaqcAuditDomainService,
)
from src.domain.services.join_engines import normalize_key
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


@router.post("/masters/qaqc", summary="UC-09: Motor 1 - Auditoría QA/QC (7 reglas de calidad de datos)")
async def uc09_run_qaqc_audit(
    req: MultiFilterInventoryRequest,
    container: MastersDependencyContainer = Depends(get_container),
):
    inv_mode, inv_anio, inv_q = _parse_version_tuple(req.versions.inventario if req.versions else None)
    ag_mode, ag_anio, ag_q = _parse_version_tuple(req.versions.agrupa_pozos if req.versions else None)
    all_wells = container.load_enriched_inventory(
        release_id=req.release_id, mode=inv_mode, ejercicio_anio=inv_anio, quarter_code=inv_q
    )
    type_wells = container.load_type_wells(mode=ag_mode, ejercicio_anio=ag_anio, quarter_code=ag_q)
    filtered = _apply_multi_filters(all_wells, req)
    engine = QaqcAuditDomainService()
    return {
        "status": "ok",
        **engine.run_full_audit(filtered, req.marco, type_wells=type_wells),
    }


@router.post("/masters/legends-and-balance", summary="UC-11: Motor 3 - Leyenda Simple, Doble Entrada (Año x Color) y Balance Previa x Nueva")
async def uc11_get_legends_and_balance(
    req: MultiFilterInventoryRequest,
    color_mode: str = Query(default="CAT_RES"),
    container: MastersDependencyContainer = Depends(get_container),
):
    inv_mode, inv_anio, inv_q = _parse_version_tuple(req.versions.inventario if req.versions else None)
    all_wells = container.load_enriched_inventory(
        release_id=req.release_id, mode=inv_mode, ejercicio_anio=inv_anio, quarter_code=inv_q
    )
    filtered = _apply_multi_filters(all_wells, req)
    data = LegendAndCategoryBalanceDomainService.build_legends_and_balance(
        filtered, color_mode, req.marco, req.category_mode
    )
    return {
        "status": "ok",
        **data,
    }


@router.post("/masters/gunbarrel", summary="UC-17: Motor 8 - Gun Barrel 2D con Línea Guía X/Y, Tolerancia [m], Eje Automático y t_Nivel")
async def uc17_get_gun_barrel(
    req: MultiFilterInventoryRequest,
    geometry_mode: str = Query(default="Todo completo"),
    guide_mode: str = Query(default="Ninguna", description="Ninguna | Línea vertical X | Línea horizontal Y"),
    axis_mode: str = Query(default="Automático simple", description="Automático simple | Este-Oeste / X fijo | Norte-Sur / Y fijo"),
    line_value: Optional[float] = Query(default=None),
    tolerance_m: float = Query(default=250.0, ge=0.0, le=10000.0),
    selected_wells: Optional[str] = Query(default=None, description="Lista de Pozo DBU separada por comas"),
    container: MastersDependencyContainer = Depends(get_container),
):
    inv_mode, inv_anio, inv_q = _parse_version_tuple(req.versions.inventario if req.versions else None)

    def _compute():
        all_wells = container.load_enriched_inventory(
            release_id=req.release_id, mode=inv_mode, ejercicio_anio=inv_anio, quarter_code=inv_q
        )
        filtered = _apply_multi_filters(all_wells, req)
        sel_list = [s.strip() for s in selected_wells.split(",") if s.strip()] if selected_wells else None
        return GunBarrelDomainService.compute_gun_barrel(
            wells=filtered,
            marco=req.marco,
            category_mode=req.category_mode,
            geometry_mode=geometry_mode,
            guide_mode=guide_mode,
            axis_mode=axis_mode,
            line_value=line_value,
            tolerance_m=tolerance_m,
            selected_wells=sel_list,
        )

    data = await run_in_threadpool(_compute)
    return {
        "status": "ok",
        **data,
    }

