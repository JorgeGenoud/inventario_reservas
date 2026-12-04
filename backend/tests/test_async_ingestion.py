import io
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.application.use_cases.async_ingestion import (
    ProcessMasterIngestionUseCase,
    SubmitMasterIngestionUseCase,
)
from src.infrastructure.async_jobs.job_repository_adapter import (
    InMemoryProgressBus,
    ThreadSafeInMemoryJobRepository,
)
from src.infrastructure.async_jobs.local_storage_adapter import LocalTempFileStorageAdapter
from src.infrastructure.async_jobs.task_queue_adapters import InMemoryAsyncQueueAdapter


def test_submit_rejects_invalid_master_or_extension(tmp_path):
    repo = ThreadSafeInMemoryJobRepository()
    bus = InMemoryProgressBus()
    storage = LocalTempFileStorageAdapter(base_dir=tmp_path)
    pub = InMemoryAsyncQueueAdapter(worker_handler=lambda j: None, max_workers=1)
    uc = SubmitMasterIngestionUseCase(storage=storage, job_repo=repo, publisher=pub, progress_bus=bus)

    try:
        uc.execute(
            master_folder="99-Inexistente",
            filename="test.xlsx",
            stream=io.BytesIO(b"abc"),
        )
        assert False, "Expected ValueError for invalid master_folder"
    except ValueError as exc:
        assert "Maestro inválido" in str(exc)

    try:
        uc.execute(
            master_folder="04-Poligonos KMZ",
            filename="test.xlsx",
            stream=io.BytesIO(b"abc"),
        )
        assert False, "Expected ValueError for invalid extension"
    except ValueError as exc:
        assert "Extensión" in str(exc)


def test_submit_and_async_worker_updates_progress_non_blocking(tmp_path):
    repo = ThreadSafeInMemoryJobRepository()
    bus = InMemoryProgressBus()
    storage = LocalTempFileStorageAdapter(base_dir=tmp_path)

    def fake_worker(job):
        repo.update_progress(job.job_id, status="PROCESSING", progress_pct=50, stage="Procesando", message="En curso")
        repo.update_progress(job.job_id, status="COMPLETED", progress_pct=100, stage="Completado", message="Listo")

    pub = InMemoryAsyncQueueAdapter(worker_handler=fake_worker, max_workers=2)
    uc = SubmitMasterIngestionUseCase(storage=storage, job_repo=repo, publisher=pub, progress_bus=bus)

    job = uc.execute(
        master_folder="01-Inventarios",
        filename="inv.xlsx",
        stream=io.BytesIO(b"dummy-excel-bytes"),
        marco="SEC",
        ejercicio_anio=2026,
        quarter_code="Q3",
    )
    assert job.job_id
    assert job.ejercicio_anio == 2026
    assert job.quarter_code == "Q3"

    global_job = uc.execute(
        master_folder="04-Poligonos KMZ",
        filename="areas.kmz",
        stream=io.BytesIO(b"dummy-kmz-bytes"),
        ejercicio_anio=2026,
        quarter_code="Q3",
    )
    assert global_job.ejercicio_anio is None
    assert global_job.quarter_code is None

    deadline = time.time() + 2.0
    while time.time() < deadline:
        cur = repo.get(job.job_id)
        if cur and cur.status == "COMPLETED":
            break
        time.sleep(0.02)

    final = repo.get(job.job_id)
    assert final is not None
    assert final.status == "COMPLETED"
    assert final.progress_pct == 100


def test_agrupa_pozos_entities_carry_nombre_archivo():
    from src.domain.entities.masters import (
        AgrupaPozosCurvaTipo,
        AgrupaPozosVolumenTecnico,
        LoteCargaMaestro,
    )

    curva = AgrupaPozosCurvaTipo(archivo="Agrupa_Pozos_SEC.xlsx", p_tipo="PT-1")
    assert curva.nombre_archivo == "Agrupa_Pozos_SEC.xlsx"

    vol = AgrupaPozosVolumenTecnico(
        marco="SEC",
        archivo="Agrupa_Pozos_SEC.xlsx",
        umr_id="U1",
        categoria="PDP",
        anio=2026,
        oil_m3_d=10.0,
        gas_km3_d=2.0,
    )
    assert vol.nombre_archivo == "Agrupa_Pozos_SEC.xlsx"

    lote = LoteCargaMaestro(
        release_id=1,
        domain_code="TECNICOS",
        marco_code="SEC",
        ejercicio_anio=2026,
        quarter_code="Q3",
        revision_label="Rev1",
        nombre_archivo="Agrupa_Pozos_SEC.xlsx",
    )
    assert lote.nombre_archivo == "Agrupa_Pozos_SEC.xlsx"


def test_process_master_ingestion_persists_pa_and_propagates_db_errors(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from src.domain.entities.masters import PaPozoPlanAnual

    staged_pa = tmp_path / "DATOS PA.xlsx"
    staged_pa.write_bytes(b"fake-pa-xlsx")
    pa_dir = tmp_path / "masters" / "05-PA"

    saved_calls = []

    class FakeReleaseRepo:
        def upsert_period_release(self, **kwargs):
            raise AssertionError("05-PA es maestro global sin Año/Q y NO debe crear releases!")

    class FakePaLoader:
        def load_annual_plan(self, path):
            assert Path(path).name == "DATOS PA.xlsx"
            return [
                PaPozoPlanAnual(
                    pozo_pa="PA-1",
                    pozo_dbu="DBU-1",
                    umr_id="UMR1",
                    fecha_pem_pa=None,
                )
            ]

    class FakePaRepo:
        def save_annual_plan(self, wells, nombre_archivo=None):
            saved_calls.append(("save_pa", nombre_archivo, len(wells)))
            return len(wells)

    fake_container = SimpleNamespace(
        folders=SimpleNamespace(
            pivot_dir=tmp_path / "masters" / "00-Archivos_Pivot",
            agrupa_dir=tmp_path / "masters" / "02-Agrupa Pozos",
            resrec_dir=tmp_path / "masters" / "03-RES-REC",
            kmz_dir=tmp_path / "masters" / "04-Poligonos KMZ",
            pa_dir=pa_dir,
        ),
        invalidate_db_cache=lambda: None,
        pa_loader=FakePaLoader(),
        pa_repo=FakePaRepo(),
        release_repo=FakeReleaseRepo(),
    )

    import src.application.use_cases.masters_pipeline as mp
    from src.infrastructure.loaders.ingestion_validator_adapter import IngestionMasterFileValidatorAdapter
    from src.domain.entities.validation_results import IngestionValidationReport

    monkeypatch.setattr(mp, "get_container", lambda: fake_container)
    monkeypatch.setattr(
        IngestionMasterFileValidatorAdapter,
        "validate_file",
        lambda self, p, m, marco=None: IngestionValidationReport(source_type=m, file_name=Path(p).name, is_valid=True, errors=[], warnings=[]),
    )

    repo = ThreadSafeInMemoryJobRepository()
    bus = InMemoryProgressBus()
    proc = ProcessMasterIngestionUseCase(job_repo=repo, progress_bus=bus)

    from src.domain.entities.ingestion_job import IngestionJob

    job = IngestionJob(
        job_id="job-pa-1",
        master_folder="05-PA",
        filename="DATOS PA.xlsx",
        file_path=str(staged_pa),
        marco="AMBOS",
        ejercicio_anio=None,
        quarter_code=None,
    )
    repo.create(job)
    proc.execute(job)

    finished = repo.get("job-pa-1")
    assert finished is not None
    assert finished.status == "COMPLETED", f"Unexpected error: {finished.error}"
    assert finished.result["records_loaded"] == 1
    assert finished.result["release_ids"] == []
    assert saved_calls[0] == ("save_pa", "DATOS PA.xlsx", 1)

    # DB failure must mark job as FAILED (not silently COMPLETED)
    class FailingPaRepo:
        def save_annual_plan(self, wells, nombre_archivo=None):
            raise RuntimeError("MariaDB write failed")

    fake_container.pa_repo = FailingPaRepo()
    fail_dir = tmp_path / "fail_dir"
    fail_dir.mkdir(parents=True, exist_ok=True)
    staged_pa_fail = fail_dir / "DATOS PA.xlsx"
    staged_pa_fail.write_bytes(b"fake-pa-xlsx")
    job_fail = IngestionJob(
        job_id="job-pa-fail",
        master_folder="05-PA",
        filename="DATOS PA.xlsx",
        file_path=str(staged_pa_fail),
        marco="AMBOS",
        ejercicio_anio=None,
        quarter_code=None,
    )
    repo.create(job_fail)
    proc.execute(job_fail)

    failed = repo.get("job-pa-fail")
    assert failed is not None
    assert failed.status == "FAILED"
    assert "MariaDB write failed" in (failed.error or "")


def test_process_master_ingestion_persists_all_other_masters_and_raises_on_db_error(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from src.domain.entities.ingestion_job import IngestionJob
    from src.domain.entities.masters import (
        AgrupaPozosCurvaTipo,
        AgrupaPozosVolumenTecnico,
        DatasetReleaseEntity,
        PoligonoKmz,
        ResRecVolumeRecord,
        is_historical_period,
    )

    recorded = []

    class FakeReleaseRepo:
        def __init__(self, fail=False):
            self.fail = fail
            self._next = 100

        def upsert_period_release(self, **kwargs):
            if self.fail:
                raise RuntimeError("DB release error")
            self._next += 1
            hist = is_historical_period(kwargs["ejercicio_anio"], reference_year=2026)
            status = "HISTORICO" if hist else "ACTUAL"
            recorded.append(("release", kwargs["domain_code"], status, kwargs.get("nombre_archivo")))
            return DatasetReleaseEntity(
                release_id=self._next,
                domain_code=kwargs["domain_code"],
                marco_code=kwargs["marco_code"],
                ejercicio_anio=kwargs["ejercicio_anio"],
                quarter_code=kwargs["quarter_code"],
                revision_label=kwargs["revision_label"],
                status_code=status,
                is_current_actual=not hist,
                sha256_manifest=kwargs["sha256_manifest"],
                nombre_archivo=kwargs.get("nombre_archivo"),
            )

    fake_container = SimpleNamespace(
        folders=SimpleNamespace(
            pivot_dir=tmp_path / "masters" / "00-Archivos_Pivot",
            agrupa_dir=tmp_path / "masters" / "02-Agrupa Pozos",
            resrec_dir=tmp_path / "masters" / "03-RES-REC",
            kmz_dir=tmp_path / "masters" / "04-Poligonos KMZ",
            pa_dir=tmp_path / "masters" / "05-PA",
        ),
        invalidate_db_cache=lambda: None,
        release_repo=FakeReleaseRepo(),
        pivot_loader=SimpleNamespace(
            load_hub_adr_lookup=lambda p: [],
            load_nivel_equivalences=lambda p: [],
            load_reference_pd_wells=lambda p: [],
            load_gor_poti_lookup=lambda p: ["gor-row"],
        ),
        pivot_repo=SimpleNamespace(
            upsert_hub_adr_rules=lambda rows: 0,
            upsert_nivel_equivalences=lambda rows: 0,
            upsert_reference_pd_wells=lambda rows: 0,
            upsert_gor_poti=lambda rows: (recorded.append(("pivot_gor", len(rows))), len(rows))[1],
        ),
        type_well_loader=SimpleNamespace(
            load_type_well_curves=lambda p: [AgrupaPozosCurvaTipo(archivo=Path(p).name, p_tipo="PT-1")]
        ),
        type_well_repo=SimpleNamespace(
            save_type_well_curves=lambda rid, c, nombre_archivo=None: (recorded.append(("tw", rid, nombre_archivo)), len(c))[1]
        ),
        tecnicos_loader=SimpleNamespace(
            load_technical_volumes=lambda p, m: [
                AgrupaPozosVolumenTecnico(
                    marco=m, archivo=Path(p).name, umr_id="U1", categoria="PDP", anio=2026, oil_m3_d=1.0, gas_km3_d=2.0
                )
            ]
        ),
        tecnicos_repo=SimpleNamespace(
            save_technical_volumes=lambda rid, r, nombre_archivo=None: (recorded.append(("tec", rid, nombre_archivo)), len(r))[1]
        ),
        resrec_loader=SimpleNamespace(
            load_resrec_balances=lambda p, m: [
                ResRecVolumeRecord(
                    marco=m,
                    archivo=Path(p).name,
                    umr_id="U1",
                    categoria="1P",
                    fluido="OIL",
                    volumen_oil_mmbbl=1.0,
                    volumen_gas_bcf=0.0,
                    volumen_boe_mmboe=1.0,
                )
            ]
        ),
        resrec_repo=SimpleNamespace(
            save_resrec_balances=lambda rid, r: (recorded.append(("resrec", rid, len(r))), len(r))[1]
        ),
        kmz_loader=SimpleNamespace(
            load_kmz_geometries=lambda p: [
                PoligonoKmz(
                    source_kmz=Path(p).name,
                    name="Area1",
                    geometry_type="Polygon",
                    coordinates_xy=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0)],
                )
            ]
        ),
        kmz_repo=SimpleNamespace(
            save_kmz_layers=lambda pms, nombre_archivo=None: (recorded.append(("kmz", nombre_archivo, len(pms))), len(pms))[1]
        ),
    )

    import src.application.use_cases.masters_pipeline as mp
    from src.infrastructure.loaders.ingestion_validator_adapter import IngestionMasterFileValidatorAdapter
    from src.domain.entities.validation_results import IngestionValidationReport

    monkeypatch.setattr(mp, "get_container", lambda: fake_container)
    monkeypatch.setattr(
        IngestionMasterFileValidatorAdapter,
        "validate_file",
        lambda self, p, m, marco=None: IngestionValidationReport(source_type=m, file_name=Path(p).name, is_valid=True, errors=[], warnings=[]),
    )

    repo = ThreadSafeInMemoryJobRepository()
    bus = InMemoryProgressBus()
    proc = ProcessMasterIngestionUseCase(job_repo=repo, progress_bus=bus)

    cases = [
        ("00-Archivos_Pivot", "00_GOR_PoTi.xlsx", "AMBOS", None, None),
        ("02-Agrupa Pozos", "Agrupa_SEC.xlsm", "SEC", 2026, "Q3"),
        ("03-RES-REC", "ResRec_SEC.xlsb", "SEC", 2025, "Q4"),
        ("04-Poligonos KMZ", "Areas.kmz", "AMBOS", None, None),
    ]
    for idx, (folder, fname, marco, anio, q) in enumerate(cases, start=1):
        staged = tmp_path / f"{idx}_{fname}"
        staged.write_bytes(b"payload")
        job = IngestionJob(
            job_id=f"job-{idx}",
            master_folder=folder,
            filename=fname,
            file_path=str(staged),
            marco=marco,
            ejercicio_anio=anio,
            quarter_code=q,
        )
        repo.create(job)
        proc.execute(job)
        done = repo.get(job.job_id)
        assert done is not None and done.status == "COMPLETED", f"{folder} failed: {done.error if done else None}"

    assert ("pivot_gor", 1) in recorded
    assert ("release", "POZOS_TIPO", "ACTUAL", "Agrupa_SEC.xlsm") in recorded
    assert ("release", "TECNICOS", "ACTUAL", "Agrupa_SEC.xlsm") in recorded
    assert ("release", "RESREC", "HISTORICO", "ResRec_SEC.xlsb") in recorded
    assert ("kmz", "Areas.kmz", 1) in recorded

    # Verify DB error is NOT swallowed for 03-RES-REC
    fake_container.release_repo = FakeReleaseRepo(fail=True)
    staged_rr = tmp_path / "rr_fail.xlsb"
    staged_rr.write_bytes(b"payload")
    job_rr_fail = IngestionJob(
        job_id="job-rr-fail",
        master_folder="03-RES-REC",
        filename="ResRec_SEC.xlsb",
        file_path=str(staged_rr),
        marco="SEC",
        ejercicio_anio=2026,
        quarter_code="Q3",
    )
    repo.create(job_rr_fail)
    proc.execute(job_rr_fail)
    done_fail = repo.get("job-rr-fail")
    assert done_fail is not None and done_fail.status == "FAILED"
    assert "DB release error" in (done_fail.error or "")


def test_masters_container_reads_strictly_from_db_never_from_folders(tmp_path):
    from src.application.use_cases.masters_pipeline import MastersDependencyContainer
    from src.domain.entities.masters import DatasetReleaseEntity, PaPozoPlanAnual, PoligonoKmz
    from src.infrastructure.persistence.mariadb_repositories import MariaDbKmzLayerRepository

    # Test fuzzy KMZ layer matching used by DB-only loader
    available_db_layers = [
        "AREAS.kmz",
        "FLUIDOS_Jul-26.kmz",
        "RP_GS_Zona A_Baja Incertidumbre.kmz",
        "RP_OIL_Zona A_Baja Incertidumbre_C+OI.km",
        "RP_OIL_Zona A_Baja Incertidumbre_RESTO.k",
    ]
    assert MariaDbKmzLayerRepository._match_kmz_layer_name("AREAS.kmz", available_db_layers) == "AREAS.kmz"
    assert MariaDbKmzLayerRepository._match_kmz_layer_name("FLUIDOS.kmz", available_db_layers) == "FLUIDOS_Jul-26.kmz"
    assert (
        MariaDbKmzLayerRepository._match_kmz_layer_name("RP_GS_ZonaA.kmz", available_db_layers)
        == "RP_GS_Zona A_Baja Incertidumbre.kmz"
    )
    assert (
        MariaDbKmzLayerRepository._match_kmz_layer_name("RP_OIL_C+OI_ZonaA.kmz", available_db_layers)
        == "RP_OIL_Zona A_Baja Incertidumbre_C+OI.km"
    )
    assert (
        MariaDbKmzLayerRepository._match_kmz_layer_name("RP_OIL_RESTO_ZonaA.kmz", available_db_layers)
        == "RP_OIL_Zona A_Baja Incertidumbre_RESTO.k"
    )

    container = MastersDependencyContainer()

    def _boom_folder(*args, **kwargs):
        raise AssertionError("Filesystem loader MUST NOT be called during runtime consumption!")

    container.inventory_loader = type("Boom", (), {"load_from_path": _boom_folder})()
    container.pivot_loader = type(
        "BoomPivot", (), {"load_hub_adr_lookup": _boom_folder, "load_gor_poti_lookup": _boom_folder}
    )()
    container.type_well_loader = type("BoomTW", (), {"load_type_well_curves": _boom_folder})()
    container.tecnicos_loader = type("BoomTec", (), {"load_technical_volumes": _boom_folder})()
    container.resrec_loader = type("BoomRR", (), {"load_resrec_balances": _boom_folder})()
    container.pa_loader = type("BoomPA", (), {"load_annual_plan": _boom_folder})()
    container.kmz_loader = type("BoomKMZ", (), {"load_kmz_geometries": _boom_folder})()

    class StubReleaseRepo:
        def resolve_effective_releases(
            self,
            domain_code,
            marco_code="AMBOS",
            mode="ACTUAL",
            ejercicio_anio=None,
            quarter_code=None,
            reference_year=None,
            reference_quarter=None,
        ):
            return []

    container.release_repo = StubReleaseRepo()
    container.pa_repo = type(
        "StubPaRepo",
        (),
        {"load_annual_plan": lambda self: [PaPozoPlanAnual("PA-1", "DBU-1", "U1", None)]},
    )()
    container.kmz_repo = type(
        "StubKmzRepo",
        (),
        {
            "load_kmz_layers": lambda self, kmz_file=None: [
                PoligonoKmz(source_kmz=kmz_file or "AREAS.kmz", name="A", geometry_type="Polygon", coordinates_xy=[(0.0, 0.0)])
            ]
        },
    )()

    # None of these may touch disk loaders, and PA/KMZ work directly without releases
    assert container.load_enriched_inventory() == []
    assert container.load_type_wells() == []
    assert container.load_tecnicos("SEC") == []
    assert container.load_resrec("SEC") == []
    assert len(container.load_pa()) == 1
    assert len(container.load_kmz("AREAS.kmz")) == 1
    assert len(container.load_kmz("FLUIDOS.kmz", simplify=False)) == 1


def test_logical_actual_vs_historico_rules_and_periodic_domain_validation():
    import pytest
    from src.domain.entities.masters import is_historical_period
    from src.infrastructure.persistence.mariadb_repositories import MariaDbReleaseRepository

    assert is_historical_period(2025, reference_year=2026) is True
    assert is_historical_period(2024, reference_year=2026) is True
    assert is_historical_period(2026, reference_year=2026) is False
    assert is_historical_period(None, reference_year=2026) is False

    assert MariaDbReleaseRepository._normalize_periodic_domain("inventario") == "INVENTARIO"
    with pytest.raises(ValueError):
        MariaDbReleaseRepository._normalize_periodic_domain("PA")
    with pytest.raises(ValueError):
        MariaDbReleaseRepository._normalize_periodic_domain("KMZ")


def test_submit_strict_draft_flag_validation_and_endpoint(tmp_path):
    import pytest
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from src.application.use_cases.async_jobs_router import router as jobs_router

    repo = ThreadSafeInMemoryJobRepository()
    bus = InMemoryProgressBus()
    storage = LocalTempFileStorageAdapter(base_dir=tmp_path)
    pub = InMemoryAsyncQueueAdapter(worker_handler=lambda j: None, max_workers=1)
    uc = SubmitMasterIngestionUseCase(storage=storage, job_repo=repo, publisher=pub, progress_bus=bus)

    for bad_draft in ("", "yes", "1", "0", None):
        with pytest.raises(ValueError, match="draft"):
            uc.execute(
                master_folder="01-Inventarios",
                filename="inv.xlsx",
                stream=io.BytesIO(b"dummy"),
                marco="SEC",
                ejercicio_anio=2026,
                quarter_code="Q2",
                draft=bad_draft,  # type: ignore[arg-type]
            )

    job_t = uc.execute(
        master_folder="01-Inventarios",
        filename="inv.xlsx",
        stream=io.BytesIO(b"dummy"),
        marco="SEC",
        ejercicio_anio=2026,
        quarter_code="Q2",
        draft="TRUE",
    )
    assert job_t.draft == "TRUE"

    job_f = uc.execute(
        master_folder="01-Inventarios",
        filename="inv.xlsx",
        stream=io.BytesIO(b"dummy"),
        marco="SEC",
        ejercicio_anio=2026,
        quarter_code="Q2",
        draft="FALSE",
    )
    assert job_f.draft == "FALSE"

    app = FastAPI()
    app.include_router(jobs_router, prefix="/api/v1")
    client = TestClient(app)

    # Sin parametro draft -> 422 Unprocessable Entity (campo Form(...) obligatorio)
    r_missing = client.post(
        "/api/v1/jobs/ingestion",
        data={"master_folder": "01-Inventarios", "marco": "SEC", "ejercicio_anio": "2026", "quarter_code": "Q2"},
        files={"file": ("inv.xlsx", b"dummy", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert r_missing.status_code == 422

    # draft="" -> 422 (Form vacío rechazado por FastAPI) o 400
    r_empty = client.post(
        "/api/v1/jobs/ingestion",
        data={"master_folder": "01-Inventarios", "marco": "SEC", "ejercicio_anio": "2026", "quarter_code": "Q2", "draft": ""},
        files={"file": ("inv.xlsx", b"dummy", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert r_empty.status_code in (400, 422)

    # draft="yes" -> 400 Bad Request
    r_invalid = client.post(
        "/api/v1/jobs/ingestion",
        data={"master_folder": "01-Inventarios", "marco": "SEC", "ejercicio_anio": "2026", "quarter_code": "Q2", "draft": "yes"},
        files={"file": ("inv.xlsx", b"dummy", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert r_invalid.status_code == 400


def test_parse_version_tuple_draft_and_resolve_effective_draft():
    from src.application.use_cases.masters_pipeline import DomainVersionSelectionDto, _parse_version_tuple
    from src.infrastructure.persistence.mariadb_repositories import MariaDbReleaseRepository

    assert _parse_version_tuple(DomainVersionSelectionDto(mode="DRAFT")) == ("DRAFT", None, None)
    assert _parse_version_tuple(DomainVersionSelectionDto(mode="draft")) == ("DRAFT", None, None)
    assert _parse_version_tuple(DomainVersionSelectionDto(mode="ACTUAL")) == ("ACTUAL", None, None)
    assert _parse_version_tuple(DomainVersionSelectionDto(mode="HISTORICO", year="2025", version="Q4")) == (
        "HISTORICO",
        2025,
        "Q4",
    )

    # Opción 1 estricta: si no hay DRAFT para un dominio/marco, retorna [] sin hacer fallback a ACTUAL
    repo = MariaDbReleaseRepository()
    res = repo.resolve_effective_releases("RESREC", "SEC", mode="DRAFT")
    assert isinstance(res, list)
    for rel in res:
        assert rel.status_code == "DRAFT"

