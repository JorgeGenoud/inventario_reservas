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

from src.infrastructure.loaders.file_signature_cache import (
    FileSignatureCacheDecorator,
    _to_clean_str,
    _to_date_or_none,
    _to_float_or_none,
    _to_int_or_none,
    _valid_excel_files_in,
)


class ExcelResRecLoaderAdapter:
    """Implementa IResRecLoaderPort soportando nativamente .xlsb (pyxlsb) y .xlsx/.xlsm (openpyxl)."""

    UMR_CANDIDATES = {"UMRID", "UMR", "IDUMR", "CODIGOUMR"}

    def __init__(self, cache: Optional[FileSignatureCacheDecorator] = None) -> None:
        self._cache = cache or FileSignatureCacheDecorator()

    @staticmethod
    def _ensure_pyxlsb_available(folder_path: Path) -> bool:
        try:
            import pyxlsb  # noqa: F401
            return True
        except ImportError:
            wheel_candidates = [
                folder_path.parent / "wheels" / "pyxlsb-1.0.10-py2.py3-none-any.whl",
                Path("C:/proyectos/App_Mapeo_Inventario_Reservas/wheels/pyxlsb-1.0.10-py2.py3-none-any.whl"),
            ]
            for whl in wheel_candidates:
                if whl.exists() and str(whl) not in sys.path:
                    sys.path.insert(0, str(whl))
            try:
                import pyxlsb  # noqa: F401
                return True
            except ImportError:
                return False

    @staticmethod
    def _compact(val: Any) -> str:
        if val is None:
            return ""
        txt = str(val).upper()
        for acc, rep in (("Á", "A"), ("É", "E"), ("Í", "I"), ("Ó", "O"), ("Ú", "U"), ("Ñ", "N")):
            txt = txt.replace(acc, rep)
        return re.sub(r"[^A-Z0-9]", "", txt)

    @classmethod
    def _find_resrec_sheet(cls, sheet_names: List[str]) -> Optional[str]:
        for s in sheet_names:
            if cls._compact(s) == "RESERVASYRECURSOS":
                return s
        for s in sheet_names:
            norm = cls._compact(s)
            if "RESERVAS" in norm and "RECURSOS" in norm:
                return s
        return sheet_names[0] if sheet_names else None

    def _parse_rows_iterator(
        self, rows_iter, file_name: str, marco_norm: str
    ) -> List[ResRecVolumeRecord]:
        header: Optional[Tuple[Any, ...]] = None
        for _ in range(25):
            cand = next(rows_iter, None)
            if cand is None:
                break
            tokens = {self._compact(c) for c in cand if c is not None}
            has_umr = bool(tokens & self.UMR_CANDIDATES)
            has_context = any(
                k in tokens
                for k in ("PAIS", "AREADERESERVAS", "AREARESERVAS", "CODIGODEFLUIDO", "NOMBREDEFLUIDO")
            )
            if has_umr and (has_context or len(tokens) >= 4):
                header = tuple(cand)
                break
        if not header:
            return []

        col_tokens = [self._compact(c) for c in header]
        idx_umr = next(
            (i for i, t in enumerate(col_tokens) if t in ("UMRID", "IDUMR", "CODIGOUMR")),
            next((i for i, t in enumerate(col_tokens) if t == "UMR"), None),
        )
        idx_cat = next(
            (i for i, t in enumerate(col_tokens) if t == "CATEGORIARESERVAS"),
            next((i for i, t in enumerate(col_tokens) if "CAT" in t), None),
        )
        idx_flu = next(
            (i for i, t in enumerate(col_tokens) if t == "NOMBREDEFLUIDO"),
            next((i for i, t in enumerate(col_tokens) if "FLUIDO" in t), None),
        )
        idx_lg = next((i for i, t in enumerate(col_tokens) if t == "LIQUIDOGAS"), None)
        idx_imp_gross = next(
            (i for i, t in enumerate(col_tokens) if "IMPERIALGROSS" in t or "OIL" in t),
            None,
        )
        idx_boe_gross = next(
            (i for i, t in enumerate(col_tokens) if "BOEGROSS" in t or "BOE" in t),
            None,
        )
        if idx_umr is None:
            return []

        records: List[ResRecVolumeRecord] = []
        for r in rows_iter:
            if idx_umr >= len(r):
                continue
            umr_val = _to_clean_str(r[idx_umr])
            if not umr_val:
                continue
            imp_val = (_to_float_or_none(r[idx_imp_gross]) if (idx_imp_gross is not None and idx_imp_gross < len(r)) else None) or 0.0
            boe_val = (_to_float_or_none(r[idx_boe_gross]) if (idx_boe_gross is not None and idx_boe_gross < len(r)) else None) or 0.0
            lg_flag = (_to_clean_str(r[idx_lg]) if (idx_lg is not None and idx_lg < len(r)) else "") or ""
            is_gas = lg_flag.upper() == "G"
            records.append(
                ResRecVolumeRecord(
                    marco=marco_norm,
                    archivo=file_name,
                    umr_id=umr_val,
                    categoria=(_to_clean_str(r[idx_cat]) if (idx_cat is not None and idx_cat < len(r)) else None) or "N/D",
                    fluido=(_to_clean_str(r[idx_flu]) if (idx_flu is not None and idx_flu < len(r)) else None) or "N/D",
                    volumen_oil_mmbbl=0.0 if is_gas else round(imp_val, 4),
                    volumen_gas_bcf=round(imp_val, 4) if is_gas else 0.0,
                    volumen_boe_mmboe=round(boe_val, 4),
                )
            )
        return records

    def load_resrec_balances(self, folder_path: Path, marco: str) -> List[ResRecVolumeRecord]:
        marco_norm = (marco or "SEC").strip().upper()
        target_dir = folder_path / marco_norm if (folder_path / marco_norm).exists() else folder_path
        has_pyxlsb = self._ensure_pyxlsb_available(folder_path)

        def _load() -> List[ResRecVolumeRecord]:
            exts = (".xlsx", ".xlsm", ".xlsb") if has_pyxlsb else (".xlsx", ".xlsm")
            files = _valid_excel_files_in(target_dir, exts)
            records: List[ResRecVolumeRecord] = []
            for f in files:
                try:
                    if f.suffix.lower() == ".xlsb" and has_pyxlsb:
                        import pyxlsb
                        with pyxlsb.open_workbook(str(f)) as wb:
                            sheet = self._find_resrec_sheet(list(wb.sheets))
                            if not sheet:
                                continue
                            with wb.get_sheet(sheet) as ws:
                                rows_gen = (tuple(cell.v for cell in row) for row in ws.rows())
                                records.extend(self._parse_rows_iterator(rows_gen, f.name, marco_norm))
                    else:
                        wb = openpyxl.load_workbook(str(f), data_only=True, read_only=True)
                        try:
                            sheet = self._find_resrec_sheet(wb.sheetnames)
                            if not sheet:
                                continue
                            ws = wb[sheet]
                            records.extend(
                                self._parse_rows_iterator(ws.iter_rows(values_only=True), f.name, marco_norm)
                            )
                        finally:
                            wb.close()
                except Exception:
                    continue
            return records

        return self._cache.get_or_load(target_dir, _load, extra_key=f"resrec_real_{marco_norm}")
