# ADR-010 — Pipeline de Datos 7 Etapas con Trazabilidad Completa (Archivo → Maestro Unificado)

- **Binds:** `load_inventory.py`, `masters_pipeline.py`, `inventory_data.py`, `join_engines.py`, `polars_vector_engines.py`
- **Prevents:** pérdida de trazabilidad entre archivo origen y pozo consolidado; reprocesamiento completo al cambiar un solo archivo; inconsistencia entre esquemas Moderno (`Inventario-Crono`) y Legado (`DATOS`)
- **Rule:** Cada archivo de inventario atraviesa **7 etapas secuenciales e inmutables** antes de consolidarse en el maestro unificado:
  1. **Detección de esquema y hojas** — `_list_excel_files()`, `_has_sheet()` detecta `Inventario-Crono` (header fila 2) vs `DATOS` (A:R pozos, T:U polígono).
  2. **Extracción de metadatos hoja `Inicio`** — `_get_workbook_info()` lee `B1=Area`, `B2=Fluido Principal`, `B3=Trimestre`, `D4=UMR ID`, busca `Area` en Col `X` → `Col V=AdR`, `Col Y=Fin Concesión`.
  3. **Normalización y sanitización geométrica** — `_normalize_dataframe()` garantiza 13 cols obligatorias + 12 opcionales, `fillna` con metadatos, `pd.to_numeric` coordenadas + `Año`, `PEM` → `datetime`, `Año = PEM.dt.year`, `dropna(Pozo DBU + 6 coords)`.
  4. **Cálculo de Grosor y Banderas** — `_compute_grosor()` escala base `[2.2..6.4]` por nivel ordenado; `CambioFlag = Previa != Nueva`, `CambioDetalle = "Previa > Nueva"`.
  5. **Consolidación multi-archivo** — `pd.concat(frames)` → `wells_df` maestro primario. Caché `.pkl` firmada por `(path, st_size, st_mtime_ns)`.
  6. **Unificación de Niveles y Vista Activa** — `build_view_dataframe()` + `_unify_nivel_column()` traduce `Nivel_Original` → `Nivel_Valido` vía `t_Nivel`, define `Categoria_Activa`, `GrupoColor`, `TextoEtiqueta` según Selector 2×2.
  7. **Enriquecimiento Pivot, Filtrado, Exclusión UPS, KPIs** — `_attach_hub_adr_to_inventory()` (Chain of Responsibility 3 niveles), `apply_inventory_filters()`, `_exclude_ups_from_mapeo()`, KPIs con **mediana de `Long` por `Pozo DBU` único** antes de promedio general.

  Cada etapa produce un artefacto inmutable; el pipeline se ejecuta en `run_in_threadpool` para no bloquear el event loop.
- **Status:** [ADOPTED] — verificado en `backend/src/loaders/inventario_loader.py`, `backend/src/application/use_cases/load_inventory.py`, `backend/src/application/use_cases/masters_pipeline.py`

## Consecuencias

- **Pro:** Trazabilidad completa archivo→pozo. Reprocesamiento incremental por archivo. Separación limpia de lógica de negocio (dominio) e I/O (infraestructura).
- **Con:** 7 pasos requieren mantenimiento de contratos entre etapas. Primera carga siempre lenta.
- **Adopción:** 100% implementado. Pipeline expuesto como `POST /api/v1/load-inventory` (UC-UPLOAD) y `POST /api/v1/masters/inventory/enriched` (UC-03).
