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


class ExcelPivotLoaderAdapter:
    """Implementa IPivotLookupLoaderPort."""

    def __init__(self, cache: Optional[FileSignatureCacheDecorator] = None) -> None:
        self._cache = cache or FileSignatureCacheDecorator()

    def load_hub_adr_lookup(self, hub_excel_path: Path) -> List[HubAdrLookupRecord]:
        def _load() -> List[HubAdrLookupRecord]:
            if not hub_excel_path.exists():
                return []
            wb = openpyxl.load_workbook(str(hub_excel_path), data_only=True, read_only=True)
            try:
                sheet = "AREAS" if "AREAS" in wb.sheetnames else wb.sheetnames[0]
                ws = wb[sheet]
                rows = ws.iter_rows(values_only=True)
                header = None
                for candidate in rows:
                    row_strs = {str(c).strip().upper() for c in candidate if c is not None}
                    if "UMR ID" in row_strs or "ADR" in row_strs:
                        header = candidate
                        break
                if not header:
                    return []
                cols = {str(c).strip().upper(): i for i, c in enumerate(header) if c is not None}

                def find_idx(candidates: List[str]) -> Optional[int]:
                    for cand in candidates:
                        if cand.upper() in cols:
                            return cols[cand.upper()]
                    return None

                idx_file = find_idx(["Archivo_Origen", "Archivo", "Archivo Fuente", "Nombre Archivo"])
                idx_umr = find_idx(["UMR ID", "UMR_ID", "UMRID", "UMR"])
                idx_adr = find_idx(["AdR"])
                idx_area = find_idx(["Area", "Área"])
                idx_hub = find_idx(["HUB"])
                idx_tipo_area = find_idx(["Tipo de Area", "Tipo de Área", "Tipo Area", "Tipo Área"])
                idx_tipo_inv = find_idx(["Tipo Inventario", "Tipo de Inventario", "Tipo_Inventario"])

                if idx_umr is None or idx_adr is None or idx_area is None:
                    return []

                records: List[HubAdrLookupRecord] = []
                for r in rows:
                    umr_val = normalize_key(r[idx_umr] if idx_umr < len(r) else None)
                    adr_val = _to_clean_str(r[idx_adr] if idx_adr < len(r) else None)
                    area_val = _to_clean_str(r[idx_area] if idx_area < len(r) else None)
                    if not umr_val or not adr_val or not area_val:
                        continue
                    file_raw = _to_clean_str(r[idx_file]) if (idx_file is not None and idx_file < len(r)) else ""
                    tipo_inv = _to_clean_str(r[idx_tipo_inv]) if (idx_tipo_inv is not None and idx_tipo_inv < len(r)) else None
                    records.append(
                        HubAdrLookupRecord(
                            archivo_key=normalize_file_key(file_raw),
                            umr_key=umr_val,
                            tipo_key=normalize_key(tipo_inv),
                            adr=adr_val,
                            area=area_val,
                            hub=_to_clean_str(r[idx_hub]) if (idx_hub is not None and idx_hub < len(r)) else None,
                            tipo_area=_to_clean_str(r[idx_tipo_area]) if (idx_tipo_area is not None and idx_tipo_area < len(r)) else None,
                            tipo_inventario=tipo_inv,
                        )
                    )
                return records
            finally:
                wb.close()

        return self._cache.get_or_load(hub_excel_path, _load, extra_key="hub_adr")

    def load_gor_poti_lookup(self, gor_excel_path: Path) -> List[GorPotiLookupRecord]:
        def _load() -> List[GorPotiLookupRecord]:
            if not gor_excel_path.exists():
                return []
            wb = openpyxl.load_workbook(str(gor_excel_path), data_only=True, read_only=True)
            try:
                ws = wb[wb.sheetnames[0]]
                rows = ws.iter_rows(values_only=True)
                header = next(rows, None)
                if not header:
                    return []
                cols = {str(c).strip().upper(): i for i, c in enumerate(header) if c is not None}
                idx_pt = next((cols[k] for k in cols if "TIPO" in k or "POTI" in k), None)
                idx_gor = next((cols[k] for k in cols if "GOR" in k), None)
                idx_file = next((cols[k] for k in cols if "ARCHIVO" in k), None)
                idx_area = next((cols[k] for k in cols if "AREA" in k or "ÁREA" in k), None)
                if idx_pt is None or idx_gor is None:
                    return []

                out: List[GorPotiLookupRecord] = []
                for r in rows:
                    pt_key = normalize_key(r[idx_pt] if idx_pt < len(r) else None)
                    gor_val = _to_float_or_none(r[idx_gor] if idx_gor < len(r) else None)
                    if not pt_key or gor_val is None:
                        continue
                    f_key = normalize_file_key(r[idx_file]) if (idx_file is not None and idx_file < len(r)) else ""
                    area_val = _to_clean_str(r[idx_area]) if (idx_area is not None and idx_area < len(r)) else None
                    out.append(GorPotiLookupRecord(p_tipo_key=pt_key, archivo_key=f_key, gor=gor_val, area=area_val))
                return out
            finally:
                wb.close()

        return self._cache.get_or_load(gor_excel_path, _load, extra_key="gor_poti")

    def load_nivel_equivalences(self, hub_excel_path: Path) -> List[Dict[str, Any]]:
        def _load() -> List[Dict[str, Any]]:
            if not hub_excel_path.exists():
                return []
            wb = openpyxl.load_workbook(str(hub_excel_path), data_only=True, read_only=True)
            try:
                sheet = next((s for s in wb.sheetnames if s.strip().upper() == "NIVEL"), None)
                if not sheet:
                    return []
                ws = wb[sheet]
                rows = ws.iter_rows(values_only=True)
                header = next(rows, None)
                if not header:
                    return []
                cols = {str(c).strip().upper(): i for i, c in enumerate(header) if c is not None}
                idx_alias = cols.get("NIVEL_INVENTARIO", 0)
                idx_gen = cols.get("NIVEL_GENERAL", 1)
                idx_val = cols.get("NIVEL_VALIDO", 2)
                idx_ord = cols.get("NIVEL_ORDEN", 3)
                idx_col = cols.get("COLOR_HEXA", 4)
                out: List[Dict[str, Any]] = []
                for r in rows:
                    alias = _to_clean_str(r[idx_alias] if idx_alias < len(r) else None)
                    if not alias:
                        continue
                    out.append(
                        {
                            "nivel_alias_key": alias,
                            "nivel_general": _to_clean_str(r[idx_gen] if idx_gen < len(r) else None) or "",
                            "nivel_valido": _to_clean_str(r[idx_val] if idx_val < len(r) else None) or alias,
                            "nivel_orden": _to_int_or_none(r[idx_ord] if idx_ord < len(r) else None) or 999,
                            "color_hexa": _to_clean_str(r[idx_col] if idx_col < len(r) else None) or "#A5A5A5",
                        }
                    )
                return out
            finally:
                wb.close()

        return self._cache.get_or_load(hub_excel_path, _load, extra_key="nivel_equiv")

    def load_reference_pd_wells(self, hub_excel_path: Path) -> List[Dict[str, Any]]:
        def _load() -> List[Dict[str, Any]]:
            if not hub_excel_path.exists():
                return []
            wb = openpyxl.load_workbook(str(hub_excel_path), data_only=True, read_only=True)
            try:
                sheet = next((s for s in wb.sheetnames if "POZOS PD" in s.strip().upper()), None)
                if not sheet:
                    return []
                ws = wb[sheet]
                rows = ws.iter_rows(values_only=True)
                header = next(rows, None)
                if not header:
                    return []
                cols = {str(c).strip().upper(): i for i, c in enumerate(header) if c is not None}
                out: List[Dict[str, Any]] = []
                for r in rows:
                    pozo = _to_clean_str(r[cols["POZO"]] if "POZO" in cols and cols["POZO"] < len(r) else None)
                    xl = _to_float_or_none(r[cols["XL"]] if "XL" in cols and cols["XL"] < len(r) else None)
                    yl = _to_float_or_none(r[cols["YL"]] if "YL" in cols and cols["YL"] < len(r) else None)
                    xe = _to_float_or_none(r[cols["XE"]] if "XE" in cols and cols["XE"] < len(r) else None)
                    ye = _to_float_or_none(r[cols["YE"]] if "YE" in cols and cols["YE"] < len(r) else None)
                    if not pozo or None in (xl, yl, xe, ye):
                        continue
                    out.append(
                        {
                            "pozo_name": pozo,
                            "reserva_cat": _to_clean_str(r[cols["RESERVA"]] if "RESERVA" in cols and cols["RESERVA"] < len(r) else None) or "PD",
                            "mapa_source": _to_clean_str(r[cols["MAPA"]] if "MAPA" in cols and cols["MAPA"] < len(r) else None),
                            "yacimiento_name": _to_clean_str(r[cols["YACIMIENTO"]] if "YACIMIENTO" in cols and cols["YACIMIENTO"] < len(r) else None),
                            "incertidumbre_fluid": _to_clean_str(r[cols["INCERT"]] if "INCERT" in cols and cols["INCERT"] < len(r) else None),
                            "fluido_code": _to_clean_str(r[cols["FLUIDO"]] if "FLUIDO" in cols and cols["FLUIDO"] < len(r) else None),
                            "xl_coord": xl,
                            "yl_coord": yl,
                            "xe_coord": xe,
                            "ye_coord": ye,
                        }
                    )
                return out
            finally:
                wb.close()

        return self._cache.get_or_load(hub_excel_path, _load, extra_key="pozos_pd_ref")
