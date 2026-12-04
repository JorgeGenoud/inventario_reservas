# Plan de Trabajo Hiperdetallado — Optimización Integral de Rendimiento (Hexagonal + SOLID)

- **Fecha:** `2026-12-04`
- **Responsable técnico:** Winston (Arquitecto de Sistemas)
- **Especificación maestra:** [SPEC-016](../specs/SPEC-016-optimizacion-rendimiento-integral-hexagonal-solid.md)
- **ADRs asociados:**
  - [ADR-037](../adr/ADR-037-optimizacion-transporte-http-concurrencia-y-cache-backend.md)
  - [ADR-038](../adr/ADR-038-optimizacion-renderizado-svg-red-cache-y-bundle-frontend.md)
- **Restricciones inviolables:**
  1. Cero cambios DDL o de datos en base de datos (solo configuración de driver, proyecciones y caché).
  2. Cumplimiento estricto de Arquitectura Hexagonal (Ports & Adapters) y principios SOLID (SRP, OCP, LSP, ISP, DIP).
  3. Compatibilidad 100 % offline con `venv` actual (`orjson` opcional con fallback limpio a `JSONResponse`).
  4. Cero regresiones funcionales ni de paridad visual; validación completa con `pytest`, `tsc -b`, `vite build` y
     tests unitarios de `@mapeo/shared`.

---

## Fase 1 — Ola 1: Quick Wins de Transporte HTTP, Concurrencia y Fluidez de Mapas

### 1.1 Backend — Compresión HTTP y serialización rápida (`interfaces/http`)
- **Tarea 1.1.1:** En `backend/main.py`, registrar `GZipMiddleware(minimum_size=1024, compresslevel=5)` antes de las
  rutas para comprimir automáticamente payloads JSON grandes (`/inventory/enriched`, `/kmz`, `/pozos-tipo`, `/resrec`).
- **Tarea 1.1.2:** En `backend/main.py`, configurar `default_response_class` con detección segura de `ORJSONResponse`
  (si `orjson` está disponible) y fallback transparente a `JSONResponse` (compatible con entornos offline).
- **Criterio de aceptación:** Respuestas > 1 KB con cabecera `Accept-Encoding: gzip` retornan `Content-Encoding: gzip`
  con reducción >= 70 % de bytes.

### 1.2 Backend — Desbloqueo del Event Loop y serialización directa (`interfaces/http`)
- **Tarea 1.2.1:** Convertir endpoints puramente síncronos de `async def` a `def` (para despacho automático al
  threadpool de Starlette/FastAPI) en:
  - `backend/src/interfaces/http/inventory_router.py`: `GET /masters/status`, `GET /filter/options`,
    `POST /masters/classification-summary`, `GET /masters/versions`, `POST /masters/activity-by-year`.
  - `backend/src/interfaces/http/analytics_router.py`: `POST /masters/qaqc`, `POST /masters/legends-and-balance`.
  - `backend/src/interfaces/http/kmz_pa_router.py`: `POST /masters/pa-compare`.
- **Tarea 1.2.2:** En `backend/src/interfaces/http/kmz_pa_router.py`, reemplazar `[asdict(pm) for pm in placemarks]`
  (que ejecuta `copy.deepcopy` recursivo sobre miles de vértices) por un serializador directo `_serialize_placemark`
  dentro de `_compute()` (ejecutado en threadpool).
- **Tarea 1.2.3:** En `backend/src/interfaces/http/inventory_router.py`, mover el armado de la lista de diccionarios
  `wells` dentro de `_compute()` para que también corra en el threadpool y no bloquee el event loop.
- **Tarea 1.2.4:** En `backend/src/interfaces/http/pozos_tipo_router.py`, mover la serialización de curvas y cálculo de
  totales EUR dentro de `_compute()` evitando `dataclasses.asdict` en el event loop.
- **Criterio de aceptación:** Peticiones concurrentes a `/masters/versions`, `/filter/options`, `/masters/status` y
  `/masters/inventory/enriched` se ejecutan en paralelo sin serializarse en el hilo principal.

### 1.3 Backend — Desacoplar `SQLALCHEMY_ECHO` (`config/database.py`)
- **Tarea 1.3.1:** Añadir campo `sqlalchemy_echo: bool = False` en `Settings` (`backend/src/config/settings.py`) leído
  desde variable opcional `SQLALCHEMY_ECHO`.
- **Tarea 1.3.2:** En `backend/src/config/database.py`, usar `settings.sqlalchemy_echo` en lugar de
  `settings.app_env == "development"` para eliminar el overhead masivo de logging SQL por consola.
- **Criterio de aceptación:** En `APP_ENV=development`, SQLAlchemy opera con `echo=False` salvo activación explícita.

### 1.4 Backend — Decorator de Caché de Releases (`infrastructure/cache` + `bootstrap`)
- **Tarea 1.4.1:** Crear `backend/src/infrastructure/cache/cached_release_repository.py` implementando
  `CachedMasterReleaseRepository` como **Decorator** sobre `MasterReleaseRepository` (cumpliendo **SRP**, **OCP** y
  **LSP**): cachea con TTL thread-safe (`RLock`) los métodos de lectura `resolve_effective_releases`,
  `list_historical_tree`, `list_draft_summary`, `get_active_release` y delega escrituras/promociones invalidando el
  caché automáticamente.
- **Tarea 1.4.2:** En `backend/src/bootstrap/container.py`, cablear `CachedMasterReleaseRepository` envolviendo al
  repositorio SQL y enlazar `invalidate()` dentro de `invalidate_db_cache()`.
- **Criterio de aceptación:** En cache hit, las consultas de versiones y resolución de releases generan 0 round-trips a
  BD; tras cualquier ingesta o promoción se invalida automáticamente.

### 1.5 Frontend — Eliminación de re-renders por píxel en mapas SVG y cada 30 s en `App.tsx`
- **Tarea 1.5.1:** En `frontend/packages/shared/src/application/services/BackendConnectivityMonitor.ts`, evitar emitir
  notificaciones a suscriptores cuando `status`, `databaseConnected`, `httpStatus` y `reason` no cambiaron (solo
  actualizar el snapshot interno).
- **Tarea 1.5.2:** Extraer `<HeaderBackendStatus />` en `frontend/mapeo-frontend/src/components/ui/` (y en `loader`)
  para encapsular `useBackendConnectivity(connectivityMonitor)` en un componente hoja, evitando re-renders de `App`
  cada 30 s.
- **Tarea 1.5.3:** En `frontend/mapeo-frontend/src/components/map/InteractiveWellMap.tsx` y
  `frontend/mapeo-frontend/src/components/map/ContinuousGeoMap.tsx`:
  - Posicionar el tooltip mediante `ref` (`tooltipRef.current.style.transform`) en `onMouseMove` sin llamar a
    `setState` en cada píxel; el estado solo cambia al entrar/salir de un pozo (`onMouseEnter` / `onMouseLeave`).
  - Extraer y memoizar (`React.memo` + `useMemo`) las capas estáticas de polígonos KMZ y trayectorias/pozos para que
    ni el hover ni cambios menores re-ejecuten los loops sobre miles de nodos SVG.
- **Tarea 1.5.4:** En `frontend/mapeo-frontend/src/App.tsx`, eliminar el `setTimeout(..., 250)` artificial en el cierre
  de `loadingInventory`.
- **Criterio de aceptación:** `onMouseMove` sobre el mapa no dispara re-renders de las capas SVG; el health check de
  30 s no re-renderiza `App` ni `MapeoTab`.

---

## Fase 2 — Ola 2: Carga Inicial, Caché Hexagonal de Red y Filtros O(N)

### 2.1 Backend — ReadModel Cacheado para Enriquecimiento de Inventario (`application` / `infrastructure`)
- **Tarea 2.1.1:** Crear `backend/src/infrastructure/cache/inventory_enrichment_cache.py` con
  `InventoryEnrichmentCache` thread-safe (clave `(release_signature, marco)`) para almacenar:
  - `pa_dbu_set` (conjunto de pozos presentes en Plan Anual),
  - `qaqc_by_pozo` (anomalías QA/QC precalculadas por pozo),
  - `master_df` (`pl.DataFrame` maestro de inventario para evitar reconstrucciones en cada filtro).
- **Tarea 2.1.2:** Integrarlo en `MastersDependencyContainer` (inyección + invalidación en `invalidate_db_cache()`) y
  consumirlo en `inventory_router.py` al resolver `/masters/inventory/enriched`.
- **Tarea 2.1.3:** Añadir pre-warming no bloqueante (en hilo daemon al iniciar `lifespan` en `backend/main.py`) para
  precargar releases e inventario `ACTUAL` si la BD está disponible.
- **Criterio de aceptación:** El segundo filtro sobre el mismo lote no vuelve a ejecutar QA/QC ni PA matching ni
  reconstruye el maestro desde BD.

### 2.2 Frontend — Decorator de Caché y Deduplicación sobre `HttpTransportPort` (`@mapeo/shared`)
- **Tarea 2.2.1:** Crear `frontend/packages/shared/src/infrastructure/http/CachedReadHttpTransportDecorator.ts` que
  implemente `HttpTransportPort` envolviendo el transporte subyacente:
  - Deduplica requests en vuelo (`inFlight`) por clave `(method, url, body)`.
  - Cachea respuestas exitosas (LRU con TTL configurable, p. ej. 60 s, para `GET` y `POST` de consulta analítica
    idempotentes declarados por prefijo/lista blanca, excluyendo mutaciones/uploads).
  - Expone `invalidate()` para limpiar ante `refreshTick` o finalización de ingesta.
- **Tarea 2.2.2:** Cablear el decorator en `frontend/mapeo-frontend/src/api/httpClient.ts` y exponer
  `invalidateMastersHttpCache()` para llamarlo cuando se completa una ingesta o el usuario fuerza refresco.
- **Criterio de aceptación:** Alternar entre pestañas sin cambiar filtros devuelve respuesta instantánea desde caché
  (0 requests duplicados) y el botón Reintentar/Refresh invalida limpiamente.

### 2.3 Frontend — Reducción de Waterfalls en Arranque (`App.tsx`)
- **Tarea 2.3.1:** En `frontend/mapeo-frontend/src/App.tsx`, desacoplar `getWellEurGorAnalytics` del `Promise.all`
  crítico de `getEnrichedInventory`: renderizar el mapa apenas llegue `getEnrichedInventory` y enriquecer `eurOilKbbl`
  / `eurGasMm3` en segundo plano al resolver `getWellEurGorAnalytics`.
- **Tarea 2.3.2:** En `App.tsx`, corregir el `useEffect` de capas KMZ de incertidumbre usando un `useRef<Set<string>>`
  de descargas en curso (`inFlightKmzRef`) y quitando `uncertaintyKmzMap` del array de dependencias para eliminar
  fetches duplicados.
- **Tarea 2.3.3:** En `frontend/mapeo-frontend/src/application/context/AppConfigContext.tsx`, agregar throttle mínimo
  (p. ej. 30 s) al refetch en `window.focus` para no disparar `GET /api/v1/config` en cada cambio de ventana.
- **Criterio de aceptación:** El mapa queda visible apenas responde `/masters/inventory/enriched`, sin esperar a
  `/masters/well-eur-gor-analytics`.

### 2.4 Frontend — Filtros O(N) y DOM liviano (`domain/` + `@mapeo/shared`)
- **Tarea 2.4.1:** En `frontend/mapeo-frontend/src/domain/selectorAndFilters.ts`, refactorizar
  `computeAllDynamicFilterOptions` de 17 pasadas con `Array.includes()` a **una sola pasada O(N)** usando `Set<string>`
  precomputados y conteo de fallos por dimensión (si un pozo falla en 0 filtros aporta a las 17 dimensiones; si falla en
  exactamente 1 filtro `k`, aporta solo a la dimensión `k`).
- **Tarea 2.4.2:** En `frontend/packages/shared/src/components/ui/StreamlitWidgets.tsx`, habilitar
  `slotProps={{ transition: { unmountOnExit: true } }}` en `Expander` para no montar DOM pesado de paneles colapsados.
- **Tarea 2.4.3:** En `frontend/mapeo-frontend/src/api/mastersMappers.ts`, reemplazar `Number(v.toFixed(1))` por
  `Math.round(v * 10) / 10`.
- **Tarea 2.4.4:** Envolver `Sidebar`, `MapeoTab`, `PozosTipoTab`, `ResRecTab` y `TecnicosTab` con `React.memo` y
  estabilizar callbacks en `App.tsx` con `useCallback`.
- **Criterio de aceptación:** El cálculo de opciones de los 17 filtros entrega exactamente los mismos resultados que la
  implementación anterior (verificable con test unitario) en una sola pasada O(N).

---

## Fase 3 — Ola 3: Motores Analíticos, BD/Ingesta y Bundle Vite

### 3.1 Backend — Motor Vectorizado Polars y Exportador Streaming detrás de Ports (DIP)
- **Tarea 3.1.1:** Precompilar las regex de `normalize_key` a nivel de módulo en
  `backend/src/domain/services/join_engines.py`.
- **Tarea 3.1.2:** Definir `TabularExportPort` en `backend/src/domain/ports/export_ports.py` y conectar
  `PolarsXlsxWriterStreamingExporter` (ya en `infrastructure/loaders/polars_excel_adapters.py`) en
  `backend/src/interfaces/http/tecnicos_router.py` para reemplazar el armado manual fila por fila con
  `openpyxl.Workbook()` en `/masters/tecnicos/export`, ejecutándolo dentro del threadpool.
- **Tarea 3.1.3:** Vectorizar la agregación de `TecnicosDomainService` mediante un adaptador/motor Polars
  (`PolarsTechnicalVolumeEngine` en `infrastructure/analytics/` detrás del puerto `TechnicalVolumeEnginePort` en
  `domain/ports/`), conservando paridad 100 % exacta de salidas y pruebas existentes (`test_tecnicos_domain_service.py`).
- **Criterio de aceptación:** `test_tecnicos_domain_service.py` pasa al 100 % con salida idéntica; `/tecnicos/export`
  usa streaming XlsxWriter sin `openpyxl` en el event loop.

### 3.2 Backend — Driver SQL, Proyección de Columnas y Reproyección KMZ Vectorizada
- **Tarea 3.2.1:** En `backend/src/infrastructure/config/database_dialects.py`, habilitar `fast_executemany=True` en
  `SqlServerDialectStrategy` (vía `connect_args` o evento `before_cursor_execute` seguro para `pyodbc`) y configurar
  `pool_size=10`, `max_overflow=20` explícitos en `MariaDbDialectStrategy`.
- **Tarea 3.2.2:** En `backend/src/domain/services/kmz_geometry_service.py`, vectorizar `_reproject_ring` usando
  `transformer.transform(xs, ys)` en lote en lugar de iterar punto a punto.
- **Tarea 3.2.3:** En `backend/src/infrastructure/db/repositories/kmz_repository.py`, evitar la sesión anidada al
  listar nombres de capas y proyectar columnas escalares en `load_vertices` en lugar de hidratar objetos ORM por
  vértice.
- **Tarea 3.2.4:** En `backend/src/infrastructure/loaders/polars_excel_adapters.py`, eliminar la ruta hardcodeada de
  otro proyecto (`C:/proyectos/cash_call/...`), y en `load_inventory_router.py` evitar la escritura de archivos
  `upload_*.parquet` huérfanos que nunca se leen.
- **Criterio de aceptación:** `test_database_dialects.py`, `test_kmz_geometry_and_limit.py`,
  `test_kmz_multigeometry_fluidos.py` y `test_repository_contracts.py` pasan al 100 %.

### 3.3 Frontend — Code Splitting (`React.lazy`) y `manualChunks` en Vite
- **Tarea 3.3.1:** En `frontend/mapeo-frontend/src/App.tsx`, cargar `PozosTipoTab`, `ResRecTab` y `TecnicosTab` con
  `React.lazy` + `<Suspense fallback={...}>` para achicar el bundle inicial (dejando `MapeoTab` eager por ser la
  pestaña activa de arranque).
- **Tarea 3.3.2:** En `frontend/mapeo-frontend/vite.config.ts` y `frontend/loader/vite.config.ts`, configurar
  `build.rollupOptions.output.manualChunks` separando `vendor-react` (`react`, `react-dom`) y `vendor-mui`
  (`@mui/*`, `@emotion/*`).
- **Criterio de aceptación:** `npm run build` genera chunks separados (`vendor-react`, `vendor-mui`, tabs lazy) con
  reducción sustancial del chunk principal y cero errores de TypeScript/Vite.

---

## Fase 4 — Verificación Integral y Cierre

1. Ejecutar suite de tests backend (`.\venv\Scripts\python.exe -m pytest backend/tests`).
2. Ejecutar tests unitarios nuevos de caché/filtros/rendimiento (backend y frontend `@mapeo/shared`).
3. Ejecutar `npm run build` (`@mapeo/analytics-web` + `@mapeo/loader-web`) y `npm test` en `frontend/`.
4. Verificar que todos los ADRs (`ADR-037`, `ADR-038`, `docs/adr/README.md`) y `SPEC-016` reflejen estado
   `ACCEPTED / IMPLEMENTED` con trazabilidad exacta a archivos modificados.
