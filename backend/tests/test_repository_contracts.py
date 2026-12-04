"""FASE 4 Contract & Parity Tests — MariaDB vs SQL Server Repositories & Hexagonal DI."""
from __future__ import annotations

from datetime import date
import subprocess
import sys
from pathlib import Path

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from src.config.database import Base
from src.config.settings import settings
from src.domain.entities.masters import (
    AnnualPlanWellEntity,
    ArpsDeclineParameters,
    GorPotiLookupRecord,
    HubAdrLookupRecord,
    InventoryWellEntity,
    KmzPlacemarkEntity,
    ResRecVolumeRecord,
    TechnicalVolumeRecord,
    TypeWellCurveEntity,
    TypeWellMonthlyPoint,
    WellTrajectory,
    WorkbookInicioMetadata,
)
from src.infrastructure.persistence import models as _models  # noqa: F401
from src.infrastructure.persistence.container import (
    get_config_repository,
    get_inventory_repository,
    get_pivot_repository,
    get_release_repository,
    get_repositories,
)
from src.infrastructure.persistence.mariadb_repositories import (
    MariaDbAnnualPlanRepository,
    MariaDbConfigRepository,
    MariaDbInventoryRepository,
    MariaDbKmzLayerRepository,
    MariaDbPivotMasterRepository,
    MariaDbReleaseRepository,
    MariaDbResRecRepository,
    MariaDbTechnicalVolumeRepository,
    MariaDbTypeWellRepository,
)
from src.infrastructure.persistence.sqlserver_repositories import (
    SQLSERVER_MAX_PARAMS,
    SQLSERVER_MERGE_APP_CONFIG_SQL,
    SqlServerConfigRepository,
    SqlServerInventoryRepository,
    SqlServerKmzRepository,
    SqlServerPaRepository,
    SqlServerPivotRepository,
    SqlServerReleaseRepository,
    SqlServerResRecRepository,
    SqlServerTechnicalVolumeRepository,
    SqlServerTypeWellRepository,
    sqlserver_safe_chunk_size,
)


def _make_sqlite_session_factory():
    """Crea un motor SQLite in-memory con las 19 tablas DER_v1 y FK enforcement activado."""
    engine = create_engine("sqlite:///:memory:", future=True)

    @event.listens_for(engine, "connect")
    def _enable_sqlite_fks(dbapi_conn, _conn_record):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, class_=Session)


@pytest.fixture(params=["mariadb", "sqlserver"])
def repos(request):
    """Fixture parametrizada: ejecuta cada contrato contra MariaDB y SQL Server repos."""
    sf = _make_sqlite_session_factory()
    return request.param, get_repositories(dbms=request.param, session_factory=sf), sf


# ============================================================================
# 1. FACTORY & HEXAGONAL DI SELECTION
# ============================================================================
def test_repository_factory_selects_expected_implementations():
    mariadb_repos = get_repositories(dbms="mariadb")
    sqlserver_repos = get_repositories(dbms="sqlserver")

    assert set(mariadb_repos.keys()) == {
        "release",
        "pivot",
        "inventory",
        "type_well",
        "technical_volume",
        "resrec",
        "pa",
        "kmz",
        "config",
    }
    assert set(sqlserver_repos.keys()) == set(mariadb_repos.keys())

    assert isinstance(mariadb_repos["release"], MariaDbReleaseRepository)
    assert isinstance(mariadb_repos["pivot"], MariaDbPivotMasterRepository)
    assert isinstance(mariadb_repos["inventory"], MariaDbInventoryRepository)
    assert isinstance(mariadb_repos["type_well"], MariaDbTypeWellRepository)
    assert isinstance(mariadb_repos["technical_volume"], MariaDbTechnicalVolumeRepository)
    assert isinstance(mariadb_repos["resrec"], MariaDbResRecRepository)
    assert isinstance(mariadb_repos["pa"], MariaDbAnnualPlanRepository)
    assert isinstance(mariadb_repos["kmz"], MariaDbKmzLayerRepository)
    assert isinstance(mariadb_repos["config"], MariaDbConfigRepository)

    assert isinstance(sqlserver_repos["release"], SqlServerReleaseRepository)
    assert isinstance(sqlserver_repos["pivot"], SqlServerPivotRepository)
    assert isinstance(sqlserver_repos["inventory"], SqlServerInventoryRepository)
    assert isinstance(sqlserver_repos["type_well"], SqlServerTypeWellRepository)
    assert isinstance(sqlserver_repos["technical_volume"], SqlServerTechnicalVolumeRepository)
    assert isinstance(sqlserver_repos["resrec"], SqlServerResRecRepository)
    assert isinstance(sqlserver_repos["pa"], SqlServerPaRepository)
    assert isinstance(sqlserver_repos["kmz"], SqlServerKmzRepository)
    assert isinstance(sqlserver_repos["config"], SqlServerConfigRepository)

    with pytest.raises(ValueError):
        get_repositories(dbms="oracle")


def test_masters_container_switches_repositories_by_dbms(monkeypatch):
    from src.application.use_cases.masters_pipeline import MastersDependencyContainer

    monkeypatch.setattr(settings, "dbms", "sqlserver")
    monkeypatch.setattr(settings, "sql_server", True)
    c_sql = MastersDependencyContainer()
    assert isinstance(c_sql.release_repo, SqlServerReleaseRepository)
    assert isinstance(c_sql.inventory_repo, SqlServerInventoryRepository)
    assert isinstance(c_sql.config_repo, SqlServerConfigRepository)
    assert isinstance(get_release_repository(), SqlServerReleaseRepository)
    assert isinstance(get_pivot_repository(), SqlServerPivotRepository)
    assert isinstance(get_inventory_repository(), SqlServerInventoryRepository)
    assert isinstance(get_config_repository(), SqlServerConfigRepository)

    monkeypatch.setattr(settings, "dbms", "mariadb")
    monkeypatch.setattr(settings, "sql_server", False)
    c_mdb = MastersDependencyContainer()
    assert isinstance(c_mdb.release_repo, MariaDbReleaseRepository)
    assert isinstance(c_mdb.inventory_repo, MariaDbInventoryRepository)
    assert isinstance(c_mdb.config_repo, MariaDbConfigRepository)


# ============================================================================
# 2. CONTRACT TESTS ACROSS ALL 9 REPOSITORIES (MARIADB <-> SQL SERVER PARITY)
# ============================================================================
def test_release_lifecycle_promotion_reject_and_rollover_contract(repos):
    _dbms, rmap, _sf = repos
    rel_repo = rmap["release"]

    # Multiple DRAFTs (active_actual_key IS NULL) must coexist without violating UQ
    d1 = rel_repo.create_draft_release(
        domain_code="INVENTARIO",
        marco_code="SEC",
        ejercicio_anio=2026,
        quarter_code="Q1",
        revision_label="Rev1",
        sha256_manifest="a" * 64,
        created_by="qa",
        nombre_archivo="inv_q1.xlsx",
    )
    d2 = rel_repo.create_draft_release(
        domain_code="INVENTARIO",
        marco_code="SEC",
        ejercicio_anio=2026,
        quarter_code="Q2",
        revision_label="Rev2",
        sha256_manifest="b" * 64,
        created_by="qa",
        nombre_archivo="inv_q2.xlsx",
    )
    d3 = rel_repo.create_draft_release(
        domain_code="INVENTARIO",
        marco_code="SEC",
        ejercicio_anio=2026,
        quarter_code="Q3",
        revision_label="Rev3",
        sha256_manifest="c" * 64,
        created_by="qa",
        nombre_archivo="inv_q3.xlsx",
    )

    assert d1.status_code == "DRAFT"
    assert rel_repo.get_release(d1.release_id).revision_label == "Rev1"
    assert len(rel_repo.list_releases(domain_code="INVENTARIO", status_code="DRAFT")) == 3

    # Promote d1 -> ACTUAL
    audit1 = rel_repo.promote_draft_to_actual(d1.release_id, actor_user="analyst", comments="First")
    assert audit1.to_status == "ACTUAL"
    assert audit1.previous_actual_release_id is None

    # Promote d2 -> ACTUAL (rotates d1 -> HISTORICO atomically, clearing active_actual_key)
    audit2 = rel_repo.promote_draft_to_actual(d2.release_id, actor_user="analyst", comments="Second")
    assert audit2.previous_actual_release_id == d1.release_id
    assert rel_repo.get_release(d1.release_id).status_code == "HISTORICO"
    assert rel_repo.get_release(d2.release_id).status_code == "ACTUAL"
    assert rel_repo.get_active_actual("INVENTARIO", "SEC", reference_year=2026).release_id == d2.release_id

    # Reject d3 -> REJECTED
    rej = rel_repo.reject_draft(d3.release_id, actor_user="reviewer", comments="Bad file")
    assert rej.status_code == "REJECTED"

    # Rollover: create new DRAFT d4 and roll over atomically
    d4 = rel_repo.upsert_period_release(
        domain_code="INVENTARIO",
        marco_code="SEC",
        ejercicio_anio=2026,
        quarter_code="Q4",
        revision_label="Rev4",
        sha256_manifest="d" * 64,
        created_by="qa",
        as_draft=True,
    )
    roll = rel_repo.rollover_drafts_to_actual(("INVENTARIO",), actor_user="admin")
    assert roll["demoted_actual_count"] == 1
    assert roll["promoted_draft_count"] == 1
    assert rel_repo.get_release(d2.release_id).status_code == "HISTORICO"
    assert rel_repo.get_release(d4.release_id).status_code == "ACTUAL"
    assert len(rel_repo.list_promotion_audit()) >= 4

    # Historical tree
    rel_repo.upsert_period_release(
        domain_code="INVENTARIO",
        marco_code="SEC",
        ejercicio_anio=2024,
        quarter_code="Q4",
        revision_label="Hist2024",
        sha256_manifest="e" * 64,
        reference_year=2026,
    )
    tree = rel_repo.list_historical_tree(("INVENTARIO",), reference_year=2026)
    assert tree == {"2024": ["Q4"]}


def test_release_reference_quarter_parity_contract(repos):
    """Valida reference_quarter para upsert, resolución de releases y árbol histórico."""
    _dbms, rmap, _sf = repos
    rel_repo = rmap["release"]

    q1 = rel_repo.upsert_period_release(
        "INVENTARIO", "SEC", 2026, "Q1", "RevQ1", "1" * 64,
        reference_year=2026, reference_quarter="Q3", as_draft=False,
    )
    q2 = rel_repo.upsert_period_release(
        "INVENTARIO", "SEC", 2026, "Q2", "RevQ2", "2" * 64,
        reference_year=2026, reference_quarter="Q3", as_draft=False,
    )
    assert q1.status_code == "HISTORICO"
    assert q2.status_code == "HISTORICO"

    assert rel_repo.resolve_effective_releases(
        "INVENTARIO", "SEC", mode="ACTUAL", reference_year=2026, reference_quarter="Q3"
    ) == []

    q3 = rel_repo.upsert_period_release(
        "INVENTARIO", "SEC", 2026, "Q3", "RevQ3", "3" * 64,
        reference_year=2026, reference_quarter="Q3", as_draft=False,
    )
    assert q3.status_code == "ACTUAL"
    assert q3.is_current_actual is True

    actual = rel_repo.resolve_effective_releases(
        "INVENTARIO", "SEC", mode="ACTUAL", reference_year=2026, reference_quarter="Q3"
    )
    assert [release.release_id for release in actual] == [q3.release_id]

    historical = rel_repo.resolve_effective_releases(
        "INVENTARIO",
        "SEC",
        mode="HISTORICO",
        ejercicio_anio=2026,
        quarter_code="Q2",
        reference_year=2026,
        reference_quarter="Q3",
    )
    assert [release.release_id for release in historical] == [q2.release_id]
    assert rel_repo.resolve_effective_releases(
        "INVENTARIO",
        "SEC",
        mode="HISTORICO",
        ejercicio_anio=2026,
        quarter_code="Q3",
        reference_year=2026,
        reference_quarter="Q3",
    ) == []

    history_tree = rel_repo.list_historical_tree(
        ("INVENTARIO",), reference_year=2026, reference_quarter="Q3"
    )
    assert history_tree == {"2026": ["Q2", "Q1"]}

    with pytest.raises(ValueError, match="modo DRAFT"):
        rel_repo.upsert_period_release(
            "INVENTARIO", "SEC", 2026, "Q4", "RevQ4", "4" * 64,
            reference_year=2026, reference_quarter="Q3", as_draft=False,
        )

    q4_draft = rel_repo.upsert_period_release(
        "INVENTARIO", "SEC", 2026, "Q4", "RevQ4Draft", "5" * 64,
        reference_year=2026, reference_quarter="Q3", as_draft=True,
    )
    assert q4_draft.status_code == "DRAFT"
    drafts = rel_repo.resolve_effective_releases(
        "INVENTARIO", "SEC", mode="DRAFT", reference_year=2026, reference_quarter="Q3"
    )
    assert [release.release_id for release in drafts] == [q4_draft.release_id]


def test_pivot_repository_contract(repos):
    _dbms, rmap, _sf = repos
    pivot = rmap["pivot"]

    hub_count = pivot.upsert_hub_adr_rules(
        [
            HubAdrLookupRecord(
                archivo_key="INV_LC.xlsx",
                umr_key="UMR-01",
                tipo_key="NOC",
                adr="ADR-LC",
                area="Loma Campana",
                hub="HUB CORE",
                tipo_area="NOC",
                tipo_inventario="NOC",
            )
        ]
    )
    assert hub_count == 1
    loaded_hub = pivot.load_hub_adr_rules()
    assert len(loaded_hub) == 1
    assert loaded_hub[0].hub == "HUB CORE"

    niv_count = pivot.upsert_nivel_equivalences(
        [
            {"nivel_alias_key": "Cocina", "nivel_valido": "COCINA", "nivel_orden": 1, "color_hexa": "#112233"},
            {"nivel_alias_key": "Cocína", "nivel_valido": "COCINA", "nivel_orden": 1, "color_hexa": "#112233"},
        ]
    )
    assert niv_count == 1

    gor_count = pivot.upsert_gor_poti([GorPotiLookupRecord(p_tipo_key="PT-01", archivo_key="", gor=150.25, area="LC")])
    assert gor_count == 1
    loaded_gor = pivot.load_gor_poti()
    assert len(loaded_gor) == 1
    assert loaded_gor[0].gor == pytest.approx(150.25)

    pd_count = pivot.upsert_reference_pd_wells(
        [{"pozo_name": "YPF.Nq.LC-1", "xl_coord": 100.5, "yl_coord": 200.5, "xe_coord": 110.5, "ye_coord": 210.5}]
    )
    assert pd_count == 1


def test_inventory_repository_contract_and_batch_chunking(repos):
    _dbms, rmap, _sf = repos
    rel_repo = rmap["release"]
    inv_repo = rmap["inventory"]

    rel = rel_repo.upsert_period_release(
        domain_code="INVENTARIO",
        marco_code="AMBOS",
        ejercicio_anio=2026,
        quarter_code="Q3",
        revision_label="InvQ3",
        sha256_manifest="1" * 64,
        reference_year=2026,
    )
    meta = WorkbookInicioMetadata(
        source_file="inv_lc.xlsx",
        area="Loma Campana",
        fluido_principal="OIL",
        trimestre="Q3",
        umr_id="UMR-LC",
        adr="ADR-1",
        fin_concesion="2048-11-30",
        ejercicio="2026",
    )
    # 130 wells * 32 cols = 4,160 params -> forces >= 3 batches in SqlServerInventoryRepository
    wells = [
        InventoryWellEntity(
            pozo_dbu=f"YPF.Nq.LC-{i}",
            trajectory=WellTrajectory(1000.0 + i, 2000.0 + i, 1050.0 + i, 2050.0 + i, 1100.0 + i, 2100.0 + i),
            pad=f"PAD-{i % 5}",
            nivel_original="COC",
            nivel="COCINA",
            zona="ZONA A",
            cat_sec_previa="PUD",
            cat_sec_nueva="PUD",
            cat_prms_previa="2P",
            cat_prms_nueva="2P",
            anio=2027,
            pem="2027-06-15",
            long_m=2500.0,
            p_tipo="PT-01",
            umr_id="UMR-LC",
            gor=120.5,
        )
        for i in range(130)
    ]

    saved = inv_repo.save_workbook_and_wells(
        release_id=rel.release_id,
        source_filename="inv_lc.xlsx",
        file_sha256="2" * 64,
        inicio_meta=meta,
        wells=wells,
    )
    assert saved == 130
    loaded = inv_repo.load_wells(release_id=rel.release_id)
    assert len(loaded) == 130
    assert loaded[0].pozo_dbu == "YPF.Nq.LC-0"
    assert loaded[0].pem == "2027-06-15"
    assert loaded[0].gor == pytest.approx(120.5)

    # Re-saving same source_filename must replace idempotently (no duplicates)
    saved_again = inv_repo.save_workbook_and_wells(
        release_id=rel.release_id,
        source_filename="inv_lc.xlsx",
        file_sha256="3" * 64,
        inicio_meta=meta,
        wells=wells[:10],
    )
    assert saved_again == 10
    assert len(inv_repo.load_wells(release_id=rel.release_id)) == 10


def test_type_well_repository_contract_with_400_monthly_points(repos):
    _dbms, rmap, _sf = repos
    rel_repo = rmap["release"]
    tw_repo = rmap["type_well"]

    rel = rel_repo.upsert_period_release(
        domain_code="POZOS_TIPO",
        marco_code="AMBOS",
        ejercicio_anio=2026,
        quarter_code="Q3",
        revision_label="TWQ3",
        sha256_manifest="4" * 64,
        reference_year=2026,
    )
    # 400 monthly points * 6 cols = 2,400 params -> exceeds SQL Server 2,100 limit without chunking
    points = [TypeWellMonthlyPoint(periodo=m, oil_m3_d=100.0 / (m + 1), gas_km3_d=25.0 / (m + 1)) for m in range(1, 401)]
    curve = TypeWellCurveEntity(
        archivo="Agrupa_LC.xlsx",
        p_tipo="PT-LC-01",
        incr_p50_p90=0.15,
        arps_params=ArpsDeclineParameters(qi_qmax=180.0, b_exponent=1.2),
        points=points,
        nombre_archivo="Agrupa_LC.xlsx",
    )

    assert tw_repo.save_type_well_curves(rel.release_id, [curve], nombre_archivo="Agrupa_LC.xlsx") == 1
    loaded = tw_repo.load_type_well_curves(release_id=rel.release_id)
    assert len(loaded) == 1
    assert loaded[0].p_tipo == "PT-LC-01"
    assert len(loaded[0].points) == 400
    assert loaded[0].points[0].periodo == 1
    assert loaded[0].points[-1].periodo == 400


def test_technical_volume_and_resrec_and_pa_and_kmz_and_config_contracts(repos):
    _dbms, rmap, _sf = repos
    rel_repo = rmap["release"]
    tech_repo = rmap["technical_volume"]
    resrec_repo = rmap["resrec"]
    pa_repo = rmap["pa"]
    kmz_repo = rmap["kmz"]
    cfg_repo = rmap["config"]

    # Technical Volumes + catalog + pre-aggregated summary
    rel_tech = rel_repo.upsert_period_release(
        domain_code="TECNICOS",
        marco_code="SEC",
        ejercicio_anio=2026,
        quarter_code="Q3",
        revision_label="TechQ3",
        sha256_manifest="5" * 64,
        reference_year=2026,
    )
    tech_recs = [
        TechnicalVolumeRecord(
            marco="SEC",
            archivo="Salida_SEC.xlsx",
            umr_id="UMR-LC",
            categoria="PDP",
            anio=2026,
            oil_m3_d=10.5,
            gas_km3_d=2.5,
            documento="DOC-1",
            fecha_ym="2026-01",
            primaria_km3=10.5,
            gas_libre_mm3=2.0,
            gas_disuelto_mm3=0.5,
        ),
        TechnicalVolumeRecord(
            marco="SEC",
            archivo="Salida_SEC.xlsx",
            umr_id="UMR-LC",
            categoria="PDP",
            anio=2026,
            oil_m3_d=4.5,
            gas_km3_d=1.5,
            documento="DOC-2",
            fecha_ym="2026-01",
            primaria_km3=4.5,
            gas_libre_mm3=1.0,
            gas_disuelto_mm3=0.5,
        ),
    ]
    assert tech_repo.save_technical_volumes(rel_tech.release_id, tech_recs) == 2
    assert tech_repo.list_technical_files_for_releases("SEC", [rel_tech.release_id]) == ["Salida_SEC.xlsx"]
    assert tech_repo.list_technical_documents_for_releases("SEC", [rel_tech.release_id]) == ["DOC-1", "DOC-2"]
    summary = tech_repo.load_technical_summary_for_releases("SEC", [rel_tech.release_id])
    assert len(summary) == 1
    assert summary[0].primaria_km3 == pytest.approx(15.0)
    assert len(tech_repo.load_technical_volumes("SEC", release_id=rel_tech.release_id)) == 2

    # ResRec
    rel_rr = rel_repo.upsert_period_release(
        domain_code="RESREC",
        marco_code="SEC",
        ejercicio_anio=2026,
        quarter_code="Q3",
        revision_label="RRQ3",
        sha256_manifest="6" * 64,
        reference_year=2026,
    )
    assert (
        resrec_repo.save_resrec_balances(
            rel_rr.release_id,
            [
                ResRecVolumeRecord(
                    marco="SEC",
                    archivo="RESREC_SEC.xlsx",
                    umr_id="UMR-LC",
                    categoria="PDP",
                    fluido="CRUDO",
                    volumen_oil_mmbbl=12.5,
                    volumen_gas_bcf=0.0,
                    volumen_boe_mmboe=12.5,
                )
            ],
        )
        == 1
    )
    rr_loaded = resrec_repo.load_resrec_balances("SEC", release_id=rel_rr.release_id)
    assert len(rr_loaded) == 1
    assert rr_loaded[0].volumen_oil_mmbbl == pytest.approx(12.5)

    # Annual Plan (05-PA)
    assert (
        pa_repo.save_annual_plan(
            [
                AnnualPlanWellEntity(
                    pozo_pa="PA-01",
                    pozo_dbu="YPF.Nq.LC-1",
                    umr_id="UMR-LC",
                    fecha_pem_pa=date(2026, 8, 1),
                    pa_nivel="COCINA",
                    pa_area_reserva="LC",
                    pa_coords=WellTrajectory(1.0, 2.0, 3.0, 4.0, 5.0, 6.0),
                )
            ],
            nombre_archivo="DATOS_PA.xlsx",
        )
        == 1
    )
    pa_loaded = pa_repo.load_annual_plan()
    assert len(pa_loaded) == 1
    assert pa_loaded[0].pozo_pa == "PA-01"
    assert pa_loaded[0].pa_coords is not None

    # KMZ
    assert (
        kmz_repo.save_kmz_layers(
            [
                KmzPlacemarkEntity(
                    source_kmz="Areas_Concesion.kmz",
                    name="Loma Campana",
                    geometry_type="Polygon",
                    coordinates_xy=[(0.0, 0.0), (10.0, 0.0), (10.0, 10.0), (0.0, 0.0)],
                    holes_xy=[[(2.0, 2.0), (4.0, 2.0), (4.0, 4.0), (2.0, 2.0)]],
                    line_color="#FF0000",
                    line_width=2.0,
                )
            ],
            nombre_archivo="Areas_Concesion.kmz",
        )
        == 1
    )
    assert kmz_repo.list_kmz_layer_names() == ["Areas_Concesion.kmz"]
    kmz_loaded = kmz_repo.load_kmz_layers("Areas_Concesion")
    assert len(kmz_loaded) == 1
    assert len(kmz_loaded[0].coordinates_xy) == 4
    assert len(kmz_loaded[0].holes_xy) == 1

    # AppConfig
    assert cfg_repo.get_config() is None
    cfg_repo.save_config({"q_actual": "Q3"})
    assert cfg_repo.get_config() == {"q_actual": "Q3"}
    cfg_repo.save_config({"q_actual": "Q4"})
    assert cfg_repo.get_config() == {"q_actual": "Q4"}


# ============================================================================
# 3. SQL SERVER DBA SAFETY CHECKS (2,100 PARAM LIMIT, MSG 1785, T-SQL LINTER)
# ============================================================================
def test_sqlserver_safe_chunk_size_never_exceeds_tds_parameter_limit():
    for cols in (1, 5, 6, 11, 14, 18, 32, 40, 100):
        batch_rows = sqlserver_safe_chunk_size(cols)
        assert batch_rows >= 1
        assert batch_rows * cols <= SQLSERVER_MAX_PARAMS < 2100


def test_sqlserver_release_delete_cascade_safe_handles_no_action_fks():
    sf = _make_sqlite_session_factory()
    rel_repo = SqlServerReleaseRepository(session_factory=sf)
    inv_repo = SqlServerInventoryRepository(session_factory=sf)

    r1 = rel_repo.create_draft_release("INVENTARIO", "SEC", 2026, "Q1", "R1", "a" * 64)
    rel_repo.promote_draft_to_actual(r1.release_id, actor_user="qa")
    r2 = rel_repo.create_draft_release("INVENTARIO", "SEC", 2026, "Q2", "R2", "b" * 64)
    rel_repo.promote_draft_to_actual(r2.release_id, actor_user="qa")

    inv_repo.save_workbook_and_wells(
        release_id=r1.release_id,
        source_filename="f1.xlsx",
        file_sha256="c" * 64,
        inicio_meta=WorkbookInicioMetadata(source_file="f1.xlsx", umr_id="U1"),
        wells=[InventoryWellEntity(pozo_dbu="P1", trajectory=WellTrajectory(1, 2, 3, 4, 5, 6), umr_id="U1")],
    )

    # r1 is referenced by auditoria_promocion_lotes.previous_actual_release_id (NO ACTION)
    # and inventarios_pozos.release_id (NO ACTION) -> cascade_safe must succeed with PRAGMA foreign_keys=ON
    assert rel_repo.delete_release_cascade_safe(r1.release_id) is True
    assert rel_repo.get_release(r1.release_id) is None
    assert rel_repo.delete_release_cascade_safe(r1.release_id) is False


def test_raw_sql_passes_both_dba_linters(tmp_path):
    from src.infrastructure.persistence.mariadb_repositories import MARIADB_UPSERT_APP_CONFIG_SQL

    sqlserver_linter = REPO_ROOT / "skills" / "dba-sqlserver" / "scripts" / "lint_sql.py"
    sql_file = tmp_path / "app_config_merge.sql"
    tsql_sample = SQLSERVER_MERGE_APP_CONFIG_SQL.replace(":nombre", "@nombre").replace(":datos", "@datos")
    sql_file.write_text(tsql_sample + "\n", encoding="utf-8")

    proc_mssql = subprocess.run(
        [sys.executable, str(sqlserver_linter), str(sql_file)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_mssql.returncode == 0, f"dba-sqlserver linter failed:\n{proc_mssql.stdout}\n{proc_mssql.stderr}"

    mariadb_linter = REPO_ROOT / "skills" / "dba-mariadb" / "scripts" / "lint_sql.py"
    mdb_file = tmp_path / "app_config_upsert.sql"
    mdb_sample = MARIADB_UPSERT_APP_CONFIG_SQL.replace(":nombre", "'App_config'").replace(":datos", "'{}'")
    mdb_file.write_text(mdb_sample + "\n", encoding="utf-8")

    proc_mdb = subprocess.run(
        [sys.executable, str(mariadb_linter), str(mdb_file)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_mdb.returncode == 0, f"dba-mariadb linter failed:\n{proc_mdb.stdout}\n{proc_mdb.stderr}"


def test_app_config_singleton_delegates_to_config_repository(monkeypatch):
    from src.config.app_config import App_config

    sf = _make_sqlite_session_factory()
    sql_cfg_repo = SqlServerConfigRepository(session_factory=sf)
    prev_data = dict(App_config._data)
    prev_override = App_config._repo_override
    try:
        App_config._repo_override = sql_cfg_repo
        App_config._data = {"q_actual": "Q3"}
        App_config._last_check = 0.0

        # Initial load seeds default row in DB
        App_config.cargar()
        assert sql_cfg_repo.get_config("App_config") == {"q_actual": "Q3"}

        # Update persists via SqlServerConfigRepository
        updated = App_config.actualizar({"q_actual": "Q4"})
        assert updated["q_actual"] == "Q4"
        assert sql_cfg_repo.get_config("App_config") == {"q_actual": "Q4"}
    finally:
        App_config._data = prev_data
        App_config._repo_override = prev_override


def test_health_endpoint_reports_active_dbms_and_sqlserver_database(monkeypatch):
    import asyncio
    import importlib.util

    spec = importlib.util.spec_from_file_location("backend_main_mod", BACKEND_DIR / "main.py")
    main_mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(main_mod)

    import src.config.database as db_mod

    async def _fake_check() -> bool:
        return True

    monkeypatch.setattr(db_mod, "check_db_connection", _fake_check)
    monkeypatch.setattr(main_mod.settings, "sql_server", True)
    monkeypatch.setattr(main_mod.settings, "dbms", "sqlserver")
    monkeypatch.setattr(main_mod.settings, "sql_database_name", "mapeo_sqlserver_prod")

    payload = asyncio.run(main_mod.health_check())
    assert payload["status"] == "ok"
    assert payload["dbms"] == "sqlserver"
    assert payload["database"] == "mapeo_sqlserver_prod"

