"""Load Inventory Use Case Router (DER_v1 + Polars + Parquet).

Handles uploading and processing inventory data files (.xlsm, .xlsx).
Creates a DRAFT release in `dataset_releases` tagged with (ejercicio_anio, quarter_code Q1..Q4)
and persists normalized workbooks + wells into `inventory_workbooks` and `inventory_well_records`.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
import shutil
import tempfile
import time
from typing import Optional
import uuid

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from starlette.concurrency import run_in_threadpool

from src.bootstrap.container import get_container
from src.domain.entities.masters import (
    VALID_QUARTER_CODES,
    WorkbookInicioMetadata,
)
from src.domain.entities.validation_results import SourceMasterType
from src.domain.exceptions import ValidationFailedError
from src.infrastructure.loaders.ingestion_validator_adapter import IngestionMasterFileValidatorAdapter
from src.domain.services.join_engines import PivotEnrichmentService
from src.domain.services.polars_vector_engines import (
    PolarsDomainConverter,
    PolarsVectorizedCalculationService,
)
from src.infrastructure.persistence.container import get_repositories

router = APIRouter(tags=["inventory"])


def _compute_file_sha256(file_path: Path) -> str:
    h = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _process_uploaded_excel_high_perf(
    tmp_path: Path,
    original_filename: str,
    ejercicio_anio: int = 2026,
    quarter_code: str = "Q3",
    marco_code: str = "AMBOS",
    revision_label: Optional[str] = None,
    created_by: str = "user",
    require_db_persistence: bool = False,
    as_draft: bool = False,
    upload_id: Optional[str] = None,
):
    """Pipeline de alta performance al subir un Excel (DER_v1 DRAFT + Polars):
    1) Parsea las 7 etapas del inventario y enriquece con Maestros Pivot (Hub/AdR y GOR).
    2) Convierte a Polars DataFrame columnar (Apache Arrow) y persiste snapshot binario Parquet (zstd).
    3) Calcula KPIs vectorizados en Polars (Rust SIMD).
    4) Crea un lote `DRAFT` en `dataset_releases` (Q1..Q4) y persiste en `inventory_workbooks` + `inventory_well_records`.
    """
    # PASO 0: Ingestion Pre-Flight Guard (Fail-Fast)
    validator = IngestionMasterFileValidatorAdapter()
    validation_report = validator.validate_file(tmp_path, SourceMasterType.INVENTARIOS)
    if not validation_report.is_valid:
        error_msgs = [f"[{e.rule_code}] {e.message}" for e in validation_report.errors]
        raise ValidationFailedError(
            message=f"El archivo '{original_filename}' no supera las validaciones obligatorias de estructura.",
            errors=error_msgs,
            warnings=[f"[{w.warning_code}] {w.message}" for w in validation_report.warnings],
            total_rows_read=validation_report.total_rows_read,
            accepted_rows_count=validation_report.accepted_rows_count,
            filename=original_filename,
        )

    t0 = time.perf_counter()
    container = get_container()

    file_sha = _compute_file_sha256(tmp_path)
    wells = container.inventory_loader.load_from_path(tmp_path)
    for w in wells:
        w.archivo_origen = original_filename

    repos = get_repositories()
    pivot_repo = repos["pivot"]
    hub = pivot_repo.load_hub_adr_rules()
    gor = pivot_repo.load_gor_poti()

    wells, matched_hub = PivotEnrichmentService.enrich_wells(wells, hub, gor)

    df_polars = PolarsDomainConverter.wells_to_polars(wells, "SEC", "NUEVA")
    safe_uid = upload_id or uuid.uuid4().hex
    parquet_path = container.polars_cache.cache_dir / f"upload_{safe_uid}.parquet"
    if not df_polars.is_empty():
        df_polars.write_parquet(parquet_path, compression="zstd")

    kpis = PolarsVectorizedCalculationService.compute_kpis_vectorized(df_polars, "SEC")

    release_id: Optional[int] = None
    db_records = 0
    db_status = "cached_in_polars_parquet_only"
    try:
        from src.config.app_config import App_config

        rel_repo = repos["release"]
        inv_repo = repos["inventory"]
        rev = revision_label or f"Upload_{Path(original_filename).stem}"[:50]
        rel = rel_repo.upsert_period_release(
            domain_code="INVENTARIO",
            marco_code=marco_code,
            ejercicio_anio=ejercicio_anio,
            quarter_code=quarter_code,
            revision_label=rev,
            sha256_manifest=file_sha,
            created_by=created_by,
            nombre_archivo=original_filename,
            reference_year=App_config.anio_actual,
            reference_quarter=App_config.q_actual,
            as_draft=as_draft,
        )
        release_id = rel.release_id
        status_code = rel.status_code
        if wells:
            w0 = wells[0]
            meta = WorkbookInicioMetadata(
                source_file=original_filename,
                area=w0.area,
                fluido_principal=w0.fluido_principal,
                trimestre=w0.trimestre,
                umr_id=w0.umr_id,
                adr=w0.adr,
                fin_concesion=w0.fin_concesion,
                ejercicio=w0.ejercicio,
            )
            db_records = inv_repo.save_workbook_and_wells(
                release_id=rel.release_id,
                source_filename=original_filename,
                file_sha256=file_sha,
                inicio_meta=meta,
                wells=wells,
            )
        db_status = f"persisted_{str(status_code).lower()}_der_v1"
    except Exception:
        if require_db_persistence:
            raise
        status_code = "CACHED"
        db_records = len(wells)
        db_status = "cached_in_polars_parquet_only"

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return {
        "release_id": release_id,
        "status_code": status_code,
        "ejercicio_anio": ejercicio_anio,
        "quarter_code": quarter_code,
        "marco_code": marco_code,
        "sha256_manifest": file_sha,
        "wells_count": len(wells),
        "hub_matched": matched_hub,
        "db_records": db_records,
        "db_status": db_status,
        "parquet_cache": str(parquet_path),
        "kpis": kpis,
        "elapsed_ms": elapsed_ms,
    }


@router.post("/load-inventory", summary="Cargar inventario en estado DRAFT (DER_v1 + Polars + Parquet)")
async def load_inventory(
    file: UploadFile = File(...),
    ejercicio_anio: int = Form(default=2026),
    quarter_code: str = Form(default="Q3"),
    marco_code: str = Form(default="AMBOS"),
    revision_label: Optional[str] = Form(default=None),
    created_by: str = Form(default="user"),
):
    """Carga un libro Excel (.xlsm, .xlsx), lo procesa con Polars y crea un lote DRAFT en MariaDB (DER_v1)."""
    filename_lower = (file.filename or "").lower()
    if not (filename_lower.endswith(".xlsx") or filename_lower.endswith(".xlsm")):
        raise HTTPException(
            status_code=400,
            detail="Formato de archivo no soportado. Use Excel (.xlsx, .xlsm).",
        )

    q_norm = (quarter_code or "Q3").strip().upper()
    if q_norm not in VALID_QUARTER_CODES:
        raise HTTPException(
            status_code=400,
            detail=f"quarter_code inválido '{quarter_code}'. Valores permitidos: {', '.join(VALID_QUARTER_CODES)}.",
        )

    suffix = Path(file.filename).suffix
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        shutil.copyfileobj(file.file, tmp)
        tmp_path = Path(tmp.name)

    try:
        result = await run_in_threadpool(
            _process_uploaded_excel_high_perf,
            tmp_path,
            file.filename,
            ejercicio_anio,
            q_norm,
            marco_code.strip().upper(),
            revision_label,
            created_by,
        )
    except ValidationFailedError as exc:
        raise HTTPException(status_code=422, detail=exc.to_dict())
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error al procesar el archivo Excel: {str(e)}",
        )
    finally:
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except Exception:
                pass

    return {
        "status": "success",
        "engine": "polars-rust-simd + pyarrow-parquet + der_v1",
        "filename": file.filename,
        "release_id": result["release_id"],
        "release_status": result["status_code"],
        "ejercicio_anio": result["ejercicio_anio"],
        "quarter_code": result["quarter_code"],
        "marco_code": result["marco_code"],
        "sha256_manifest": result["sha256_manifest"],
        "records_processed": result["wells_count"],
        "rows_loaded": result["wells_count"],
        "hub_matched": result["hub_matched"],
        "db_status": result["db_status"],
        "parquet_cache": result["parquet_cache"],
        "kpis": result["kpis"],
        "kpis_polars": result["kpis"],
        "elapsed_ms": result["elapsed_ms"],
        "message": (
            f"Archivo '{file.filename}' cargado en DRAFT (release_id={result['release_id']}, "
            f"{result['ejercicio_anio']} {result['quarter_code']}) en {result['elapsed_ms']} ms."
        ),
    }
