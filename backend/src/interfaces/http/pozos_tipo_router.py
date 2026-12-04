"""Endpoints HTTP de Pozos Tipo y analítica EUR/GOR (UC-04, UC-12)."""
from __future__ import annotations

from dataclasses import asdict
from typing import Any, Dict, List, Optional, Tuple

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import StreamingResponse
from starlette.concurrency import run_in_threadpool

from src.bootstrap.container import MastersDependencyContainer, get_container
from src.config.app_config import App_config
from src.domain.entities.masters import InventarioPozo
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


@router.post("/masters/pozos-tipo", summary="UC-04: Maestro Pozos Tipo (02-Agrupa Pozos) con escalamiento P50/P90 y Arps")
async def uc04_get_type_wells(
    req: MultiFilterInventoryRequest,
    container: MastersDependencyContainer = Depends(get_container),
):
    ag_mode, ag_anio, ag_q = _parse_version_tuple(req.versions.agrupa_pozos if req.versions else None)
    def _compute():
        curves = container.load_type_wells(
            release_id=req.release_id, mode=ag_mode, ejercicio_anio=ag_anio, quarter_code=ag_q
        )
        return [
            {
                "archivo": c.archivo,
                "p_tipo": c.p_tipo,
                "incr_p50_p90": c.incr_p50_p90,
                "factor_fasb_bdp": c.factor_fasb_bdp,
                "factor_ngl_bdp": c.factor_ngl_bdp,
                "factor_gasol_bdp": c.factor_gasol_bdp,
                "arps_params": asdict(c.arps_params),
                "qi_oil": round(max((pt.oil_m3_d for pt in c.points), default=0.0), 3),
                "qi_gas": round(max((pt.gas_km3_d for pt in c.points), default=0.0), 3),
                "points": [
                    {"Periodo": pt.periodo, "Oil": round(pt.oil_m3_d, 4), "Gas": round(pt.gas_km3_d, 4)}
                    for pt in c.points
                ],
                **c.compute_eur_totals(req.escenario_pt),
            }
            for c in curves
        ]

    curves_payload = await run_in_threadpool(_compute)
    return {
        "status": "ok",
        "escenario": req.escenario_pt,
        "count": len(curves_payload),
        "curves": curves_payload,
    }


@router.post("/masters/well-eur-gor-analytics", summary="UC-12: Motor 4 - Hash-Join O(1) en Polars para EUR, Subproductos y GOR")
async def uc12_get_well_eur_and_gor_analytics(
    req: MultiFilterInventoryRequest,
    container: MastersDependencyContainer = Depends(get_container),
):
    inv_mode, inv_anio, inv_q = _parse_version_tuple(req.versions.inventario if req.versions else None)
    ag_mode, ag_anio, ag_q = _parse_version_tuple(req.versions.agrupa_pozos if req.versions else None)

    def _compute():
        all_wells = container.load_enriched_inventory(
            release_id=req.release_id, mode=inv_mode, ejercicio_anio=inv_anio, quarter_code=inv_q
        )
        filtered = _apply_multi_filters(all_wells, req)
        curves = container.load_type_wells(
            mode=ag_mode, ejercicio_anio=ag_anio, quarter_code=ag_q
        )
        wells_df = PolarsDomainConverter.wells_to_polars(filtered, req.marco, req.category_mode)
        return PolarsVectorizedCalculationService.compute_well_eur_join_vectorized(
            wells_df, curves, req.escenario_pt
        )

    analytics = await run_in_threadpool(_compute)
    return {
        "status": "ok",
        **analytics,
    }

