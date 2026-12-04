# ADR-003 — Caché multinivel: L1 RAM + L2 Apache Parquet (zstd) con firma SHA-256

- **Binds:** `UC-01`, `UC-02`, `UC-03`, `UC-04`, `UC-05`, `UC-06`, `UC-07`, `UC-08`, `UC-13` (todos los casos de uso que leen archivos locales)
- **Prevents:** releer archivos Excel de 140+ archivos de inventario, 146 archivos de Agrupa Pozos, 10 archivos RES-REC, 11 archivos KMZ en cada petición; inconsistencia entre sessión y disco; lecturas redundantes que degradan la performance del tablero
- **Rule:** Todo adaptador de lectura de archivos debe estar decorado con `FileSignatureCacheDecorator` (L1 RAM) y, para DataFrames grandes, `PolarsParquetCacheDecorator` (L1 RAM + L2 `.parquet` con `compression="zstd"`). La firma de invalidación es `SHA-256(path, st_size, st_mtime_ns)` — **no** el hash del contenido, para evitar lectura completa del archivo. La caché se invalida automáticamente cuando la firma cambia. La caché L2 se persiste en `{MAPEO_CACHE_DIR}/parquet/` con nombre `{sha256_firma}.parquet`.
- **Status:** [ADOPTED] — verificado en `backend/src/infrastructure/loaders/polars_excel_adapters.py`

## Alternativas Consideradas

1. **Solo caché en RAM (L1):** Rápida pero pierde datos al reiniciar el backend. Cada arranque requiere releer todos los archivos.
2. **Solo caché en disco (`.pkl`):** Persistente pero lenta deserialización de pickle y riesgo de incompatibilidad de versiones.
3. **Caché distribuida (Redis):** Complejidad innecesaria para un sistema de usuario único en desarrollo local. Se deja como `Deferred` para cuando haya multi-usuario.

## Consecuencias

- **Pro:** Lecturas subsiguientes del mismo archivo son O(1) en RAM o deserialización binaria columnar (Parquet/zstd). Invalidación automática y segura ante cambios de archivo. Sin acoplar lógica de caché a los parsers.
- **Con:** Consumo de RAM y disco. Primera carga siempre lenta. Requiere manejo de permisos de escritura en `{MAPEO_CACHE_DIR}`.
- **Adopción:** Implementada en `FastExcelPolarsReaderStrategy` + `PolarsParquetCacheDecorator`. Verificada en benchmarks de `performance_excel_report.md`.
