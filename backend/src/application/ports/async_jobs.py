"""Application Ports for Asynchronous File Ingestion (Hexagonal Architecture)."""
from __future__ import annotations

from pathlib import Path
from typing import AsyncIterator, BinaryIO, Optional, Protocol

from src.domain.entities.ingestion_job import IngestionJob, JobProgressEvent


class FileStoragePort(Protocol):
    """Secondary port for streaming uploaded files to temporary/shared storage."""

    def save_stream(self, filename: str, stream: BinaryIO) -> Path:
        ...

    def delete(self, path: str | Path) -> None:
        ...


class JobRepositoryPort(Protocol):
    """Secondary port for thread-safe persistence of IngestionJob state."""

    def create(self, job: IngestionJob) -> None:
        ...

    def get(self, job_id: str) -> Optional[IngestionJob]:
        ...

    def update_progress(
        self,
        job_id: str,
        *,
        status: str,
        progress_pct: int,
        stage: str,
        message: str,
        result: Optional[dict] = None,
        error: Optional[str] = None,
    ) -> Optional[IngestionJob]:
        ...


class EventPublisherPort(Protocol):
    """Secondary port for enqueuing ingestion jobs (RabbitMQ or In-Memory)."""

    def publish_ingestion(self, job: IngestionJob) -> None:
        ...


class ProgressBusPort(Protocol):
    """Secondary port for broadcasting real-time progress events to SSE subscribers."""

    def publish(self, event: JobProgressEvent) -> None:
        ...

    def subscribe(self, job_id: str) -> AsyncIterator[JobProgressEvent]:
        ...
