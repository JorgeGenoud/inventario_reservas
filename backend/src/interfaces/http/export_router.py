"""Endpoints HTTP de exportación streaming Excel/TXT (UC-16, UC-19)."""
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
    ClassificationSummaryDomainService,
    LegendAndCategoryBalanceDomainService,
    QaqcAuditDomainService,
)
from src.domain.services.join_engines import (
    AnnualPlanMatchingDomainService,
    normalize_key,
)
from src.infrastructure.loaders.polars_excel_adapters import PolarsXlsxWriterStreamingExporter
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


def _build_report_polars_dataframe(
    container: MastersDependencyContainer,
    req: MultiFilterInventoryRequest,
    report_type: str = "inventory",
):
    import polars as pl
    inv_mode, inv_anio, inv_q = _parse_version_tuple(req.versions.inventario if req.versions else None)
    all_wells = container.load_enriched_inventory(
        release_id=req.release_id, mode=inv_mode, ejercicio_anio=inv_anio, quarter_code=inv_q
    )
    filtered = _apply_multi_filters(all_wells, req)
    rt = (report_type or "inventory").strip().lower()

    if rt == "qaqc":
        ag_mode, ag_anio, ag_q = _parse_version_tuple(req.versions.agrupa_pozos if req.versions else None)
        type_wells = container.load_type_wells(mode=ag_mode, ejercicio_anio=ag_anio, quarter_code=ag_q)
        audit = QaqcAuditDomainService().run_full_audit(filtered, req.marco, type_wells=type_wells)
        rows = []
        for rule in audit.get("rules", []):
            for item in rule.get("sample_anomalies", []):
                rows.append({
                    "rule_id": rule["rule_id"],
                    "rule_name": rule["rule_name"],
                    "severity": rule["severity"],
                    "pozo_dbu": item.get("pozo_dbu", ""),
                    "area": item.get("area", ""),
                    "detail": item.get("detail", ""),
                })
        return pl.DataFrame(rows) if rows else pl.DataFrame({"status": ["Sin anomalías QA/QC"]})

    if rt == "classification":
        summary = ClassificationSummaryDomainService.compute_summary(filtered, req.marco, req.category_mode)
        rows = summary.get("reservas_detail", []) + summary.get("reservas_cumulative", [])
        return pl.DataFrame(rows) if rows else pl.DataFrame({"status": ["Sin datos"]})

    if rt == "balance":
        data = LegendAndCategoryBalanceDomainService.build_legends_and_balance(
            filtered, "CAT_RES", req.marco, req.category_mode
        )
        rows = data.get("category_migration_balance", {}).get("rows", [])
        return pl.DataFrame(rows) if rows else pl.DataFrame({"status": ["Sin datos"]})

    if rt == "pa_compare":
        pa_wells = container.load_pa()
        comp = AnnualPlanMatchingDomainService.compare_pa_vs_inventory(pa_wells, filtered)
        rows = comp.get("matched", []) + comp.get("pa_only", [])
        return pl.DataFrame(rows) if rows else pl.DataFrame({"status": ["Sin datos"]})

    return PolarsDomainConverter.wells_to_polars(filtered, req.marco, req.category_mode)


@router.post("/masters/export/excel", summary="UC-16: ADR-005 - Exportación Excel Streaming Multi-Reporte con Polars + XlsxWriter + BytesIO (< 1s)")
@limiter.limit("30/minute")
async def uc16_export_filtered_inventory_excel(
    request: Request,
    req: MultiFilterInventoryRequest,
    report_type: str = Query(default="inventory", description="inventory | qaqc | classification | balance | pa_compare"),
    container: MastersDependencyContainer = Depends(get_container),
):
    def _generate_buffer():
        df_polars = _build_report_polars_dataframe(container, req, report_type)
        return PolarsXlsxWriterStreamingExporter.export_dataframe_to_bytes(
            df_polars, sheet_name=f"{report_type}_{req.marco}"[:31]
        )

    buffer = await run_in_threadpool(_generate_buffer)
    filename = f"{report_type}_polars_{req.marco.lower()}.xlsx"
    return StreamingResponse(
        buffer,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/masters/export/txt", summary="UC-19: Exportación Streaming TXT Tabulado (TSV) Multi-Reporte con Polars (< 10 ms)")
@limiter.limit("30/minute")
async def uc19_export_filtered_inventory_txt(
    request: Request,
    req: MultiFilterInventoryRequest,
    report_type: str = Query(default="inventory", description="inventory | qaqc | classification | balance | pa_compare"),
    container: MastersDependencyContainer = Depends(get_container),
):
    def _generate_buffer():
        df_polars = _build_report_polars_dataframe(container, req, report_type)
        return PolarsXlsxWriterStreamingExporter.export_dataframe_to_tsv_bytes(df_polars)

    buffer = await run_in_threadpool(_generate_buffer)
    filename = f"{report_type}_polars_{req.marco.lower()}_tabulado.txt"
    return StreamingResponse(
        buffer,
        media_type="text/tab-separated-values; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )

