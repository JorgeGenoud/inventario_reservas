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


class ExcelAnnualPlanLoaderAdapter:
    """Implementa IAnnualPlanLoaderPort para 05-PA/DATOS PA.xlsx (hoja PA)."""

    def __init__(self, cache: Optional[FileSignatureCacheDecorator] = None) -> None:
        self._cache = cache or FileSignatureCacheDecorator()

    def load_annual_plan(self, pa_excel_path: Path) -> List[AnnualPlanWellEntity]:
        def _load() -> List[AnnualPlanWellEntity]:
            if not pa_excel_path.exists():
                return []
            wb = openpyxl.load_workbook(str(pa_excel_path), data_only=True, read_only=True)
            try:
                if "PA" not in wb.sheetnames:
                    return []
                ws = wb["PA"]
                rows = ws.iter_rows(values_only=True)
                header = next(rows, None)
                if not header:
                    return []
                col_map = {str(c).strip(): i for i, c in enumerate(header) if c is not None}
                required = ["POZO PA", "FECHA_PEM_PA", "UMR ID", "Pozo DBU"]
                if any(req not in col_map for req in required):
                    return []

                def get_c(r: Tuple[Any, ...], name: str) -> Any:
                    idx = col_map.get(name)
                    return r[idx] if (idx is not None and idx < len(r)) else None

                pa_wells: List[AnnualPlanWellEntity] = []
                for r in rows:
                    pozo_pa = _to_clean_str(get_c(r, "POZO PA")) or ""
                    pozo_dbu = _to_clean_str(get_c(r, "Pozo DBU")) or ""
                    umr_id = _to_clean_str(get_c(r, "UMR ID")) or ""
                    if not pozo_pa and not pozo_dbu:
                        continue

                    bx = _to_float_or_none(get_c(r, "Coord_E-O_Boca"))
                    by = _to_float_or_none(get_c(r, "Coord_N-S_Boca"))
                    lx = _to_float_or_none(get_c(r, "Coord_E-O_LP"))
                    ly = _to_float_or_none(get_c(r, "Coord_N-S_LP"))
                    ex = _to_float_or_none(get_c(r, "Coord_E-O_EP"))
                    ey = _to_float_or_none(get_c(r, "Coord_N-S_EP"))

                    pa_traj = (
                        WellTrajectory(float(bx), float(by), float(lx), float(ly), float(ex), float(ey))
                        if None not in (bx, by, lx, ly, ex, ey)
                        else None
                    )

                    pa_wells.append(
                        AnnualPlanWellEntity(
                            pozo_pa=pozo_pa,
                            pozo_dbu=pozo_dbu,
                            umr_id=umr_id,
                            fecha_pem_pa=_to_date_or_none(get_c(r, "FECHA_PEM_PA")),
                            pa_nivel=_to_clean_str(get_c(r, "Nivel")) or _to_clean_str(get_c(r, "NIVEL PA")) or "",
                            pa_area_reserva=_to_clean_str(get_c(r, "AREA DE RESERVA")) or "",
                            pa_coords=pa_traj,
                        )
                    )
                return pa_wells
            finally:
                wb.close()

        return self._cache.get_or_load(pa_excel_path, _load, extra_key="annual_plan")
