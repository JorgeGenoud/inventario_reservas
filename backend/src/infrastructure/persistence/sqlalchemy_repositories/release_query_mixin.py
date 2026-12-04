"""Consultas de lectura para releases (IReleaseQueryPort — ISP)."""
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
    SqlAlchemyRepositoryBase,
    strip_fixed_char,
    to_release_entity,
    utc_now_naive,
)



class ReleaseQueryMixin(SqlAlchemyRepositoryBase):
    """Operaciones de solo lectura sobre `dataset_releases`."""

    def get_release(self, release_id: int) -> Optional[DatasetReleaseEntity]:
        with self._open_session() as db:
            row = db.get(DatasetReleaseModel, release_id)
            return to_release_entity(row) if row else None

    def get_active_actual(
        self,
        domain_code: str,
        marco_code: str = "AMBOS",
        reference_year: Optional[int] = None,
    ) -> Optional[DatasetReleaseEntity]:
        dom = self._normalize_periodic_domain(domain_code)
        mrc = (marco_code or "AMBOS").strip().upper()
        ref_year = int(reference_year) if reference_year is not None else current_calendar_year()
        with self._open_session() as db:
            stmt = (
                select(DatasetReleaseModel)
                .where(
                    DatasetReleaseModel.domain_code == dom,
                    DatasetReleaseModel.is_current_actual == True,
                    DatasetReleaseModel.status_code == "ACTUAL",
                    DatasetReleaseModel.ejercicio_anio >= ref_year,
                )
                .order_by(
                    DatasetReleaseModel.ejercicio_anio.desc(),
                    DatasetReleaseModel.quarter_code.desc(),
                    DatasetReleaseModel.promoted_at.desc(),
                    DatasetReleaseModel.release_id.desc(),
                )
            )
            rows = db.execute(stmt).scalars().all()
            for r in rows:
                if (strip_fixed_char(r.marco_code) or "") == mrc:
                    return to_release_entity(r)
            if mrc != "AMBOS":
                for r in rows:
                    if (strip_fixed_char(r.marco_code) or "") == "AMBOS":
                        return to_release_entity(r)
            return to_release_entity(rows[0]) if rows else None

    def resolve_effective_releases(
        self,
        domain_code: str,
        marco_code: str = "AMBOS",
        mode: str = "ACTUAL",
        ejercicio_anio: Optional[int] = None,
        quarter_code: Optional[str] = None,
        reference_year: Optional[int] = None,
        reference_quarter: Optional[str] = None,
    ) -> List[DatasetReleaseEntity]:
        dom = self._normalize_periodic_domain(domain_code)
        mrc = (marco_code or "AMBOS").strip().upper()
        mode_norm = (mode or "ACTUAL").strip().upper()
        ref_year = int(reference_year) if reference_year is not None else current_calendar_year()
        ref_q = self._normalize_quarter(reference_quarter) if reference_quarter else None

        with self._open_session() as db:
            if mode_norm == "DRAFT":
                stmt = select(DatasetReleaseModel).where(
                    DatasetReleaseModel.domain_code == dom,
                    DatasetReleaseModel.status_code == "DRAFT",
                )
                if ejercicio_anio is not None:
                    stmt = stmt.where(DatasetReleaseModel.ejercicio_anio == int(ejercicio_anio))
                if quarter_code:
                    stmt = stmt.where(DatasetReleaseModel.quarter_code == self._normalize_quarter(quarter_code))
                stmt = stmt.order_by(
                    DatasetReleaseModel.promoted_at.desc(),
                    DatasetReleaseModel.created_at.desc(),
                    DatasetReleaseModel.release_id.desc(),
                )
                rows = db.execute(stmt).scalars().all()
                if not rows:
                    return []
                if mrc != "AMBOS":
                    marco_rows = [r for r in rows if (strip_fixed_char(r.marco_code) or "") in (mrc, "AMBOS")]
                    if not marco_rows:
                        return []
                    rows = marco_rows
                top = rows[0]
                top_q = strip_fixed_char(top.quarter_code)
                return [
                    to_release_entity(r)
                    for r in rows
                    if r.ejercicio_anio == top.ejercicio_anio and strip_fixed_char(r.quarter_code) == top_q
                ]

            stmt = select(DatasetReleaseModel).where(
                DatasetReleaseModel.domain_code == dom,
                DatasetReleaseModel.status_code.notin_(("DRAFT", "REJECTED")),
            )

            if mode_norm == "HISTORICO":
                if ref_q is not None:
                    stmt = stmt.where(
                        or_(
                            DatasetReleaseModel.ejercicio_anio < ref_year,
                            and_(
                                DatasetReleaseModel.ejercicio_anio == ref_year,
                                DatasetReleaseModel.quarter_code < ref_q,
                            ),
                        )
                    )
                    if ejercicio_anio is not None and quarter_code:
                        req_anio = int(ejercicio_anio)
                        req_q = self._normalize_quarter(quarter_code)
                        if (req_anio, req_q) >= (ref_year, ref_q):
                            return []
                        stmt = stmt.where(
                            DatasetReleaseModel.ejercicio_anio == req_anio,
                            DatasetReleaseModel.quarter_code == req_q,
                        )
                    else:
                        if ejercicio_anio is not None:
                            req_anio = int(ejercicio_anio)
                            if req_anio > ref_year:
                                return []
                            stmt = stmt.where(DatasetReleaseModel.ejercicio_anio == req_anio)
                        if quarter_code:
                            stmt = stmt.where(
                                DatasetReleaseModel.quarter_code == self._normalize_quarter(quarter_code)
                            )
                else:
                    stmt = stmt.where(DatasetReleaseModel.ejercicio_anio < ref_year)
                    if ejercicio_anio is not None:
                        req_anio = int(ejercicio_anio)
                        if req_anio >= ref_year:
                            return []
                        stmt = stmt.where(DatasetReleaseModel.ejercicio_anio == req_anio)
                    if quarter_code:
                        stmt = stmt.where(
                            DatasetReleaseModel.quarter_code == self._normalize_quarter(quarter_code)
                        )
            else:
                if ref_q is not None and ejercicio_anio is None and not quarter_code:
                    stmt = stmt.where(
                        DatasetReleaseModel.status_code == "ACTUAL",
                        DatasetReleaseModel.is_current_actual == True,
                        DatasetReleaseModel.ejercicio_anio == ref_year,
                        DatasetReleaseModel.quarter_code == ref_q,
                    )
                else:
                    stmt = stmt.where(DatasetReleaseModel.ejercicio_anio >= ref_year)
                    if ejercicio_anio is not None:
                        stmt = stmt.where(DatasetReleaseModel.ejercicio_anio == int(ejercicio_anio))
                    if quarter_code:
                        stmt = stmt.where(
                            DatasetReleaseModel.quarter_code == self._normalize_quarter(quarter_code)
                        )

            stmt = stmt.order_by(
                DatasetReleaseModel.is_current_actual.desc(),
                DatasetReleaseModel.ejercicio_anio.desc(),
                DatasetReleaseModel.quarter_code.desc(),
                DatasetReleaseModel.release_id.desc(),
            )
            rows = db.execute(stmt).scalars().all()
            if not rows:
                return []

            if mrc != "AMBOS":
                marco_rows = [r for r in rows if (strip_fixed_char(r.marco_code) or "") in (mrc, "AMBOS")]
                if marco_rows:
                    rows = marco_rows

            if mode_norm != "HISTORICO" and ejercicio_anio is None and not quarter_code:
                actual_rows = [
                    r for r in rows if bool(r.is_current_actual) and (strip_fixed_char(r.status_code) == "ACTUAL")
                ]
                if actual_rows:
                    rows = actual_rows

            top = rows[0]
            top_q = strip_fixed_char(top.quarter_code)
            return [
                to_release_entity(r)
                for r in rows
                if r.ejercicio_anio == top.ejercicio_anio and strip_fixed_char(r.quarter_code) == top_q
            ]

    def list_historical_tree(
        self,
        domain_codes: tuple[str, ...],
        reference_year: Optional[int] = None,
        reference_quarter: Optional[str] = None,
    ) -> Dict[str, List[str]]:
        ref_year = int(reference_year) if reference_year is not None else current_calendar_year()
        ref_q = self._normalize_quarter(reference_quarter) if reference_quarter else None
        doms = [self._normalize_periodic_domain(d) for d in domain_codes if d]
        if not doms:
            return {}
        hist_filter = (
            or_(
                DatasetReleaseModel.ejercicio_anio < ref_year,
                and_(
                    DatasetReleaseModel.ejercicio_anio == ref_year,
                    DatasetReleaseModel.quarter_code < ref_q,
                ),
            )
            if ref_q is not None
            else (DatasetReleaseModel.ejercicio_anio < ref_year)
        )
        with self._open_session() as db:
            rows = db.execute(
                select(DatasetReleaseModel.ejercicio_anio, DatasetReleaseModel.quarter_code)
                .where(
                    DatasetReleaseModel.domain_code.in_(doms),
                    DatasetReleaseModel.status_code.notin_(("DRAFT", "REJECTED")),
                    hist_filter,
                )
                .distinct()
            ).all()
        tree: Dict[str, set[str]] = {}
        for anio, q in rows:
            if anio is None or not q:
                continue
            tree.setdefault(str(int(anio)), set()).add(str(q).strip().upper())
        return {
            year: sorted(quarters, reverse=True)
            for year, quarters in sorted(tree.items(), key=lambda item: int(item[0]), reverse=True)
        }

    def list_draft_summary(self, domain_codes: tuple[str, ...]) -> List[Dict[str, Any]]:
        doms = [self._normalize_periodic_domain(d) for d in domain_codes if d]
        if not doms:
            return []
        with self._open_session() as db:
            rows = db.execute(
                select(DatasetReleaseModel)
                .where(
                    DatasetReleaseModel.domain_code.in_(doms),
                    DatasetReleaseModel.status_code == "DRAFT",
                )
                .order_by(
                    DatasetReleaseModel.promoted_at.desc(),
                    DatasetReleaseModel.release_id.desc(),
                )
            ).scalars().all()
            return [
                {
                    "release_id": r.release_id,
                    "domain_code": strip_fixed_char(r.domain_code),
                    "marco_code": strip_fixed_char(r.marco_code),
                    "ejercicio_anio": r.ejercicio_anio,
                    "quarter_code": strip_fixed_char(r.quarter_code),
                    "nombre_archivo": r.nombre_archivo,
                }
                for r in rows
            ]

    def list_releases(
        self,
        domain_code: Optional[str] = None,
        status_code: Optional[str] = None,
        ejercicio_anio: Optional[int] = None,
        quarter_code: Optional[str] = None,
    ) -> List[DatasetReleaseEntity]:
        with self._open_session() as db:
            stmt = select(DatasetReleaseModel)
            if domain_code:
                stmt = stmt.where(DatasetReleaseModel.domain_code == domain_code.strip().upper())
            if status_code:
                stmt = stmt.where(DatasetReleaseModel.status_code == status_code.strip().upper())
            if ejercicio_anio:
                stmt = stmt.where(DatasetReleaseModel.ejercicio_anio == int(ejercicio_anio))
            if quarter_code:
                stmt = stmt.where(DatasetReleaseModel.quarter_code == quarter_code.strip().upper())
            stmt = stmt.order_by(DatasetReleaseModel.release_id.desc())
            return [to_release_entity(r) for r in db.execute(stmt).scalars().all()]
