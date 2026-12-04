"""SQL Server Implementation of IResRecRepositoryPort (03-RES-REC)."""
from __future__ import annotations

from decimal import Decimal
from typing import List, Optional

from sqlalchemy import delete, select

from src.domain.entities.masters import ResRecVolumeRecord
from src.infrastructure.persistence.models import ResRecUmrBalanceModel
from src.infrastructure.persistence.sqlalchemy_repositories._base import (
    SqlServerRepositoryBase,
    resolve_release_period,
    sqlserver_chunked_ids,
    sqlserver_chunked_insert,
    strip_fixed_char,
)
from src.infrastructure.persistence.sqlalchemy_repositories.release_repository import (
    SqlAlchemyReleaseRepository as SqlServerReleaseRepository,
)


class SqlAlchemyResRecRepository(SqlServerRepositoryBase):
    """Implementa IResRecRepositoryPort en SQL Server con chunking seguro (<=2000 params/stmt)."""

    def save_resrec_balances(self, release_id: int, records: List[ResRecVolumeRecord]) -> int:
        with self._open_session() as db:
            with db.begin():
                anio_rel, quarter_rel = resolve_release_period(db, release_id)
                pairs = {(r.marco.strip().upper()[:10], r.archivo[:255]) for r in records if r.archivo}
                for m_code, s_file in pairs:
                    db.execute(
                        delete(ResRecUmrBalanceModel).where(
                            ResRecUmrBalanceModel.release_id == release_id,
                            ResRecUmrBalanceModel.marco_code == m_code,
                            ResRecUmrBalanceModel.source_filename == s_file,
                        )
                    )
                payload = [
                    {
                        "release_id": release_id,
                        "ejercicio_anio": anio_rel,
                        "quarter_code": quarter_rel,
                        "marco_code": r.marco.strip().upper()[:10],
                        "source_filename": r.archivo[:255],
                        "umr_id": r.umr_id[:40],
                        "area_reservas": (r.adr or "")[:120] or None,
                        "concesion_nombre": (r.concesion or "")[:150] or None,
                        "operador_nombre": (r.operador or "")[:120] or None,
                        "participacion_wi": Decimal(str(round(float(r.participacion or 0.0), 6))),
                        "res_rec_tipo": ((r.resrec or "Res").strip() or "Res")[:15],
                        "categoria_reservas": r.categoria[:40],
                        "nombre_fluido": r.fluido[:80],
                        "vol_metrico_gross": Decimal(str(round(float(r.vol_metrico_gross or 0.0), 6))),
                        "vol_metrico_neto": Decimal(str(round(float(r.vol_metrico_net or 0.0), 6))),
                        "vol_imperial_gross": Decimal(
                            str(
                                round(
                                    float(
                                        r.vol_imperial_gross
                                        if r.vol_imperial_gross != 0.0
                                        else (r.volumen_gas_bcf if r.volumen_gas_bcf != 0.0 else r.volumen_oil_mmbbl)
                                    ),
                                    6,
                                )
                            )
                        ),
                        "vol_imperial_neto": Decimal(str(round(float(r.vol_imperial_net or 0.0), 6))),
                        "vol_boe_gross": Decimal(
                            str(round(float(r.vol_boe_gross if r.vol_boe_gross != 0.0 else r.volumen_boe_mmboe), 6))
                        ),
                        "vol_boe_neto": Decimal(str(round(float(r.vol_boe_net or 0.0), 6))),
                        "liquido_gas_flag": "G" if abs(r.volumen_gas_bcf) > 0 and r.volumen_oil_mmbbl == 0 else "L",
                    }
                    for r in records
                ]
                return sqlserver_chunked_insert(db, ResRecUmrBalanceModel, payload)

    def load_resrec_balances(self, marco: str, release_id: Optional[int] = None) -> List[ResRecVolumeRecord]:
        marco_norm = (marco or "SEC").strip().upper()
        if release_id is not None:
            return self.load_resrec_balances_for_releases(marco_norm, [release_id])
        rels = SqlServerReleaseRepository(self._session_factory).resolve_effective_releases(
            "RESREC", marco_norm, mode="ACTUAL"
        )
        rids = [r.release_id for r in rels if r.release_id is not None]
        return self.load_resrec_balances_for_releases(marco_norm, rids)

    def load_resrec_balances_for_releases(
        self, marco: str, release_ids: List[int]
    ) -> List[ResRecVolumeRecord]:
        marco_norm = (marco or "SEC").strip().upper()
        if not release_ids:
            return []
        out: List[ResRecVolumeRecord] = []
        with self._open_session() as db:
            for id_chunk in sqlserver_chunked_ids(release_ids):
                rows = db.execute(
                    select(ResRecUmrBalanceModel).where(
                        ResRecUmrBalanceModel.release_id.in_(id_chunk),
                        ResRecUmrBalanceModel.marco_code == marco_norm,
                    )
                ).scalars().all()
                for r in rows:
                    flag = strip_fixed_char(r.liquido_gas_flag) or "L"
                    out.append(
                        ResRecVolumeRecord(
                            marco=strip_fixed_char(r.marco_code) or marco_norm,
                            archivo=r.source_filename,
                            umr_id=r.umr_id,
                            categoria=r.categoria_reservas,
                            fluido=r.nombre_fluido or "N/D",
                            volumen_oil_mmbbl=0.0 if flag == "G" else float(r.vol_imperial_gross),
                            volumen_gas_bcf=float(r.vol_imperial_gross) if flag == "G" else 0.0,
                            volumen_boe_mmboe=float(r.vol_boe_gross),
                            adr=r.area_reservas or "",
                            concesion=r.concesion_nombre or "",
                            operador=r.operador_nombre or "",
                            participacion=float(r.participacion_wi or 0.0),
                            resrec=(r.res_rec_tipo or "Res").strip() or "Res",
                            vol_metrico_gross=float(r.vol_metrico_gross or 0.0),
                            vol_imperial_gross=float(r.vol_imperial_gross or 0.0),
                            vol_boe_gross=float(r.vol_boe_gross or 0.0),
                            vol_metrico_net=float(r.vol_metrico_neto or 0.0),
                            vol_imperial_net=float(r.vol_imperial_neto or 0.0),
                            vol_boe_net=float(r.vol_boe_neto or 0.0),
                        )
                    )
        return out
