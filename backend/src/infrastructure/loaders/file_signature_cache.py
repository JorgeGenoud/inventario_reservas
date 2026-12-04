"""Infrastructure Adapters for the 6 Local Folder Masters + Signature Cache Decorator.

Implements the 7 Ports defined in `src.domain.ports.master_loaders`:
1. ExcelInventoryLoaderAdapter       -> 01-Inventarios (7 full stages, Inicio B1:D4 & cols V,X,Y, dropna coords, Grosor, t_Nivel)
2. ExcelPivotLoaderAdapter           -> 00-Archivos_Pivot (01_Hub y AdR.xlsx & 00_GOR_PoTi.xlsx)
3. ExcelAgrupaPozosLoaderAdapter     -> 02-Agrupa Pozos (Curvas Pozos Tipo + Volúmenes Técnicos)
4. ExcelResRecLoaderAdapter          -> 03-RES-REC (Balances Volumétricos SEC / PRMS)
5. KmzPolygonLoaderAdapter           -> 04-Poligonos KMZ (Descompresión KMZ/KML + Reproyección Gauss-Krüger EPSG:22182)
6. ExcelAnnualPlanLoaderAdapter      -> 05-PA (DATOS PA.xlsx hoja PA)
7. FileSignatureCacheDecorator       -> Patrón Decorator para cachear por firma (path, size, mtime_ns)
"""
from __future__ import annotations

from datetime import date, datetime, timedelta
from io import BytesIO
import math
from pathlib import Path
import re
import sys
from typing import Any, Callable, Dict, List, Optional, Tuple, TypeVar
import zipfile

import openpyxl

from src.domain.entities.masters import (
    AnnualPlanWellEntity,
    ArpsDeclineParameters,
    GorPotiLookupRecord,
    HubAdrLookupRecord,
    InventoryWellEntity,
    KmzPlacemarkEntity,
    ResRecVolumeRecord,
    TechnicalVolumeRecord,
    TypeWellCurveEntity,
    TypeWellMonthlyPoint,
    WellTrajectory,
    WorkbookInicioMetadata,
)
from src.domain.services.join_engines import (
    normalize_file_key,
    normalize_key,
    unify_nivel_value,
)

T = TypeVar("T")


# ============================================================================
# DECORATOR PATTERN: CACHÉ EN MEMORIA FIRMADO POR (PATH, SIZE, MTIME_NS)

class FileSignatureCacheDecorator:
    """Patrón Decorator que envuelve cualquier función lectora de archivos/carpetas."""

    def __init__(self) -> None:
        self._store: Dict[Tuple[str, ...], Any] = {}

    @staticmethod
    def compute_signature(path: Path, extra_key: str = "") -> Tuple[str, ...]:
        p = Path(path)
        if not p.exists():
            return (str(p), "missing", extra_key)
        if p.is_file():
            st = p.stat()
            return (str(p.resolve()), str(st.st_size), str(st.st_mtime_ns), extra_key)
        parts = [str(p.resolve()), extra_key]
        for child in sorted(p.glob("*")):
            if child.is_file() and not child.name.startswith("~$"):
                st = child.stat()
                parts.append(f"{child.name}:{st.st_size}:{st.st_mtime_ns}")
        return tuple(parts)

    def get_or_load(self, path: Path, loader_fn: Callable[[], T], extra_key: str = "") -> T:
        sig = self.compute_signature(path, extra_key)
        if sig not in self._store:
            self._store[sig] = loader_fn()
        return self._store[sig]

    def clear(self) -> None:
        self._store.clear()


def _to_float_or_none(val: Any) -> Optional[float]:
    if val is None or val == "":
        return None
    try:
        f = float(val)
        return None if math.isnan(f) else f
    except Exception:
        return None


def _to_int_or_none(val: Any) -> Optional[int]:
    f = _to_float_or_none(val)
    return int(f) if f is not None else None


def _to_clean_str(val: Any) -> Optional[str]:
    if val is None:
        return None
    txt = str(val).strip()
    if txt == "" or txt.lower() in ("nan", "none", "<na>"):
        return None
    return txt


def _to_date_or_none(val: Any) -> Optional[date]:
    if val is None:
        return None
    if isinstance(val, datetime):
        return val.date()
    if isinstance(val, date):
        return val
    txt = str(val).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(txt[:10], fmt).date()
        except Exception:
            pass
    return None


def _valid_excel_files_in(folder_or_file: Path, extensions: Tuple[str, ...] = (".xlsx", ".xlsm")) -> List[Path]:
    p = Path(folder_or_file)
    if not p.exists():
        return []
    if p.is_file():
        return [p] if (not p.name.startswith("~$") and p.suffix.lower() in extensions) else []
    files: List[Path] = []
    for item in sorted(p.iterdir(), key=lambda x: x.name.lower()):
        if item.is_file() and not item.name.startswith("~$") and item.suffix.lower() in extensions:
            files.append(item)
    return files

