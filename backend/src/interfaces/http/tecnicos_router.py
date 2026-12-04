"""Endpoints HTTP de Volúmenes Técnicos SEC/SPE (UC-05, UC-05 export)."""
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
from src.domain.services.tecnicos_domain_service import (
    TecnicosDomainService,
    TecnicosQueryCriteria,
)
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


@router.post("/masters/tecnicos", summary="UC-05: Maestro Volúmenes Técnicos (Unidades, FVU/FC, Pozo/Perfil, Resúmenes y Perfiles)")
async def uc05_get_technical_volumes(
    req: TecnicosQueryRequest,
    container: MastersDependencyContainer = Depends(get_container),
):
    inv_mode, inv_anio, inv_q = _parse_version_tuple(req.versions.inventario if req.versions else None)
    ag_mode, ag_anio, ag_q = _parse_version_tuple(req.versions.agrupa_pozos if req.versions else None)

    def _compute():
        all_wells = container.load_enriched_inventory(
            release_id=req.release_id, mode=inv_mode, ejercicio_anio=inv_anio, quarter_code=inv_q
        )
        filtered = _apply_multi_filters(all_wells, req)
        active_umrs_raw = sorted({w.umr_id for w in filtered if w.umr_id})
        active_umrs = {normalize_key(u) for u in active_umrs_raw}
        selected_files = [a.strip() for a in req.tecnicos_archivos if a.strip()]
        selected_docs = [d.strip() for d in req.tecnicos_documentos if d.strip()]
        needs_detail = bool(req.include_full_data or selected_docs)

        records = container.load_tecnicos(
            req.marco,
            mode=ag_mode,
            ejercicio_anio=ag_anio,
            quarter_code=ag_q,
            include_raw_detail=needs_detail,
            source_filenames=selected_files or None,
            umr_ids=active_umrs_raw or None,
            documentos=selected_docs or None,
        )
        result = TecnicosDomainService.evaluate(records, filtered, req.to_tecnicos_criteria())

        # Asegurar catálogo completo de archivos y documentos desde MariaDB sin escanear detalle completo
        marco_norm, rids, _ = container.resolve_tecnicos_release_ids(
            req.marco, mode=ag_mode, ejercicio_anio=ag_anio, quarter_code=ag_q
        )
        if rids and hasattr(container.tecnicos_repo, "list_technical_files_for_releases"):
            all_files = container.tecnicos_repo.list_technical_files_for_releases(marco_norm, list(rids))
            if all_files:
                result.setdefault("options", {})["archivos"] = all_files
        if rids and hasattr(container.tecnicos_repo, "list_technical_documents_for_releases"):
            doc_cache_key = (
                "TECNICOS_DOCS",
                marco_norm,
                rids,
                tuple(sorted(selected_files)),
                tuple(sorted(active_umrs_raw)),
            )
            docs_opts = container._get_cached_db(
                doc_cache_key,
                lambda: container.tecnicos_repo.list_technical_documents_for_releases(
                    marco_norm,
                    list(rids),
                    source_filenames=selected_files or None,
                    umr_ids=active_umrs_raw or None,
                ),
            )
            if docs_opts:
                result.setdefault("options", {})["documentos"] = docs_opts

        return len(active_umrs), result

    umr_cnt, result = await run_in_threadpool(_compute)
    return {
        "status": "ok",
        "marco": req.marco,
        "active_umr_count": umr_cnt,
        **result,
    }


@router.post("/masters/tecnicos/export", summary="UC-05b: Exportación TXT / Excel de Volúmenes Técnicos")
@limiter.limit("30/minute")
async def uc05_export_technical_volumes(
    request: Request,
    req: TecnicosQueryRequest,
    fmt: str = Query(default="txt", pattern="^(txt|xlsx)$"),
    container: MastersDependencyContainer = Depends(get_container),
):
    import io
    import openpyxl

    inv_mode, inv_anio, inv_q = _parse_version_tuple(req.versions.inventario if req.versions else None)
    ag_mode, ag_anio, ag_q = _parse_version_tuple(req.versions.agrupa_pozos if req.versions else None)

    def _compute():
        all_wells = container.load_enriched_inventory(
            release_id=req.release_id, mode=inv_mode, ejercicio_anio=inv_anio, quarter_code=inv_q
        )
        filtered = _apply_multi_filters(all_wells, req)
        active_umrs_raw = sorted({w.umr_id for w in filtered if w.umr_id})
        selected_files = [a.strip() for a in req.tecnicos_archivos if a.strip()]
        selected_docs = [d.strip() for d in req.tecnicos_documentos if d.strip()]
        records = container.load_tecnicos(
            req.marco,
            mode=ag_mode,
            ejercicio_anio=ag_anio,
            quarter_code=ag_q,
            include_raw_detail=True,
            source_filenames=selected_files or None,
            umr_ids=active_umrs_raw or None,
            documentos=selected_docs or None,
        )
        criteria = TecnicosQueryCriteria(
            marco=req.marco,
            archivos=tuple(req.tecnicos_archivos),
            sistema_unidades=req.sistema_unidades,
            horizonte_tecnico=req.horizonte_tecnico,
            documentos=tuple(req.tecnicos_documentos),
            categorias=tuple(req.tecnicos_categorias),
            inicio_mes=req.inicio_mes,
            fin_mes=req.fin_mes,
            profile_rate_mode=req.profile_rate_mode,
            include_post_fc_profiles=False,
            include_full_data=True,
        )
        return TecnicosDomainService.evaluate(records, filtered, criteria)

    res = await run_in_threadpool(_compute)
    rows = res.get("full_data", [])
    headers = list(rows[0].keys()) if rows else [
        "UMR ID", "Archivo", "Pozo/Perfil", "Cat_Actual", "AdR", "Area", "FECHA", "Fin de Concesión"
    ]

    if fmt == "xlsx":
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Volumenes Tecnicos"
        ws.append(headers)
        for row in rows:
            ws.append([row.get(h, "") for h in headers])
        buf = io.BytesIO()
        wb.save(buf)
        buf.seek(0)
        return StreamingResponse(
            buf,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": 'attachment; filename="volumenes_tecnicos.xlsx"'},
        )

    lines = ["\t".join(headers)]
    for row in rows:
        lines.append("\t".join(str(row.get(h, "")) for h in headers))
    txt_bytes = io.BytesIO("\n".join(lines).encode("utf-8"))
    return StreamingResponse(
        txt_bytes,
        media_type="text/tab-separated-values; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="volumenes_tecnicos.txt"'},
    )

