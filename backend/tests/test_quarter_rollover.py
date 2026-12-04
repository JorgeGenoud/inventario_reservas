import io
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.application.use_cases.async_ingestion import SubmitMasterIngestionUseCase
from src.application.use_cases.quarter_rollover import RolloverActualQuarterUseCase
from src.domain.entities.masters import VALID_DOMAIN_CODES
from src.infrastructure.async_jobs.job_repository_adapter import (
    InMemoryProgressBus,
    ThreadSafeInMemoryJobRepository,
)
from src.infrastructure.async_jobs.local_storage_adapter import LocalTempFileStorageAdapter
from src.infrastructure.async_jobs.task_queue_adapters import InMemoryAsyncQueueAdapter


class FakeConfigStore:
    def __init__(self, q_actual: str = "Q3", anio_actual: int = 2026) -> None:
        self._data: Dict[str, Any] = {"q_actual": q_actual, "anio_actual": anio_actual}

    @property
    def q_actual(self) -> str:
        return str(self._data["q_actual"])

    @property
    def anio_actual(self) -> int:
        return int(self._data["anio_actual"])

    def actualizar(self, cambios: Dict[str, Any]) -> Dict[str, Any]:
        self._data.update(cambios)
        return dict(self._data)


class FakeReleaseRepo:
    def __init__(self) -> None:
        self.calls: list[Tuple[tuple[str, ...], str]] = []

    def rollover_drafts_to_actual(
        self,
        periodic_domains: tuple[str, ...],
        actor_user: str = "system",
    ) -> Dict[str, Any]:
        self.calls.append((periodic_domains, actor_user))
        return {
            "demoted_actual_count": 3,
            "promoted_draft_count": 2,
            "promoted_releases": [
                {"release_id": 10, "domain_code": "INVENTARIO", "marco_code": "SEC", "ejercicio_anio": 2026, "quarter_code": "Q4"},
                {"release_id": 11, "domain_code": "RESREC", "marco_code": "AMBOS", "ejercicio_anio": 2026, "quarter_code": "Q4"},
            ],
        }


def test_rollover_actual_quarter_updates_config_and_promotes_drafts():
    cfg = FakeConfigStore(q_actual="Q3")
    repo = FakeReleaseRepo()
    uc = RolloverActualQuarterUseCase(config_store=cfg, release_repo=repo)

    res = uc.execute(target_quarter="q4", actor_user="tester")

    assert res["status"] == "ok"
    assert res["q_previous"] == "Q3"
    assert res["q_actual"] == "Q4"
    assert res["demoted_actual_count"] == 3
    assert res["promoted_draft_count"] == 2
    assert cfg.q_actual == "Q4"
    assert repo.calls == [(VALID_DOMAIN_CODES, "tester")]


def test_rollover_rejects_invalid_or_same_quarter():
    cfg = FakeConfigStore(q_actual="Q3")
    repo = FakeReleaseRepo()
    uc = RolloverActualQuarterUseCase(config_store=cfg, release_repo=repo)

    for bad_q in ("Q5", "", "Q3"):
        try:
            uc.execute(target_quarter=bad_q)
            assert False, f"Expected ValueError for {bad_q!r}"
        except ValueError:
            pass

    assert repo.calls == []
    assert cfg.q_actual == "Q3"


def test_submit_rejects_draft_true_for_global_masters(tmp_path):
    repo = ThreadSafeInMemoryJobRepository()
    bus = InMemoryProgressBus()
    storage = LocalTempFileStorageAdapter(base_dir=tmp_path)
    pub = InMemoryAsyncQueueAdapter(worker_handler=lambda j: None, max_workers=1)
    uc = SubmitMasterIngestionUseCase(storage=storage, job_repo=repo, publisher=pub, progress_bus=bus)

    for master, fname in (
        ("00-Archivos_Pivot", "pivot.xlsx"),
        ("04-Poligonos KMZ", "capa.kmz"),
        ("05-PA", "pa.xlsx"),
    ):
        try:
            uc.execute(
                master_folder=master,
                filename=fname,
                stream=io.BytesIO(b"abc"),
                draft="TRUE",
            )
            assert False, f"Expected ValueError for global master {master} with draft=TRUE"
        except ValueError as exc:
            assert "no admite modo DRAFT" in str(exc)


def test_rollover_q4_to_q1_increments_anio_actual():
    cfg = FakeConfigStore(q_actual="Q4", anio_actual=2026)
    repo = FakeReleaseRepo()
    uc = RolloverActualQuarterUseCase(config_store=cfg, release_repo=repo)

    res = uc.execute(target_quarter="Q1", actor_user="tester")
    assert res["q_previous"] == "Q4"
    assert res["q_actual"] == "Q1"
    assert res["anio_previous"] == 2026
    assert res["anio_actual"] == 2027
    assert cfg.anio_actual == 2027


@pytest.mark.parametrize("dbms", ["mariadb", "sqlserver"])
def test_period_rules_brecha_1_and_2_with_sqlite(dbms, monkeypatch):
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from src.infrastructure.persistence.container import get_repositories
    from src.infrastructure.persistence.models import Base

    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    monkeypatch.setattr(
        "src.infrastructure.persistence.sqlalchemy_repositories._base.SyncSessionLocal",
        Session,
    )
    repo = get_repositories(dbms=dbms, session_factory=Session)["release"]

    # 1. Subir 2026 Q1 cuando (2026, Q3) es el actual -> va a HISTORICO, NO a ACTUAL
    r_q1 = repo.upsert_period_release(
        "INVENTARIO", "SEC", 2026, "Q1", "rev_q1", "a" * 64,
        reference_year=2026, reference_quarter="Q3", as_draft=False,
    )
    assert r_q1.status_code == "HISTORICO"
    assert r_q1.is_current_actual is False
    assert repo.resolve_effective_releases(
        "INVENTARIO", "SEC", mode="ACTUAL", reference_year=2026, reference_quarter="Q3"
    ) == []

    # 2. Subir 2026 Q2 y 2025 Q4 -> tambien HISTORICO; subir 2026 Q3 -> ACTUAL
    repo.upsert_period_release(
        "INVENTARIO", "SEC", 2026, "Q2", "rev_q2", "b" * 64,
        reference_year=2026, reference_quarter="Q3", as_draft=False,
    )
    repo.upsert_period_release(
        "INVENTARIO", "SEC", 2025, "Q4", "rev_25q4", "c" * 64,
        reference_year=2026, reference_quarter="Q3", as_draft=False,
    )
    r_q3 = repo.upsert_period_release(
        "INVENTARIO", "SEC", 2026, "Q3", "rev_q3", "d" * 64,
        reference_year=2026, reference_quarter="Q3", as_draft=False,
    )
    assert r_q3.status_code == "ACTUAL"
    assert r_q3.is_current_actual is True

    eff_act = repo.resolve_effective_releases(
        "INVENTARIO", "SEC", mode="ACTUAL", reference_year=2026, reference_quarter="Q3"
    )
    assert len(eff_act) == 1
    assert eff_act[0].quarter_code == "Q3"

    # 3. Brecha 1 + Brecha 2: arbol historico incluye 2026 en orden descendente ['Q2', 'Q1']
    tree = repo.list_historical_tree(("INVENTARIO",), reference_year=2026, reference_quarter="Q3")
    assert list(tree.keys()) == ["2026", "2025"]
    assert tree["2026"] == ["Q2", "Q1"]
    assert tree["2025"] == ["Q4"]

    # 4. Futuro sin DRAFT debe rechazarse
    with pytest.raises(ValueError, match="modo DRAFT"):
        repo.upsert_period_release(
            "INVENTARIO", "SEC", 2026, "Q4", "rev_q4", "e" * 64,
            reference_year=2026, reference_quarter="Q3", as_draft=False,
        )
