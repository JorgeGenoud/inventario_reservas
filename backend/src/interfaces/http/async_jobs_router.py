"""Primary Adapter (FastAPI) + Composition Root for Asynchronous Master Ingestion."""
from __future__ import annotations

from dataclasses import asdict
import json
from typing import AsyncIterator, Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import JSONResponse, StreamingResponse

from src.application.use_cases.async_ingestion import (
    ProcessMasterIngestionUseCase,
    SubmitMasterIngestionUseCase,
)
from src.domain.entities.ingestion_job import MASTER_FOLDERS
from src.infrastructure.async_jobs.job_repository_adapter import (
    InMemoryProgressBus,
    ThreadSafeInMemoryJobRepository,
)
from src.infrastructure.async_jobs.local_storage_adapter import LocalTempFileStorageAdapter
from src.infrastructure.async_jobs.task_queue_adapters import build_event_publisher

router = APIRouter(tags=["async-jobs"])

# Composition Root (DI)
_JOB_REPO = ThreadSafeInMemoryJobRepository()
_PROGRESS_BUS = InMemoryProgressBus()
_FILE_STORAGE = LocalTempFileStorageAdapter()
_PROCESSOR = ProcessMasterIngestionUseCase(job_repo=_JOB_REPO, progress_bus=_PROGRESS_BUS)
_PUBLISHER = build_event_publisher(worker_handler=_PROCESSOR.execute)
_SUBMIT_UC = SubmitMasterIngestionUseCase(
    storage=_FILE_STORAGE,
    job_repo=_JOB_REPO,
    publisher=_PUBLISHER,
    progress_bus=_PROGRESS_BUS,
)


@router.post(
    "/jobs/ingestion",
    status_code=202,
    summary="Subida asíncrona no bloqueante para los 6 maestros (202 Accepted + job_id)",
)
async def submit_master_ingestion(
    file: UploadFile = File(...),
    master_folder: str = Form(default="01-Inventarios"),
    marco: str = Form(default="SEC"),
    ejercicio_anio: Optional[int] = Form(default=None),
    quarter_code: Optional[str] = Form(default=None),
    draft: str = Form(...),
):
    if master_folder not in MASTER_FOLDERS:
        raise HTTPException(
            status_code=400,
            detail=f"master_folder inválido '{master_folder}'. Permitidos: {', '.join(MASTER_FOLDERS)}",
        )
    draft_norm = (draft or "").strip().upper()
    if draft_norm not in ("TRUE", "FALSE"):
        raise HTTPException(
            status_code=400,
            detail="El parámetro 'draft' es obligatorio y debe ser exactamente 'TRUE' o 'FALSE'.",
        )
    try:
        job = _SUBMIT_UC.execute(
            master_folder=master_folder,
            filename=file.filename or "upload.xlsx",
            stream=file.file,
            marco=marco,
            ejercicio_anio=ejercicio_anio,
            quarter_code=quarter_code,
            draft=draft_norm,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return JSONResponse(
        status_code=202,
        content={
            "status": job.status,
            "job_id": job.job_id,
            "master_folder": job.master_folder,
            "filename": job.filename,
            "progress_pct": job.progress_pct,
            "stage": job.stage,
            "message": job.message,
        },
    )


@router.get("/jobs/{job_id}", summary="Consultar estado actual de un job de ingesta")
async def get_ingestion_job_status(job_id: str):
    job = _JOB_REPO.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' no encontrado")
    return asdict(job.to_event())


@router.get("/jobs/{job_id}/events", summary="Stream SSE de progreso de procesamiento en backend")
async def stream_ingestion_job_events(job_id: str):
    job = _JOB_REPO.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' no encontrado")

    async def event_stream() -> AsyncIterator[str]:
        current = _JOB_REPO.get(job_id)
        if current is not None:
            yield f"data: {json.dumps(asdict(current.to_event()), ensure_ascii=False)}\n\n"
            if current.status in ("COMPLETED", "FAILED"):
                return

        async for event in _PROGRESS_BUS.subscribe(job_id):
            if event is None:
                yield ": heartbeat\n\n"
                continue
            yield f"data: {json.dumps(asdict(event), ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
