"""Endpoints HTTP de ResRec (UC-06)."""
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


@router.post("/masters/resrec", summary="UC-06: Maestro Balances Volumétricos 03-RES-REC pivoteado con Polars LazyFrame")
async def uc06_get_resrec_balances(
    req: MultiFilterInventoryRequest,
    container: MastersDependencyContainer = Depends(get_container),
):
    inv_mode, inv_anio, inv_q = _parse_version_tuple(req.versions.inventario if req.versions else None)
    rr_mode, rr_anio, rr_q = _parse_version_tuple(req.versions.res_rec if req.versions else None)

    def _compute():
        all_wells = container.load_enriched_inventory(
            release_id=req.release_id, mode=inv_mode, ejercicio_anio=inv_anio, quarter_code=inv_q
        )
        filtered = _apply_multi_filters(all_wells, req)
        active_umrs = {normalize_key(w.umr_id) for w in filtered if w.umr_id}
        records = container.load_resrec(
            req.marco, mode=rr_mode, ejercicio_anio=rr_anio, quarter_code=rr_q
        )
        agg = PolarsVectorizedCalculationService.aggregate_resrec_vectorized(records, active_umrs)
        return len(active_umrs), agg

    umr_cnt, agg = await run_in_threadpool(_compute)
    return {
        "status": "ok",
        "marco": req.marco,
        "active_umr_count": umr_cnt,
        **agg,
    }

