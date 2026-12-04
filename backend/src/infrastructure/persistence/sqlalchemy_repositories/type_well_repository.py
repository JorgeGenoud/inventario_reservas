"""SQL Server Implementation of ITypeWellRepositoryPort (02-Agrupa Pozos / Pozos Tipo)."""
from __future__ import annotations

from decimal import Decimal
from typing import Dict, List, Optional

from sqlalchemy import delete, or_, select

from src.domain.entities.masters import (
    ArpsDeclineParameters,
    TypeWellCurveEntity,
    TypeWellMonthlyPoint,
)
from src.domain.services.join_engines import normalize_file_key
from src.infrastructure.persistence.models import (
    TypeWellHeaderModel,
    TypeWellMonthlyPointModel,
)
from src.infrastructure.persistence.sqlalchemy_repositories._base import (
    SqlServerRepositoryBase,
    resolve_release_period,
    sqlserver_chunked_ids,
    sqlserver_chunked_insert,
)
from src.infrastructure.persistence.sqlalchemy_repositories.release_repository import (
    SqlAlchemyReleaseRepository as SqlServerReleaseRepository,
)


class SqlAlchemyTypeWellRepository(SqlServerRepositoryBase):
    """Implementa ITypeWellRepositoryPort para SQL Server (chunking seguro en puntos mensuales)."""

    def save_type_well_curves(
        self,
        release_id: int,
        curves: List[TypeWellCurveEntity],
        nombre_archivo: Optional[str] = None,
    ) -> int:
        with self._open_session() as db:
            with db.begin():
                anio_rel, quarter_rel = resolve_release_period(db, release_id)
                file_name_norm = (nombre_archivo[:255] if nombre_archivo else None)
                canonical_fkey = normalize_file_key(nombre_archivo)[:150] if nombre_archivo else ""
                fkeys = list(
                    {
                        *(c.archivo_key[:150] for c in curves if c.archivo_key),
                        *([canonical_fkey] if canonical_fkey else []),
                    }
                )
                del_conds = []
                if fkeys:
                    for fk_chunk in sqlserver_chunked_ids(fkeys):
                        del_conds.append(TypeWellHeaderModel.source_filename_key.in_(fk_chunk))
                if file_name_norm:
                    del_conds.append(TypeWellHeaderModel.nombre_archivo == file_name_norm)
                if del_conds:
                    old_hdr_ids = db.execute(
                        select(TypeWellHeaderModel.type_well_id).where(
                            TypeWellHeaderModel.release_id == release_id,
                            or_(*del_conds),
                        )
                    ).scalars().all()
                    if old_hdr_ids:
                        for id_chunk in sqlserver_chunked_ids(old_hdr_ids):
                            db.execute(
                                delete(TypeWellMonthlyPointModel).where(
                                    TypeWellMonthlyPointModel.type_well_id.in_(id_chunk)
                                )
                            )
                            db.execute(
                                delete(TypeWellHeaderModel).where(
                                    TypeWellHeaderModel.type_well_id.in_(id_chunk)
                                )
                            )

                count = 0
                seen = set()
                for c in curves:
                    fkey = (canonical_fkey or c.archivo_key)[:150]
                    pkey = c.p_tipo_key[:120]
                    if (fkey, pkey) in seen:
                        continue
                    seen.add((fkey, pkey))
                    totals = c.compute_eur_totals("P90")
                    file_name_val = (nombre_archivo or c.nombre_archivo or c.archivo or "")[:255] or None
                    hdr = TypeWellHeaderModel(
                        release_id=release_id,
                        ejercicio_anio=anio_rel,
                        quarter_code=quarter_rel,
                        source_filename_key=fkey,
                        nombre_archivo=file_name_val,
                        p_tipo_code=c.p_tipo[:120],
                        p_tipo_key=pkey,
                        incr_p50_p90=Decimal(str(round(float(c.incr_p50_p90 or 0.0), 6))),
                        factor_fasb_bdp=Decimal(str(round(float(c.factor_fasb_bdp), 6))) if c.factor_fasb_bdp is not None else None,
                        factor_ngl_bdp=Decimal(str(round(float(c.factor_ngl_bdp), 6))) if c.factor_ngl_bdp is not None else None,
                        factor_gasol_bdp=Decimal(str(round(float(c.factor_gasol_bdp), 6))) if c.factor_gasol_bdp is not None else None,
                        qi_qmax=Decimal(str(round(float(c.arps_params.qi_qmax), 4))) if c.arps_params and c.arps_params.qi_qmax is not None else None,
                        t_qmax_mes=Decimal(str(round(float(c.arps_params.t_qmax_mes), 2))) if c.arps_params and c.arps_params.t_qmax_mes is not None else None,
                        dei_anual=Decimal(str(round(float(c.arps_params.dei_anual), 6))) if c.arps_params and c.arps_params.dei_anual is not None else None,
                        b_exponent=Decimal(str(round(float(c.arps_params.b_exponent), 4))) if c.arps_params and c.arps_params.b_exponent is not None else None,
                        t_switch_mes=Decimal(str(round(float(c.arps_params.t_switch_mes), 2))) if c.arps_params and c.arps_params.t_switch_mes is not None else None,
                        def_anual=Decimal(str(round(float(c.arps_params.def_anual), 6))) if c.arps_params and c.arps_params.def_anual is not None else None,
                        long_referencia_m=Decimal(str(round(float(c.arps_params.long_referencia_m), 2))) if c.arps_params and c.arps_params.long_referencia_m is not None else None,
                        long_max_pnd_m=Decimal(str(round(float(c.arps_params.long_max_pnd_m), 2))) if c.arps_params and c.arps_params.long_max_pnd_m is not None else None,
                        eur_oil_p90_calc_km3=Decimal(str(round(totals["eur_oil_km3"], 4))),
                        eur_gas_p90_calc_mm3=Decimal(str(round(totals["eur_gas_mm3"], 4))),
                    )
                    db.add(hdr)
                    db.flush()
                    if c.points:
                        pts_payload = [
                            {
                                "type_well_id": hdr.type_well_id,
                                "periodo_mes": int(pt.periodo),
                                "ejercicio_anio": anio_rel,
                                "quarter_code": quarter_rel,
                                "gas_km3_d": Decimal(str(round(float(pt.gas_km3_d), 6))),
                                "oil_m3_d": Decimal(str(round(float(pt.oil_m3_d), 6))),
                            }
                            for pt in c.points
                        ]
                        # Crítico en SQL Server: una curva puede tener 360+ meses (6 cols -> >2,100 params sin chunking)
                        sqlserver_chunked_insert(db, TypeWellMonthlyPointModel, pts_payload)
                    count += 1
                return count

    def load_type_well_curves(self, release_id: Optional[int] = None) -> List[TypeWellCurveEntity]:
        if release_id is not None:
            return self.load_type_well_curves_for_releases([release_id])
        rels = SqlServerReleaseRepository(self._session_factory).resolve_effective_releases(
            "POZOS_TIPO", "AMBOS", mode="ACTUAL"
        )
        rids = [r.release_id for r in rels if r.release_id is not None]
        return self.load_type_well_curves_for_releases(rids)

    def load_type_well_curves_for_releases(self, release_ids: List[int]) -> List[TypeWellCurveEntity]:
        if not release_ids:
            return []
        with self._open_session() as db:
            hdrs: List[TypeWellHeaderModel] = []
            for id_chunk in sqlserver_chunked_ids(release_ids):
                hdrs.extend(
                    db.execute(
                        select(TypeWellHeaderModel)
                        .where(TypeWellHeaderModel.release_id.in_(id_chunk))
                        .order_by(TypeWellHeaderModel.type_well_id.asc())
                    ).scalars().all()
                )
            if not hdrs:
                return []
            hdr_ids = [h.type_well_id for h in hdrs]
            pts_by_id: Dict[int, List[TypeWellMonthlyPoint]] = {}
            for hdr_chunk in sqlserver_chunked_ids(hdr_ids):
                pts_rows = db.execute(
                    select(
                        TypeWellMonthlyPointModel.type_well_id,
                        TypeWellMonthlyPointModel.periodo_mes,
                        TypeWellMonthlyPointModel.oil_m3_d,
                        TypeWellMonthlyPointModel.gas_km3_d,
                    )
                    .where(TypeWellMonthlyPointModel.type_well_id.in_(hdr_chunk))
                    .order_by(TypeWellMonthlyPointModel.type_well_id, TypeWellMonthlyPointModel.periodo_mes)
                ).all()
                for tw_id, per_mes, oil_v, gas_v in pts_rows:
                    pts_by_id.setdefault(tw_id, []).append(
                        TypeWellMonthlyPoint(
                            periodo=int(per_mes),
                            oil_m3_d=float(oil_v),
                            gas_km3_d=float(gas_v),
                        )
                    )
            return [
                TypeWellCurveEntity(
                    archivo=h.source_filename_key,
                    p_tipo=h.p_tipo_code,
                    incr_p50_p90=float(h.incr_p50_p90),
                    factor_fasb_bdp=float(h.factor_fasb_bdp) if h.factor_fasb_bdp is not None else None,
                    factor_ngl_bdp=float(h.factor_ngl_bdp) if h.factor_ngl_bdp is not None else None,
                    factor_gasol_bdp=float(h.factor_gasol_bdp) if h.factor_gasol_bdp is not None else None,
                    arps_params=ArpsDeclineParameters(
                        qi_qmax=float(h.qi_qmax) if h.qi_qmax is not None else None,
                        t_qmax_mes=float(h.t_qmax_mes) if h.t_qmax_mes is not None else None,
                        dei_anual=float(h.dei_anual) if h.dei_anual is not None else None,
                        b_exponent=float(h.b_exponent) if h.b_exponent is not None else None,
                        t_switch_mes=float(h.t_switch_mes) if h.t_switch_mes is not None else None,
                        def_anual=float(h.def_anual) if h.def_anual is not None else None,
                        long_referencia_m=float(h.long_referencia_m) if h.long_referencia_m is not None else None,
                        long_max_pnd_m=float(h.long_max_pnd_m) if h.long_max_pnd_m is not None else None,
                    ),
                    points=pts_by_id.get(h.type_well_id, []),
                    nombre_archivo=(h.nombre_archivo or h.source_filename_key),
                )
                for h in hdrs
            ]
