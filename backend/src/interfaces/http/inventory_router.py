"""Endpoints HTTP de inventario, KPIs, filtros, versiones y actividad (UC-01..03, 10, 13..15)."""
from __future__ import annotations

from dataclasses import asdict
from typing import Any, Dict, List, Optional, Tuple

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import StreamingResponse
from starlette.concurrency import run_in_threadpool

from src.bootstrap.container import MastersDependencyContainer, get_container
from src.config.app_config import App_config
from src.config.settings import settings
from src.domain.entities.masters import InventarioPozo
from src.domain.services.calculation_engines import (
    ActivityByYearDomainService,
    ClassificationSummaryDomainService,
    QaqcAuditDomainService,
)
from src.domain.services.join_engines import (
    AnnualPlanMatchingDomainService,
    InventoryKpiDomainService,
    normalize_key,
)
from src.domain.specifications.inventory_filter_spec import InventoryFilterEngine
from src.domain.services.polars_vector_engines import (
    PolarsDomainConverter,
    PolarsVectorizedCalculationService,
)
from src.domain.services.tecnicos_domain_service import TecnicosQueryCriteria
from src.interfaces.http.masters_schemas import (
    DomainVersionSelectionDto,
    MultiFilterInventoryRequest,
    SourceVersionsContextDto,
    TecnicosQueryRequest,
    _apply_multi_filters,
    _parse_version_tuple,
)
from src.interfaces.http.rate_limiter import limiter

router = APIRouter(tags=["masters-pipeline"])


@router.get("/masters/status", summary="UC-01: Estado de los 6 maestros en base de datos (DER_v1)")
def uc01_get_masters_status(container: MastersDependencyContainer = Depends(get_container)):
    active_dbms = settings.active_dbms
    releases = [
        r for r in container.release_repo.list_releases()
        if r.status_code not in ("DRAFT", "REJECTED")
    ]
    by_dom: Dict[str, int] = {}
    for rel in releases:
        by_dom[rel.domain_code] = by_dom.get(rel.domain_code, 0) + 1
    pivot_count = len(container.pivot_repo.load_hub_adr_rules()) + len(container.pivot_repo.load_gor_poti())
    kmz_layers = container.kmz_repo.list_kmz_layer_names()
    pa_count = len(container.load_pa())
    masters_report = {
        "00-Archivos_Pivot": {"source": active_dbms, "mode": "SIEMPRE_VIGENTE", "exists": pivot_count > 0, "record_count": pivot_count},
        "01-Inventarios": {"source": active_dbms, "mode": "PERIODICO", "exists": by_dom.get("INVENTARIO", 0) > 0, "releases_count": by_dom.get("INVENTARIO", 0)},
        "02-Agrupa Pozos": {
            "source": active_dbms,
            "mode": "PERIODICO",
            "exists": (by_dom.get("POZOS_TIPO", 0) + by_dom.get("TECNICOS", 0)) > 0,
            "releases_count": by_dom.get("POZOS_TIPO", 0) + by_dom.get("TECNICOS", 0),
        },
        "03-RES-REC": {"source": active_dbms, "mode": "PERIODICO", "exists": by_dom.get("RESREC", 0) > 0, "releases_count": by_dom.get("RESREC", 0)},
        "04-Poligonos KMZ": {"source": active_dbms, "mode": "SIEMPRE_VIGENTE", "exists": len(kmz_layers) > 0, "layers_count": len(kmz_layers)},
        "05-PA": {"source": active_dbms, "mode": "SIEMPRE_VIGENTE", "exists": pa_count > 0, "record_count": pa_count},
    }
    return {
        "status": "ok",
        "source": active_dbms,
        "folders": masters_report,
    }


@router.get("/filter/options", summary="UC-02: Opciones dinámicas de los 17 filtros del Sidebar")
def uc02_get_filter_options(
    marco: str = Query(default="SEC"),
    category_mode: str = Query(default="NUEVA"),
    inventory_mode: str = Query(default="ACTUAL"),
    inventory_year: Optional[str] = Query(default=None),
    inventory_version: Optional[str] = Query(default=None),
    container: MastersDependencyContainer = Depends(get_container),
):
    inv_mode, inv_anio, inv_q = _parse_version_tuple(
        DomainVersionSelectionDto(mode=inventory_mode, year=inventory_year, version=inventory_version)
    )
    wells = container.load_enriched_inventory(
        mode=inv_mode, ejercicio_anio=inv_anio, quarter_code=inv_q
    )
    return {
        "status": "ok",
        "total_wells_loaded": len(wells),
        "options": InventoryFilterEngine.extract_filter_options(
            wells, marco=marco, category_mode=category_mode
        ),
    }


@router.post("/masters/inventory/enriched", summary="UC-03: Maestro Inventario enriquecido + 4 KPIs (Motor Vectorial Polars)")
async def uc03_get_enriched_inventory(
    req: MultiFilterInventoryRequest,
    container: MastersDependencyContainer = Depends(get_container),
):
    inv_mode, inv_anio, inv_q = _parse_version_tuple(req.versions.inventario if req.versions else None)

    def _compute():
        all_wells = container.load_enriched_inventory(
            release_id=req.release_id, mode=inv_mode, ejercicio_anio=inv_anio, quarter_code=inv_q
        )
        filtered = _apply_multi_filters(all_wells, req)
        df_polars = PolarsDomainConverter.wells_to_polars(filtered, req.marco, req.category_mode)
        kpis = PolarsVectorizedCalculationService.compute_kpis_vectorized(df_polars, req.marco)
        all_visible = InventoryKpiDomainService.filter_out_ups(filtered, req.marco)
        total_visible_count = len(all_visible)
        visible = all_visible[: req.limit] if req.limit is not None else all_visible

        # Enriquecer flags reales por pozo: PA y QA/QC cacheados por lote/marco (ADR-037)
        inv_sig = (req.release_id, inv_mode, inv_anio, inv_q, len(all_wells))
        ag_mode, ag_anio, ag_q = _parse_version_tuple(req.versions.agrupa_pozos if req.versions else None)

        def _build_pa_set() -> set[str]:
            pa_set: set[str] = set()
            try:
                pa_wells = container.load_pa()
                pa_cmp = AnnualPlanMatchingDomainService.compare_pa_vs_inventory(pa_wells, all_wells)
                for item in pa_cmp.get("matched_items", []):
                    if item.get("pozo_dbu"):
                        pa_set.add(str(item["pozo_dbu"]).strip().upper())
            except Exception:
                pass
            return pa_set

        def _build_qaqc_map() -> Dict[str, str]:
            qmap: Dict[str, str] = {}
            try:
                type_wells = container.load_type_wells(mode=ag_mode, ejercicio_anio=ag_anio, quarter_code=ag_q)
                audit = QaqcAuditDomainService().run_full_audit(all_wells, marco=req.marco, type_wells=type_wells)
                for rule in audit.get("rules", []):
                    r_name = rule.get("rule_name") or rule.get("rule") or rule.get("rule_id") or "Anomalía QA/QC"
                    for item in rule.get("items", []):
                        p = str(item.get("pozo_dbu", "")).strip().upper()
                        if p and p not in qmap:
                            qmap[p] = r_name
            except Exception:
                pass
            return qmap

        pa_dbu_set = container.enrichment_cache.get_or_compute_pa_set(("PA", inv_sig), _build_pa_set)
        qaqc_by_pozo = container.enrichment_cache.get_or_compute_qaqc_map(
            ("QAQC", inv_sig, req.marco, ag_mode, ag_anio, ag_q),
            _build_qaqc_map,
        )

        wells_payload = [
            {
                "pozo_dbu": w.pozo_dbu,
                "pad": w.pad,
                "hub": w.hub,
                "tipo_area": w.tipo_area,
                "adr": w.adr,
                "area": w.area,
                "fluido": w.fluido_principal,
                "archivo_origen": w.archivo_origen,
                "tipo_inventario": w.tipo_inventario,
                "umr_id": w.umr_id,
                "trimestre": w.trimestre,
                "nivel": w.nivel,
                "nivel_original": w.nivel_original,
                "p_tipo": w.p_tipo,
                "categoria_activa": w.active_category(req.marco, req.category_mode),
                "cat_sec_previa": w.cat_sec_previa,
                "cat_sec_nueva": w.cat_sec_nueva,
                "cat_prms_previa": w.cat_prms_previa,
                "cat_prms_nueva": w.cat_prms_nueva,
                "anio": w.anio,
                "zona": w.zona,
                "long_m": w.long_m or w.trajectory.horizontal_branch_length_m,
                "grosor": w.grosor,
                "gor": w.gor,
                "cambio_flag": w.cambio_flag_for(req.marco),
                "cambio_detalle": w.cambio_detalle_for(req.marco),
                "en_pa": str(w.pozo_dbu).strip().upper() in pa_dbu_set,
                "anomalia_qaqc": qaqc_by_pozo.get(str(w.pozo_dbu).strip().upper()),
                "has_valid_geometry": w.trajectory.is_valid(),
                "boca": [w.trajectory.boca_x, w.trajectory.boca_y],
                "lp": [w.trajectory.lp_x, w.trajectory.lp_y],
                "ep": [w.trajectory.ep_x, w.trajectory.ep_y],
            }
            for w in visible
        ]

        return {
            "status": "ok",
            "kpis": kpis,
            "count": len(wells_payload),
            "total_visible_count": total_visible_count,
            "truncated": len(wells_payload) < total_visible_count,
            "wells": wells_payload,
        }

    return await run_in_threadpool(_compute)


@router.post("/masters/classification-summary", summary="UC-10: Motor 2 - Resumen acumulativo 1P/2P/3P y 1C/2C/3C (SEC/PRMS)")
def uc10_get_classification_summary(
    req: MultiFilterInventoryRequest,
    include_proved_developed: bool = Query(default=True),
    container: MastersDependencyContainer = Depends(get_container),
):
    inv_mode, inv_anio, inv_q = _parse_version_tuple(req.versions.inventario if req.versions else None)
    all_wells = container.load_enriched_inventory(
        release_id=req.release_id, mode=inv_mode, ejercicio_anio=inv_anio, quarter_code=inv_q
    )
    filtered = _apply_multi_filters(all_wells, req)
    summary = ClassificationSummaryDomainService.compute_summary(
        filtered, req.marco, req.category_mode, include_proved_developed
    )
    return {
        "status": "ok",
        **summary,
    }


@router.get("/masters/versions", summary="UC-13: Árbol de versiones ACTUAL (año actual) e HISTORICO (< año actual)")
def uc13_get_source_versions(
    inventory_mode: str = Query(default="ACTUAL"),
    inventory_year: Optional[str] = Query(default=None),
    inventory_version: Optional[str] = Query(default=None),
    agrupa_mode: str = Query(default="ACTUAL"),
    agrupa_year: Optional[str] = Query(default=None),
    agrupa_version: Optional[str] = Query(default=None),
    resrec_mode: str = Query(default="ACTUAL"),
    resrec_year: Optional[str] = Query(default=None),
    resrec_version: Optional[str] = Query(default=None),
    container: MastersDependencyContainer = Depends(get_container),
):
    from src.config.app_config import App_config

    ref_year = App_config.anio_actual
    ref_q = App_config.q_actual

    def _meta(mode: str, yr: Optional[str], ver: Optional[str], domains: tuple[str, ...]) -> Dict[str, Any]:
        mode_norm = (mode or "ACTUAL").strip().upper()
        if mode_norm == "DRAFT":
            for dom in domains:
                eff = container.release_repo.resolve_effective_releases(
                    dom, mode="DRAFT", reference_year=ref_year, reference_quarter=ref_q
                )
                if eff:
                    return {
                        "mode": "DRAFT",
                        "year": str(eff[0].ejercicio_anio) if eff[0].ejercicio_anio is not None else str(ref_year),
                        "version": str(eff[0].quarter_code or "DRAFT"),
                        "path": f"{settings.active_dbms}://lotes_carga_maestros",
                    }
            return {"mode": "DRAFT", "year": str(ref_year), "version": "SIN_DRAFT", "path": f"{settings.active_dbms}://lotes_carga_maestros"}
        if mode_norm == "HISTORICO" and yr and ver:
            try:
                yr_int = int(str(yr).strip())
            except ValueError:
                yr_int = None
            ver_q = str(ver).strip().upper()
            if yr_int is not None and (yr_int, ver_q) < (ref_year, ref_q):
                for dom in domains:
                    eff = container.release_repo.resolve_effective_releases(
                        dom,
                        mode="HISTORICO",
                        ejercicio_anio=yr_int,
                        quarter_code=ver_q,
                        reference_year=ref_year,
                        reference_quarter=ref_q,
                    )
                    if eff:
                        return {
                            "mode": "HISTORICO",
                            "year": str(eff[0].ejercicio_anio),
                            "version": str(eff[0].quarter_code or ver),
                            "path": f"{settings.active_dbms}://lotes_carga_maestros",
                        }
                return {
                    "mode": "HISTORICO",
                    "year": str(yr_int),
                    "version": ver_q,
                    "path": f"{settings.active_dbms}://lotes_carga_maestros",
                }
        for dom in domains:
            eff = container.release_repo.resolve_effective_releases(
                dom, mode="ACTUAL", reference_year=ref_year, reference_quarter=ref_q
            )
            if eff:
                return {
                    "mode": "ACTUAL",
                    "year": str(eff[0].ejercicio_anio) if eff[0].ejercicio_anio is not None else str(ref_year),
                    "version": eff[0].quarter_code or eff[0].revision_label,
                    "path": f"{settings.active_dbms}://lotes_carga_maestros",
                }
        return {"mode": "ACTUAL", "year": str(ref_year), "version": "ACTUAL", "path": f"{settings.active_dbms}://lotes_carga_maestros"}

    active_sources = {
        "Inventario": _meta(inventory_mode, inventory_year, inventory_version, ("INVENTARIO",)),
        "Agrupa Pozos": _meta(agrupa_mode, agrupa_year, agrupa_version, ("TECNICOS", "POZOS_TIPO")),
        "RES-REC": _meta(resrec_mode, resrec_year, resrec_version, ("RESREC",)),
    }
    is_historical = any(m["mode"] == "HISTORICO" for m in active_sources.values())
    is_draft = any(m["mode"] == "DRAFT" for m in active_sources.values())

    return {
        "status": "ok",
        "current_calendar_year": ref_year,
        "is_historical_mode": is_historical,
        "is_draft_mode": is_draft,
        "active_sources": active_sources,
        "available_history": {
            "Inventario": container.release_repo.list_historical_tree(
                ("INVENTARIO",), reference_year=ref_year, reference_quarter=ref_q
            ),
            "Agrupa Pozos": container.release_repo.list_historical_tree(
                ("TECNICOS", "POZOS_TIPO"), reference_year=ref_year, reference_quarter=ref_q
            ),
            "RES-REC": container.release_repo.list_historical_tree(
                ("RESREC",), reference_year=ref_year, reference_quarter=ref_q
            ),
        },
        "available_drafts": {
            "Inventario": container.release_repo.list_draft_summary(("INVENTARIO",)),
            "Agrupa Pozos": container.release_repo.list_draft_summary(("TECNICOS", "POZOS_TIPO")),
            "RES-REC": container.release_repo.list_draft_summary(("RESREC",)),
        },
        "global_masters": {
            "00-Archivos_Pivot": "SIEMPRE_VIGENTE",
            "04-Poligonos KMZ": "SIEMPRE_VIGENTE",
            "05-PA": "SIEMPRE_VIGENTE",
        },
    }


@router.post("/masters/activity-by-year", summary="UC-14: Pieza 2 - Actividad por Año (Oil/Gas x Categoría) y Frames de Animación")
def uc14_get_activity_by_year(
    req: MultiFilterInventoryRequest,
    include_existing_no_year: bool = Query(default=True),
    container: MastersDependencyContainer = Depends(get_container),
):
    inv_mode, inv_anio, inv_q = _parse_version_tuple(req.versions.inventario if req.versions else None)
    all_wells = container.load_enriched_inventory(
        release_id=req.release_id, mode=inv_mode, ejercicio_anio=inv_anio, quarter_code=inv_q
    )
    filtered = _apply_multi_filters(all_wells, req)
    data = ActivityByYearDomainService.compute_activity_and_animation(
        filtered, req.marco, req.category_mode, include_existing_no_year
    )
    return {
        "status": "ok",
        **data,
    }


@router.post("/masters/group-centroids", summary="UC-15: Pieza 3 - Centroides Espaciales (Mediana X_LP, Y_LP en Polars) por AdR o Área")
async def uc15_get_group_centroids(
    req: MultiFilterInventoryRequest,
    group_by: str = Query(default="AdR", description="AdR o Area"),
    container: MastersDependencyContainer = Depends(get_container),
):
    inv_mode, inv_anio, inv_q = _parse_version_tuple(req.versions.inventario if req.versions else None)

    def _compute():
        all_wells = container.load_enriched_inventory(
            release_id=req.release_id, mode=inv_mode, ejercicio_anio=inv_anio, quarter_code=inv_q
        )
        filtered = _apply_multi_filters(all_wells, req)
        df_polars = PolarsDomainConverter.wells_to_polars(filtered, req.marco, req.category_mode)
        return PolarsVectorizedCalculationService.compute_group_centroids_vectorized(df_polars, group_by, req.marco)

    data = await run_in_threadpool(_compute)
    return {
        "status": "ok",
        **data,
    }

