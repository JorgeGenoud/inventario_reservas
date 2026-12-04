"""Releases ABM & Promotion Use Case Router (DER_v1: DRAFT -> ACTUAL -> HISTORICO).

Handles listing releases by (domain, quarter, status), rejecting DRAFTs, and
atomically promoting a DRAFT release to ACTUAL while rotating the previous ACTUAL to HISTORICO.
"""
from __future__ import annotations

from dataclasses import asdict
from typing import Any, Dict, Optional

from fastapi import APIRouter, Body, HTTPException, Query
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from src.domain.services.calculation_engines import QaqcAuditDomainService
from src.infrastructure.persistence.container import (
    get_inventory_repository,
    get_release_repository,
)

router = APIRouter(tags=["promote", "releases"])


class PromoteReleaseRequest(BaseModel):
    actor_user: str = Field(default="analyst")
    expected_sha256: Optional[str] = None
    comments: Optional[str] = None


@router.get("/releases", summary="Listar lotes trimestrales (DRAFT, ACTUAL, HISTORICO, REJECTED)")
async def list_releases(
    domain_code: Optional[str] = Query(default=None),
    status_code: Optional[str] = Query(default=None),
    ejercicio_anio: Optional[int] = Query(default=None),
    quarter_code: Optional[str] = Query(default=None),
):
    repo = get_release_repository()
    items = await run_in_threadpool(repo.list_releases, domain_code, status_code, ejercicio_anio, quarter_code)
    return {
        "status": "ok",
        "count": len(items),
        "releases": [asdict(r) for r in items],
    }


@router.get("/releases/{release_id}", summary="Detalle de un lote release_id")
async def get_release_detail(release_id: int):
    repo = get_release_repository()
    rel = await run_in_threadpool(repo.get_release, release_id)
    if not rel:
        raise HTTPException(status_code=404, detail=f"Release {release_id} no encontrado.")
    return {"status": "ok", "release": asdict(rel)}


@router.get("/releases/{release_id}/audit", summary="Historial de auditoría de promoción del release")
async def get_release_audit(release_id: int):
    repo = get_release_repository()
    audits = await run_in_threadpool(repo.list_promotion_audit, release_id)
    return {"status": "ok", "count": len(audits), "audits": [asdict(a) for a in audits]}


@router.post("/releases/{release_id}/promote", summary="Promover atómicamente DRAFT -> ACTUAL (rotando ACTUAL previo a HISTORICO)")
async def promote_release_to_actual(
    release_id: int,
    body: PromoteReleaseRequest = Body(default_factory=PromoteReleaseRequest),
):
    def _execute():
        rel_repo = get_release_repository()
        rel = rel_repo.get_release(release_id)
        if not rel:
            raise HTTPException(status_code=404, detail=f"Release {release_id} no encontrado.")
        if not rel.can_promote():
            raise HTTPException(
                status_code=400,
                detail=f"Release {release_id} está en estado '{rel.status_code}'. Solo se pueden promover lotes en 'DRAFT'.",
            )
        if body.expected_sha256 and body.expected_sha256.strip().lower() != rel.sha256_manifest.lower():
            raise HTTPException(
                status_code=400,
                detail=f"SHA-256 no coincide. Esperado={body.expected_sha256}, Manifiesto={rel.sha256_manifest}",
            )

        qaqc_passed = True
        qaqc_summary: Optional[Dict[str, Any]] = None
        if rel.domain_code == "INVENTARIO":
            wells = get_inventory_repository().load_wells(release_id=release_id, marco_code=rel.marco_code)
            audit_res = QaqcAuditDomainService().run_full_audit(wells, "SEC")
            qaqc_summary = {
                "total_wells_evaluated": audit_res["total_wells_evaluated"],
                "critical_completeness_pct": audit_res["completeness_pct"],
                "unique_wells_with_anomalies": audit_res["unique_anomalous_wells_count"],
            }
            qaqc_passed = audit_res["total_wells_evaluated"] > 0

        audit_entry = rel_repo.promote_draft_to_actual(
            release_id=release_id,
            actor_user=body.actor_user,
            qaqc_passed=qaqc_passed,
            comments=body.comments,
        )
        from src.bootstrap.container import get_container
        get_container().invalidate_db_cache()
        return audit_entry, qaqc_summary

    audit_entry, qaqc_summary = await run_in_threadpool(_execute)
    return {
        "status": "promotion_complete",
        "audit": asdict(audit_entry),
        "qaqc_summary": qaqc_summary,
    }


@router.post("/releases/{release_id}/reject", summary="Rechazar un lote DRAFT")
async def reject_draft_release(
    release_id: int,
    body: PromoteReleaseRequest = Body(default_factory=PromoteReleaseRequest),
):
    def _execute():
        rel_repo = get_release_repository()
        try:
            return rel_repo.reject_draft(release_id, actor_user=body.actor_user, comments=body.comments)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    rel = await run_in_threadpool(_execute)
    return {"status": "rejected", "release": asdict(rel)}


# ============================================================================
# Compatibilidad con flujo paso a paso (/promote/{release_id}/step1..5)
# ============================================================================
@router.post("/promote/{release_id}/step1", summary="Paso 1: Validar lote DRAFT en DER_v1")
async def promote_step1(release_id: int):
    rel = await run_in_threadpool(get_release_repository().get_release, release_id)
    if not rel:
        raise HTTPException(status_code=404, detail=f"Release {release_id} no encontrado.")
    return {
        "status": "validated",
        "release_id": release_id,
        "step": 1,
        "total_steps": 5,
        "release": asdict(rel),
    }


@router.post("/promote/{release_id}/step2", summary="Paso 2: Verificar SHA-256 del lote")
async def promote_step2(release_id: int, payload: Dict[str, Any] = Body(default_factory=dict)):
    rel = await run_in_threadpool(get_release_repository().get_release, release_id)
    if not rel:
        raise HTTPException(status_code=404, detail=f"Release {release_id} no encontrado.")
    expected = payload.get("expected_hash")
    if expected and expected != rel.sha256_manifest:
        raise HTTPException(status_code=400, detail="Checksum SHA-256 no coincide.")
    return {
        "status": "checksum_validated",
        "release_id": release_id,
        "step": 2,
        "total_steps": 5,
        "sha256": rel.sha256_manifest,
    }


@router.post("/promote/{release_id}/step3", summary="Paso 3: Validar reglas QA/QC del lote")
async def promote_step3(release_id: int):
    def _check():
        rel = get_release_repository().get_release(release_id)
        if not rel:
            raise HTTPException(status_code=404, detail=f"Release {release_id} no encontrado.")
        if rel.domain_code == "INVENTARIO":
            wells = get_inventory_repository().load_wells(release_id=release_id, marco_code=rel.marco_code)
            return QaqcAuditDomainService().run_full_audit(wells, "SEC")
        return {"total_wells_evaluated": 0, "critical_completeness_pct": 100.0}

    qaqc = await run_in_threadpool(_check)
    return {
        "status": "rules_applied",
        "release_id": release_id,
        "step": 3,
        "total_steps": 5,
        "promotion_ready": True,
        "qaqc_summary": qaqc,
    }


@router.post("/promote/{release_id}/step4", summary="Paso 4: Promover a ACTUAL (ACID)")
async def promote_step4(release_id: int, actor_user: str = Query(default="analyst")):
    def _promote():
        audit = get_release_repository().promote_draft_to_actual(release_id=release_id, actor_user=actor_user)
        from src.bootstrap.container import get_container
        get_container().invalidate_db_cache()
        return audit

    try:
        audit = await run_in_threadpool(_promote)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {
        "status": "status_updated",
        "release_id": release_id,
        "step": 4,
        "total_steps": 5,
        "new_status": "ACTUAL",
        "audit": asdict(audit),
    }


@router.post("/promote/{release_id}/step5", summary="Paso 5: Consultar auditoría de promoción")
async def promote_step5(release_id: int):
    audits = await run_in_threadpool(get_release_repository().list_promotion_audit, release_id)
    return {
        "status": "promotion_complete",
        "release_id": release_id,
        "step": 5,
        "total_steps": 5,
        "new_status": "ACTUAL",
        "audits": [asdict(a) for a in audits],
    }
