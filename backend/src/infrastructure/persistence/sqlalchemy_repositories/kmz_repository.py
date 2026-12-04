"""SQL Server Implementation of IKmzLayerRepositoryPort (04-Poligonos KMZ)."""
from __future__ import annotations

from decimal import Decimal
import re
from typing import Dict, List, Optional, Tuple

from sqlalchemy import delete, select

from src.domain.entities.masters import KmzPlacemarkEntity
from src.infrastructure.persistence.models import (
    KmzLayerVertexModel,
    KmzSpatialLayerModel,
)
from src.infrastructure.persistence.sqlalchemy_repositories._base import (
    SqlServerRepositoryBase,
    sqlserver_chunked_ids,
    sqlserver_chunked_insert,
    strip_fixed_char,
)


class SqlAlchemyKmzRepository(SqlServerRepositoryBase):
    """Implementa IKmzLayerRepositoryPort en SQL Server (maestro global KMZ con chunking seguro)."""

    def save_kmz_layers(
        self,
        placemarks: List[KmzPlacemarkEntity],
        nombre_archivo: Optional[str] = None,
    ) -> int:
        with self._open_session() as db:
            with db.begin():
                layer_types = list({pm.source_kmz[:40] for pm in placemarks if pm.coordinates_xy and pm.source_kmz})
                if layer_types:
                    old_ids: List[int] = []
                    for lt_chunk in sqlserver_chunked_ids(layer_types):
                        old_ids.extend(
                            db.execute(
                                select(KmzSpatialLayerModel.placemark_id).where(
                                    KmzSpatialLayerModel.kmz_layer_type.in_(lt_chunk)
                                )
                            ).scalars().all()
                        )
                    if old_ids:
                        for id_chunk in sqlserver_chunked_ids(old_ids):
                            db.execute(
                                delete(KmzLayerVertexModel).where(KmzLayerVertexModel.placemark_id.in_(id_chunk))
                            )
                            db.execute(
                                delete(KmzSpatialLayerModel).where(KmzSpatialLayerModel.placemark_id.in_(id_chunk))
                            )

                file_val = (nombre_archivo[:255] if nombre_archivo else None)
                count = 0
                for pm in placemarks:
                    if not pm.coordinates_xy:
                        continue
                    xs = [p[0] for p in pm.coordinates_xy]
                    ys = [p[1] for p in pm.coordinates_xy]
                    layer = KmzSpatialLayerModel(
                        kmz_layer_type=pm.source_kmz[:40],
                        nombre_archivo=(file_val or pm.source_kmz[:255]),
                        placemark_name=pm.name[:150],
                        geometry_type=pm.geometry_type[:20],
                        line_color_hex=pm.line_color[:7],
                        fill_color_hex=(pm.fill_color or "")[:30] or None,
                        line_width=Decimal(str(round(float(pm.line_width or 1.4), 2))),
                        predominant_adr=(pm.predominant_adr or "")[:120] or None,
                        bbox_min_x=Decimal(str(round(min(xs), 2))),
                        bbox_max_x=Decimal(str(round(max(xs), 2))),
                        bbox_min_y=Decimal(str(round(min(ys), 2))),
                        bbox_max_y=Decimal(str(round(max(ys), 2))),
                    )
                    db.add(layer)
                    db.flush()

                    v_payload = [
                        {
                            "placemark_id": layer.placemark_id,
                            "ring_index": 0,
                            "vertex_seq": idx,
                            "x_gk": Decimal(str(round(pt[0], 2))),
                            "y_gk": Decimal(str(round(pt[1], 2))),
                        }
                        for idx, pt in enumerate(pm.coordinates_xy)
                    ]
                    for h_idx, hole in enumerate(pm.holes_xy or [], start=1):
                        for v_idx, pt in enumerate(hole):
                            v_payload.append(
                                {
                                    "placemark_id": layer.placemark_id,
                                    "ring_index": h_idx,
                                    "vertex_seq": v_idx,
                                    "x_gk": Decimal(str(round(pt[0], 2))),
                                    "y_gk": Decimal(str(round(pt[1], 2))),
                                }
                            )
                    sqlserver_chunked_insert(db, KmzLayerVertexModel, v_payload)
                    count += 1
                return count

    @staticmethod
    def _kmz_tokens(name: str) -> set[str]:
        base = re.sub(r"\.(kmz|kml|km|k)$", "", name.strip(), flags=re.IGNORECASE)
        base = re.sub(r"Zona\s*([ABC])", r"Zona \1", base, flags=re.IGNORECASE)
        return {tok.upper() for tok in re.split(r"[\s_]+", base) if tok}

    @classmethod
    def _match_kmz_layer_name(cls, kmz_file: str, available: List[str]) -> Optional[str]:
        target = kmz_file[:40]
        if target in available:
            return target
        req_low = kmz_file.strip().lower()
        for cand in available:
            if cand.lower() == req_low or cand.lower().startswith(req_low.split(".")[0]):
                return cand
        req_tokens = cls._kmz_tokens(kmz_file)
        if not req_tokens:
            return None
        matches = [cand for cand in available if req_tokens.issubset(cls._kmz_tokens(cand))]
        if len(matches) == 1:
            return matches[0]
        if matches:
            return sorted(matches, key=len)[0]
        return None

    def list_kmz_layer_names(self) -> List[str]:
        with self._open_session() as db:
            rows = db.execute(select(KmzSpatialLayerModel.kmz_layer_type).distinct()).scalars().all()
            return sorted(str(r) for r in rows if r)

    def load_kmz_layers(self, kmz_file: Optional[str] = None) -> List[KmzPlacemarkEntity]:
        with self._open_session() as db:
            stmt = select(KmzSpatialLayerModel)
            if kmz_file:
                available = self.list_kmz_layer_names()
                matched_name = self._match_kmz_layer_name(kmz_file, available)
                stmt = stmt.where(KmzSpatialLayerModel.kmz_layer_type == (matched_name or kmz_file[:40]))
            layers = db.execute(stmt.order_by(KmzSpatialLayerModel.placemark_id.asc())).scalars().all()
            if not layers:
                return []

            layer_ids = [l.placemark_id for l in layers]
            rings_by_layer: Dict[int, Dict[int, List[Tuple[float, float]]]] = {}
            for id_chunk in sqlserver_chunked_ids(layer_ids):
                verts = db.execute(
                    select(KmzLayerVertexModel)
                    .where(KmzLayerVertexModel.placemark_id.in_(id_chunk))
                    .order_by(
                        KmzLayerVertexModel.placemark_id,
                        KmzLayerVertexModel.ring_index,
                        KmzLayerVertexModel.vertex_seq,
                    )
                ).scalars().all()
                for v in verts:
                    rings_by_layer.setdefault(v.placemark_id, {}).setdefault(int(v.ring_index), []).append(
                        (float(v.x_gk), float(v.y_gk))
                    )

            out: List[KmzPlacemarkEntity] = []
            for l in layers:
                rings = rings_by_layer.get(l.placemark_id, {})
                outer = rings.get(0, [])
                holes = [rings[k] for k in sorted(rings.keys()) if k > 0]
                out.append(
                    KmzPlacemarkEntity(
                        source_kmz=l.kmz_layer_type,
                        name=l.placemark_name,
                        geometry_type=l.geometry_type,
                        coordinates_xy=outer,
                        holes_xy=holes,
                        line_color=strip_fixed_char(l.line_color_hex) or "#64748B",
                        fill_color=l.fill_color_hex,
                        line_width=float(l.line_width),
                        predominant_adr=l.predominant_adr,
                    )
                )
            return out
