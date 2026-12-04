"""Domain Entity and Value Objects for Asynchronous Master File Ingestion."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, Literal, Optional, Tuple

MASTER_FOLDERS: Tuple[str, ...] = (
    "00-Archivos_Pivot",
    "01-Inventarios",
    "02-Agrupa Pozos",
    "03-RES-REC",
    "04-Poligonos KMZ",
    "05-PA",
)

PERIOD_MASTERS: Tuple[str, ...] = (
    "01-Inventarios",
    "02-Agrupa Pozos",
    "03-RES-REC",
)

GLOBAL_MASTERS: Tuple[str, ...] = (
    "00-Archivos_Pivot",
    "04-Poligonos KMZ",
    "05-PA",
)

JobStatus = Literal["QUEUED", "PROCESSING", "COMPLETED", "FAILED"]
DraftFlag = Literal["TRUE", "FALSE"]


def _utc_iso_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(frozen=True)
class EventoProgresoCarga:
    """Immutable progress event emitted during background master processing."""

    job_id: str
    status: JobStatus
    progress_pct: int
    stage: str
    message: str
    master_folder: str
    filename: str
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    timestamp: str = field(default_factory=_utc_iso_now)


@dataclass
class TareaCargaArchivo:
    """Entity representing an asynchronous master file ingestion job."""

    job_id: str
    master_folder: str
    filename: str
    file_path: str
    marco: str = "SEC"
    ejercicio_anio: Optional[int] = None
    quarter_code: Optional[str] = None
    draft: DraftFlag = "FALSE"
    status: JobStatus = "QUEUED"
    progress_pct: int = 0
    stage: str = "Encolado"
    message: str = "Archivo recibido, en cola para procesamiento"
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    created_at: str = field(default_factory=_utc_iso_now)
    updated_at: str = field(default_factory=_utc_iso_now)

    def to_event(self) -> "EventoProgresoCarga":
        return EventoProgresoCarga(
            job_id=self.job_id,
            status=self.status,
            progress_pct=self.progress_pct,
            stage=self.stage,
            message=self.message,
            master_folder=self.master_folder,
            filename=self.filename,
            result=self.result,
            error=self.error,
            timestamp=self.updated_at,
        )


JobProgressEvent = EventoProgresoCarga
IngestionJob = TareaCargaArchivo
