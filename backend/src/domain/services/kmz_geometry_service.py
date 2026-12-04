"""Servicio de dominio para simplificación y reproyección bajo demanda de capas KMZ."""
from __future__ import annotations

from dataclasses import replace
import re
from typing import List, Optional, Tuple

from src.domain.entities.masters import KmzPlacemarkEntity

SOURCE_CRS_EPSG = "EPSG:22182"
_EPSG_PATTERN = re.compile(r"^EPSG:\d{4,6}$")


def normalize_epsg(raw: Optional[str]) -> str:
    """Normaliza un código EPSG (ej. '22182' o 'epsg:4326' -> 'EPSG:4326')."""
    txt = (raw or "").strip().upper()
    if not txt:
        return SOURCE_CRS_EPSG
    if txt.isdigit():
        txt = f"EPSG:{txt}"
    if not _EPSG_PATTERN.match(txt):
        raise ValueError(f"Formato de código EPSG inválido: '{raw}'. Use el formato 'EPSG:XXXXX'.")
    return txt


def decimate_ring(
    coords: List[Tuple[float, float]],
    max_points: int,
    is_polygon: bool = True,
) -> List[Tuple[float, float]]:
    """Diezma un anillo/línea a como máximo `max_points` vértices preservando cierre."""
    n = len(coords)
    if max_points < 4 or n <= max_points or n < 4:
        return list(coords)

    closed = is_polygon and coords[0] == coords[-1]
    base = coords[:-1] if closed else coords
    target = max(3, max_points - 1) if closed else max(2, max_points)

    if len(base) <= target:
        return list(coords)

    last_idx = len(base) - 1
    step = last_idx / float(target - 1)
    sampled = [base[min(last_idx, int(round(i * step)))] for i in range(target)]
    if closed and sampled[0] != sampled[-1]:
        sampled.append(sampled[0])
    return sampled


def _reproject_ring(
    coords: List[Tuple[float, float]],
    transformer: object,
) -> List[Tuple[float, float]]:
    if not coords:
        return []
    xs = [pt[0] for pt in coords]
    ys = [pt[1] for pt in coords]
    nxs, nys = transformer.transform(xs, ys)  # type: ignore[attr-defined]
    return [(round(float(nx), 6), round(float(ny), 6)) for nx, ny in zip(nxs, nys)]


def transform_kmz_placemarks(
    placemarks: List[KmzPlacemarkEntity],
    simplify: bool = True,
    max_points: int = 1000,
    target_epsg: str = SOURCE_CRS_EPSG,
) -> List[KmzPlacemarkEntity]:
    """Aplica simplificación y reproyección desde EPSG:22182 sin mutar las entidades base."""
    epsg_norm = normalize_epsg(target_epsg)
    transformer = None
    if epsg_norm != SOURCE_CRS_EPSG:
        try:
            from pyproj import Transformer
        except ImportError as exc:
            raise RuntimeError("Motor de reproyección geográfica 'pyproj' no disponible en el servidor.") from exc
        try:
            transformer = Transformer.from_crs(SOURCE_CRS_EPSG, epsg_norm, always_xy=True)
        except Exception as exc:
            raise ValueError(f"Código EPSG no soportado '{epsg_norm}': {exc}") from exc

    transformed: List[KmzPlacemarkEntity] = []
    for pm in placemarks:
        is_poly = (pm.geometry_type or "Polygon").strip().lower() == "polygon"
        outer = list(pm.coordinates_xy)
        holes = [list(h) for h in (pm.holes_xy or [])]

        if simplify and max_points > 0:
            outer = decimate_ring(outer, max_points=max_points, is_polygon=is_poly)
            holes = [decimate_ring(h, max_points=max_points, is_polygon=True) for h in holes]

        if transformer is not None:
            outer = _reproject_ring(outer, transformer)
            holes = [_reproject_ring(h, transformer) for h in holes]

        transformed.append(replace(pm, coordinates_xy=outer, holes_xy=holes))
    return transformed
