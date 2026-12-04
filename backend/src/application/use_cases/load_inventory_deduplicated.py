"""Load Inventory Use Case with Deduplication (Hexagonal Architecture).

Extends the original load_inventory.py to add 100% solid duplicate prevention
using SHA256 content hashing and database-level checks.

Patrón hexagonal: La use case depende del puerto IDeduplicationService
definido en el dominio, y la infraestructura concreta está en
infrastructure/deduplication.py.
"""

import tempfile
import shutil
from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from starlette.concurrency import run_in_threadpool
from pathlib import Path

from src.application.use_cases.load_inventory import (
    _process_uploaded_excel_high_perf,
    router as original_router,
)
from src.application.ports.deduplication_port import (
    IDeduplicationService,
    DeduplicationResult,
)
from src.infrastructure.deduplication import Sha256DeduplicationService


# Instancia concreta del servicio de deduplicación
dedup_service: IDeduplicationService = Sha256DeduplicationService()


EXACT_MESSAGE = "YA EXISTE LA INFORMACION QUE INTENTA SUBIR!"

def _check_deduplication(
    file_sha256: str,
    domain_code: str,
    marco_code: str,
    ejercicio_anio: int,
    quarter_code: str,
) -> DeduplicationResult:
    """Verificar si el archivo ya fue cargado (mismo hash + mismo período).

    Returns:
        DeduplicationResult con el estado y release_id si ya existe.
    """
    # 1. Verificar si es duplicado exacto (mismo hash + mismo período)
    if dedup_service.is_duplicate(
        file_sha256=file_sha256,
        domain_code=domain_code,
        marco_code=marco_code,
        ejercicio_anio=ejercicio_anio,
        quarter_code=quarter_code,
    ):
        # 2. Obtener el release_id existente
        existing_id = dedup_service.get_existing_release(
            domain_code=domain_code,
            marco_code=marco_code,
            ejercicio_anio=ejercicio_anio,
            quarter_code=quarter_code,
            file_sha256=file_sha256,
        )
        return DeduplicationResult(
            status=DeduplicationResult.EXISTING_RELEASE,
            release_id=existing_id,
            message=EXACT_MESSAGE,
        )

    # 3. No es duplicado - es un nuevo archivo
    return DeduplicationResult(
        status=DeduplicationResult.NEW_FILE,
        message="Archivo nuevo - se procederá con el carga normal.",
    )


router = APIRouter(tags=["inventory"])


@router.post(
    "/load-inventory-deduplicated",
    summary="Cargar inventario con prevención de duplicados sólida",
)
async def load_inventory_deduplicated(
    file: UploadFile = File(...),
    ejercicio_anio: int = Form(default=2026),
    quarter_code: str = Form(default="Q3"),
    marco_code: str = Form(default="AMBOS"),
    revision_label: Optional[str] = Form(default=None),
    created_by: str = Form(default="user"),
):
    """Cargar un libro Excel con prevención de duplicados 100% sólida.

    Mecanismo:
    1. Compute SHA256 del archivo entrante
    2. Verificar en BD si existe un release con ese hash + mismo período
    3. Si existe → retornar release_id existente (no crear duplicado)
    4. Si no existe → proceder con carga normal creando nuevo release
    """
    filename_lower = (file.filename or "").lower()
    if not (filename_lower.endswith(".xlsx") or filename_lower.endswith(".xlsm")):
        raise HTTPException(
            status_code=400,
            detail="Formato de archivo no soportado. Use Excel (.xlsx, .xlsm).",
        )

    q_norm = (quarter_code or "Q3").strip().upper()
    from src.domain.entities.masters import VALID_QUARTER_CODES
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
        # PASO 0: Compute SHA256 ANTES de procesar (para deduplicación)
        file_sha256 = Sha256DeduplicationService.compute_sha256(tmp_path)

        # PASO 1: Verificar deduplicación
        dedup_result = _check_deduplication(
            file_sha256=file_sha256,
            domain_code="INVENTARIO",
            marco_code=marco_code.strip().upper(),
            ejercicio_anio=ejercicio_anio,
            quarter_code=q_norm,
        )

        if dedup_result.is_existing:
            # Archivo ya existe - retornar release existente
            from src.infrastructure.persistence.container import get_release_repository
            rel_repo = get_release_repository()
            existing_rel = rel_repo.get_release(dedup_result.release_id)

            if existing_rel is None:
                raise HTTPException(
                    status_code=404,
                    detail=f"Release {dedup_result.release_id} no encontrado en BD (inconsistencia de deduplicación).",
                )

            # Resetear puntero del archivo para posible re-procesamiento
            file.file.seek(0)

            return {
                "status": "duplicate_prevented",
                "engine": "polars-rust-simd + parquet + der_v1",
                "filename": file.filename,
                "message": dedup_result.message,
                "release_id": existing_rel.release_id,
                "release_status": existing_rel.status_code,
                "ejercicio_anio": existing_rel.ejercicio_anio,
                "quarter_code": existing_rel.quarter_code,
                "sha256_manifest": existing_rel.sha256_manifest,
                "records_processed": 0,
                "db_status": existing_rel.status_code.lower(),
                "is_duplicate": True,
                "duplicate_message": dedup_result.message,
            }

        # PASO 2: Si no es duplicado, proceder con carga normal
        file.file.seek(0)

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

        # Agregar información de deduplicación al resultado
        result["is_duplicate"] = False
        result["duplicate_message"] = None

        return {
            "status": "success",
            "engine": "polars-rust-simd + parquet + der_v1",
            "filename": file.filename,
            "release_id": result["release_id"],
            "release_status": result["status_code"],
            "ejercicio_anio": result["ejercicio_anio"],
            "quarter_code": result["quarter_code"],
            "sha256_manifest": result["sha256_manifest"],
            "records_processed": result["wells_count"],
            "rows_loaded": result["wells_count"],
            "hub_matched": result["hub_matched"],
            "db_status": result["db_status"],
            "parquet_cache": result["parquet_cache"],
            "kpis": result["kpis"],
            "elapsed_ms": result["elapsed_ms"],
            "is_duplicate": False,
            "duplicate_message": None,
            "message": (
                f"Archivo '{file.filename}' cargado en DRAFT (release_id={result['release_id']}, "
                f"{result['ejercicio_anio']} {result['quarter_code']}) en {result['elapsed_ms']} ms."
            ),
        }

    except HTTPException:
        raise
    except Exception as e:
        import traceback
        traceback.print_exc()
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