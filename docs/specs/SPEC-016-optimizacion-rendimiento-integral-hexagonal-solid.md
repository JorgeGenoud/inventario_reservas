---
id: SPEC-016
title: Optimización Integral de Rendimiento (Backend + Frontend) con Arquitectura Hexagonal y SOLID
status: IMPLEMENTED
updated_at: "2026-12-04"
related_adrs:
  - ADR-037
  - ADR-038
  - ADR-001
  - ADR-002
  - ADR-008
  - ADR-032
---

# SPEC-016 — Optimización Integral de Rendimiento (Hexagonal + SOLID)

## 1. Objetivo y Alcance

Reducir significativamente el tiempo de carga inicial, la latencia de interacción (filtros, cambio de pestañas,
hover/pan/zoom en mapas SVG) y el costo de procesamiento analítico en `App_Mapeo_Inventario_Reservas`, manteniendo:
- 100 % de paridad funcional y numérica en ambos frontends (`@mapeo/analytics-web` y `@mapeo/loader-web`) y en la API
  FastAPI;
- 0 cambios en el esquema o datos de base de datos;
- cumplimiento estricto de Arquitectura Hexagonal (Ports & Adapters) y principios SOLID.

## 2. Contratos de Backend (`ADR-037`)

### 2.1 Transporte HTTP y Concurrencia
- `backend/main.py` registra `GZipMiddleware(minimum_size=1024, compresslevel=5)` y utiliza `ORJSONResponse` cuando
  `orjson` esté instalado, con fallback automático a `JSONResponse`.
- Endpoints síncronos en `inventory_router.py`, `analytics_router.py` y `kmz_pa_router.py` se declaran como `def` (no
  `async def`) para ejecutarse en el threadpool sin bloquear el event loop.
- La serialización de KMZ en `kmz_pa_router.py` evita `dataclasses.asdict` (`deepcopy` recursivo) y opera dentro del
  threadpool.

### 2.2 Caché Hexagonal vía Decorators y ReadModel
- `CachedMasterReleaseRepository` (`infrastructure/cache/cached_release_repository.py`) envuelve a
  `MasterReleaseRepository` respetando exactamente su interfaz (**LSP**), cacheando lecturas de releases/árbol
  histórico/drafts con `RLock` + TTL e invalidando ante cualquier operación de escritura o llamada a
  `invalidate_db_cache()`.
- `InventoryEnrichmentCache` (`infrastructure/cache/inventory_enrichment_cache.py`) cachea `pa_dbu_set` y
  `qaqc_by_pozo` por `(release_signature, marco)`, evitando recalcular QA/QC y Plan Anual en cada filtro.
- `lifespan` en `backend/main.py` dispara un pre-warming no bloqueante en hilo daemon.

### 2.3 Persistencia, Proyección y Motores detrás de Ports
- `Settings.sqlalchemy_echo` (default `False`, env `SQLALCHEMY_ECHO`) reemplaza el acoplamiento `app_env == "development"`.
- `SqlServerDialectStrategy` habilita `fast_executemany=True` en conexiones `pyodbc`; `MariaDbDialectStrategy` fija
  `pool_size=10`, `max_overflow=20`.
- `kmz_repository.py` proyecta columnas escalares en lectura de vértices sin sesiones anidadas; `kmz_geometry_service.py`
  vectoriza `_reproject_ring` en lote con `pyproj`.
- `domain/ports/export_ports.py` (`TabularExportPort`) y `domain/ports/technical_volume_engine_port.py`
  (`TechnicalVolumeEnginePort`) desacoplan el dominio y los routers de `openpyxl` y `polars`.
- `join_engines.py` precompila las expresiones regulares de `normalize_key`.

## 3. Contratos de Frontend (`ADR-038`)

### 3.1 Caché y Deduplicación Hexagonal (`@mapeo/shared`)
- `CachedReadHttpTransportDecorator` implementa `HttpTransportPort` (`application/ports/HttpTransportPort.ts`):
  - deduplica solicitudes concurrentes idénticas (`inFlight`);
  - cachea respuestas exitosas de consultas de lectura (`GET` y `POST` sobre endpoints analíticos de consulta) con TTL
    configurable y tope LRU;
  - expone `invalidate()` invocado en refrescos manuales y al completarse ingestas asíncronas.

### 3.2 Arranque sin Waterfalls y Aislamiento de Re-renders
- `App.tsx` desacopla `getWellEurGorAnalytics` del `Promise.all` inicial, renderizando el mapa apenas llega
  `getEnrichedInventory`, elimina el `setTimeout(..., 250)` artificial y previene descargas duplicadas en capas KMZ de
  incertidumbre.
- `BackendConnectivityMonitor` evita emitir notificaciones cuando el estado semántico no cambia; `HeaderBackendStatus`
  aísla `useBackendConnectivity` en un componente hoja en ambas apps.
- `InteractiveWellMap.tsx` y `ContinuousGeoMap.tsx` posicionan el tooltip vía `ref` en `onMouseMove` (0 `setState` por
  píxel) y memoizan las capas SVG estáticas.

### 3.3 Filtros O(N), DOM Diferido y Code Splitting
- `computeAllDynamicFilterOptions` (`selectorAndFilters.ts`) ejecuta una única pasada O(N) con `Set<string>` y conteo
  de fallos por dimensión, preservando paridad exacta con el contrato de `ADR-018`.
- `Expander` (`StreamlitWidgets.tsx`) desmonta el contenido colapsado (`unmountOnExit: true`).
- `App.tsx` carga `PozosTipoTab`, `ResRecTab` y `TecnicosTab` vía `React.lazy` + `Suspense`; ambos `vite.config.ts`
  configuran `manualChunks` (`vendor-react`, `vendor-mui`).

## 4. Criterios de Verificación

1. `.\venv\Scripts\python.exe -m pytest backend/tests` — 100 % en verde.
2. `npm run build` en `frontend/` (`@mapeo/analytics-web` + `@mapeo/loader-web`) — 0 errores TS/Vite, chunks
   separados verificados.
3. `npm test` en `frontend/` (`@mapeo/shared`) — 100 % en verde incluyendo tests del nuevo
   `CachedReadHttpTransportDecorator`.
