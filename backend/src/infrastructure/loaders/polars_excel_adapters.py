"""High-Performance Polars + PyArrow + XlsxWriter Infrastructure Adapters.

Implements the techniques from `performance_excel_report.md` (ADR-003, ADR-005, ADR-008):
1. Strategy Pattern (`FastExcelPolarsReaderStrategy`): uses `fastexcel` (Rust Calamine -> Arrow -> Polars)
   when available, with automatic fallback to `openpyxl`/`pyxlsb` -> `pl.DataFrame`.
2. Binary Columnar Caching (`PolarsParquetCacheDecorator`): persists decoded Excel tables as compressed
   Apache Parquet (`.parquet` via `pyarrow` / `polars`) signed by `(path, size, mtime_ns)` for < 10 ms reads.
3. Streaming Excel Export (`PolarsXlsxWriterStreamingExporter`): generates multi-sheet `.xlsx` files
   in an in-memory `io.BytesIO` buffer using `xlsxwriter` + `polars` (< 1 s, zero disk writes).
"""
from __future__ import annotations

import hashlib
from io import BytesIO
from pathlib import Path
import statistics
import sys
import tempfile
from typing import Any, Callable, Dict, List, Optional, Tuple
import zipfile

import polars as pl
import xlsxwriter

from src.domain.entities.masters import InventoryWellEntity, KmzPlacemarkEntity
from src.domain.services.join_engines import InventoryKpiDomainService, normalize_key


class PolarsParquetCacheDecorator:
    """Decorator Pattern (ADR-008): Transición binaria columnar a Apache Parquet con Polars + PyArrow."""

    def __init__(self, cache_dir: Optional[Path] = None) -> None:
        primary = cache_dir or (Path(__file__).resolve().parents[3] / ".cache_polars_parquet")
        try:
            primary.mkdir(parents=True, exist_ok=True)
            self.cache_dir = primary
        except Exception:
            fallback = Path(tempfile.gettempdir()) / "mapeo_polars_parquet"
            fallback.mkdir(parents=True, exist_ok=True)
            self.cache_dir = fallback
        self._mem_cache: Dict[str, pl.DataFrame] = {}

    @staticmethod
    def compute_digest(target_path: Path, extra_tag: str = "") -> str:
        p = Path(target_path)
        if not p.exists():
            return hashlib.sha256(f"missing:{p}:{extra_tag}".encode("utf-8")).hexdigest()[:24]
        if p.is_file():
            st = p.stat()
            raw = f"{p.resolve()}:{st.st_size}:{st.st_mtime_ns}:{extra_tag}"
            return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]

        parts = [f"{p.resolve()}:{extra_tag}"]
        for child in sorted(p.glob("*")):
            if child.is_file() and not child.name.startswith("~$"):
                st = child.stat()
                parts.append(f"{child.name}:{st.st_size}:{st.st_mtime_ns}")
        return hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()[:24]

    def get_or_build_dataframe(
        self,
        target_path: Path,
        tag: str,
        builder_fn: Callable[[], pl.DataFrame],
    ) -> pl.DataFrame:
        digest = self.compute_digest(target_path, tag)
        cache_key = f"{tag}_{digest}"

        # 1) Hit instantáneo en memoria RAM (< 0.1 ms)
        if cache_key in self._mem_cache:
            return self._mem_cache[cache_key]

        # 2) Hit en disco binario columnar Apache Parquet (< 5 ms con PyArrow/Polars)
        parquet_file = self.cache_dir / f"{cache_key}.parquet"
        if parquet_file.exists():
            try:
                df = pl.read_parquet(parquet_file)
                self._mem_cache[cache_key] = df
                return df
            except Exception:
                pass

        # 3) Construcción inicial desde Excel y transición a Parquet
        df = builder_fn()
        if not df.is_empty():
            try:
                df.write_parquet(parquet_file, compression="zstd")
            except Exception:
                pass
        self._mem_cache[cache_key] = df
        return df


class FastExcelPolarsReaderStrategy:
    """Strategy Pattern (ADR-003 / ADR-008): Decodifica hojas Excel a Polars DataFrame vía Arrow/Calamine."""

    @staticmethod
    def has_fastexcel() -> bool:
        try:
            import fastexcel  # noqa: F401
            return True
        except ImportError:
            return False

    @classmethod
    def read_sheet_to_polars(
        cls,
        excel_path: Path,
        sheet_name: str,
        header_row: int = 0,
    ) -> pl.DataFrame:
        if cls.has_fastexcel():
            import fastexcel
            reader = fastexcel.read_excel(str(excel_path))
            sheet = reader.load_sheet_by_name(sheet_name, header_row=header_row)
            return pl.from_arrow(sheet.to_arrow())

        # Fallback vía Polars read_excel con openpyxl
        return pl.read_excel(
            source=excel_path,
            sheet_name=sheet_name,
            engine="openpyxl",
            read_options={"header_row": header_row},
        )


class PolarsXlsxWriterStreamingExporter:
    """Implementa ADR-005: Exportación Excel y TXT Tabulado (TSV) en memoria con Polars + XlsxWriter para FastAPI StreamingResponse."""

    @staticmethod
    def export_dataframe_to_bytes(
        df: pl.DataFrame,
        sheet_name: str = "Inventario_Polars",
    ) -> BytesIO:
        buffer = BytesIO()
        with xlsxwriter.Workbook(buffer, {"in_memory": True}) as wb:
            df.write_excel(
                workbook=wb,
                worksheet=sheet_name[:31],
                autofit=True,
                header_format={"bold": True, "bg_color": "#156082", "font_color": "#FFFFFF"},
            )
        buffer.seek(0)
        return buffer

    @staticmethod
    def export_dataframe_to_tsv_bytes(df: pl.DataFrame) -> BytesIO:
        """Exporta pl.DataFrame a TXT tabulado (TSV UTF-8) en memoria en < 10 ms."""
        buffer = BytesIO()
        df.write_csv(buffer, separator="\t")
        buffer.seek(0)
        return buffer

    @classmethod
    def export_rows_to_xlsx(
        cls,
        rows: list[dict] | tuple[dict, ...],
        headers: list[str] | tuple[str, ...],
        sheet_name: str = "Datos",
    ) -> BytesIO:
        """Implementa TabularExportPort: exporta lista de dicts a XLSX streaming con XlsxWriter."""
        if rows:
            df = pl.DataFrame(
                {h: [r.get(h, "") for r in rows] for h in headers},
                strict=False,
            )
        else:
            df = pl.DataFrame({h: pl.Series(name=h, values=[], dtype=pl.Utf8) for h in headers})
        return cls.export_dataframe_to_bytes(df, sheet_name=sheet_name)

    @classmethod
    def export_rows_to_tsv(
        cls,
        rows: list[dict] | tuple[dict, ...],
        headers: list[str] | tuple[str, ...],
    ) -> BytesIO:
        """Implementa TabularExportPort: exporta lista de dicts a TSV UTF-8 en memoria."""
        if rows:
            df = pl.DataFrame(
                {h: [r.get(h, "") for r in rows] for h in headers},
                strict=False,
            )
        else:
            df = pl.DataFrame({h: pl.Series(name=h, values=[], dtype=pl.Utf8) for h in headers})
        return cls.export_dataframe_to_tsv_bytes(df)
