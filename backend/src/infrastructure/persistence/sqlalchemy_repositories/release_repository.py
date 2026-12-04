"""Repositorio SQLAlchemy unificado para ciclo de vida y auditoría de releases."""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import and_, delete, or_, select, update

from src.domain.entities.masters import (
    DatasetPromotionAuditEntity,
    DatasetReleaseEntity,
    VALID_DOMAIN_CODES,
    current_calendar_year,
    is_historical_period,
)
from src.infrastructure.persistence.models import (
    DatasetPromotionAuditModel,
    DatasetReleaseModel,
    InventoryWellRecordModel,
)
from src.infrastructure.persistence.sqlalchemy_repositories._base import (
    SqlServerRepositoryBase,
    strip_fixed_char,
    to_release_entity,
    utc_now_naive,
)


from src.domain.ports.master_repositories import IReleaseRepositoryPort
from src.infrastructure.persistence.sqlalchemy_repositories.release_query_mixin import ReleaseQueryMixin


class SqlAlchemyReleaseRepository(ReleaseQueryMixin, IReleaseRepositoryPort):
    """Repositorio unificado de releases (MariaDB + SQL Server via IDialectWriteStrategy)."""

    @staticmethod
    def _normalize_periodic_domain(domain_code: str) -> str:
        dom = (domain_code or "").strip().upper()
        if dom not in VALID_DOMAIN_CODES:
            raise ValueError(
                f"Dominio '{dom}' no es periódico; PA y KMZ son maestros globales siempre vigentes sin release_id."
            )
        return dom

    @staticmethod
    def _normalize_quarter(quarter_code: Optional[str]) -> str:
        q = (quarter_code or "").strip().upper()
        if q not in ("Q1", "Q2", "Q3", "Q4"):
            raise ValueError(f"quarter_code inválido '{quarter_code}'. Valores permitidos: Q1, Q2, Q3, Q4.")
        return q

    def create_draft_release(
        self,
        domain_code: str,
        marco_code: str,
        ejercicio_anio: Optional[int],
        quarter_code: Optional[str],
        revision_label: str,
        sha256_manifest: str,
        created_by: str = "system",
        nombre_archivo: Optional[str] = None,
    ) -> DatasetReleaseEntity:
        dom_norm = self._normalize_periodic_domain(domain_code)
        if ejercicio_anio is None or not quarter_code:
            raise ValueError(f"El dominio '{dom_norm}' requiere ejercicio_anio y quarter_code (Q1..Q4).")
        resolved_anio = int(ejercicio_anio)
        resolved_q = self._normalize_quarter(quarter_code)
        with self._open_session() as db:
            row = DatasetReleaseModel(
                domain_code=dom_norm,
                marco_code=marco_code.strip().upper(),
                ejercicio_anio=resolved_anio,
                quarter_code=resolved_q,
                revision_label=revision_label.strip(),
                status_code="DRAFT",
                is_current_actual=False,
                active_actual_key=None,
                sha256_manifest=sha256_manifest,
                nombre_archivo=(nombre_archivo[:255] if nombre_archivo else None),
                created_by=created_by,
            )
            db.add(row)
            db.commit()
            db.refresh(row)
            return to_release_entity(row)

    def upsert_period_release(
        self,
        domain_code: str,
        marco_code: str,
        ejercicio_anio: int,
        quarter_code: str,
        revision_label: str,
        sha256_manifest: str,
        created_by: str = "system",
        nombre_archivo: Optional[str] = None,
        reference_year: Optional[int] = None,
        reference_quarter: Optional[str] = None,
        as_draft: bool = False,
    ) -> DatasetReleaseEntity:
        """Crea o actualiza un lote periódico directo a ACTUAL, HISTORICO o DRAFT (si as_draft=True)."""
        dom_norm = self._normalize_periodic_domain(domain_code)
        mrc_norm = (marco_code or "AMBOS").strip().upper()
        anio = int(ejercicio_anio)
        q_norm = self._normalize_quarter(quarter_code)
        ref_year = int(reference_year) if reference_year is not None else current_calendar_year()
        ref_q = self._normalize_quarter(reference_quarter) if reference_quarter else None
        if ref_q is not None:
            if not as_draft and (anio, q_norm) > (ref_year, ref_q):
                raise ValueError(
                    f"El período {anio} {q_norm} es posterior al vigente ({ref_year} {ref_q}); debe cargarse en modo DRAFT."
                )
            is_hist = (anio, q_norm) < (ref_year, ref_q)
        else:
            is_hist = is_historical_period(anio, reference_year=ref_year)
        now_ts = utc_now_naive()

        with self._open_session() as db:
            with db.begin():
                if as_draft:
                    existing = db.execute(
                        select(DatasetReleaseModel)
                        .where(
                            DatasetReleaseModel.domain_code == dom_norm,
                            DatasetReleaseModel.marco_code == mrc_norm,
                            DatasetReleaseModel.ejercicio_anio == anio,
                            DatasetReleaseModel.quarter_code == q_norm,
                            DatasetReleaseModel.status_code == "DRAFT",
                        )
                        .order_by(DatasetReleaseModel.release_id.desc())
                        .with_for_update()
                    ).scalars().first()
                    target_status = "DRAFT"
                    target_is_actual = False
                    target_actual_key = None
                else:
                    existing = db.execute(
                        select(DatasetReleaseModel)
                        .where(
                            DatasetReleaseModel.domain_code == dom_norm,
                            DatasetReleaseModel.marco_code == mrc_norm,
                            DatasetReleaseModel.ejercicio_anio == anio,
                            DatasetReleaseModel.quarter_code == q_norm,
                            DatasetReleaseModel.status_code.notin_(("DRAFT", "REJECTED")),
                        )
                        .order_by(DatasetReleaseModel.release_id.desc())
                        .with_for_update()
                    ).scalars().first()

                    if is_hist:
                        target_status = "HISTORICO"
                        target_is_actual = False
                        target_actual_key = None
                    else:
                        active_cur = db.execute(
                            select(DatasetReleaseModel)
                            .where(
                                DatasetReleaseModel.domain_code == dom_norm,
                                DatasetReleaseModel.marco_code == mrc_norm,
                                DatasetReleaseModel.is_current_actual == True,
                                DatasetReleaseModel.status_code == "ACTUAL",
                            )
                            .order_by(DatasetReleaseModel.release_id.desc())
                            .with_for_update()
                        ).scalars().first()

                        should_be_actual = (
                            (anio, q_norm) == (ref_year, ref_q)
                            if ref_q is not None
                            else (
                                active_cur is None
                                or (anio, q_norm)
                                >= (
                                    int(active_cur.ejercicio_anio or 0),
                                    (strip_fixed_char(active_cur.quarter_code) or ""),
                                )
                            )
                        )
                        if should_be_actual:
                            target_status = "ACTUAL"
                            target_is_actual = True
                            target_actual_key = f"{dom_norm}:{mrc_norm}"
                            if active_cur is not None and (
                                existing is None or active_cur.release_id != existing.release_id
                            ):
                                active_cur.status_code = "HISTORICO"
                                active_cur.is_current_actual = False
                                active_cur.active_actual_key = None
                                db.flush()
                        else:
                            target_status = "HISTORICO"
                            target_is_actual = False
                            target_actual_key = None

                if existing is not None:
                    existing.revision_label = revision_label.strip()
                    existing.status_code = target_status
                    existing.is_current_actual = target_is_actual
                    existing.active_actual_key = target_actual_key
                    existing.sha256_manifest = sha256_manifest
                    if nombre_archivo:
                        existing.nombre_archivo = nombre_archivo[:255]
                    existing.promoted_by = created_by
                    existing.promoted_at = now_ts
                    db.flush()
                    return to_release_entity(existing)

                row = DatasetReleaseModel(
                    domain_code=dom_norm,
                    marco_code=mrc_norm,
                    ejercicio_anio=anio,
                    quarter_code=q_norm,
                    revision_label=revision_label.strip(),
                    status_code=target_status,
                    is_current_actual=target_is_actual,
                    active_actual_key=target_actual_key,
                    sha256_manifest=sha256_manifest,
                    nombre_archivo=(nombre_archivo[:255] if nombre_archivo else None),
                    created_by=created_by,
                    promoted_by=created_by,
                    promoted_at=now_ts,
                )
                db.add(row)
                db.flush()
                return to_release_entity(row)

    def promote_draft_to_actual(
        self,
        release_id: int,
        actor_user: str,
        qaqc_passed: bool = True,
        comments: Optional[str] = None,
    ) -> DatasetPromotionAuditEntity:
        with self._open_session() as db:
            with db.begin():
                target = db.execute(
                    select(DatasetReleaseModel)
                    .where(DatasetReleaseModel.release_id == release_id)
                    .with_for_update()
                ).scalar_one_or_none()

                if target is None:
                    raise ValueError(f"Release {release_id} no existe.")
                target_status = strip_fixed_char(target.status_code) or ""
                if target_status != "DRAFT":
                    raise ValueError(
                        f"Release {release_id} está en estado '{target_status}'; solo se promueve desde 'DRAFT'."
                    )

                dom_clean = strip_fixed_char(target.domain_code) or ""
                mrc_clean = strip_fixed_char(target.marco_code) or ""

                prev_actual = db.execute(
                    select(DatasetReleaseModel)
                    .where(
                        DatasetReleaseModel.domain_code == dom_clean,
                        DatasetReleaseModel.marco_code == mrc_clean,
                        DatasetReleaseModel.is_current_actual == True,
                    )
                    .with_for_update()
                ).scalar_one_or_none()

                prev_id: Optional[int] = None
                if prev_actual is not None:
                    prev_id = prev_actual.release_id
                    prev_actual.status_code = "HISTORICO"
                    prev_actual.is_current_actual = False
                    prev_actual.active_actual_key = None
                    # Flush obligatorio para liberar el índice único filtrado antes de asignar active_actual_key
                    db.flush()

                now_ts = utc_now_naive()
                target.status_code = "ACTUAL"
                target.is_current_actual = True
                target.active_actual_key = f"{dom_clean}:{mrc_clean}"
                target.promoted_by = actor_user
                target.promoted_at = now_ts

                audit = DatasetPromotionAuditModel(
                    release_id=target.release_id,
                    previous_actual_release_id=prev_id,
                    from_status="DRAFT",
                    to_status="ACTUAL",
                    sha256_verified=strip_fixed_char(target.sha256_manifest) or "",
                    qaqc_passed=qaqc_passed,
                    actor_user=actor_user,
                    comments=comments,
                    executed_at=now_ts,
                )
                db.add(audit)
                db.flush()
                return DatasetPromotionAuditEntity(
                    audit_id=audit.audit_id,
                    release_id=audit.release_id,
                    previous_actual_release_id=audit.previous_actual_release_id,
                    from_status=strip_fixed_char(audit.from_status) or "",
                    to_status=strip_fixed_char(audit.to_status) or "",
                    sha256_verified=strip_fixed_char(audit.sha256_verified) or "",
                    qaqc_passed=bool(audit.qaqc_passed),
                    actor_user=audit.actor_user,
                    comments=audit.comments,
                    executed_at=audit.executed_at,
                )

    def reject_draft(self, release_id: int, actor_user: str, comments: Optional[str] = None) -> DatasetReleaseEntity:
        with self._open_session() as db:
            with db.begin():
                target = db.execute(
                    select(DatasetReleaseModel)
                    .where(DatasetReleaseModel.release_id == release_id)
                    .with_for_update()
                ).scalar_one_or_none()
                if target is None:
                    raise ValueError(f"Release {release_id} no existe.")
                target_status = strip_fixed_char(target.status_code) or ""
                if target_status != "DRAFT":
                    raise ValueError(f"Solo se pueden rechazar lotes en 'DRAFT' (actual: {target_status}).")
                target.status_code = "REJECTED"
                target.is_current_actual = False
                target.active_actual_key = None
                db.add(
                    DatasetPromotionAuditModel(
                        release_id=target.release_id,
                        previous_actual_release_id=None,
                        from_status="DRAFT",
                        to_status="REJECTED",
                        sha256_verified=strip_fixed_char(target.sha256_manifest) or "",
                        qaqc_passed=False,
                        actor_user=actor_user,
                        comments=comments,
                    )
                )
                db.flush()
                return to_release_entity(target)

    def rollover_drafts_to_actual(
        self,
        periodic_domains: tuple[str, ...],
        actor_user: str = "system",
    ) -> Dict[str, Any]:
        """Transición atómica ACID: ACTUAL -> HISTORICO y DRAFT -> ACTUAL en SQL Server."""
        doms = [self._normalize_periodic_domain(d) for d in periodic_domains if d]
        if not doms:
            return {"demoted_actual_count": 0, "promoted_draft_count": 0, "promoted_releases": []}

        now_ts = utc_now_naive()
        promoted_releases: List[Dict[str, Any]] = []

        with self._open_session() as db:
            with db.begin():
                # Orden determinista por release_id para minimizar riesgo de deadlock en UPDLOCK
                actual_rows = db.execute(
                    select(DatasetReleaseModel)
                    .where(
                        DatasetReleaseModel.domain_code.in_(doms),
                        or_(
                            DatasetReleaseModel.status_code == "ACTUAL",
                            DatasetReleaseModel.is_current_actual == True,
                        ),
                    )
                    .order_by(DatasetReleaseModel.release_id.asc())
                    .with_for_update()
                ).scalars().all()

                prev_actual_by_key: Dict[Tuple[str, str], int] = {}
                for row in actual_rows:
                    dom_k = strip_fixed_char(row.domain_code) or ""
                    mrc_k = strip_fixed_char(row.marco_code) or ""
                    prev_actual_by_key.setdefault((dom_k, mrc_k), row.release_id)
                    row.status_code = "HISTORICO"
                    row.is_current_actual = False
                    row.active_actual_key = None

                # Liberar UQ_lotes_carga_maestros_active_actual_key antes de promover los DRAFT
                db.flush()

                draft_rows = db.execute(
                    select(DatasetReleaseModel)
                    .where(
                        DatasetReleaseModel.domain_code.in_(doms),
                        DatasetReleaseModel.status_code == "DRAFT",
                    )
                    .order_by(
                        DatasetReleaseModel.ejercicio_anio.desc(),
                        DatasetReleaseModel.quarter_code.desc(),
                        DatasetReleaseModel.promoted_at.desc(),
                        DatasetReleaseModel.release_id.desc(),
                    )
                    .with_for_update()
                ).scalars().all()

                promoted_keys: set[Tuple[str, str]] = set()
                for draft_row in draft_rows:
                    dom_k = strip_fixed_char(draft_row.domain_code) or ""
                    mrc_k = strip_fixed_char(draft_row.marco_code) or ""
                    key = (dom_k, mrc_k)
                    if key not in promoted_keys:
                        promoted_keys.add(key)
                        draft_row.status_code = "ACTUAL"
                        draft_row.is_current_actual = True
                        draft_row.active_actual_key = f"{dom_k}:{mrc_k}"
                        draft_row.promoted_by = actor_user
                        draft_row.promoted_at = now_ts

                        db.add(
                            DatasetPromotionAuditModel(
                                release_id=draft_row.release_id,
                                previous_actual_release_id=prev_actual_by_key.get(key),
                                from_status="DRAFT",
                                to_status="ACTUAL",
                                sha256_verified=strip_fixed_char(draft_row.sha256_manifest) or "",
                                qaqc_passed=True,
                                actor_user=actor_user,
                                comments="Rollover trimestral irreversible (q_actual)",
                                executed_at=now_ts,
                            )
                        )
                        promoted_releases.append(
                            {
                                "release_id": draft_row.release_id,
                                "domain_code": dom_k,
                                "marco_code": mrc_k,
                                "ejercicio_anio": draft_row.ejercicio_anio,
                                "quarter_code": strip_fixed_char(draft_row.quarter_code),
                            }
                        )
                    else:
                        draft_row.status_code = "HISTORICO"
                        draft_row.is_current_actual = False
                        draft_row.active_actual_key = None

                db.flush()

        return {
            "demoted_actual_count": len(actual_rows),
            "promoted_draft_count": len(promoted_releases),
            "promoted_releases": promoted_releases,
        }

    def list_promotion_audit(self, release_id: Optional[int] = None) -> List[DatasetPromotionAuditEntity]:
        with self._open_session() as db:
            stmt = select(DatasetPromotionAuditModel)
            if release_id is not None:
                stmt = stmt.where(DatasetPromotionAuditModel.release_id == release_id)
            stmt = stmt.order_by(DatasetPromotionAuditModel.audit_id.desc())
            return [
                DatasetPromotionAuditEntity(
                    audit_id=a.audit_id,
                    release_id=a.release_id,
                    previous_actual_release_id=a.previous_actual_release_id,
                    from_status=strip_fixed_char(a.from_status) or "",
                    to_status=strip_fixed_char(a.to_status) or "",
                    sha256_verified=strip_fixed_char(a.sha256_verified) or "",
                    qaqc_passed=bool(a.qaqc_passed),
                    actor_user=a.actor_user,
                    comments=a.comments,
                    executed_at=a.executed_at,
                )
                for a in db.execute(stmt).scalars().all()
            ]

    def delete_release_cascade_safe(self, release_id: int) -> bool:
        """Elimina un release delegando el borrado seguro al dialecto activo."""
        with self._open_session() as db:
            with db.begin():
                return self._write_strategy.delete_release_cascade_safe(db, int(release_id))
