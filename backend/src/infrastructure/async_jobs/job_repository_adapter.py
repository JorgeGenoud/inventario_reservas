"""Secondary Adapters: Thread-Safe Job Repository & SSE Progress Bus."""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import threading
from typing import AsyncIterator, Dict, List, Optional

from src.domain.entities.ingestion_job import IngestionJob, JobProgressEvent


class ThreadSafeInMemoryJobRepository:
    """Thread-safe in-memory JobRepositoryPort protected by RLock with 24h TTL cleanup."""

    def __init__(self, retention_seconds: int = 86400) -> None:
        self._lock = threading.RLock()
        self._jobs: Dict[str, IngestionJob] = {}
        self._retention_seconds = max(1, int(retention_seconds))

    def _purge_expired_locked(self) -> int:
        now = datetime.now(timezone.utc)
        expired_ids: List[str] = []
        for job_id, job in self._jobs.items():
            if job.status not in ("COMPLETED", "FAILED"):
                continue
            ts_raw = job.updated_at or job.created_at
            if not ts_raw:
                continue
            try:
                ts = datetime.fromisoformat(ts_raw)
                if ts.tzinfo is None:
                    ts = ts.replace(tzinfo=timezone.utc)
                if (now - ts).total_seconds() > self._retention_seconds:
                    expired_ids.append(job_id)
            except ValueError:
                continue
        for job_id in expired_ids:
            self._jobs.pop(job_id, None)
        return len(expired_ids)

    def purge_expired(self) -> int:
        """Elimina jobs finalizados (COMPLETED/FAILED) más antiguos que `retention_seconds`."""
        with self._lock:
            return self._purge_expired_locked()

    def create(self, job: IngestionJob) -> None:
        with self._lock:
            self._purge_expired_locked()
            self._jobs[job.job_id] = job

    def get(self, job_id: str) -> Optional[IngestionJob]:
        with self._lock:
            return self._jobs.get(job_id)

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
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                return None
            job.status = status  # type: ignore[assignment]
            job.progress_pct = max(0, min(100, int(progress_pct)))
            job.stage = stage
            job.message = message
            if result is not None:
                job.result = result
            if error is not None:
                job.error = error
            job.updated_at = datetime.now(timezone.utc).isoformat()
            if status in ("COMPLETED", "FAILED"):
                self._purge_expired_locked()
            return job


class InMemoryProgressBus:
    """Thread-safe bridge between background worker threads and FastAPI async SSE streams."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._subscribers: Dict[str, List[tuple[asyncio.AbstractEventLoop, asyncio.Queue[JobProgressEvent]]]] = {}

    def publish(self, event: JobProgressEvent) -> None:
        with self._lock:
            subs = list(self._subscribers.get(event.job_id, []))
        for loop, queue in subs:
            try:
                loop.call_soon_threadsafe(queue.put_nowait, event)
            except RuntimeError:
                continue

    async def subscribe(
        self,
        job_id: str,
        heartbeat_seconds: float = 15.0,
    ) -> AsyncIterator[Optional[JobProgressEvent]]:
        loop = asyncio.get_running_loop()
        queue: asyncio.Queue[JobProgressEvent] = asyncio.Queue()
        entry = (loop, queue)
        with self._lock:
            self._subscribers.setdefault(job_id, []).append(entry)
        try:
            while True:
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=heartbeat_seconds)
                except asyncio.TimeoutError:
                    yield None
                    continue
                yield event
                if event.status in ("COMPLETED", "FAILED"):
                    break
        finally:
            with self._lock:
                lst = self._subscribers.get(job_id, [])
                if entry in lst:
                    lst.remove(entry)
                if not lst and job_id in self._subscribers:
                    self._subscribers.pop(job_id, None)
