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


class ExcelAgrupaPozosLoaderAdapter:
    """Implementa ITypeWellLoaderPort e ITechnicalVolumeLoaderPort con el parser real de celdas y hojas."""

    INVALID_CURVE_NAMES = {
        "", "NAN", "NONE", "MES", "PERIODO", "PERÍODO", "GAS", "OIL",
        "GAS KM3/D", "GAS KM3D", "OIL M3/D", "OIL M3D", "KM3/D", "M3/D",
        "LONG", "LONG REFERENCIA", "LONG REFERENCIA (M)", "LONG. REFERENCIA [M]",
        "LONG MAX PARA PND", "LONG. MAX PARA PND [M]", "REFERENCIA", "REFERENCIA (M)",
        "QI/QMÁX", "QI/QMAX", "T QMÁX", "T QMAX", "DEI (ANUAL)", "B",
        "T SWITCH (MES)", "DEF (ANUAL)",
    }

    def __init__(self, cache: Optional[FileSignatureCacheDecorator] = None) -> None:
        self._cache = cache or FileSignatureCacheDecorator()

    @staticmethod
    def _compact_token(val: Any) -> str:
        if val is None:
            return ""
        txt = str(val).upper()
        for acc, rep in (("Á", "A"), ("É", "E"), ("Í", "I"), ("Ó", "O"), ("Ú", "U"), ("Ñ", "N")):
            txt = txt.replace(acc, rep)
        return re.sub(r"[^A-Z0-9]", "", txt)

    @classmethod
    def _is_pozos_tipo_sheet(cls, sheet_name: str) -> bool:
        s = cls._compact_token(sheet_name)
        return "POZOSTIPO" in s or ("POZOS" in s and "TIPO" in s) or "LISTASPOZOS" in s

    @classmethod
    def _extract_p_tipo_params_from_grid(cls, grid: List[Tuple[Any, ...]]) -> Dict[str, Dict[str, Optional[float]]]:
        """Lee la tabla P_Tipo_list en las primeras 120 filas de la hoja PozosTipo.
        
        Soporta dos formatos:
        1. Formato PTIPO: cabecera con "PTIPO"/"PTIPOLISTA" y parámetros INCR P50 P90
        2. Formato Listas_Pozos: hoja "Listas_Pozos x Mov" con identificadores C1_E, C2_E, etc.
        """
        # Detectar formato Listas_Pozos basándose en el nombre de la hoja compactado
        if grid and grid[0]:
            compact_row0 = " ".join(cls._compact_token(v) for v in grid[0] if v is not None)
            if "LISTASPOZOS" in compact_row0:
                # Formato Listas_Pozos: no hay parámetros ARPS, retornar vacío
                return {}
        
        header_idx: Optional[int] = None
        for idx in range(min(len(grid), 120)):
            row_compact = " ".join(cls._compact_token(v) for v in grid[idx] if v is not None)
            has_ptipo = any(k in row_compact for k in ("PTIPO", "PTIPOLIST", "PTIPOLISTA"))
            has_incr = "INCR" in row_compact and "P50" in row_compact and "P90" in row_compact
            if has_ptipo and has_incr:
                header_idx = idx
                break
        if header_idx is None:
            return {}

        header_tokens = [cls._compact_token(c) for c in grid[header_idx]]
        col_pt = next((i for i, h in enumerate(header_tokens) if "PTIPO" in h), 0)
        col_incr = next((i for i, h in enumerate(header_tokens) if "INCR" in h and "P50" in h), None)
        col_fasb = next((i for i, h in enumerate(header_tokens) if "FASB" in h and "BDP" in h), None)
        col_ngl = next((i for i, h in enumerate(header_tokens) if "NGL" in h and "BDP" in h), None)
        col_gasol = next((i for i, h in enumerate(header_tokens) if "GASOL" in h and "BDP" in h), None)

        params_by_pt: Dict[str, Dict[str, Optional[float]]] = {}
        for row in grid[header_idx + 1 :]:
            if col_pt >= len(row):
                continue
            pt_raw = _to_clean_str(row[col_pt])
            if not pt_raw:
                continue
            pt_key = normalize_key(pt_raw)
            if pt_key in ("", "NAN", "NONE", "0", "P_TIPO_LIST", "P TIPO LIST", "P_TIPO"):
                continue
            if pt_key not in params_by_pt:
                params_by_pt[pt_key] = {
                    "incr": _to_float_or_none(row[col_incr]) if (col_incr is not None and col_incr < len(row)) else 0.0,
                    "fasb": _to_float_or_none(row[col_fasb]) if (col_fasb is not None and col_fasb < len(row)) else None,
                    "ngl": _to_float_or_none(row[col_ngl]) if (col_ngl is not None and col_ngl < len(row)) else None,
                    "gasol": _to_float_or_none(row[col_gasol]) if (col_gasol is not None and col_gasol < len(row)) else None,
                }
        return params_by_pt

    @classmethod
    def _find_curve_name(cls, grid: List[Tuple[Any, ...]], gas_col: int, oil_col: int, data_start_row: int) -> str:
        candidates: List[str] = []
        max_r = min(data_start_row, len(grid))
        for col in (gas_col, oil_col):
            for r_idx in range(max_r):
                row = grid[r_idx]
                if col >= len(row):
                    continue
                txt = _to_clean_str(row[col])
                if not txt:
                    continue
                if txt.upper() in cls.INVALID_CURVE_NAMES:
                    continue
                if _to_float_or_none(txt) is not None:
                    continue
                candidates.append(txt)
        for cand in candidates:
            if "PT" in cand.upper():
                return cand
        return candidates[-1] if candidates else f"Curva_{gas_col + 1}_{oil_col + 1}"

    @classmethod
    def _extract_arps_header_for_pair(
        cls, grid: List[Tuple[Any, ...]], gas_col: int, oil_col: int, data_start_row: int
    ) -> ArpsDeclineParameters:
        """Extrae Qi/Qmax, t Qmax, Dei, b, t switch, Def y Longitudes de referencia de las filas superiores."""
        qi = t_qmax = dei = b_exp = t_sw = def_an = long_ref = long_max = None
        max_r = min(data_start_row, len(grid), 20)
        for r_idx in range(max_r):
            row = grid[r_idx]
            g_cell = row[gas_col] if gas_col < len(row) else None
            o_cell = row[oil_col] if oil_col < len(row) else None
            tok_g = cls._compact_token(g_cell)
            tok_o = cls._compact_token(o_cell)

            if "QIQMAX" in tok_g:
                qi = _to_float_or_none(o_cell)
            elif "TQMAX" in tok_g:
                t_qmax = _to_float_or_none(o_cell)
            elif "DEIANUAL" in tok_g or tok_g == "DEI":
                dei = _to_float_or_none(o_cell)
            elif tok_g == "B":
                b_exp = _to_float_or_none(o_cell)
            elif "TSWITCH" in tok_g:
                t_sw = _to_float_or_none(o_cell)
            elif "DEFANUAL" in tok_g or tok_g == "DEF":
                def_an = _to_float_or_none(o_cell)
            elif "LONGREFERENCIA" in tok_g or "LONGMAX" in tok_o:
                if r_idx + 1 < max_r:
                    next_row = grid[r_idx + 1]
                    if gas_col < len(next_row):
                        long_ref = _to_float_or_none(next_row[gas_col])
                    if oil_col < len(next_row):
                        long_max = _to_float_or_none(next_row[oil_col])

        return ArpsDeclineParameters(
            qi_qmax=qi,
            t_qmax_mes=t_qmax,
            dei_anual=dei,
            b_exponent=b_exp,
            t_switch_mes=t_sw,
            def_anual=def_an,
            long_referencia_m=long_ref,
            long_max_pnd_m=long_max,
        )

    def _parse_pozos_tipo_workbook(self, file_path: Path) -> List[TypeWellCurveEntity]:
        wb = openpyxl.load_workbook(str(file_path), data_only=True, read_only=True)
        curves: List[TypeWellCurveEntity] = []
        try:
            for sheet_name in wb.sheetnames:
                if not self._is_pozos_tipo_sheet(sheet_name):
                    continue
                ws = wb[sheet_name]
                grid = list(ws.iter_rows(values_only=True))
                if not grid:
                    continue

                params_map = self._extract_p_tipo_params_from_grid(grid)

                # Detectar formato Listas_Pozos xMov basándose en el nombre de la hoja
                # (ej: "Listas_Pozos x Mov", "Listas Pozos SEC", etc.)
                hoja_nombre = str(sheet_name).lower()
                es_listas_pozos = (
                    "listas_pozos" in hoja_nombre
                    or "listas pozos" in hoja_nombre
                )

                if es_listas_pozos:
                    # Formato Listas_Pozos xMov: los nombres de curva están en la fila 0,
                    # columnas 0-5, y los datos en filas subsiguientes también en columnas 0-5.
                    # No hay parámetros ARPS, usamos incr_p50_p90 = 0.0
                    # Usamos el índice de fila como período (no hay datos de mes explícitos)
                    for r_idx, row in enumerate(grid):
                        if r_idx == 0:
                            continue  # Saltar fila de encabezado
                        if len(row) < 2:
                            continue
                        # Nombre de curva: usar la columna 0 compactada
                        umr_val = self._compact_token(row[0]) if len(row) > 0 else ""
                        if not umr_val:
                            continue

                        # Determinar el identificador de curva
                        c_name = umr_val[:20]  # Limitar longitud

                        # Extraer valores de gas y aceite de las columnas disponibles
                        # Columna 4 típicamente es fluido (PD, PRO_PPER_PD)
                        # Columnas 0-3 pueden tener valores numéricos o identificadores
                        g_val = _to_float_or_none(row[2]) if len(row) > 2 and row[2] is not None else None
                        o_val = _to_float_or_none(row[3]) if len(row) > 3 and row[3] is not None else None

                        # Si no hay valores en columnas 2-3, intentar columnas 0-1
                        if g_val is None and o_val is None:
                            g_val = _to_float_or_none(row[0]) if len(row) > 0 and row[0] is not None else None
                            o_val = _to_float_or_none(row[1]) if len(row) > 1 and row[1] is not None else None

                        # Período: usar el número de fila (1-indexado) si no hay datos de mes
                        per_num = r_idx  # usamos el índice de fila como período

                        # Crear punto mensual
                        pt = TypeWellMonthlyPoint(
                            periodo=per_num,
                            oil_m3_d=float(o_val or 0.0),
                            gas_km3_d=float(g_val or 0.0),
                        )

                        # Buscar si ya existe esta curva
                        existing_idx = None
                        for i, existing in enumerate(curves):
                            if existing.p_tipo == c_name and existing.archivo == file_path.name:
                                existing_idx = i
                                break

                        if existing_idx is not None:
                            # Agregar punto a la curva existente
                            curves[existing_idx].points.append(pt)
                        else:
                            # Crear nueva curva con incr_p50_p90 = 0.0
                            curves.append(
                                TypeWellCurveEntity(
                                    archivo=file_path.name,
                                    p_tipo=c_name,
                                    incr_p50_p90=0.0,
                                    factor_fasb_bdp=None,
                                    factor_ngl_bdp=None,
                                    factor_gasol_bdp=None,
                                    arps_params=None,
                                    points=[pt],
                                    nombre_archivo=file_path.name,
                                )
                            )
                    return curves

                # Formato original: cabecera PTIPO
                mes_col = 8        # Columna I
                first_gas_col = 9  # Columna J
                n_cols = max((len(r) for r in grid[:30]), default=0)
                if n_cols <= first_gas_col:
                    continue

                for gas_col in range(first_gas_col, n_cols, 2):
                    oil_col = gas_col + 1
                    points: List[TypeWellMonthlyPoint] = []
                    data_start_row: Optional[int] = None

                    for r_idx, row in enumerate(grid):
                        if mes_col >= len(row):
                            continue
                        per_num = _to_int_or_none(row[mes_col])
                        if per_num is None or per_num <= 0:
                            continue
                        g_val = _to_float_or_none(row[gas_col]) if gas_col < len(row) else None
                        o_val = _to_float_or_none(row[oil_col]) if oil_col < len(row) else None
                        if g_val is None and o_val is None:
                            continue
                        if data_start_row is None:
                            data_start_row = r_idx
                        points.append(
                            TypeWellMonthlyPoint(
                                periodo=per_num,
                                oil_m3_d=float(o_val or 0.0),
                                gas_km3_d=float(g_val or 0.0),
                            )
                        )

                    if not points or data_start_row is None:
                        continue

                    c_name = self._find_curve_name(grid, gas_col, oil_col, data_start_row)
                    p_info = params_map.get(normalize_key(c_name), {})
                    arps = self._extract_arps_header_for_pair(grid, gas_col, oil_col, data_start_row)
                    curves.append(
                        TypeWellCurveEntity(
                            archivo=file_path.name,
                            p_tipo=c_name,
                            incr_p50_p90=float(p_info.get("incr") or 0.0),
                            factor_fasb_bdp=p_info.get("fasb"),
                            factor_ngl_bdp=p_info.get("ngl"),
                            factor_gasol_bdp=p_info.get("gasol"),
                            arps_params=arps,
                            points=points,
                            nombre_archivo=file_path.name,
                        )
                    )
            return curves
        finally:
            wb.close()

    def load_type_well_curves(self, folder_path: Path) -> List[TypeWellCurveEntity]:
        def _load() -> List[TypeWellCurveEntity]:
            p = Path(folder_path)
            search_dirs = [p]
            if p.is_dir():
                inv_sibling = p.parent / "01-Inventarios"
                if inv_sibling.exists() and inv_sibling != p:
                    search_dirs.insert(0, inv_sibling)
                if (p / "SEC").exists():
                    search_dirs.append(p / "SEC")

            all_curves: List[TypeWellCurveEntity] = []
            for d in search_dirs:
                files = _valid_excel_files_in(d, (".xlsx", ".xlsm"))
                for f in files:
                    try:
                        all_curves.extend(self._parse_pozos_tipo_workbook(f))
                    except Exception:
                        continue
                if all_curves:
                    break
            return all_curves

        return self._cache.get_or_load(folder_path, _load, extra_key="pozos_tipo_real")

    def load_technical_volumes(self, folder_path: Path, marco: str) -> List[TechnicalVolumeRecord]:
        """Lee la hoja Salida_Inventario buscando 'UMR ID' en las primeras 40 filas."""
        from src.infrastructure.loaders.technical_volumes_parser import parse_technical_volumes_in_dir

        marco_norm = (marco or "SEC").strip().upper()
        target_dir = folder_path / marco_norm if (folder_path / marco_norm).exists() else folder_path
        return self._cache.get_or_load(
            target_dir,
            lambda: parse_technical_volumes_in_dir(target_dir, marco_norm, self._compact_token),
            extra_key=f"tecnicos_real_{marco_norm}",
        )
