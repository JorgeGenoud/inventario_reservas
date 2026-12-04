"""Application Use Cases for Non-Blocking Master File Ingestion."""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any, BinaryIO, Dict, Optional
import uuid

from src.application.ports.async_jobs import (
    EventPublisherPort,
    FileStoragePort,
    JobRepositoryPort,
    ProgressBusPort,
)
from src.domain.entities.ingestion_job import (
    GLOBAL_MASTERS,
    IngestionJob,
    MASTER_FOLDERS,
    PERIOD_MASTERS,
)
from src.domain.exceptions import ValidationFailedError

ALLOWED_EXTENSIONS_BY_MASTER: Dict[str, tuple[str, ...]] = {
    "00-Archivos_Pivot": (".xlsx", ".xlsm"),
    "01-Inventarios": (".xlsx", ".xlsm"),
    "02-Agrupa Pozos": (".xlsx", ".xlsm"),
    "03-RES-REC": (".xlsx", ".xlsm", ".xlsb"),
    "04-Poligonos KMZ": (".kmz", ".kml"),
    "05-PA": (".xlsx", ".xlsm"),
}


class SubmitMasterIngestionUseCase:
    """Lightweight ingestion use case: stages file, registers job, enqueues task."""

    def __init__(
        self,
        storage: FileStoragePort,
        job_repo: JobRepositoryPort,
        publisher: EventPublisherPort,
        progress_bus: ProgressBusPort,
    ) -> None:
        self._storage = storage
        self._job_repo = job_repo
        self._publisher = publisher
        self._progress_bus = progress_bus

    def execute(
        self,
        *,
        master_folder: str,
        filename: str,
        stream: BinaryIO,
        marco: str = "SEC",
        ejercicio_anio: Optional[int] = None,
        quarter_code: Optional[str] = None,
        draft: str = "FALSE",
    ) -> IngestionJob:
        if master_folder not in MASTER_FOLDERS:
            raise ValueError(
                f"Maestro inválido '{master_folder}'. Permitidos: {', '.join(MASTER_FOLDERS)}"
            )

        draft_norm = (draft if isinstance(draft, str) else "").strip().upper()
        if draft_norm not in ("TRUE", "FALSE"):
            raise ValueError(
                "El parámetro 'draft' es obligatorio y debe ser exactamente 'TRUE' o 'FALSE'."
            )

        if master_folder in GLOBAL_MASTERS and draft_norm == "TRUE":
            raise ValueError(
                f"El maestro '{master_folder}' no admite modo DRAFT. Solo Inventario, Agrupa Pozos y RES-REC pueden cargarse como DRAFT."
            )

        suffix = Path(filename or "").suffix.lower()
        allowed = ALLOWED_EXTENSIONS_BY_MASTER[master_folder]
        if suffix not in allowed:
            raise ValueError(
                f"Extensión '{suffix}' no soportada para {master_folder}. Permitidas: {', '.join(allowed)}"
            )

        if master_folder in GLOBAL_MASTERS:
            resolved_anio: Optional[int] = None
            resolved_quarter: Optional[str] = None
        else:
            if ejercicio_anio is None:
                raise ValueError(f"{master_folder} requiere año (ejercicio_anio).")
            q_norm = (quarter_code or "").strip().upper()
            if q_norm not in ("Q1", "Q2", "Q3", "Q4"):
                raise ValueError(f"{master_folder} requiere trimestre válido (Q1..Q4).")
            resolved_anio = int(ejercicio_anio)
            resolved_quarter = q_norm

        staged_path = self._storage.save_stream(filename, stream)
        job = IngestionJob(
            job_id=uuid.uuid4().hex,
            master_folder=master_folder,
            filename=Path(filename).name,
            file_path=str(staged_path),
            marco=(marco or "SEC").strip().upper(),
            ejercicio_anio=resolved_anio,
            quarter_code=resolved_quarter,
            draft=draft_norm,  # type: ignore[arg-type]
        )
        self._job_repo.create(job)
        self._progress_bus.publish(job.to_event())
        self._publisher.publish_ingestion(job)
        return job


class ProcessMasterIngestionUseCase:
    """Worker use case: processes staged master file via OCP handler registry."""

    def __init__(
        self,
        job_repo: JobRepositoryPort,
        progress_bus: ProgressBusPort,
        handlers: Optional[Dict[str, Any]] = None,
    ) -> None:
        from src.application.use_cases.ingestion_handlers import build_default_ingestion_handlers

        self._job_repo = job_repo
        self._progress_bus = progress_bus
        self._handlers = handlers if handlers is not None else build_default_ingestion_handlers()

    def _emit(
        self,
        job_id: str,
        *,
        status: str,
        pct: int,
        stage: str,
        message: str,
        result: Dict[str, Any] | None = None,
        error: str | None = None,
    ) -> None:
        updated = self._job_repo.update_progress(
            job_id,
            status=status,
            progress_pct=pct,
            stage=stage,
            message=message,
            result=result,
            error=error,
        )
        if updated is not None:
            self._progress_bus.publish(updated.to_event())

    def execute(self, job: IngestionJob) -> None:
        staged = Path(job.file_path)
        try:
            self._emit(
                job.job_id,
                status="PROCESSING",
                pct=10,
                stage="Validando archivo",
                message=f"Validando {job.filename} para {job.master_folder}...",
            )

            if not staged.exists():
                raise FileNotFoundError(f"Archivo en staging no encontrado: {staged}")

            handler = self._handlers.get(job.master_folder)
            if handler is None:
                raise ValueError(f"No hay handler de ingesta registrado para '{job.master_folder}'.")

            from src.application.use_cases.masters_pipeline import get_container

            container = get_container()

            file_sha = ""
            if job.master_folder != "01-Inventarios":
                self._emit(
                    job.job_id,
                    status="PROCESSING",
                    pct=25,
                    stage="Validando estructura",
                    message=f"Verificando integridad y estructura de {job.filename} ({job.master_folder})...",
                )
                h = hashlib.sha256()
                with open(staged, "rb") as f_sha:
                    for chunk in iter(lambda: f_sha.read(65536), b""):
                        h.update(chunk)
                file_sha = h.hexdigest()
                self._emit(
                    job.job_id,
                    status="PROCESSING",
                    pct=50,
                    stage="Parseando y persistiendo maestro",
                    message=f"Leyendo y persistiendo {job.filename} en base de datos ({job.master_folder})...",
                )

            exec_result = handler.handle(job, staged, file_sha, container, self._emit)

            self._emit(
                job.job_id,
                status="PROCESSING",
                pct=85,
                stage="Actualizando caché",
                message="Invalidando cachés tras confirmar persistencia en BD...",
            )
            container.invalidate_db_cache()

            final_result = (
                exec_result.custom_result
                if exec_result.custom_result is not None
                else {
                    "master_folder": job.master_folder,
                    "nombre_archivo": job.filename,
                    "records_loaded": exec_result.records_loaded,
                    "release_ids": exec_result.release_ids,
                    "ejercicio_anio": job.ejercicio_anio,
                    "quarter_code": job.quarter_code,
                    "draft": job.draft,
                }
            )
            final_msg = (
                exec_result.custom_message
                or f"{job.filename} actualizado en {job.master_folder} ({exec_result.records_loaded} registros)."
            )
            self._emit(
                job.job_id,
                status="COMPLETED",
                pct=100,
                stage="Completado",
                message=final_msg,
                result=final_result,
            )
        except ValidationFailedError as exc:
            self._emit(
                job.job_id,
                status="FAILED",
                pct=100,
                stage="Validación rechazada",
                message=exc.message,
                result=exc.to_dict(),
                error=exc.message,
            )
        except Exception as exc:
            self._emit(
                job.job_id,
                status="FAILED",
                pct=100,
                stage="Error",
                message=f"Error procesando {job.filename}: {exc}",
                error=str(exc),
            )
        finally:
            if staged.exists():
                try:
                    staged.unlink()
                except Exception:
                    pass
            if len(staged.parent.name) == 32:
                try:
                    staged.parent.rmdir()
                except Exception:
                    pass
