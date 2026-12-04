"""Endpoints de Validación de Ingesta Nivel 1 y Auditoría QA/QC Nivel 2.

Arquitectura Hexagonal: Primary/Driving Adapter (FastAPI Router).
Expone validación pre-flight (dry-run) y auditoría profunda de calidad sobre datasets cargados.
"""
from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field

from src.bootstrap.container import get_container
from src.domain.entities.validation_results import (
    IngestionValidationReport,
    SourceMasterType,
)
from src.domain.services.qaqc_domain_service import PolarsQaqcAuditEngine
from src.infrastructure.loaders.ingestion_validator_adapter import (
    IngestionMasterFileValidatorAdapter,
)

router = APIRouter(prefix="/validation", tags=["validation"])
_validator = IngestionMasterFileValidatorAdapter()
_qaqc_engine = PolarsQaqcAuditEngine()


class ValidationResponseDto(BaseModel):
    is_valid: bool
    source_type: str
    file_name: str
    total_rows_read: int
    accepted_rows_count: int
    rejected_rows_count: int
    errors: List[Dict[str, Any]]
    warnings: List[Dict[str, Any]]
    metadata: Dict[str, Any]


@router.post("/preflight-upload", response_model=ValidationResponseDto, summary="Validación estructural previa (Dry-Run)")
async def preflight_validate_file(
    file: UploadFile = File(..., description="Archivo Excel (.xlsx, .xlsm, .xlsb)"),
    source_type: SourceMasterType = Form(SourceMasterType.INVENTARIOS, description="Carpeta maestra destino"),
):
    """Ejecuta validaciones Nivel 1 (formato, hojas obligatorias, columnas, dropna coordenadas)

    sin persistir cambios en base de datos.
    """
    filename = file.filename or "upload.xlsx"
    ext = Path(filename).suffix.lower()

    with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp:
        tmp_path = Path(tmp.name)
        content = await file.read()
        tmp_path.write_bytes(content)

    try:
        report = _validator.validate_file(tmp_path, source_type)
        return ValidationResponseDto(
            is_valid=report.is_valid,
            source_type=report.source_type.value,
            file_name=filename,
            total_rows_read=report.total_rows_read,
            accepted_rows_count=report.accepted_rows_count,
            rejected_rows_count=report.rejected_rows_count,
            errors=[e.__dict__ for e in report.errors],
            warnings=[w.__dict__ for w in report.warnings],
            metadata=report.metadata,
        )
    finally:
        try:
            tmp_path.unlink(missing_ok=True)
        except Exception:
            pass


@router.get("/qaqc/audit", summary="Ejecuta auditoría QA/QC Nivel 2 sobre el dataset actual")
async def get_qaqc_audit(
    marco: str = "SEC",
    category_mode: str = "NUEVA",
    mode: str = "ACTUAL",
    ejercicio_anio: Optional[int] = None,
    quarter_code: Optional[str] = None,
):
    """Ejecuta el motor de calidad vectorizado en Polars sobre el inventario activo en memoria."""
    container = get_container()
    wells = await run_in_threadpool(
        container.load_enriched_inventory,
        mode=mode,
        ejercicio_anio=ejercicio_anio,
        quarter_code=quarter_code,
    )
    if not wells:
        return {
            "total_wells_evaluated": 0,
            "anomalous_wells_count": 0,
            "anomalous_well_ids": [],
            "duplicate_groups_count": 0,
            "anomalies": {},
        }

    type_wells = await run_in_threadpool(
        container.load_type_wells,
        mode=mode,
        ejercicio_anio=ejercicio_anio,
        quarter_code=quarter_code,
    )

    from src.domain.services.polars_vector_engines import PolarsDomainConverter
    df_polars = await run_in_threadpool(
        PolarsDomainConverter.wells_to_polars,
        wells,
        marco,
        category_mode,
        type_wells,
    )

    audit_summary = await run_in_threadpool(_qaqc_engine.audit_inventory, df_polars)
    return {
        "total_wells_evaluated": audit_summary.total_wells_evaluated,
        "anomalous_wells_count": audit_summary.anomalous_wells_count,
        "anomalous_well_ids": audit_summary.anomalous_well_ids,
        "duplicate_groups_count": audit_summary.duplicate_groups_count,
        "anomalies": {
            "coords_x": [a.__dict__ for a in audit_summary.coords_x_anomalies],
            "coords_y": [a.__dict__ for a in audit_summary.coords_y_anomalies],
            "dist_boca_lp": [a.__dict__ for a in audit_summary.boca_lp_dist_anomalies],
            "nulls_zeros": [a.__dict__ for a in audit_summary.null_and_zero_anomalies],
            "eur_outliers": [a.__dict__ for a in audit_summary.eur_outlier_anomalies],
        },
    }
