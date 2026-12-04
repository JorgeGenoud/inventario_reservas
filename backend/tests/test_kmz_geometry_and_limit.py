"""Pruebas unitarias para simplificación/reproyección KMZ y límite opcional de inventario."""
from __future__ import annotations

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

from src.domain.entities.masters import KmzPlacemarkEntity
from src.domain.services.kmz_geometry_service import (
    decimate_ring,
    normalize_epsg,
    transform_kmz_placemarks,
)
from src.interfaces.http.masters_schemas import MultiFilterInventoryRequest


def _make_closed_ring(n_points: int, offset: float = 0.0) -> list[tuple[float, float]]:
    pts = [(2500000.0 + offset + float(i * 10), 5750000.0 + offset + float(i * 5)) for i in range(n_points)]
    pts.append(pts[0])
    return pts


def test_decimate_ring_preserves_closure_and_bounds():
    ring = _make_closed_ring(2500)
    reduced = decimate_ring(ring, max_points=200, is_polygon=True)
    assert len(reduced) <= 200
    assert reduced[0] == reduced[-1]
    assert reduced[0] == ring[0]


def test_transform_kmz_placemarks_simplifies_outer_and_holes_without_mutating():
    outer = _make_closed_ring(1500)
    hole = _make_closed_ring(800, offset=50.0)
    pm = KmzPlacemarkEntity(
        source_kmz="AREAS.kmz",
        name="Area Test",
        geometry_type="Polygon",
        coordinates_xy=outer,
        holes_xy=[hole],
        line_color="#808080",
        fill_color="rgba(10,20,30,0.4)",
        line_width=1.2,
    )

    out = transform_kmz_placemarks([pm], simplify=True, max_points=120, target_epsg="EPSG:22182")
    assert len(out) == 1
    assert len(out[0].coordinates_xy) <= 120
    assert len(out[0].holes_xy) == 1
    assert len(out[0].holes_xy[0]) <= 120
    # Entidad original intacta
    assert len(pm.coordinates_xy) == 1501
    assert len(pm.holes_xy[0]) == 801

    raw = transform_kmz_placemarks([pm], simplify=False, max_points=120, target_epsg="EPSG:22182")
    assert len(raw[0].coordinates_xy) == 1501


def test_normalize_epsg_and_reprojection():
    assert normalize_epsg("22182") == "EPSG:22182"
    assert normalize_epsg(" epsg:4326 ") == "EPSG:4326"
    assert normalize_epsg("") == "EPSG:22182"

    with pytest.raises(ValueError):
        normalize_epsg("INVALID_CRS")

    pm = KmzPlacemarkEntity(
        source_kmz="AREAS.kmz",
        name="Reproj Test",
        geometry_type="Polygon",
        coordinates_xy=_make_closed_ring(10),
        holes_xy=[],
        line_color="#808080",
        fill_color=None,
        line_width=1.0,
    )
    reproj = transform_kmz_placemarks([pm], simplify=False, max_points=1000, target_epsg="EPSG:4326")
    lon, lat = reproj[0].coordinates_xy[0]
    assert -75.0 < lon < -60.0
    assert -45.0 < lat < -30.0


def test_kmz_router_maps_invalid_epsg_to_422_and_missing_pyproj_to_503(monkeypatch):
    import asyncio

    from fastapi import HTTPException

    from src.interfaces.http.kmz_pa_router import uc07_get_kmz_layers

    class _FakeKmzRepo:
        def list_kmz_layer_names(self):
            return ["AREAS.kmz"]

    class _FakeContainer:
        kmz_repo = _FakeKmzRepo()

        def load_kmz(self, kmz_file, simplify=True, max_points=1000, target_epsg="EPSG:22182"):
            return transform_kmz_placemarks(
                [
                    KmzPlacemarkEntity(
                        source_kmz=kmz_file,
                        name="Area",
                        geometry_type="Polygon",
                        coordinates_xy=_make_closed_ring(6),
                        holes_xy=[],
                        line_color="#808080",
                        fill_color=None,
                        line_width=1.0,
                    )
                ],
                simplify=simplify,
                max_points=max_points,
                target_epsg=target_epsg,
            )

    with pytest.raises(HTTPException) as exc_422:
        asyncio.run(
            uc07_get_kmz_layers(
                kmz_file="AREAS.kmz",
                attach_neighbor_adr=False,
                simplify=True,
                max_points=500,
                target_epsg="INVALID",
                container=_FakeContainer(),
            )
        )
    assert exc_422.value.status_code == 422

    import builtins

    real_import = builtins.__import__

    def _block_pyproj(name, *args, **kwargs):
        if name == "pyproj":
            raise ImportError("pyproj blocked for test")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", _block_pyproj)
    with pytest.raises(HTTPException) as exc_503:
        asyncio.run(
            uc07_get_kmz_layers(
                kmz_file="AREAS.kmz",
                attach_neighbor_adr=False,
                simplify=True,
                max_points=500,
                target_epsg="EPSG:4326",
                container=_FakeContainer(),
            )
        )
    assert exc_503.value.status_code == 503


def test_multi_filter_inventory_request_allows_unlimited_none():
    req_default = MultiFilterInventoryRequest(marco="PRMS")
    assert req_default.limit is None

    req_explicit = MultiFilterInventoryRequest(marco="SEC", limit=25000)
    assert req_explicit.limit == 25000
