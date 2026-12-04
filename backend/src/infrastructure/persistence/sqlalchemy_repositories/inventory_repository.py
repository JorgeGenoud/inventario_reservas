"""SQL Server Implementation of IInventoryRepositoryPort (01-Inventarios)."""
from __future__ import annotations

from decimal import Decimal
from typing import List, Optional

from sqlalchemy import delete, select

from src.domain.entities.masters import (
    InventoryWellEntity,
    WellTrajectory,
    WorkbookInicioMetadata,
)
from src.domain.services.join_engines import normalize_key
from src.infrastructure.persistence.models import (
    InventoryWellRecordModel,
    InventoryWorkbookModel,
)
from src.infrastructure.persistence.sqlalchemy_repositories._base import (
    SqlServerRepositoryBase,
    parse_date_safe,
    parse_datetime_safe,
    resolve_release_period,
    sqlserver_chunked_ids,
    sqlserver_chunked_insert,
)
from src.infrastructure.persistence.sqlalchemy_repositories.release_repository import (
    SqlAlchemyReleaseRepository as SqlServerReleaseRepository,
)


def _fmt_num_str(val: float, decimals: int) -> str:
    return str(Decimal(str(round(float(val), decimals))))


class SqlAlchemyInventoryRepository(SqlServerRepositoryBase):
    """Implementa IInventoryRepositoryPort sobre inventarios_libros + inventarios_pozos en SQL Server.

    Particularidades SQL Server contempladas:
    - `inventarios_pozos` tiene 32 columnas por fila -> chunk máximo seguro de ~62 filas por INSERT (< 2,100 params).
    - Columnas numéricas almacenadas como `NVARCHAR` en `inventarios_pozos` se serializan explícitamente a `str`
      para evitar conversiones implícitas / errores de binding en `pyodbc`.
    - Cláusulas `IN (...)` particionadas en bloques de <= 1,000 IDs.
    """

    def save_workbook_and_wells(
        self,
        release_id: int,
        source_filename: str,
        file_sha256: str,
        inicio_meta: WorkbookInicioMetadata,
        wells: List[InventoryWellEntity],
    ) -> int:
        with self._open_session() as db:
            with db.begin():
                anio_rel, quarter_rel = resolve_release_period(db, release_id)
                src_norm = source_filename[:255]
                old_wb_ids = db.execute(
                    select(InventoryWorkbookModel.workbook_id).where(
                        InventoryWorkbookModel.release_id == release_id,
                        InventoryWorkbookModel.source_filename == src_norm,
                    )
                ).scalars().all()
                if old_wb_ids:
                    for id_chunk in sqlserver_chunked_ids(old_wb_ids):
                        db.execute(
                            delete(InventoryWellRecordModel).where(
                                InventoryWellRecordModel.workbook_id.in_(id_chunk)
                            )
                        )
                        db.execute(
                            delete(InventoryWorkbookModel).where(
                                InventoryWorkbookModel.workbook_id.in_(id_chunk)
                            )
                        )

                wb = InventoryWorkbookModel(
                    release_id=release_id,
                    ejercicio_anio=anio_rel,
                    quarter_code=quarter_rel,
                    source_filename=src_norm,
                    file_sha256=file_sha256[:64],
                    umr_id=(inicio_meta.umr_id or (wells[0].umr_id if wells else "N/D") or "N/D")[:40],
                    area_inicio=(inicio_meta.area or "")[:120] or None,
                    fluido_principal=(inicio_meta.fluido_principal or "")[:40] or None,
                    trimestre_inicio=(inicio_meta.trimestre or "")[:40] or None,
                    adr_inicio=(inicio_meta.adr or "")[:120] or None,
                    fin_concesion_date=parse_datetime_safe(inicio_meta.fin_concesion),
                    ejercicio_tag=(inicio_meta.ejercicio or "")[:40] or None,
                )
                db.add(wb)
                db.flush()

                payload = []
                for w in wells:
                    d_pem = parse_date_safe(w.pem)
                    payload.append(
                        {
                            "release_id": release_id,
                            "workbook_id": wb.workbook_id,
                            "ejercicio_anio": anio_rel,
                            "quarter_code": quarter_rel,
                            "pozo_dbu": (w.pozo_dbu or "")[:120],
                            "pozo_dbu_norm": normalize_key(w.pozo_dbu)[:120],
                            "pad_code": (w.pad or "")[:120] or None,
                            "umr_id": (w.umr_id or wb.umr_id or "N/D")[:40],
                            "nivel_original": (w.nivel_original or w.nivel or "N/D")[:80],
                            "nivel_valido": (w.nivel or w.nivel_original or "N/D")[:80],
                            "zona_code": (w.zona or "")[:60] or None,
                            "p_tipo_code": (w.p_tipo or "")[:120] or None,
                            "p_tipo_key": normalize_key(w.p_tipo)[:120] or None,
                            "fecha_pem": (d_pem.isoformat() if d_pem is not None else None),
                            "anio_pem": int(w.anio) if w.anio is not None else None,
                            "long_rama_m": _fmt_num_str(w.long_m, 2) if w.long_m is not None else None,
                            "gor_fila": _fmt_num_str(w.gor, 4) if w.gor is not None else None,
                            "cat_sec_previa": (w.cat_sec_previa or "")[:40] or None,
                            "cat_sec_nueva": (w.cat_sec_nueva or "")[:40] or None,
                            "cat_prms_previa": (w.cat_prms_previa or "")[:40] or None,
                            "cat_prms_nueva": (w.cat_prms_nueva or "")[:40] or None,
                            "is_ups_sec": w.is_ups_in_framework("SEC"),
                            "is_ups_prms": w.is_ups_in_framework("PRMS"),
                            "cambio_flag_sec": w.cambio_flag_sec,
                            "cambio_flag_prms": (w.cat_prms_previa or "") != (w.cat_prms_nueva or ""),
                            "boca_x": _fmt_num_str(w.trajectory.boca_x, 2),
                            "boca_y": _fmt_num_str(w.trajectory.boca_y, 2),
                            "lp_x": _fmt_num_str(w.trajectory.lp_x, 2),
                            "lp_y": _fmt_num_str(w.trajectory.lp_y, 2),
                            "ep_x": _fmt_num_str(w.trajectory.ep_x, 2),
                            "ep_y": _fmt_num_str(w.trajectory.ep_y, 2),
                            "grosor_traza": _fmt_num_str(w.grosor or 2.8, 2),
                        }
                    )
                return sqlserver_chunked_insert(db, InventoryWellRecordModel, payload)

    def load_wells(
        self,
        release_id: Optional[int] = None,
        marco_code: str = "AMBOS",
    ) -> List[InventoryWellEntity]:
        if release_id is not None:
            return self.load_wells_for_releases([release_id])
        rels = SqlServerReleaseRepository(self._session_factory).resolve_effective_releases(
            "INVENTARIO", marco_code, mode="ACTUAL"
        )
        rids = [r.release_id for r in rels if r.release_id is not None]
        return self.load_wells_for_releases(rids)

    def load_wells_for_releases(self, release_ids: List[int]) -> List[InventoryWellEntity]:
        if not release_ids:
            return []
        out: List[InventoryWellEntity] = []
        with self._open_session() as db:
            for id_chunk in sqlserver_chunked_ids(release_ids):
                stmt = (
                    select(InventoryWellRecordModel, InventoryWorkbookModel)
                    .join(
                        InventoryWorkbookModel,
                        InventoryWellRecordModel.workbook_id == InventoryWorkbookModel.workbook_id,
                    )
                    .where(InventoryWellRecordModel.release_id.in_(id_chunk))
                    .order_by(InventoryWellRecordModel.id.asc())
                )
                rows = db.execute(stmt).all()
                for w, wb in rows:
                    traj = WellTrajectory(
                        boca_x=float(w.boca_x),
                        boca_y=float(w.boca_y),
                        lp_x=float(w.lp_x),
                        lp_y=float(w.lp_y),
                        ep_x=float(w.ep_x),
                        ep_y=float(w.ep_y),
                    )
                    out.append(
                        InventoryWellEntity(
                            pozo_dbu=w.pozo_dbu,
                            trajectory=traj,
                            pad=w.pad_code,
                            nivel_original=w.nivel_original,
                            nivel=w.nivel_valido,
                            zona=w.zona_code,
                            cat_sec_previa=w.cat_sec_previa,
                            cat_sec_nueva=w.cat_sec_nueva,
                            cat_prms_previa=w.cat_prms_previa,
                            cat_prms_nueva=w.cat_prms_nueva,
                            anio=int(w.anio_pem) if w.anio_pem is not None else None,
                            pem=(
                                w.fecha_pem.isoformat()
                                if hasattr(w.fecha_pem, "isoformat")
                                else (str(w.fecha_pem) if w.fecha_pem else None)
                            ),
                            long_m=float(w.long_rama_m) if w.long_rama_m is not None else None,
                            p_tipo=w.p_tipo_code,
                            grosor=float(w.grosor_traza),
                            area=wb.area_inicio,
                            umr_id=w.umr_id,
                            ejercicio=wb.ejercicio_tag,
                            fluido_principal=wb.fluido_principal,
                            trimestre=wb.trimestre_inicio,
                            archivo_origen=wb.source_filename,
                            adr=wb.adr_inicio,
                            fin_concesion=(
                                wb.fin_concesion_date.isoformat()
                                if hasattr(wb.fin_concesion_date, "isoformat")
                                else (str(wb.fin_concesion_date) if wb.fin_concesion_date else None)
                            ),
                            gor=float(w.gor_fila) if w.gor_fila is not None else None,
                        )
                    )
        return out
