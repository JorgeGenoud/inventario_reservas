"""Pruebas unitarias y de concurrencia para Área 3 — Concurrencia y Rendimiento (REM-P1-01).

Valida:
  - `TTLCache(maxsize=128, ttl=300)` en `MastersDependencyContainer`.
  - Purga automática de jobs finalizados > 24 h en `ThreadSafeInMemoryJobRepository`.
  - Heartbeat SSE y cierre limpio en `InMemoryProgressBus`.
  - Limpieza garantizada del archivo temporal en `InMemoryAsyncQueueAdapter` (`finally`).
  - `App_config` sin polling SQL oculto en `@property q_actual`/`anio_actual` + `refresh()` explícito.
  - `SqlServerDialectStrategy.engine_kwargs()` usa `QueuePool(10, 20)` y respeta `driver`.
  - `container.py` instancia 1 repositorio lazy cacheado (no los 9).
  - Prueba concurrente con 10 corrutinas simultáneas (`asyncio.gather`) sin bloqueo ni fuga en caché.
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from cachetools import TTLCache
from sqlalchemy.pool import QueuePool

from src.application.use_cases.masters_pipeline import MastersDependencyContainer
from src.config.app_config import AppConfigSingleton
from src.config import database as db_mod
from src.domain.entities.ingestion_job import IngestionJob, JobProgressEvent
from src.infrastructure.async_jobs.job_repository_adapter import (
    InMemoryProgressBus,
    ThreadSafeInMemoryJobRepository,
)
from src.infrastructure.async_jobs.task_queue_adapters import InMemoryAsyncQueueAdapter
from src.infrastructure.config.database_dialects import SqlServerDialectStrategy
from src.infrastructure.persistence import container as repo_container


def _make_job(job_id: str, status: str = "QUEUED", updated_at: str | None = None, file_path: str = "") -> IngestionJob:
    ts = updated_at or datetime.now(timezone.utc).isoformat()
    return IngestionJob(
        job_id=job_id,
        master_folder="01-Inventarios",
        filename="test.xlsx",
        file_path=file_path,
        marco="SEC",
        status=status,  # type: ignore[arg-type]
        updated_at=ts,
    )


def test_masters_container_uses_bounded_ttlcache():
    container = MastersDependencyContainer(dbms="mariadb")
    assert isinstance(container._db_mem_cache, TTLCache)
    assert container._db_mem_cache.maxsize == 128
    assert container._db_mem_cache.ttl == 300

    for i in range(160):
        container._get_cached_db(("TEST", i), lambda v=i: [v])
    assert len(container._db_mem_cache) <= 128


def test_job_repository_purges_completed_jobs_older_than_24h():
    repo = ThreadSafeInMemoryJobRepository(retention_seconds=86400)
    old_ts = (datetime.now(timezone.utc) - timedelta(hours=25)).isoformat()
    fresh_ts = datetime.now(timezone.utc).isoformat()

    # Insert directly to test explicit purge_expired()
    repo._jobs["old-done"] = _make_job("old-done", status="COMPLETED", updated_at=old_ts)
    repo._jobs["old-failed"] = _make_job("old-failed", status="FAILED", updated_at=old_ts)
    repo._jobs["old-running"] = _make_job("old-running", status="PROCESSING", updated_at=old_ts)
    repo._jobs["fresh-done"] = _make_job("fresh-done", status="COMPLETED", updated_at=fresh_ts)

    purged = repo.purge_expired()
    assert purged == 2
    assert repo.get("old-done") is None
    assert repo.get("old-failed") is None
    assert repo.get("old-running") is not None
    assert repo.get("fresh-done") is not None


@pytest.mark.asyncio
async def test_progress_bus_emits_heartbeat_and_closes_on_terminal_event():
    bus = InMemoryProgressBus()
    received = []

    async def _consumer():
        async for ev in bus.subscribe("job-hb", heartbeat_seconds=0.05):
            received.append(ev)
            if ev is None:
                bus.publish(
                    JobProgressEvent(
                        job_id="job-hb",
                        master_folder="01-Inventarios",
                        filename="test.xlsx",
                        status="COMPLETED",
                        progress_pct=100,
                        stage="DONE",
                        message="Listo",
                    )
                )

    await asyncio.wait_for(_consumer(), timeout=2.0)
    assert None in received
    assert received[-1] is not None
    assert received[-1].status == "COMPLETED"
    assert "job-hb" not in bus._subscribers


def test_in_memory_queue_cleans_staging_file_even_on_worker_error(tmp_path: Path):
    staging = tmp_path / "staging_upload.xlsx"
    staging.write_bytes(b"dummy")
    done_event = asyncio.Event()

    def _failing_worker(_job: IngestionJob) -> None:
        raise RuntimeError("boom")

    adapter = InMemoryAsyncQueueAdapter(worker_handler=_failing_worker, max_workers=1)
    adapter.publish_ingestion(_make_job("job-clean", file_path=str(staging)))
    adapter._executor.shutdown(wait=True)
    assert not staging.exists()
    assert done_event is not None


def test_app_config_properties_do_not_trigger_sql_polling():
    fake_repo = MagicMock()
    fake_repo.get_config.return_value = {"q_actual": "Q4", "anio_actual": 2026}

    cfg = AppConfigSingleton()
    prev_override = cfg._repo_override
    try:
        cfg._repo_override = fake_repo
        cfg.refresh()
        assert fake_repo.get_config.call_count == 1

        # Multiple property reads must be O(1) in RAM with 0 additional SQL calls
        for _ in range(50):
            assert cfg.q_actual == "Q4"
            assert cfg.anio_actual == 2026
            assert cfg.get("q_actual") == "Q4"
            assert cfg.to_dict()["q_actual"] == "Q4"
        assert fake_repo.get_config.call_count == 1
    finally:
        cfg._repo_override = prev_override


def test_sqlserver_engine_kwargs_uses_queuepool_and_respects_driver():
    strategy = SqlServerDialectStrategy()
    kwargs_modern = strategy.engine_kwargs(echo=False, driver="ODBC Driver 18 for SQL Server")
    assert kwargs_modern["poolclass"] is QueuePool
    assert kwargs_modern["pool_size"] == 10
    assert kwargs_modern["max_overflow"] == 20
    assert kwargs_modern["pool_pre_ping"] is True
    assert kwargs_modern["pool_recycle"] == 1800

    with patch.object(SqlServerDialectStrategy, "_resolve_installed_driver", return_value="SQL Server"):
        kwargs_legacy = strategy.engine_kwargs(echo=False, driver="SQL Server")
        assert kwargs_legacy["use_setinputsizes"] is False


def test_repository_container_lazy_and_cached():
    repo_container.clear_repository_cache()
    r1 = repo_container.get_config_repository(dbms="mariadb")
    r2 = repo_container.get_config_repository(dbms="mariadb")
    assert r1 is r2
    # Only the requested key ('mariadb', 'config') should be instantiated in cache, not all 9
    assert list(repo_container._DEFAULT_REPO_CACHE.keys()) == [("mariadb", "config")]


@pytest.mark.asyncio
async def test_concurrent_10_vus_cache_and_non_blocking_health():
    container = MastersDependencyContainer(dbms="mariadb")
    calls = {"count": 0}

    def _loader():
        calls["count"] += 1
        return [{"pozo": f"P-{i}"} for i in range(10)]

    async def _vu(idx: int):
        data = await asyncio.to_thread(container._get_cached_db, ("CONC", idx % 3), _loader)
        with patch.object(db_mod, "async_engine", None), patch.object(db_mod, "_ping_sync_db", return_value=True):
            ok = await db_mod.check_db_connection()
        return len(data), ok

    results = await asyncio.gather(*[_vu(i) for i in range(10)])
    assert len(results) == 10
    assert all(length == 10 and ok is True for length, ok in results)
    assert len(container._db_mem_cache) <= 3
