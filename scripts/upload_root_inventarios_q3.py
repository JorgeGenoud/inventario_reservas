#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Script para subir todos los archivos Excel en la raíz de 01-Inventarios
como Q3 2026 ACTUAL (excluyendo carpeta HISTORICO).
"""

import sys
import time
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1] / "backend"
BACKEND_SRC = BACKEND_ROOT / "src"
sys.path.insert(0, str(BACKEND_ROOT))
sys.path.insert(0, str(BACKEND_SRC))

from src.application.use_cases.load_inventory import _process_uploaded_excel_high_perf
from src.application.use_cases.masters_pipeline import DataFoldersConfig


def main():
    folders = DataFoldersConfig()
    root_dir = folders.inventarios_dir

    # Buscar .xlsm en la raíz (NO en HISTORICO)
    all_xlsm = list(root_dir.glob("*.xlsm"))
    xlsm_files = [f for f in all_xlsm if not f.name.startswith("~$")]

    print(f"[INFO] Carpeta raíz: {root_dir}")
    print(f"[INFO] Archivos .xlsm en raíz (excluyendo HISTORICO): {len(xlsm_files)}")
    print("-" * 80)

    # Mostrar lista
    for i, f in enumerate(xlsm_files, 1):
        print(f"  {i:3d}. {f.name}")

    print("-" * 80)

    # Auto-confirmar
    print("[INFO] Iniciando carga como 2026 Q3 ACTUAL...")

    results = []
    total_start = time.perf_counter()

    for i, file_path in enumerate(xlsm_files, 1):
        print(f"\n[{i}/{len(xlsm_files)}] {file_path.name}")

        try:
            result = _process_uploaded_excel_high_perf(
                tmp_path=file_path,
                original_filename=file_path.name,
                ejercicio_anio=2026,
                quarter_code="Q3",
                marco_code="AMBOS",
                revision_label=f"ROOT_Q3_2026_{file_path.stem}"[:50],
                created_by="root_loader_q3",
                require_db_persistence=True,
            )
            status = "[OK]" if result["db_status"].startswith("persisted") else "[WARN]"
            print(f"      {status} release_id={result['release_id']}, wells={result['wells_count']}, "
                  f"db_records={result['db_records']}, {result['elapsed_ms']}ms")
            results.append({"file": file_path.name, **result})

        except Exception as e:
            print(f"      [ERROR] {e}")
            results.append({"file": file_path.name, "error": str(e)})

    total_elapsed = round((time.perf_counter() - total_start) * 1000, 2)

    # Resumen final
    print("\n" + "=" * 80)
    print("[INFO] RESUMEN FINAL - CARGA RAÍZ Q3 2026 ACTUAL")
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