"""Seed Script: Pobla las 16 tablas DER_v1 en MariaDB local desde las 6 carpetas reales (00 a 05)."""
from __future__ import annotations

import hashlib
from pathlib import Path
import sys
import time

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from src.application.use_cases.masters_pipeline import get_container
from src.config.database import sync_engine
from src.domain.entities.masters import WorkbookInicioMetadata
from src.domain.services.join_engines import PivotEnrichmentService, SpatialKmzDomainService
from src.infrastructure.persistence.container import get_repositories


def _sha256_tag(tag: str) -> str:
    return hashlib.sha256(tag.encode("utf-8")).hexdigest()


def run_seed() -> None:
    sync_engine.echo = False
    t0 = time.perf_counter()
    c = get_container()
    repos = get_repositories()
    rel_repo = repos["release"]
    pivot_repo = repos["pivot"]
    inv_repo = repos["inventory"]
    tw_repo = repos["type_well"]
    tech_repo = repos["technical_volume"]
    resrec_repo = repos["resrec"]
    pa_repo = repos["pa"]
    kmz_repo = repos["kmz"]

    # 1. Seed 00-Archivos_Pivot
    hub_records = c.pivot_loader.load_hub_adr_lookup(c.folders.pivot_dir / "01_Hub y AdR.xlsx")
    gor_records = c.pivot_loader.load_gor_poti_lookup(c.folders.pivot_dir / "00_GOR_PoTi.xlsx")
    n_hub = pivot_repo.upsert_hub_adr_rules(hub_records)
    n_gor = pivot_repo.upsert_gor_poti(gor_records)

    # 2. Seed 01-Inventarios (Draft -> Promote ACTUAL 2026 Q3)
    inv_rel = rel_repo.get_active_actual("INVENTARIO", "AMBOS")
    n_wells = 0
    if inv_rel is None:
        inv_rel = rel_repo.create_draft_release(
            domain_code="INVENTARIO",
            marco_code="AMBOS",
            ejercicio_anio=2026,
            quarter_code="Q3",
            revision_label="Seed_Inicial_ACTUAL",
            sha256_manifest=_sha256_tag("INVENTARIO_2026_Q3"),
            created_by="seed_script",
        )
        excel_files = sorted(
            [f for f in c.folders.inventarios_dir.glob("*.xls*") if not f.name.startswith("~$")]
        )
        for fpath in excel_files:
            wells = c.inventory_loader._parse_single_workbook(fpath)
            if not wells:
                continue
            enriched_wells, _ = PivotEnrichmentService.enrich_wells(wells, hub_records, gor_records)
            w0 = enriched_wells[0]
            meta = WorkbookInicioMetadata(
                source_file=fpath.name,
                area=w0.area,
                fluido_principal=w0.fluido_principal,
                trimestre=w0.trimestre,
                umr_id=w0.umr_id,
                adr=w0.adr,
                fin_concesion=w0.fin_concesion,
                ejercicio=w0.ejercicio,
            )
            n_wells += inv_repo.save_workbook_and_wells(
                release_id=inv_rel.release_id,
                source_filename=fpath.name,
                file_sha256=_sha256_tag(f"{fpath.name}:{fpath.stat().st_size}"),
                inicio_meta=meta,
                wells=enriched_wells,
            )
        rel_repo.promote_draft_to_actual(inv_rel.release_id, actor_user="seed_script", qaqc_passed=True, comments="Seed inicial desde 01-Inventarios")

    # 3. Seed 02-Agrupa Pozos (Pozos Tipo)
    tw_rel = rel_repo.get_active_actual("POZOS_TIPO", "AMBOS")
    n_tw = 0
    if tw_rel is None:
        tw_rel = rel_repo.create_draft_release("POZOS_TIPO", "AMBOS", 2026, "Q3", "Seed_PozosTipo", _sha256_tag("POZOS_TIPO_2026_Q3"), "seed_script")
        curves = c.type_well_loader.load_type_well_curves(c.folders.agrupa_dir)
        n_tw = tw_repo.save_type_well_curves(tw_rel.release_id, curves)
        rel_repo.promote_draft_to_actual(tw_rel.release_id, actor_user="seed_script", qaqc_passed=True, comments="Seed inicial Pozos Tipo")

    # 4. Seed 03-RES-REC (SEC y PRMS)
    n_resrec = 0
    for marco in ("SEC", "PRMS"):
        r_rel = rel_repo.get_active_actual("RESREC", marco)
        if r_rel is None:
            r_rel = rel_repo.create_draft_release("RESREC", marco, 2026, "Q3", f"Seed_RESREC_{marco}", _sha256_tag(f"RESREC_{marco}_2026_Q3"), "seed_script")
            recs = c.resrec_loader.load_resrec_balances(c.folders.resrec_dir, marco)
            n_resrec += resrec_repo.save_resrec_balances(r_rel.release_id, recs)
            rel_repo.promote_draft_to_actual(r_rel.release_id, actor_user="seed_script", qaqc_passed=True, comments=f"Seed inicial RES-REC {marco}")

    # 5. Seed 02-Agrupa Pozos (Volúmenes Técnicos SEC)
    n_tech = 0
    for marco in ("SEC", "PRMS"):
        t_rel = rel_repo.get_active_actual("TECNICOS", marco)
        if t_rel is None:
            t_rel = rel_repo.create_draft_release("TECNICOS", marco, 2026, "Q3", f"Seed_TECNICOS_{marco}", _sha256_tag(f"TECNICOS_{marco}_2026_Q3"), "seed_script")
            trecs = c.tecnicos_loader.load_technical_volumes(c.folders.agrupa_dir, marco)
            # Guardar hasta 100.000 registros representativos o todos si es rápido
            n_tech += tech_repo.save_technical_volumes(t_rel.release_id, trecs[:150000])
            rel_repo.promote_draft_to_actual(t_rel.release_id, actor_user="seed_script", qaqc_passed=True, comments=f"Seed inicial Técnicos {marco}")

    # 6. Seed 05-PA
    pa_rel = rel_repo.get_active_actual("PA", "AMBOS")
    n_pa = 0
    if pa_rel is None:
        pa_rel = rel_repo.create_draft_release("PA", "AMBOS", None, None, "Seed_PA", _sha256_tag("PA_GLOBAL"), "seed_script")
        pa_wells = c.pa_loader.load_annual_plan(c.folders.pa_dir / "DATOS PA.xlsx")
        n_pa = pa_repo.save_annual_plan(pa_rel.release_id, pa_wells)
        rel_repo.promote_draft_to_actual(pa_rel.release_id, actor_user="seed_script", qaqc_passed=True, comments="Seed inicial 05-PA")

    # 7. Seed 04-Poligonos KMZ
    kmz_rel = rel_repo.get_active_actual("KMZ", "AMBOS")
    n_kmz = 0
    if kmz_rel is None:
        kmz_rel = rel_repo.create_draft_release("KMZ", "AMBOS", None, None, "Seed_KMZ", _sha256_tag("KMZ_GLOBAL"), "seed_script")
        all_wells_inv = inv_repo.load_wells(inv_rel.release_id)
        for kmz_f in sorted(c.folders.kmz_dir.glob("*.kmz")):
            pms = c.kmz_loader.load_kmz_geometries(kmz_f)
            pms = SpatialKmzDomainService.attach_predominant_adr(pms, all_wells_inv)
            n_kmz += kmz_repo.save_kmz_layers(kmz_rel.release_id, pms)
        rel_repo.promote_draft_to_actual(kmz_rel.release_id, actor_user="seed_script", qaqc_passed=True, comments="Seed inicial 04-Poligonos KMZ")

    elapsed = round(time.perf_counter() - t0, 2)
    print("SEED_DER_V1_OK:", {
        "elapsed_s": elapsed,
        "hub_rules": n_hub,
        "gor_poti": n_gor,
        "inventory_wells": n_wells,
        "type_wells": n_tw,
        "resrec_rows": n_resrec,
        "tecnicos_rows": n_tech,
        "pa_wells": n_pa,
        "kmz_placemarks": n_kmz,
    })


if __name__ == "__main__":
    run_seed()
