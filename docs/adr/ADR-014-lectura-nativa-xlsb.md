# ADR-014 — Lectura Nativa de Excel Binario `.xlsb` con `pyxlsb` (RES-REC)

- **Binds:** `ExcelResRecLoaderAdapter`, `UC-06`, `masters_pipeline.py`
- **Prevents:** fallos de lectura en archivos `.xlsb` de 6.009 registros; dependencia de Excel instalado o LibreOffice para conversión; pérdida de datos por conversión intermedia
- **Rule:** El adaptador `ExcelResRecLoaderAdapter` debe **leer nativamente archivos `.xlsb`** usando **`pyxlsb`** (wheel local `packages/pyxlsb-1.0.10-py2.py3-none-any.whl` si no está en PyPI). No se permite convertir a `.xlsx` previamente. La lectura detecta automáticamente la hoja `Reservas y Recursos` (búsqueda flexible en primeras 25 filas priorizando columna exacta `UMR ID` sobre `UMR`) y extrae los 27 volúmenes por categoría y fluido (Gross/Net, Métrico/Imperial/BOE, `Liquido Gas = L/G`).
- **Status:** [ADOPTED] — verificado en `backend/src/infrastructure/loaders/masters_filesystem_adapters.py` (`ExcelResRecLoaderAdapter`)

## Métricas Verificadas

- Archivo: `SEC_YPF_2026_Q3_Reservas y Recursos por UMR_20261016_1000.xlsb`
- Registros leídos: **6.009**
- Tiempo de lectura + parseo: <500 ms (incluido en benchmark UC-06)

## Alternativas Consideradas

1. **`openpyxl` + conversión previa:** Requiere Excel/LibreOffice instalado. Frágil en CI/CD.
2. **`pandas.read_excel(engine="pyxlsb")`:** Pandas usa pyxlsb internamente pero añade overhead de conversión a DataFrame pandas. Polars nativo es más rápido.
3. **`pyxlsb` directo + Polars:** Lectura binaria nativa → `pl.DataFrame` → vectorizado. Máxima performance, sin dependencias externas.

## Consecuencias

- **Pro:** Lectura fiable de `.xlsb` en cualquier entorno (Linux, Docker, CI). Sin conversión intermedia. Performance nativa.
- **Con:** `pyxlsb` no siempre en PyPI (wheel local incluido). API de `pyxlsb` más bajo nivel que `openpyxl`.
- **Adopción:** 100% implementado. UC-06 procesa 6.009 registros `.xlsb` nativos.
