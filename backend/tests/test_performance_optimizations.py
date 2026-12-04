"""Pruebas unitarias de las optimizaciones de rendimiento Hexagonal + SOLID (ADR-037)."""
from __future__ import annotations

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from src.domain.services.join_engines import normalize_key
from src.domain.services.kmz_geometry_service import _reproject_ring
from src.infrastructure.cache.cached_release_repository import CachedMasterReleaseRepository
from src.infrastructure.cache.inventory_enrichment_cache import InventoryEnrichmentCache
from src.infrastructure.config.database_dialects import (
    MariaDbDialectStrategy,
    SqlServerDialectStrategy,
)
from src.infrastructure.loaders.polars_excel_adapters import PolarsXlsxWriterStreamingExporter


class _DummyReleaseRepo:
    def __init__(self) -> None:
        self.read_calls = 0
        self.write_calls = 0

    def resolve_effective_releases(self, domain: str, mode: str = "ACTUAL") -> list[str]:
        self.read_calls += 1
        return [f"{domain}:{mode}:{self.read_calls}"]

    def upsert_period_release(self, domain: str) -> str:
        self.write_calls += 1
        return f"upserted:{domain}"


def test_cached_release_repository_preserves_lsp_caches_reads_and_invalidates_on_write() -> None:
    inner = _DummyReleaseRepo()
    cached = CachedMasterReleaseRepository(inner, maxsize=32, ttl=60)

    # LSP: isinstance debe reconocer al repositorio envuelto
    assert isinstance(cached, _DummyReleaseRepo)

    first = cached.resolve_effective_releases("INVENTARIO", mode="ACTUAL")
    second = cached.resolve_effective_releases("INVENTARIO", mode="ACTUAL")
    assert first == second
    assert inner.read_calls == 1

    # Cualquier escritura invalida automáticamente el caché
    cached.upsert_period_release("INVENTARIO")
    third = cached.resolve_effective_releases("INVENTARIO", mode="ACTUAL")
    assert inner.read_calls == 2
    assert third != first


def test_inventory_enrichment_cache_reuses_and_invalidates() -> None:
    cache = InventoryEnrichmentCache(maxsize=16, ttl=60)
    calls = {"pa": 0, "qaqc": 0}

    def _pa() -> set[str]:
        calls["pa"] += 1
        return {"POZO-1"}

    def _qaqc() -> dict[str, str]:
        calls["qaqc"] += 1
        return {"POZO-1": "Regla 1"}

    assert cache.get_or_compute_pa_set(("PA", 1), _pa) == {"POZO-1"}
    assert cache.get_or_compute_pa_set(("PA", 1), _pa) == {"POZO-1"}
    assert calls["pa"] == 1

    assert cache.get_or_compute_qaqc_map(("QAQC", 1), _qaqc) == {"POZO-1": "Regla 1"}
    assert cache.get_or_compute_qaqc_map(("QAQC", 1), _qaqc) == {"POZO-1": "Regla 1"}
    assert calls["qaqc"] == 1

    cache.invalidate()
    cache.get_or_compute_pa_set(("PA", 1), _pa)
    assert calls["pa"] == 2


def test_dialect_engine_kwargs_expose_pool_and_fast_executemany() -> None:
    maria = MariaDbDialectStrategy().engine_kwargs(echo=False)
    assert maria["echo"] is False
    assert maria["pool_size"] == 10
    assert maria["max_overflow"] == 20

    sqls = SqlServerDialectStrategy().engine_kwargs(echo=False)
    assert sqls["fast_executemany"] is True
    assert sqls["pool_size"] == 10


def test_normalize_key_and_vectorized_reproject_ring() -> None:
    assert normalize_key("  12345.0 ") == "12345"
    assert normalize_key("  pozo   a-1 ") == "POZO A-1"

    class _BatchTransformer:
        def transform(self, xs, ys):
            return [x + 1.0 for x in xs], [y + 2.0 for y in ys]

    res = _reproject_ring([(10.0, 20.0), (30.0, 40.0)], _BatchTransformer())
    assert res == [(11.0, 22.0), (31.0, 42.0)]


def test_streaming_exporter_rows_xlsx_and_tsv() -> None:
    rows = [{"UMR ID": "U1", "Vol": 12.5}, {"UMR ID": "U2", "Vol": 7.0}]
    headers = ["UMR ID", "Vol"]
    xlsx_buf = PolarsXlsxWriterStreamingExporter.export_rows_to_xlsx(rows, headers, sheet_name="Test")
    assert xlsx_buf.getvalue()[:2] == b"PK"  # Firma ZIP válida de XLSX

    tsv_buf = PolarsXlsxWriterStreamingExporter.export_rows_to_tsv(rows, headers)
    tsv_text = tsv_buf.getvalue().decode("utf-8")
    assert "UMR ID\tVol" in tsv_text
    assert "U1\t12.5" in tsv_text
