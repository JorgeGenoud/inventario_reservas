"""SQL Server Implementation of IPivotMasterRepositoryPort (00-Archivos_Pivot)."""
from __future__ import annotations

from decimal import Decimal
import unicodedata
from typing import Any, Dict, List

from sqlalchemy import delete, select

from src.domain.entities.masters import GorPotiLookupRecord, HubAdrLookupRecord
from src.infrastructure.persistence.models import (
    ArchivoPivotPozosPdRefModel,
    DimGorPotiModel,
    DimHubAdrUmrModel,
    DimNivelEquivalenceModel,
)
from src.infrastructure.persistence.sqlalchemy_repositories._base import (
    SqlServerRepositoryBase,
    sqlserver_chunked_insert,
)


class SqlAlchemyPivotRepository(SqlServerRepositoryBase):
    """Implementa IPivotMasterRepositoryPort para SQL Server con chunking seguro (<=2000 params/stmt)."""

    def upsert_hub_adr_rules(self, records: List[HubAdrLookupRecord]) -> int:
        with self._open_session() as db:
            with db.begin():
                db.execute(delete(DimHubAdrUmrModel))
                payload = [
                    {
                        "umr_id": r.umr_key,
                        "archivo_origen_key": (r.archivo_key or "")[:150],
                        "tipo_inventario_key": (r.tipo_key or "")[:40],
                        "priority_level": 1 if r.archivo_key else (2 if r.tipo_key else 3),
                        "hub_name": (r.hub or "SIN HUB")[:80],
                        "tipo_area": (r.tipo_area or "NOC")[:40],
                        "adr_code": (r.adr or "Sin AdR")[:120],
                        "area_name": (r.area or "Sin Área")[:120],
                        "tipo_inventario": (r.tipo_inventario or "")[:60] or None,
                        "archivo_origen": (r.archivo_key or "")[:255] or None,
                        "is_active": True,
                    }
                    for r in records
                    if r.umr_key
                ]
                return sqlserver_chunked_insert(db, DimHubAdrUmrModel, payload)

    def load_hub_adr_rules(self) -> List[HubAdrLookupRecord]:
        with self._open_session() as db:
            rows = db.execute(select(DimHubAdrUmrModel).where(DimHubAdrUmrModel.is_active == True)).scalars().all()
            return [
                HubAdrLookupRecord(
                    archivo_key=r.archivo_origen_key,
                    umr_key=r.umr_id,
                    tipo_key=r.tipo_inventario_key,
                    adr=r.adr_code,
                    area=r.area_name,
                    hub=r.hub_name,
                    tipo_area=r.tipo_area,
                    tipo_inventario=r.tipo_inventario,
                )
                for r in rows
            ]

    def upsert_nivel_equivalences(self, rows: List[Dict[str, Any]]) -> int:
        def _ci_ai_key(val: str) -> str:
            nfd = unicodedata.normalize("NFD", val.strip().upper())
            return "".join(ch for ch in nfd if unicodedata.category(ch) != "Mn")

        with self._open_session() as db:
            with db.begin():
                db.execute(delete(DimNivelEquivalenceModel))
                seen = set()
                payload = []
                for r in rows:
                    k = str(r.get("nivel_alias_key") or "").strip()[:80]
                    dedup_key = _ci_ai_key(k)
                    if not k or dedup_key in seen:
                        continue
                    seen.add(dedup_key)
                    payload.append(
                        {
                            "nivel_alias_key": k,
                            "nivel_valido": str(r.get("nivel_valido") or k)[:80],
                            "nivel_general": str(r.get("nivel_general") or "")[:80] or None,
                            "nivel_orden": int(r.get("nivel_orden") or 999),
                            "color_hexa": str(r.get("color_hexa") or "#A5A5A5")[:7],
                        }
                    )
                return sqlserver_chunked_insert(db, DimNivelEquivalenceModel, payload)

    def upsert_reference_pd_wells(self, rows: List[Dict[str, Any]]) -> int:
        with self._open_session() as db:
            with db.begin():
                db.execute(delete(ArchivoPivotPozosPdRefModel))
                payload = [
                    {
                        "pozo_name": str(r["pozo_name"])[:120],
                        "reserva_cat": str(r.get("reserva_cat") or "PD")[:30],
                        "mapa_source": (str(r.get("mapa_source") or "")[:150] or None),
                        "yacimiento_name": (str(r.get("yacimiento_name") or "")[:120] or None),
                        "incertidumbre_fluid": (str(r.get("incertidumbre_fluid") or "")[:40] or None),
                        "fluido_code": (str(r.get("fluido_code") or "")[:40] or None),
                        "xl_coord": Decimal(str(round(float(r["xl_coord"]), 2))),
                        "yl_coord": Decimal(str(round(float(r["yl_coord"]), 2))),
                        "xe_coord": Decimal(str(round(float(r["xe_coord"]), 2))),
                        "ye_coord": Decimal(str(round(float(r["ye_coord"]), 2))),
                    }
                    for r in rows
                    if r.get("pozo_name")
                ]
                return sqlserver_chunked_insert(db, ArchivoPivotPozosPdRefModel, payload)

    def upsert_gor_poti(self, records: List[GorPotiLookupRecord]) -> int:
        with self._open_session() as db:
            with db.begin():
                db.execute(delete(DimGorPotiModel))
                seen = set()
                payload = []
                for r in records:
                    k = (r.p_tipo_key or "").strip()[:120]
                    if not k or k in seen:
                        continue
                    seen.add(k)
                    payload.append(
                        {
                            "p_tipo_key": k,
                            "p_tipo_display": k,
                            "gor_poti": Decimal(str(round(float(r.gor), 4))),
                            "comentario": (r.area or "")[:500] or None,
                        }
                    )
                return sqlserver_chunked_insert(db, DimGorPotiModel, payload)

    def load_gor_poti(self) -> List[GorPotiLookupRecord]:
        with self._open_session() as db:
            rows = db.execute(select(DimGorPotiModel)).scalars().all()
            return [
                GorPotiLookupRecord(
                    p_tipo_key=r.p_tipo_key,
                    archivo_key="",
                    gor=float(r.gor_poti),
                    area=r.comentario,
                )
                for r in rows
            ]
