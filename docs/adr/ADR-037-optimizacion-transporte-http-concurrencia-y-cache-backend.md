# ADR-037 — Optimización de Transporte HTTP, Concurrencia y Caché Hexagonal en Backend

- **Estado:** `ACCEPTED / IMPLEMENTED` — Actualizado: `2026-12-04`
- **Relacionado con:** [ADR-001](ADR-001-arquitectura-hexagonal-ports-adapters.md),
  [ADR-002](ADR-002-motor-vectorial-polars.md),
  [ADR-003](ADR-003-cache-multinivel-parquet.md),
  [ADR-005](ADR-005-exportacion-streaming-excel.md),
  [ADR-027](ADR-027-persistencia-dual-dbms-mariadb-sqlserver.md)
- **Previene:** transferencia de varios MB de JSON sin comprimir, bloqueo del event loop de FastAPI por endpoints
  `async def` que ejecutan I/O síncrono, recálculo redundante de QA/QC y Plan Anual en cada filtro, consultas
  repetitivas de releases a BD antes de verificar caché, saturación de consola por `SQLAlchemy echo=True`,
  reproyección KMZ punto a punto y acoplamiento de caché o `openpyxl` en routers/dominio.

## Contexto

La auditoría integral del backend reveló cinco cuellos de botella dominantes:
1. `backend/main.py` carecía de `GZipMiddleware` y serialización JSON acelerada, sirviendo payloads masivos crudos.
2. Múltiples endpoints de lectura y exportación declarados `async def` ejecutaban consultas SQL, `dataclasses.asdict`
   (con `deepcopy` recursivo) o armado de `openpyxl.Workbook()` directamente en el event loop principal.
3. `POST /masters/inventory/enriched` recalculaba en cada petición las 7 reglas de QA/QC y el matching de Plan Anual,
   mientras `MastersDependencyContainer` consultaba `resolve_effective_releases` en BD antes de leer `_db_mem_cache`.
4. `backend/src/config/database.py` activaba `echo=True` automáticamente cuando `APP_ENV=development`, y SQL Server no
   habilitaba `fast_executemany=True`.
5. `TecnicosDomainService` agregaba en bucles Python puros y `kmz_geometry_service.py` reproyectaba vértice por
   vértice.

## Decisión

1. **Transporte HTTP y concurrencia (`interfaces/http`):**
   - Registrar `GZipMiddleware(minimum_size=1024, compresslevel=5)` en `backend/main.py` y usar `ORJSONResponse` cuando
     esté instalado (con fallback transparente a `JSONResponse` para entornos offline).
   - Declarar como `def` los endpoints síncronos de lectura/analítica para despacho automático al threadpool de
     Starlette/FastAPI y mover toda serialización pesada dentro de `_compute()`, reemplazando `dataclasses.asdict` en
     KMZ por un serializador directo.
2. **Caché Hexagonal vía Decorators (`infrastructure/cache` — SRP/OCP/LSP):**
   - Introducir `CachedMasterReleaseRepository` como Decorator sobre `MasterReleaseRepository` (TTL thread-safe e
     invalidación automática en escrituras y en `invalidate_db_cache()`).
   - Introducir `InventoryEnrichmentCache` para reutilizar `pa_dbu_set` y `qaqc_by_pozo` por `(release_signature, marco)`
     sin recalcularlos en cada interacción de filtros, más pre-warming no bloqueante en `lifespan`.
3. **Configuración de BD, Proyección y Motores Vectoriales (`infrastructure/` + `domain/ports/`):**
   - Desacoplar `SQLALCHEMY_ECHO` (default `False`) de `APP_ENV` en `settings.py` y `database.py`.
   - Habilitar `fast_executemany=True` en SQL Server y `pool_size=10, max_overflow=20` en MariaDB.
   - Proyectar columnas escalares en `kmz_repository.py` evitando sesiones anidadas; vectorizar `_reproject_ring` en
     lote con `pyproj`.
   - Definir `TabularExportPort` y `TechnicalVolumeEnginePort` en `domain/ports/` para inyectar
     `PolarsXlsxWriterStreamingExporter` y `PolarsTechnicalVolumeEngine` desde `infrastructure/`, cumpliendo **DIP**.
   - Precompilar las regex de `normalize_key`, quitar rutas hardcodeadas externas en `polars_excel_adapters.py` y evitar
     archivos `upload_*.parquet` huérfanos en `load_inventory_router.py`.

## Consecuencias

- **Pro:** Reducción del 75–90 % del tráfico HTTP, paralelismo real en arranque, eliminación de recálculos QA/QC+PA por
  filtro y cumplimiento estricto de Arquitectura Hexagonal y SOLID sin modificar el esquema de base de datos.
- **Con:** Los cachés en memoria viven por proceso; si se despliega con múltiples workers en producción, cada worker
  mantendrá su propia copia (coherente con `ADR-021` y `ADR-024`) con invalidación local y TTL acotado.

## Trazabilidad en Código

- `docs/specs/SPEC-016-optimizacion-rendimiento-integral-hexagonal-solid.md`
- `docs/planes/PLAN-optimizacion-rendimiento-integral.md`
- `backend/main.py`
- `backend/src/config/settings.py`
- `backend/src/config/database.py`
- `backend/src/infrastructure/config/database_dialects.py`
- `backend/src/infrastructure/cache/cached_release_repository.py`
- `backend/src/infrastructure/cache/inventory_enrichment_cache.py`
- `backend/src/domain/ports/export_ports.py`
- `backend/src/domain/ports/technical_volume_engine_port.py`
- `backend/src/infrastructure/analytics/polars_technical_volume_engine.py`
- `backend/src/bootstrap/container.py`
- `backend/src/interfaces/http/inventory_router.py`
- `backend/src/interfaces/http/analytics_router.py`
- `backend/src/interfaces/http/kmz_pa_router.py`
- `backend/src/interfaces/http/pozos_tipo_router.py`
- `backend/src/interfaces/http/tecnicos_router.py`
- `backend/src/interfaces/http/load_inventory_router.py`
- `backend/src/domain/services/kmz_geometry_service.py`
- `backend/src/domain/services/join_engines.py`
- `backend/src/infrastructure/db/repositories/kmz_repository.py`
- `backend/src/infrastructure/loaders/polars_excel_adapters.py`
