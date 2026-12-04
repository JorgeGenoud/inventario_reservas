"""SQL Server Implementation of IAnnualPlanRepositoryPort (05-PA)."""
from __future__ import annotations

from decimal import Decimal
from typing import List, Optional

from sqlalchemy import delete, select

from src.domain.entities.masters import AnnualPlanWellEntity, WellTrajectory
from src.domain.services.join_engines import normalize_key
from src.infrastructure.persistence.models import AnnualPlanWellModel
from src.infrastructure.persistence.sqlalchemy_repositories._base import (
    SqlServerRepositoryBase,
    parse_date_safe,
    sqlserver_chunked_insert,
)


class SqlAlchemyPaRepository(SqlServerRepositoryBase):
    """Implementa IAnnualPlanRepositoryPort para SQL Server (05-PA maestro global sin Año ni Q)."""

    def save_annual_plan(
        self,
        wells: List[AnnualPlanWellEntity],
        nombre_archivo: Optional[str] = None,
    ) -> int:
        with self._open_session() as db:
            with db.begin():
                db.execute(delete(AnnualPlanWellModel))
                file_val = (nombre_archivo[:255] if nombre_archivo else None)
                payload = [
                    {
                        "nombre_archivo": file_val,
                        "pa_area_reserva": (w.pa_area_reserva or "")[:120] or None,
                        "pozo_pa": (w.pozo_pa or "")[:120],
                        "fecha_pem_pa": parse_date_safe(w.fecha_pem_pa) if w.fecha_pem_pa is not None else None,
                        "umr_id": (w.umr_id or "N/D")[:40],
                        "pozo_dbu": (w.pozo_dbu or "")[:120] or None,
                        "pozo_dbu_norm": normalize_key(w.pozo_dbu)[:120],
                        "pa_boca_x": Decimal(str(round(w.pa_coords.boca_x, 2))) if w.pa_coords else None,
                        "pa_boca_y": Decimal(str(round(w.pa_coords.boca_y, 2))) if w.pa_coords else None,
                        "pa_lp_x": Decimal(str(round(w.pa_coords.lp_x, 2))) if w.pa_coords else None,
                        "pa_lp_y": Decimal(str(round(w.pa_coords.lp_y, 2))) if w.pa_coords else None,
                        "pa_ep_x": Decimal(str(round(w.pa_coords.ep_x, 2))) if w.pa_coords else None,
                        "pa_ep_y": Decimal(str(round(w.pa_coords.ep_y, 2))) if w.pa_coords else None,
                        "pa_nivel": (w.pa_nivel or "")[:80] or None,
                    }
                    for w in wells
                ]
                return sqlserver_chunked_insert(db, AnnualPlanWellModel, payload)

    def load_annual_plan(self) -> List[AnnualPlanWellEntity]:
        with self._open_session() as db:
            rows = db.execute(select(AnnualPlanWellModel).order_by(AnnualPlanWellModel.pa_well_id.asc())).scalars().all()
            out: List[AnnualPlanWellEntity] = []
            for r in rows:
                traj = (
                    WellTrajectory(
                        float(r.pa_boca_x),
                        float(r.pa_boca_y),
                        float(r.pa_lp_x),
                        float(r.pa_lp_y),
                        float(r.pa_ep_x),
                        float(r.pa_ep_y),
                    )
                    if None not in (r.pa_boca_x, r.pa_boca_y, r.pa_lp_x, r.pa_lp_y, r.pa_ep_x, r.pa_ep_y)
                    else None
                )
                out.append(
                    AnnualPlanWellEntity(
                        pozo_pa=r.pozo_pa,
                        pozo_dbu=r.pozo_dbu or "",
                        umr_id=r.umr_id,
                        fecha_pem_pa=r.fecha_pem_pa,
                        pa_nivel=r.pa_nivel or "",
                        pa_area_reserva=r.pa_area_reserva or "",
                        pa_coords=traj,
                    )
                )
            return out
