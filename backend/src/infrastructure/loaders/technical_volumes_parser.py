"""Parser de volúmenes técnicos (hoja Salida_Inventario) para Agrupa Pozos."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Callable, List, Optional, Tuple

import openpyxl

from src.domain.entities.masters import TechnicalVolumeRecord
from src.infrastructure.loaders.file_signature_cache import (
    _to_clean_str,
    _to_float_or_none,
    _to_int_or_none,
    _valid_excel_files_in,
)


def _parse_fecha_ym(val: Any) -> Tuple[Optional[str], int]:
    if val is None or val == "":
        return None, 0
    if isinstance(val, (datetime, date)):
        return f"{val.year:04d}-{val.month:02d}", val.year
    if isinstance(val, (int, float)) and not isinstance(val, bool) and val > 10000:
        try:
            dt = date(1899, 12, 30) + timedelta(days=int(float(val)))
            return f"{dt.year:04d}-{dt.month:02d}", dt.year
        except Exception:
            pass
    s = str(val).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%Y-%m", "%m/%Y", "%Y/%m/%d"):
        try:
            dt = datetime.strptime(s[:10], fmt)
            return f"{dt.year:04d}-{dt.month:02d}", dt.year
        except Exception:
            continue
    return None, 0


def _col_float(row: Tuple[Any, ...], idx: Optional[int]) -> float:
    if idx is None or idx >= len(row):
        return 0.0
    return _to_float_or_none(row[idx]) or 0.0


def parse_technical_volumes_in_dir(
    target_dir: Path,
    marco_norm: str,
    compact_token: Callable[[Any], str],
) -> List[TechnicalVolumeRecord]:
    """Lee la hoja Salida_Inventario buscando 'UMR ID' en las primeras 40 filas."""
    files = _valid_excel_files_in(target_dir, (".xlsx", ".xlsm"))
    records: List[TechnicalVolumeRecord] = []
    for f in files:
        try:
            wb = openpyxl.load_workbook(str(f), data_only=True, read_only=True)
            try:
                sheet = next(
                    (s for s in wb.sheetnames if compact_token(s) == "SALIDAINVENTARIO"),
                    None,
                )
                if not sheet:
                    continue
                ws = wb[sheet]
                rows_iter = ws.iter_rows(values_only=True)
                header: Optional[Tuple[Any, ...]] = None
                for _ in range(40):
                    cand = next(rows_iter, None)
                    if cand is None:
                        break
                    if any(compact_token(c) == "UMRID" for c in cand if c is not None):
                        header = cand
                        break
                if not header:
                    continue

                col_tokens = [compact_token(c) for c in header]

                def _find_col(*predicates) -> Optional[int]:
                    for pred in predicates:
                        idx = next((i for i, t in enumerate(col_tokens) if pred(t)), None)
                        if idx is not None:
                            return idx
                    return None

                idx_umr = _find_col(lambda t: t == "UMRID")
                idx_doc = _find_col(lambda t: t == "DOCUMENTO", lambda t: "DOCUMENTO" in t)
                idx_cat = _find_col(
                    lambda t: t in ("CATACTUAL", "CATEGORIAACTUAL"),
                    lambda t: "CAT" in t,
                )
                idx_fecha = _find_col(lambda t: t == "FECHA", lambda t: "FECHA" in t)
                idx_anio = _find_col(lambda t: t in ("ANO", "ANIO", "YEAR"))
                idx_prim = _find_col(
                    lambda t: t.startswith("PRIMARIA"),
                    lambda t: "OIL" in t or "PETR" in t,
                )
                idx_cond = _find_col(lambda t: t.startswith("CONDENSADO"))
                idx_ngl = _find_col(lambda t: t == "NGL" or t.startswith("NGL"))
                idx_gaso = _find_col(lambda t: t.startswith("GASOLINA"))
                idx_gas_libre = _find_col(lambda t: t.startswith("GASLIBRE"))
                idx_gas_dis = _find_col(lambda t: t.startswith("GASDISUELTO"))
                idx_gas_gen = _find_col(lambda t: "GAS" in t)

                if idx_umr is None:
                    continue

                for r in rows_iter:
                    if idx_umr >= len(r):
                        continue
                    umr_val = _to_clean_str(r[idx_umr])
                    if not umr_val:
                        continue

                    fecha_ym, parsed_anio = (
                        _parse_fecha_ym(r[idx_fecha])
                        if (idx_fecha is not None and idx_fecha < len(r))
                        else (None, 0)
                    )
                    anio_val = parsed_anio or (
                        (_to_int_or_none(r[idx_anio]) if (idx_anio is not None and idx_anio < len(r)) else None) or 0
                    )
                    prim = _col_float(r, idx_prim)
                    cond = _col_float(r, idx_cond)
                    ngl = _col_float(r, idx_ngl)
                    gaso = _col_float(r, idx_gaso)
                    gas_libre = _col_float(r, idx_gas_libre)
                    gas_dis = _col_float(r, idx_gas_dis)
                    if idx_gas_libre is None and idx_gas_dis is None and idx_gas_gen is not None:
                        gas_libre = _col_float(r, idx_gas_gen)

                    records.append(
                        TechnicalVolumeRecord(
                            marco=marco_norm,
                            archivo=f.name,
                            umr_id=umr_val,
                            categoria=(_to_clean_str(r[idx_cat]) if (idx_cat is not None and idx_cat < len(r)) else None) or "N/D",
                            anio=anio_val,
                            oil_m3_d=prim,
                            gas_km3_d=gas_libre + gas_dis,
                            documento=(_to_clean_str(r[idx_doc]) if (idx_doc is not None and idx_doc < len(r)) else None) or "",
                            fecha_ym=fecha_ym,
                            primaria_km3=prim,
                            condensado_km3=cond,
                            ngl_km3=ngl,
                            gasolina_km3=gaso,
                            gas_libre_mm3=gas_libre,
                            gas_disuelto_mm3=gas_dis,
                            nombre_archivo=f.name,
                        )
                    )
            finally:
                wb.close()
        except Exception:
            continue
    return records
