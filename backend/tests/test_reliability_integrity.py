"""Pruebas de integridad y confiabilidad para Área 4 (REM-P0-03).

Valida:
  - Rollover ACID con `SqlAlchemyUnitOfWork`: un fallo en `uow.config.save_config()` revierte
    por completo las transiciones `ACTUAL -> HISTORICO` y `DRAFT -> ACTUAL` en BD.
  - Rollover exitoso dispara `on_committed()` **después** del commit.
  - `/api/v1/load-inventory` devuelve HTTP `422` (no `500`) cuando falla validación Nivel 1.
  - `async_ingestion.py` captura `ValidationFailedError` marcando job `FAILED` con detalle estructurado
    e invoca `container.invalidate_db_cache()` **después** de confirmar persistencia en BD.
"""
from __future__ import annotations

import io
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from src.interfaces.http import load_inventory_router as load_inv_mod
from src.application.use_cases.async_ingestion import ProcessMasterIngestionUseCase
from src.application.use_cases.quarter_rollover import RolloverActualQuarterUseCase
from src.config.database import Base
from src.domain.entities.ingestion_job import IngestionJob
from src.domain.exceptions import ValidationFailedError
from src.infrastructure.async_jobs.job_repository_adapter import (
    InMemoryProgressBus,
    ThreadSafeInMemoryJobRepository,
)
from src.infrastructure.persistence.models import AppConfigModel, DatasetReleaseModel
from src.infrastructure.persistence.sqlalchemy_uow import SqlAlchemyUnitOfWork


def _create_sqlite_session_factory():
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class _FakeConfigStore:
    def __init__(self, q: str = "Q3", anio: int = 2026) -> None:
        self._data = {"q_actual": q, "anio_actual": anio}
        self.refresh_calls = 0

    @property
    def q_actual(self) -> str:
        return self._data["q_actual"]

    @property
    def anio_actual(self) -> int:
        return self._data["anio_actual"]

    def to_dict(self):
        return dict(self._data)

    def refresh(self):
        self.refresh_calls += 1
        return dict(self._data)

    def actualizar(self, cambios):
        self._data.update(cambios)
        return dict(self._data)


def test_rollover_uow_rolls_back_releases_when_config_save_fails():
    session_factory = _create_sqlite_session_factory()
    with session_factory() as db:
        with db.begin():
            db.add(
                DatasetReleaseModel(
                    domain_code="INVENTARIO",
                    marco_code="AMBOS",
                    ejercicio_anio=2026,
                    quarter_code="Q3",
                    revision_label="rev_actual",
                    status_code="ACTUAL",
                    is_current_actual=True,
                    sha256_manifest="a" * 64,
                    created_by="admin",
                )
            )
            db.add(
                DatasetReleaseModel(
                    domain_code="INVENTARIO",
                    marco_code="AMBOS",
                    ejercicio_anio=2026,
                    quarter_code="Q4",
                    revision_label="rev_draft",
                    status_code="DRAFT",
                    is_current_actual=False,
                    sha256_manifest="b" * 64,
                    created_by="admin",
                )
            )
            db.add(AppConfigModel(nombre="App_config", datos='{"q_actual": "Q3", "anio_actual": 2026}'))

    class _FailingConfigUoW(SqlAlchemyUnitOfWork):
        def __enter__(self):
            super().__enter__()
            self.config.save_config = MagicMock(side_effect=RuntimeError("Fallo simulado en app_config"))
            return self

    on_committed = MagicMock()
    use_case = RolloverActualQuarterUseCase(
        config_store=_FakeConfigStore("Q3", 2026),
        uow=_FailingConfigUoW(session_factory=session_factory, dbms="mariadb"),
        on_committed=on_committed,
    )

    with pytest.raises(RuntimeError, match="Fallo simulado en app_config"):
        use_case.execute(target_quarter="Q4", actor_user="admin")

    # Verificar rollback íntegro: ACTUAL sigue ACTUAL, DRAFT sigue DRAFT, on_committed NO se ejecutó
    on_committed.assert_not_called()
    with session_factory() as db:
        releases = {r.revision_label: (r.status_code, r.is_current_actual) for r in db.execute(select(DatasetReleaseModel)).scalars().all()}
        assert releases["rev_actual"] == ("ACTUAL", True)
        assert releases["rev_draft"] == ("DRAFT", False)


def test_rollover_uow_commits_atomically_and_calls_on_committed():
    session_factory = _create_sqlite_session_factory()
    with session_factory() as db:
        with db.begin():
            db.add(
                DatasetReleaseModel(
                    domain_code="INVENTARIO",
                    marco_code="AMBOS",
                    ejercicio_anio=2026,
                    quarter_code="Q3",
                    revision_label="rev_actual",
                    status_code="ACTUAL",
                    is_current_actual=True,
                    sha256_manifest="a" * 64,
                    created_by="admin",
                )
            )
            db.add(
                DatasetReleaseModel(
                    domain_code="INVENTARIO",
                    marco_code="AMBOS",
                    ejercicio_anio=2026,
                    quarter_code="Q4",
                    revision_label="rev_draft",
                    status_code="DRAFT",
                    is_current_actual=False,
                    sha256_manifest="b" * 64,
                    created_by="admin",
                )
            )
            db.add(AppConfigModel(nombre="App_config", datos='{"q_actual": "Q3", "anio_actual": 2026}'))

    on_committed = MagicMock()
    cfg_store = _FakeConfigStore("Q3", 2026)
    use_case = RolloverActualQuarterUseCase(
        config_store=cfg_store,
        uow=SqlAlchemyUnitOfWork(session_factory=session_factory, dbms="mariadb"),
        on_committed=on_committed,
    )

    res = use_case.execute(target_quarter="Q4", actor_user="admin")
    assert res["status"] == "ok"
    assert res["q_actual"] == "Q4"
    on_committed.assert_called_once()
    assert cfg_store.refresh_calls == 1

    with session_factory() as db:
        releases = {r.revision_label: (r.status_code, r.is_current_actual) for r in db.execute(select(DatasetReleaseModel)).scalars().all()}
        assert releases["rev_actual"] == ("HISTORICO", False)
        assert releases["rev_draft"] == ("ACTUAL", True)
        cfg_row = db.execute(select(AppConfigModel).where(AppConfigModel.nombre == "App_config")).scalar_one()
        datos = cfg_row.datos
        if isinstance(datos, str):
            assert '"q_actual": "Q4"' in datos
        else:
            assert datos["q_actual"] == "Q4"


def test_load_inventory_endpoint_returns_422_on_validation_failed_error():
    app = FastAPI()
    app.include_router(load_inv_mod.router, prefix="/api/v1")

    err = ValidationFailedError(
        message="Estructura inválida",
        errors=["[MISSING_COL] Falta columna Pozo DBU"],
        warnings=[],
        total_rows_read=10,
        accepted_rows_count=0,
        filename="bad.xlsx",
    )

    with patch.object(load_inv_mod, "_process_uploaded_excel_high_perf", side_effect=err):
        client = TestClient(app)
        resp = client.post(
            "/api/v1/load-inventory",
            files={"file": ("bad.xlsx", io.BytesIO(b"PK\x03\x04dummy"), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
            data={"ejercicio_anio": "2026", "quarter_code": "Q3", "marco_code": "AMBOS"},
        )

    assert resp.status_code == 422
    detail = resp.json()["detail"]
    assert detail["message"] == "Estructura inválida"
    assert detail["errors"] == ["[MISSING_COL] Falta columna Pozo DBU"]


def test_async_ingestion_invalidates_cache_post_db_and_captures_validation_error(tmp_path: Path):
    staged = tmp_path / "pa.xlsx"
    staged.write_bytes(b"PK\x03\x04dummy")

    job_repo = ThreadSafeInMemoryJobRepository()
    bus = InMemoryProgressBus()
    job = IngestionJob(
        job_id="job-pa-1",
        master_folder="05-PA",
        filename="DATOS PA.xlsx",
        file_path=str(staged),
        marco="SEC",
        draft="FALSE",
    )
    job_repo.create(job)

    events_order = []
    fake_container = MagicMock()
    fake_container.pa_loader.load_annual_plan.return_value = [MagicMock()]

    def _save_pa(*_args, **_kwargs):
        events_order.append("db_save")
        return 7

    def _invalidate():
        events_order.append("invalidate_cache")

    fake_container.pa_repo.save_annual_plan.side_effect = _save_pa
    fake_container.invalidate_db_cache.side_effect = _invalidate

    uc = ProcessMasterIngestionUseCase(job_repo=job_repo, progress_bus=bus)
    with patch("src.application.use_cases.masters_pipeline.get_container", return_value=fake_container):
        uc.execute(job)

    assert events_order == ["db_save", "invalidate_cache"]
    done = job_repo.get("job-pa-1")
    assert done is not None and done.status == "COMPLETED"

    # Caso 2: ValidationFailedError -> FAILED con detalle estructurado
    staged_bad = tmp_path / "inv_bad.xlsx"
    staged_bad.write_bytes(b"PK\x03\x04dummy")
    job_bad = IngestionJob(
        job_id="job-inv-bad",
        master_folder="01-Inventarios",
        filename="inv_bad.xlsx",
        file_path=str(staged_bad),
        marco="SEC",
        draft="TRUE",
    )
    job_repo.create(job_bad)
    val_err = ValidationFailedError(message="Falta hoja Inicio", errors=["[SHEET] Falta hoja Inicio"])

    with (
        patch("src.application.use_cases.masters_pipeline.get_container", return_value=fake_container),
        patch("src.application.use_cases.load_inventory._process_uploaded_excel_high_perf", side_effect=val_err),
    ):
        uc.execute(job_bad)

    failed = job_repo.get("job-inv-bad")
    assert failed is not None
    assert failed.status == "FAILED"
    assert failed.stage == "Validación rechazada"
    assert failed.result is not None and failed.result["errors"] == ["[SHEET] Falta hoja Inicio"]
