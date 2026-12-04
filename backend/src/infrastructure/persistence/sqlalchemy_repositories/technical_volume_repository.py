"""SQL Server Implementation of ITechnicalVolumeRepositoryPort (02-Agrupa Pozos / Salida_Inventario)."""
from __future__ import annotations

from decimal import Decimal
from typing import Any, List, Optional

from sqlalchemy import delete, func, insert, or_, select

from src.domain.entities.masters import TechnicalVolumeRecord
from src.infrastructure.persistence.models import (
    AgrupaPozosArchivoModel,
    AgrupaPozosVolumenResumenModel,
    TechnicalVolumeProfileModel,
)
from src.infrastructure.persistence.sqlalchemy_repositories._base import (
    SqlServerRepositoryBase,
    parse_date_safe,
    resolve_release_period,
    sqlserver_chunked_ids,
    sqlserver_chunked_insert,
    strip_fixed_char,
)
from src.infrastructure.persistence.sqlalchemy_repositories.release_repository import (
    SqlAlchemyReleaseRepository as SqlServerReleaseRepository,
)


class SqlAlchemyTechnicalVolumeRepository(SqlServerRepositoryBase):
    """Implementa ITechnicalVolumeRepositoryPort en SQL Server con chunking seguro (<=2000 params/stmt)."""

    def save_technical_volumes(
        self,
        release_id: int,
        *args,
        **kwargs,
    ) -> int:
        records: Any = None
        marco: Optional[str] = None
        nombre_archivo: Optional[str] = kwargs.get("nombre_archivo")

        if len(args) == 1:
            records = args[0]
        elif len(args) >= 2:
            if isinstance(args[0], str) and (isinstance(args[1], list) or hasattr(args[1], "__iter__")):
                marco = args[0]
                records = args[1]
                if len(args) >= 3 and nombre_archivo is None:
                    nombre_archivo = args[2]
            else:
                records = args[0]
                if nombre_archivo is None:
                    nombre_archivo = args[1]
        else:
            records = kwargs.get("records")
            marco = kwargs.get("marco")

        if records is None:
            records = []

        with self._open_session() as db:
            with db.begin():
                anio_rel, quarter_rel = resolve_release_period(db, release_id)
                src_files = list({r.archivo[:255] for r in records if getattr(r, "archivo", None)})
                del_conds = []
                if src_files:
                    for sf_chunk in sqlserver_chunked_ids(src_files):
                        del_conds.append(TechnicalVolumeProfileModel.source_filename.in_(sf_chunk))
                if nombre_archivo:
                    del_conds.append(TechnicalVolumeProfileModel.nombre_archivo == nombre_archivo[:255])
                if del_conds:
                    db.execute(
                        delete(TechnicalVolumeProfileModel).where(
                            TechnicalVolumeProfileModel.release_id == release_id,
                            or_(*del_conds),
                        )
                    )

                payload = [
                    {
                        "release_id": release_id,
                        "ejercicio_anio": anio_rel,
                        "quarter_code": quarter_rel,
                        "marco_code": (getattr(r, "marco", None) or marco or "SEC").strip().upper()[:10],
                        "source_filename": getattr(r, "archivo", "")[:255],
                        "nombre_archivo": (
                            (nombre_archivo or getattr(r, "nombre_archivo", None) or getattr(r, "archivo", None) or "")[:255]
                            or None
                        ),
                        "umr_id": getattr(r, "umr_id", "")[:40],
                        "documento_name": (getattr(r, "documento", "") or "")[:150] or None,
                        "cat_actual": getattr(r, "categoria", "")[:40],
                        "primaria_m3_d": Decimal(
                            str(round(float(getattr(r, "primaria_km3", None) or getattr(r, "oil_m3_d", 0.0) or 0.0), 6))
                        ),
                        "condensado_m3_d": Decimal(str(round(float(getattr(r, "condensado_km3", 0.0) or 0.0), 6))),
                        "ngl_m3_d": Decimal(str(round(float(getattr(r, "ngl_km3", 0.0) or 0.0), 6))),
                        "gasolina_m3_d": Decimal(str(round(float(getattr(r, "gasolina_km3", 0.0) or 0.0), 6))),
                        "gas_libre_km3_d": Decimal(
                            str(round(float(getattr(r, "gas_libre_mm3", None) or getattr(r, "gas_km3_d", 0.0) or 0.0), 6))
                        ),
                        "gas_disuelto_km3_d": Decimal(str(round(float(getattr(r, "gas_disuelto_mm3", 0.0) or 0.0), 6))),
                        "fecha_periodo": parse_date_safe(f"{r.fecha_ym}-01") if getattr(r, "fecha_ym", None) else None,
                        "anio_produccion": int(getattr(r, "anio", 0) or 0),
                        "incluir_flag": "SI",
                    }
                    for r in records
                ]
                sqlserver_chunked_insert(db, TechnicalVolumeProfileModel, payload)

                # Sincronizar catálogo de archivos y tabla resumen pre-agregada (Opción A)
                if del_conds:
                    arch_conds = []
                    res_conds = []
                    if src_files:
                        for sf_chunk in sqlserver_chunked_ids(src_files):
                            arch_conds.append(AgrupaPozosArchivoModel.source_filename.in_(sf_chunk))
                            res_conds.append(AgrupaPozosVolumenResumenModel.source_filename.in_(sf_chunk))
                    if nombre_archivo:
                        arch_conds.append(AgrupaPozosArchivoModel.nombre_archivo == nombre_archivo[:255])
                    if arch_conds:
                        db.execute(
                            delete(AgrupaPozosArchivoModel).where(
                                AgrupaPozosArchivoModel.release_id == release_id,
                                or_(*arch_conds),
                            )
                        )
                    if res_conds:
                        db.execute(
                            delete(AgrupaPozosVolumenResumenModel).where(
                                AgrupaPozosVolumenResumenModel.release_id == release_id,
                                or_(*res_conds),
                            )
                        )

                for sf_chunk in sqlserver_chunked_ids(src_files):
                    db.execute(
                        insert(AgrupaPozosArchivoModel).from_select(
                            [
                                "release_id",
                                "marco_code",
                                "ejercicio_anio",
                                "quarter_code",
                                "source_filename",
                                "nombre_archivo",
                                "registros_count",
                            ],
                            select(
                                TechnicalVolumeProfileModel.release_id,
                                TechnicalVolumeProfileModel.marco_code,
                                func.max(TechnicalVolumeProfileModel.ejercicio_anio),
                                func.max(TechnicalVolumeProfileModel.quarter_code),
                                TechnicalVolumeProfileModel.source_filename,
                                func.max(TechnicalVolumeProfileModel.nombre_archivo),
                                func.count(),
                            )
                            .where(
                                TechnicalVolumeProfileModel.release_id == release_id,
                                TechnicalVolumeProfileModel.source_filename.in_(sf_chunk),
                            )
                            .group_by(
                                TechnicalVolumeProfileModel.release_id,
                                TechnicalVolumeProfileModel.marco_code,
                                TechnicalVolumeProfileModel.source_filename,
                            ),
                        )
                    )
                    db.execute(
                        insert(AgrupaPozosVolumenResumenModel).from_select(
                            [
                                "release_id",
                                "marco_code",
                                "ejercicio_anio",
                                "quarter_code",
                                "source_filename",
                                "umr_id",
                                "cat_actual",
                                "fecha_periodo",
                                "anio_produccion",
                                "primaria_m3_d",
                                "condensado_m3_d",
                                "ngl_m3_d",
                                "gasolina_m3_d",
                                "gas_libre_km3_d",
                                "gas_disuelto_km3_d",
                                "registros_count",
                            ],
                            select(
                                TechnicalVolumeProfileModel.release_id,
                                TechnicalVolumeProfileModel.marco_code,
                                func.max(TechnicalVolumeProfileModel.ejercicio_anio),
                                func.max(TechnicalVolumeProfileModel.quarter_code),
                                TechnicalVolumeProfileModel.source_filename,
                                TechnicalVolumeProfileModel.umr_id,
                                TechnicalVolumeProfileModel.cat_actual,
                                TechnicalVolumeProfileModel.fecha_periodo,
                                TechnicalVolumeProfileModel.anio_produccion,
                                func.coalesce(func.sum(TechnicalVolumeProfileModel.primaria_m3_d), 0),
                                func.coalesce(func.sum(TechnicalVolumeProfileModel.condensado_m3_d), 0),
                                func.coalesce(func.sum(TechnicalVolumeProfileModel.ngl_m3_d), 0),
                                func.coalesce(func.sum(TechnicalVolumeProfileModel.gasolina_m3_d), 0),
                                func.coalesce(func.sum(TechnicalVolumeProfileModel.gas_libre_km3_d), 0),
                                func.coalesce(func.sum(TechnicalVolumeProfileModel.gas_disuelto_km3_d), 0),
                                func.count(),
                            )
                            .where(
                                TechnicalVolumeProfileModel.release_id == release_id,
                                TechnicalVolumeProfileModel.source_filename.in_(sf_chunk),
                            )
                            .group_by(
                                TechnicalVolumeProfileModel.release_id,
                                TechnicalVolumeProfileModel.marco_code,
                                TechnicalVolumeProfileModel.source_filename,
                                TechnicalVolumeProfileModel.umr_id,
                                TechnicalVolumeProfileModel.cat_actual,
                                TechnicalVolumeProfileModel.fecha_periodo,
                                TechnicalVolumeProfileModel.anio_produccion,
                            ),
                        )
                    )

                return len(payload)

    def list_technical_files_for_releases(self, marco: str, release_ids: List[int]) -> List[str]:
        marco_norm = (marco or "SEC").strip().upper()
        if not release_ids:
            return []
        found: set[str] = set()
        with self._open_session() as db:
            for id_chunk in sqlserver_chunked_ids(release_ids):
                rows = db.execute(
                    select(AgrupaPozosArchivoModel.source_filename)
                    .where(
                        AgrupaPozosArchivoModel.release_id.in_(id_chunk),
                        AgrupaPozosArchivoModel.marco_code == marco_norm,
                    )
                    .distinct()
                ).scalars().all()
                for r in rows:
                    if r:
                        found.add(str(r))
        return sorted(found)

    def list_technical_documents_for_releases(
        self,
        marco: str,
        release_ids: List[int],
        source_filenames: Optional[List[str]] = None,
        umr_ids: Optional[List[str]] = None,
    ) -> List[str]:
        marco_norm = (marco or "SEC").strip().upper()
        if not release_ids:
            return []
        docs: set[str] = set()
        with self._open_session() as db:
            for id_chunk in sqlserver_chunked_ids(release_ids):
                stmt = select(TechnicalVolumeProfileModel.documento_name).where(
                    TechnicalVolumeProfileModel.release_id.in_(id_chunk),
                    TechnicalVolumeProfileModel.marco_code == marco_norm,
                    TechnicalVolumeProfileModel.documento_name.is_not(None),
                )
                if source_filenames:
                    stmt = stmt.where(TechnicalVolumeProfileModel.source_filename.in_(source_filenames[:1000]))
                if umr_ids:
                    stmt = stmt.where(TechnicalVolumeProfileModel.umr_id.in_(umr_ids[:1000]))
                rows = db.execute(stmt.distinct()).scalars().all()
                for r in rows:
                    if r and str(r).strip():
                        docs.add(str(r).strip())
        return sorted(docs)

    def load_technical_summary_for_releases(
        self,
        marco: str,
        release_ids: List[int],
        source_filenames: Optional[List[str]] = None,
        umr_ids: Optional[List[str]] = None,
    ) -> List[TechnicalVolumeRecord]:
        marco_norm = (marco or "SEC").strip().upper()
        if not release_ids:
            return []
        out: List[TechnicalVolumeRecord] = []
        with self._open_session() as db:
            for id_chunk in sqlserver_chunked_ids(release_ids):
                stmt = select(
                    AgrupaPozosVolumenResumenModel.marco_code,
                    AgrupaPozosVolumenResumenModel.source_filename,
                    AgrupaPozosVolumenResumenModel.umr_id,
                    AgrupaPozosVolumenResumenModel.cat_actual,
                    AgrupaPozosVolumenResumenModel.anio_produccion,
                    AgrupaPozosVolumenResumenModel.primaria_m3_d,
                    AgrupaPozosVolumenResumenModel.condensado_m3_d,
                    AgrupaPozosVolumenResumenModel.ngl_m3_d,
                    AgrupaPozosVolumenResumenModel.gasolina_m3_d,
                    AgrupaPozosVolumenResumenModel.gas_libre_km3_d,
                    AgrupaPozosVolumenResumenModel.gas_disuelto_km3_d,
                    AgrupaPozosVolumenResumenModel.fecha_periodo,
                ).where(
                    AgrupaPozosVolumenResumenModel.release_id.in_(id_chunk),
                    AgrupaPozosVolumenResumenModel.marco_code == marco_norm,
                )
                if source_filenames:
                    stmt = stmt.where(AgrupaPozosVolumenResumenModel.source_filename.in_(source_filenames[:1000]))
                if umr_ids:
                    stmt = stmt.where(AgrupaPozosVolumenResumenModel.umr_id.in_(umr_ids[:1000]))
                rows = db.execute(stmt).all()
                for r in rows:
                    out.append(
                        TechnicalVolumeRecord(
                            marco=strip_fixed_char(r[0]) or marco_norm,
                            archivo=r[1],
                            umr_id=r[2],
                            categoria=r[3],
                            anio=int(r[4]),
                            oil_m3_d=float(r[5]),
                            gas_km3_d=float(r[9]) + float(r[10]),
                            documento="",
                            fecha_ym=(r[11].strftime("%Y-%m") if r[11] else None),
                            primaria_km3=float(r[5]),
                            condensado_km3=float(r[6]),
                            ngl_km3=float(r[7]),
                            gasolina_km3=float(r[8]),
                            gas_libre_mm3=float(r[9]),
                            gas_disuelto_mm3=float(r[10]),
                            nombre_archivo=r[1],
                        )
                    )
        return out

    def load_technical_volumes(self, marco: str, release_id: Optional[int] = None) -> List[TechnicalVolumeRecord]:
        marco_norm = (marco or "SEC").strip().upper()
        if release_id is not None:
            return self.load_technical_volumes_for_releases(marco_norm, [release_id])
        rels = SqlServerReleaseRepository(self._session_factory).resolve_effective_releases("TECNICOS", marco_norm)
        rids = [r.release_id for r in rels if r.release_id is not None]
        if not rids:
            return []
        return self.load_technical_volumes_for_releases(marco_norm, rids)

    def load_technical_volumes_for_releases(
        self,
        marco: str,
        release_ids: List[int],
        source_filenames: Optional[List[str]] = None,
        umr_ids: Optional[List[str]] = None,
        documentos: Optional[List[str]] = None,
    ) -> List[TechnicalVolumeRecord]:
        marco_norm = (marco or "SEC").strip().upper()
        if not release_ids:
            return []
        out: List[TechnicalVolumeRecord] = []
        with self._open_session() as db:
            for id_chunk in sqlserver_chunked_ids(release_ids):
                stmt = select(
                    TechnicalVolumeProfileModel.marco_code,
                    TechnicalVolumeProfileModel.source_filename,
                    TechnicalVolumeProfileModel.umr_id,
                    TechnicalVolumeProfileModel.cat_actual,
                    TechnicalVolumeProfileModel.anio_produccion,
                    TechnicalVolumeProfileModel.primaria_m3_d,
                    TechnicalVolumeProfileModel.condensado_m3_d,
                    TechnicalVolumeProfileModel.ngl_m3_d,
                    TechnicalVolumeProfileModel.gasolina_m3_d,
                    TechnicalVolumeProfileModel.gas_libre_km3_d,
                    TechnicalVolumeProfileModel.gas_disuelto_km3_d,
                    TechnicalVolumeProfileModel.documento_name,
                    TechnicalVolumeProfileModel.fecha_periodo,
                    TechnicalVolumeProfileModel.nombre_archivo,
                ).where(
                    TechnicalVolumeProfileModel.release_id.in_(id_chunk),
                    TechnicalVolumeProfileModel.marco_code == marco_norm,
                )
                if source_filenames:
                    stmt = stmt.where(TechnicalVolumeProfileModel.source_filename.in_(source_filenames[:1000]))
                if umr_ids:
                    stmt = stmt.where(TechnicalVolumeProfileModel.umr_id.in_(umr_ids[:1000]))
                if documentos:
                    stmt = stmt.where(TechnicalVolumeProfileModel.documento_name.in_(documentos[:1000]))
                rows = db.execute(stmt).all()
                for r in rows:
                    out.append(
                        TechnicalVolumeRecord(
                            marco=strip_fixed_char(r[0]) or marco_norm,
                            archivo=r[1],
                            umr_id=r[2],
                            categoria=r[3],
                            anio=int(r[4]),
                            oil_m3_d=float(r[5]),
                            gas_km3_d=float(r[9]) + float(r[10]),
                            documento=r[11] or "",
                            fecha_ym=(r[12].strftime("%Y-%m") if r[12] else None),
                            primaria_km3=float(r[5]),
                            condensado_km3=float(r[6]),
                            ngl_km3=float(r[7]),
                            gasolina_km3=float(r[8]),
                            gas_libre_mm3=float(r[9]),
                            gas_disuelto_mm3=float(r[10]),
                            nombre_archivo=(r[13] or r[1]),
                        )
                    )
        return out
