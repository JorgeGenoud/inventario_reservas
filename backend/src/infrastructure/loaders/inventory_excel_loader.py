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


class ExcelInventoryLoaderAdapter:
    """Implementa IInventoryWorkbookLoaderPort siguiendo las 7 etapas de inventario_loader.py."""

    MULTI_SHEET_NAME = "Inventario-Crono"
    LEGACY_SHEET_NAME = "DATOS"
    INICIO_SHEET_NAME = "Inicio"
    ESCALA_GROSOR_BASE = [2.2, 2.8, 3.4, 4.0, 4.6, 5.2, 5.8, 6.4]

    def __init__(self, cache: Optional[FileSignatureCacheDecorator] = None) -> None:
        self._cache = cache or FileSignatureCacheDecorator()

    @staticmethod
    def _extract_ejercicio(excel_path: Path) -> Optional[str]:
        match = re.search(r"(Q.*)$", excel_path.stem, flags=re.IGNORECASE)
        return match.group(1).strip() if match else None

    def _read_inicio_metadata(self, wb: openpyxl.Workbook, excel_path: Path) -> WorkbookInicioMetadata:
        area = fluido = trimestre = umr_id = adr = fin_concesion = None
        if self.INICIO_SHEET_NAME in wb.sheetnames:
            ws = wb[self.INICIO_SHEET_NAME]
            rows = list(ws.iter_rows(min_row=1, max_row=4, min_col=2, max_col=4, values_only=True))
            if len(rows) >= 1:
                area = _to_clean_str(rows[0][0])            # B1
            if len(rows) >= 2:
                fluido = _to_clean_str(rows[1][0])          # B2
            if len(rows) >= 3:
                trimestre = _to_clean_str(rows[2][0])       # B3
            if len(rows) >= 4 and len(rows[3]) >= 3:
                umr_id = _to_clean_str(rows[3][2])          # D4

            # Lookup en columnas V (22), X (24), Y (25) (1-based en openpyxl)
            if area:
                for r in ws.iter_rows(min_row=1, max_row=120, min_col=22, max_col=25, values_only=True):
                    col_v, _col_w, col_x, col_y = r[0], r[1], r[2], r[3]
                    if _to_clean_str(col_x) == area:
                        adr = _to_clean_str(col_v)
                        dt_fin = _to_date_or_none(col_y)
                        fin_concesion = dt_fin.isoformat() if dt_fin else _to_clean_str(col_y)
                        break

        return WorkbookInicioMetadata(
            source_file=excel_path.name,
            area=area,
            fluido_principal=fluido,
            trimestre=trimestre,
            umr_id=umr_id,
            adr=adr,
            fin_concesion=fin_concesion,
            ejercicio=self._extract_ejercicio(excel_path),
        )

    def _parse_single_workbook(self, excel_path: Path) -> List[InventoryWellEntity]:
        wb = openpyxl.load_workbook(str(excel_path), data_only=True, read_only=True)
        try:
            meta = self._read_inicio_metadata(wb, excel_path)
            if self.MULTI_SHEET_NAME in wb.sheetnames:
                ws = wb[self.MULTI_SHEET_NAME]
                min_row = 2  # Fila 2 en Excel
            elif self.LEGACY_SHEET_NAME in wb.sheetnames:
                ws = wb[self.LEGACY_SHEET_NAME]
                min_row = 1
            else:
                return []

            rows_iter = ws.iter_rows(min_row=min_row, values_only=True)
            header_row = next(rows_iter, None)
            if not header_row:
                return []

            col_map: Dict[str, int] = {
                str(col_name).strip(): idx
                for idx, col_name in enumerate(header_row)
                if col_name is not None and str(col_name).strip() != ""
            }

            def get_val(row_tuple: Tuple[Any, ...], name: str) -> Any:
                idx = col_map.get(name)
                return row_tuple[idx] if (idx is not None and idx < len(row_tuple)) else None

            wells: List[InventoryWellEntity] = []
            for row in rows_iter:
                pozo_dbu = _to_clean_str(get_val(row, "Pozo DBU"))
                if not pozo_dbu:
                    continue

                bx = _to_float_or_none(get_val(row, "Coord_E-O_Boca"))
                by = _to_float_or_none(get_val(row, "Coord_N-S_Boca"))
                lx = _to_float_or_none(get_val(row, "Coord_E-O_LP"))
                ly = _to_float_or_none(get_val(row, "Coord_N-S_LP"))
                ex = _to_float_or_none(get_val(row, "Coord_E-O_EP"))
                ey = _to_float_or_none(get_val(row, "Coord_N-S_EP"))

                # Etapa 3: dropna estricto sobre Pozo DBU + las 6 coordenadas (jamás inventar coordenadas)
                if None in (bx, by, lx, ly, ex, ey):
                    continue

                traj = WellTrajectory(
                    boca_x=float(bx), boca_y=float(by),
                    lp_x=float(lx), lp_y=float(ly),
                    ep_x=float(ex), ep_y=float(ey),
                )
                if not traj.is_valid():
                    continue

                pem_dt = _to_date_or_none(get_val(row, "PEM"))
                anio = _to_int_or_none(get_val(row, "Año"))
                if anio is None and pem_dt is not None:
                    anio = pem_dt.year

                nivel_orig = _to_clean_str(get_val(row, "Nivel"))
                nivel_unif = unify_nivel_value(nivel_orig)

                wells.append(
                    InventoryWellEntity(
                        pozo_dbu=pozo_dbu,
                        trajectory=traj,
                        pad=_to_clean_str(get_val(row, "Pad")),
                        nivel_original=nivel_orig,
                        nivel=nivel_unif,
                        zona=_to_clean_str(get_val(row, "Zona")),
                        cat_sec_previa=_to_clean_str(get_val(row, "CatRes_Previa")),
                        cat_sec_nueva=_to_clean_str(get_val(row, "CatRes_Nueva")),
                        cat_prms_previa=_to_clean_str(get_val(row, "CatRes_PRMS_Previa")),
                        cat_prms_nueva=_to_clean_str(get_val(row, "CatRes_PRMS_Nueva")),
                        anio=anio,
                        pem=pem_dt.isoformat() if pem_dt else None,
                        long_m=_to_float_or_none(get_val(row, "Long")),
                        p_tipo=_to_clean_str(get_val(row, "P Tipo")) or _to_clean_str(get_val(row, "Pozo Tipo")),
                        area=_to_clean_str(get_val(row, "Area")) or meta.area,
                        umr_id=_to_clean_str(get_val(row, "UMR ID")) or meta.umr_id,
                        ejercicio=_to_clean_str(get_val(row, "Ejercicio")) or meta.ejercicio,
                        fluido_principal=_to_clean_str(get_val(row, "Fluido Principal")) or meta.fluido_principal,
                        trimestre=_to_clean_str(get_val(row, "Trimestre")) or meta.trimestre,
                        archivo_origen=meta.source_file,
                        adr=_to_clean_str(get_val(row, "AdR")) or meta.adr,
                        fin_concesion=_to_clean_str(get_val(row, "Fin de Concesión")) or meta.fin_concesion,
                    )
                )

            # Etapa 4: Asignar Grosor estratigráfico por archivo
            unique_niveles = sorted({w.nivel for w in wells if w.nivel})
            grosor_map: Dict[str, float] = {}
            for i, niv in enumerate(unique_niveles):
                grosor_map[niv] = (
                    self.ESCALA_GROSOR_BASE[i]
                    if i < len(self.ESCALA_GROSOR_BASE)
                    else self.ESCALA_GROSOR_BASE[-1] + 0.5 * (i - len(self.ESCALA_GROSOR_BASE) + 1)
                )
            for w in wells:
                w.grosor = grosor_map.get(w.nivel or "", 2.8)

            return wells
        finally:
            wb.close()

    def load_from_path(self, folder_or_file: Path) -> List[InventoryWellEntity]:
        def _load() -> List[InventoryWellEntity]:
            files = _valid_excel_files_in(folder_or_file, (".xlsx", ".xlsm"))
            all_wells: List[InventoryWellEntity] = []
            for f in files:
                try:
                    all_wells.extend(self._parse_single_workbook(f))
                except Exception:
                    continue
            return all_wells

        return self._cache.get_or_load(folder_or_file, _load, extra_key="inventory")
