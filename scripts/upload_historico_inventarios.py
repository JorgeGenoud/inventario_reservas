#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Script para subir todos los archivos históricos de inventarios a la BD.
Organiza por año y trimestre según la estructura de carpetas HISTORICO.
"""

import sys
import time
from pathlib import Path

# Asegurar que el backend está en el path
BACKEND_SRC = Path(__file__).resolve().parents[1] / "backend" / "src"
BACKEND_ROOT = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(BACKEND_ROOT))
sys.path.insert(0, str(BACKEND_SRC))

from src.application.use_cases.load_inventory import _process_uploaded_excel_high_perf
from src.application.use_cases.masters_pipeline import DataFoldersConfig


def extract_year_quarter_from_path(file_path: Path, hist_root: Path) -> tuple[int, str] | None:
    """
    Extrae año y trimestre de la ruta relativa al HISTORICO.
    Estructura esperada: HISTORICO/2025/Q4-2025/archivo.xlsm
    """
    try:
        rel = file_path.relative_to(hist_root)
        parts = rel.parts
        if len(parts) >= 2:
            year_str = parts[0]
            quarter_folder = parts[1]  # ej: "Q4-2025", "Q1-2026", "Q3-2026"

            year = int(year_str)

            # Parsear trimestre de la carpeta: Q1, Q2, Q3, Q4
            quarter_code = quarter_folder.split("-")[0].upper()  # "Q4-2025" -> "Q4"

            if quarter_code in ("Q1", "Q2", "Q3", "Q4"):
                return year, quarter_code
    except (ValueError, IndexError):
        pass
    return None


def main():
    # Configurar rutas
    folders = DataFoldersConfig()
    hist_root = folders.inventarios_dir / "HISTORICO"

    if not hist_root.exists():
        print(f"❌ No existe la carpeta HISTORICO: {hist_root}")
        return 1

    # Buscar todos los .xlsm en HISTORICO
    xlsm_files = list(hist_root.rglob("*.xlsm"))
    xlsm_files = [f for f in xlsm_files if not f.name.startswith("~$")]  # ignorar temporales de Excel

    print(f"[INFO] Carpeta HISTORICO: {hist_root}")
    print(f"[INFO] Archivos .xlsm encontrados: {len(xlsm_files)}")
    print("-" * 80)

    # Agrupar por año/trimestre para mostrar resumen
    by_year_quarter: dict[tuple[int, str], list[Path]] = {}
    for f in xlsm_files:
        yq = extract_year_quarter_from_path(f, hist_root)
        if yq:
            by_year_quarter.setdefault(yq, []).append(f)
        else:
            print(f"[WARN] No se pudo determinar año/trimestre para: {f.relative_to(hist_root)}")

    # Mostrar plan de carga
    print("\n[INFO] PLAN DE CARGA:")
    for (year, quarter), files in sorted(by_year_quarter.items()):
        print(f"  {year} {quarter}: {len(files)} archivos")
    print("-" * 80)

    # Auto-confirmar para ejecución desatendida
    print("[INFO] Iniciando carga automática...")

    # Procesar cada archivo
    results = []
    total_start = time.perf_counter()

    for (year, quarter), files in sorted(by_year_quarter.items()):
        print(f"\n[INFO] Procesando {year} {quarter} ({len(files)} archivos)...")
        for i, file_path in enumerate(files, 1):
            rel_path = file_path.relative_to(hist_root)
            print(f"  [{i}/{len(files)}] {rel_path}")

            try:
                result = _process_uploaded_excel_high_perf(
                    tmp_path=file_path,
                    original_filename=file_path.name,
                    ejercicio_anio=year,
                    quarter_code=quarter,
                    marco_code="AMBOS",
                    revision_label=f"HISTORICO_{year}_{quarter}_{file_path.stem}"[:50],
                    created_by="historico_loader",
                    require_db_persistence=True,
                )
                status = "[OK]" if result["db_status"].startswith("persisted") else "[WARN]"
                print(f"      {status} release_id={result['release_id']}, wells={result['wells_count']}, "
                      f"db_records={result['db_records']}, {result['elapsed_ms']}ms")
                results.append({"file": str(rel_path), "year": year, "quarter": quarter, **result})

            except Exception as e:
                print(f"      [ERROR] {e}")
                results.append({"file": str(rel_path), "year": year, "quarter": quarter, "error": str(e)})

    total_elapsed = round((time.perf_counter() - total_start) * 1000, 2)

    # Resumen final
    print("\n" + "=" * 80)
    print("[INFO] RESUMEN FINAL")
    print("=" * 80)
    ok = sum(1 for r in results if "error" not in r)
    err = sum(1 for r in results if "error" in r)
    total_wells = sum(r.get("wells_count", 0) for r in results if "error" not in r)
    total_db = sum(r.get("db_records", 0) for r in results if "error" not in r)

    print(f"Archivos procesados: {len(results)}")
    print(f"  [OK] Exitosos: {ok}")
    print(f"  [ERROR] Errores: {err}")
    print(f"  Total wells leidos: {total_wells}")
    print(f"  Total registros en BD: {total_db}")
    print(f"  Tiempo total: {total_elapsed} ms")

    if err > 0:
        print("\n[ERROR] ERRORES:")
        for r in results:
            if "error" in r:
                print(f"  - {r['file']}: {r['error']}")

    return 0 if err == 0 else 1


if __name__ == "__main__":
    sys.exit(main())