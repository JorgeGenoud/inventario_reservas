#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Script para subir todos los archivos históricos de Agrupa Pozos a la BD.
Organiza por año, trimestre y marco (SEC/PRMS) según la estructura de carpetas HISTORICO.

Carga dos dominios:
- POZOS_TIPO (curvas de declinación Arps)
- TECNICOS (volúmenes técnicos por UMR)
"""

import sys
import time
import hashlib
import openpyxl
from datetime import datetime, date, timedelta
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1] / "backend"
BACKEND_SRC = BACKEND_ROOT / "src"
sys.path.insert(0, str(BACKEND_ROOT))
sys.path.insert(0, str(BACKEND_SRC))

from src.infrastructure.persistence.mariadb_repositories import (
    MariaDbReleaseRepository,
    MariaDbTypeWellRepository,
    MariaDbTechnicalVolumeRepository,
)
from src.infrastructure.loaders.masters_filesystem_adapters import (
    ExcelAgrupaPozosLoaderAdapter,
    FileSignatureCacheDecorator,
    _to_float_or_none,
    _to_int_or_none,
    _to_clean_str,
)
from src.domain.entities.masters import (
    current_calendar_year,
    TechnicalVolumeRecord,
    ArpsDeclineParameters,
)
from src.domain.services.join_engines import normalize_key


def extract_year_quarter_marco_from_path(file_path: Path, hist_root: Path):
    """
    Extrae año, trimestre y marco de la ruta relativa al HISTORICO.
    Estructura: HISTORICO/2025/Q4-2025/SEC/archivo.xlsm
    """
    try:
        rel = file_path.relative_to(hist_root)
        parts = rel.parts
        if len(parts) >= 3:
            year_str = parts[0]
            quarter_folder = parts[1]  # ej: "Q4-2025"
            marco = parts[2].upper()   # "SEC" o "PRMS"

            year = int(year_str)
            quarter_code = quarter_folder.split("-")[0].upper()  # "Q4-2025" -> "Q4"

            if quarter_code in ("Q1", "Q2", "Q3", "Q4") and marco in ("SEC", "PRMS"):
                return year, quarter_code, marco
    except (ValueError, IndexError):
        pass
    return None


def main():
    folders_root = Path("C:/proyectos/App_Mapeo_Inventario_Reservas")
    hist_root = folders_root / "02-Agrupa Pozos" / "HISTORICO"

    if not hist_root.exists():
        print(f"[ERROR] No existe la carpeta HISTORICO: {hist_root}")
        return 1

    # Buscar todos los .xlsm en HISTORICO
    all_xlsm = list(hist_root.rglob("*.xlsm"))
    xlsm_files = [f for f in all_xlsm if not f.name.startswith("~$")]

    print(f"[INFO] Carpeta HISTORICO: {hist_root}")
    print(f"[INFO] Archivos .xlsm encontrados: {len(xlsm_files)}")
    print("-" * 80)

    # Agrupar por año/trimestre/marco
    by_year_quarter_marco = {}
    for f in xlsm_files:
        yqm = extract_year_quarter_marco_from_path(f, hist_root)
        if yqm:
            by_year_quarter_marco.setdefault(yqm, []).append(f)
        else:
            print(f"[WARN] No se pudo determinar año/trimestre/marco para: {f.relative_to(hist_root)}")

    # Mostrar plan de carga
    print("\n[INFO] PLAN DE CARGA HISTORICO AGRUPA POZOS:")
    for (year, quarter, marco), files in sorted(by_year_quarter_marco.items()):
        print(f"  {year} {quarter} {marco}: {len(files)} archivos")
    print("-" * 80)

    # Auto-confirmar
    print("[INFO] Iniciando carga histórica...")

    # Inicializar adaptadores y repositorios
    cache = FileSignatureCacheDecorator()
    agrupa_loader = ExcelAgrupaPozosLoaderAdapter(cache)
    release_repo = MariaDbReleaseRepository()
    type_well_repo = MariaDbTypeWellRepository()
    tecnicos_repo = MariaDbTechnicalVolumeRepository()

    ref_year = current_calendar_year()

    results = []
    total_start = time.perf_counter()

    for (year, quarter, marco), files in sorted(by_year_quarter_marco.items()):
        print(f"\n[INFO] Procesando {year} {quarter} {marco} ({len(files)} archivos)...")

        # Cargar curvas de tipo pozo (POZOS_TIPO)
        all_curves = []
        for file_path in files:
            try:
                curves = agrupa_loader._parse_pozos_tipo_workbook(file_path)
                for c in curves:
                    c.archivo = file_path.name
                    c.nombre_archivo = file_path.name
                all_curves.extend(curves)
            except Exception as e:
                print(f"  [WARN] Error parseando {file_path.name} (Pozos Tipo): {e}")

        # Cargar volúmenes técnicos (TECNICOS)
        all_tecnicos = []
        for file_path in files:
            try:
                wb = openpyxl.load_workbook(str(file_path), data_only=True, read_only=True)
                try:
                    sheet = next(
                        (s for s in wb.sheetnames if agrupa_loader._compact_token(s) == "SALIDAINVENTARIO"),
                        None,
                    )
                    if sheet:
                        ws = wb[sheet]
                        rows_iter = ws.iter_rows(values_only=True)
                        header = None
                        for _ in range(40):
                            cand = next(rows_iter, None)
                            if cand is None:
                                break
                            if any(agrupa_loader._compact_token(c) == "UMRID" for c in cand if c is not None):
                                header = cand
                                break
                        if header:
                            col_tokens = [agrupa_loader._compact_token(c) for c in header]

                            def _find_col(*predicates):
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

                            if idx_umr is not None:
                                def _parse_fecha_ym(val):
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

                                def _col_float(row, idx):
                                    if idx is None or idx >= len(row):
                                        return 0.0
                                    return _to_float_or_none(row[idx]) or 0.0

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

                                    all_tecnicos.append(
                                        TechnicalVolumeRecord(
                                            marco=marco,
                                            archivo=file_path.name,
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
                                            nombre_archivo=file_path.name,
                                        )
                                    )
                finally:
                    wb.close()
            except Exception as e:
                print(f"  [WARN] Error parseando {file_path.name} (Tecnicos): {e}")

        # Persistir en BD
        try:
            from datetime import datetime as dt
            import hashlib

            # Crear hash combinado de todos los archivos
            combined_content = b""
            for f in files:
                with open(f, "rb") as fp:
                    combined_content += fp.read()
            file_sha = hashlib.sha256(combined_content).hexdigest()

            rev_label = f"HISTORICO_{year}_{quarter}_{marco}_{files[0].stem}"[:50]

            # Crear release POZOS_TIPO
            rel_tipo = release_repo.upsert_period_release(
                domain_code="POZOS_TIPO",
                marco_code=marco,
                ejercicio_anio=year,
                quarter_code=quarter,
                revision_label=rev_label,
                sha256_manifest=file_sha,
                created_by="historico_agrupa_loader",
                nombre_archivo=f"{len(files)} archivos",
            )

            # Crear release TECNICOS
            rel_tec = release_repo.upsert_period_release(
                domain_code="TECNICOS",
                marco_code=marco,
                ejercicio_anio=year,
                quarter_code=quarter,
                revision_label=rev_label,
                sha256_manifest=file_sha,
                created_by="historico_agrupa_loader",
                nombre_archivo=f"{len(files)} archivos",
            )

            # Guardar curvas
            if all_curves:
                type_well_repo.save_type_well_curves(
                    release_id=rel_tipo.release_id,
                    curves=all_curves,
                )

            # Guardar volúmenes técnicos
            if all_tecnicos:
                tecnicos_repo.save_technical_volumes(
                    release_id=rel_tec.release_id,
                    marco=marco,
                    records=all_tecnicos,
                )

            status = f"[OK] release_tipo={rel_tipo.release_id}({rel_tipo.status_code}), release_tec={rel_tec.release_id}({rel_tec.status_code}), curves={len(all_curves)}, tecnicos={len(all_tecnicos)}"
            print(f"  {status} {sum(f.stat().st_size for f in files) / 1e6:.1f}MB")

            results.append({
                "year": year, "quarter": quarter, "marco": marco,
                "files": len(files),
                "release_tipo_id": rel_tipo.release_id,
                "release_tipo_status": rel_tipo.status_code,
                "release_tec_id": rel_tec.release_id,
                "release_tec_status": rel_tec.status_code,
                "curves": len(all_curves),
                "tecnicos": len(all_tecnicos),
            })

        except Exception as e:
            print(f"  [ERROR] Persistiendo {year} {quarter} {marco}: {e}")
            results.append({"year": year, "quarter": quarter, "marco": marco, "error": str(e)})

    total_elapsed = round((time.perf_counter() - total_start) * 1000, 2)

    # Resumen final
    print("\n" + "=" * 80)
    print("[INFO] RESUMEN FINAL - HISTORICO AGRUPA POZOS")
    print("=" * 80)
    ok = sum(1 for r in results if "error" not in r)
    err = sum(1 for r in results if "error" in r)
    total_curves = sum(r.get("curves", 0) for r in results if "error" not in r)
    total_tecnicos = sum(r.get("tecnicos", 0) for r in results if "error" not in r)

    print(f"Grupos año/trimestre/marco procesados: {len(results)}")
    print(f"  [OK] Exitosos: {ok}")
    print(f"  [ERROR] Errores: {err}")
    print(f"  Total curvas (Pozos Tipo): {total_curves}")
    print(f"  Total registros (Tecnicos): {total_tecnicos}")
    print(f"  Tiempo total: {total_elapsed} ms")

    if err > 0:
        print("\n[ERROR] ERRORES:")
        for r in results:
            if "error" in r:
                print(f"  - {r['year']} {r['quarter']} {r['marco']}: {r['error']}")

    return 0 if err == 0 else 1


if __name__ == "__main__":
    sys.exit(main())