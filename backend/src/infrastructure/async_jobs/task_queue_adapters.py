"""Secondary Adapters: Task Queue / Event Publisher (RabbitMQ + In-Memory Fallback)."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import threading
from typing import Callable

from src.domain.entities.ingestion_job import IngestionJob

INGESTION_QUEUE_NAME = "mapeo.masters.ingestion"


class InMemoryAsyncQueueAdapter:
    """Executes ingestion jobs asynchronously with bounded concurrency (Semaphore)."""

    def __init__(
        self,
        worker_handler: Callable[[IngestionJob], None],
        max_workers: int = 2,
    ) -> None:
        self._worker_handler = worker_handler
        self._executor = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="mapeo-ingest")
        self._semaphore = threading.Semaphore(max_workers)

    def publish_ingestion(self, job: IngestionJob) -> None:
        def _run() -> None:
            with self._semaphore:
                try:
                    self._worker_handler(job)
                finally:
                    if job.file_path:
                        try:
                            Path(job.file_path).unlink(missing_ok=True)
                        except OSError:
                            pass

        self._executor.submit(_run)


class RabbitMqEventPublisherAdapter:
    """Publishes ingestion job messages to RabbitMQ (requires `aio-pika` or `pika`)."""

    def __init__(self, amqp_url: str, queue_name: str = INGESTION_QUEUE_NAME) -> None:
        self._amqp_url = amqp_url
        self._queue_name = queue_name

    def publish_ingestion(self, job: IngestionJob) -> None:
        import pika  # type: ignore

        payload = json.dumps(
            {
                "job_id": job.job_id,
                "master_folder": job.master_folder,
                "filename": job.filename,
                "file_path": job.file_path,
                "marco": job.marco,
                "ejercicio_anio": job.ejercicio_anio,
                "quarter_code": job.quarter_code,
            }
        ).encode("utf-8")

        params = pika.URLParameters(self._amqp_url)
        conn = pika.BlockingConnection(params)
        try:
            ch = conn.channel()
            ch.queue_declare(queue=self._queue_name, durable=True)
            ch.basic_publish(
                exchange="",
                routing_key=self._queue_name,
                body=payload,
                properties=pika.BasicProperties(delivery_mode=2),
            )
        finally:
            conn.close()


def build_event_publisher(worker_handler: Callable[[IngestionJob], None]):
    """Composition Root factory: uses RabbitMQ when RABBITMQ_URL is set and pika is installed."""
    amqp_url = os.getenv("RABBITMQ_URL", "").strip()
    if amqp_url:
        try:
            import pika  # noqa: F401
            return RabbitMqEventPublisherAdapter(amqp_url=amqp_url)
        except ImportError:
            pass
    return InMemoryAsyncQueueAdapter(worker_handler=worker_handler, max_workers=2)
