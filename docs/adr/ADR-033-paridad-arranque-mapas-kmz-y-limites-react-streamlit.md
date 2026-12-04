# ADR-033 — Paridad de Arranque, Renderizado KMZ con Huecos, Reproyección y Universo Sin Corte

- **Estado:** `ACCEPTED / IMPLEMENTED` — Actualizado: `2026-12-02`
- **Relacionado con:** [ADR-008](ADR-008-frontend-mapa-isotropico-svg.md),
  [ADR-015](ADR-015-crs-gauss-kruger.md), [ADR-016](ADR-016-selector-2x2-control-vista.md),
  [ADR-032](ADR-032-resiliencia-http-hexagonal-y-conectividad-frontend.md),
  [ADR-034](ADR-034-ingesta-multigeometry-linestring-y-render-fluidos-kmz.md)
- **Previene:** truncamiento silencioso de zonas por corte fijo de 20.000 pozos; tráfico KMZ innecesario al
  arranque; discrepancias visuales entre React y Streamlit (envolvente Convex Hull automática, relleno opaco en
  Áreas KMZ, pérdida de huecos internos en mapas EUR/GOR); controles de UI desconectados (`kmzDetail`, `kmzEpsg`,
  `kmzLineWidth`); clasificación ambigua de errores HTTP (`422` vs. `503`).

## Contexto

La auditoría comparativa entre `frontend/mapeo-frontend` (React + FastAPI) y la aplicación Streamlit original
(`app.py`, `map_enhancements.py`, `src/plots/map_plot.py`) detectó siete brechas concretas de comportamiento al
arranque y en renderizado geoespacial:

1. `AREAS.kmz` se precargaba en el montaje aunque iniciaba desactivada (`false`).
2. El marco (`SEC`/`PRMS`) persistía en `localStorage`, desviándose de la sesión limpia de Streamlit (`PRMS`).
3. `showPolygon: true` dibujaba siempre un Convex Hull sobre los Ending Points, mientras Streamlit moderno
   (`Inventario-Crono`) no muestra envolvente al abrir.
4. `POST /masters/inventory/enriched` aplicaba `[: req.limit]` (20.000 desde React) sin informar truncamiento.
5. `kmzDetail`, `kmzEpsg` y `kmzLineWidth` existían en la barra lateral sin propagarse al backend/mapa, y
   `container.load_kmz` ignoraba el parámetro `simplify`.
6. En mapas EUR/GOR (`ContinuousGeoMap.tsx`), las capas KMZ se dibujaban con `<polyline>` sin procesar `holes_xy`
   y con relleno no transparente en Áreas KMZ.
7. El filtrado de coordenadas `(0, 0)` en `mapGeometry.ts` no cubría la rama fallback ni exponía trazabilidad de
   pozos omitidos frente a los KPIs.

## Decisión

1. **Comportamiento al arranque (paridad con Streamlit):**
   - `AREAS.kmz` pasa a carga bajo demanda (solo cuando `showAreaPolygonsKmz || showNeighborAdrNames`).
   - La persistencia del marco migra de `localStorage` a `sessionStorage` (`?marco= -> sessionStorage -> PRMS`).
   - `showPolygon` inicia en `false`; el Convex Hull permanece disponible si el usuario activa el checkbox.
2. **Universo completo sin truncamiento silencioso:**
   - `MultiFilterInventoryRequest.limit` cambia a `Optional[int] = Field(default=None, ge=1, le=200000)`.
   - `POST /masters/inventory/enriched` devuelve el universo filtrado no-UPS completo cuando `limit is None`, y
     expone siempre `total_visible_count`, `count` y `truncated`.
3. **Simplificación y reproyección KMZ bajo demanda en backend:**
   - Se introduce el servicio de dominio `kmz_geometry_service.py` que diezma anillos exteriores y huecos
     (`holes_xy`) preservando cierre cuando `simplify=True` y reproyecta desde `EPSG:22182` hacia `target_epsg`
     con `pyproj.Transformer` sin mutar las entidades cacheadas.
   - `container.load_kmz` separa caché `RAW` y `VIEW` por `(kmz_file, simplify, max_points, target_epsg)`.
   - **Semántica HTTP estricta en `GET /masters/kmz`:** códigos EPSG inválidos o no soportados devuelven
     **HTTP 422** (`ValueError`); ausencia del motor `pyproj` en el servidor devuelve **HTTP 503**
     (`RuntimeError`).
   - El frontend envía `max_points` y `target_epsg` con *debounce* de 300 ms y recarga solo capas KMZ activas.
4. **Renderer SVG KMZ unificado y estilo de Áreas:**
   - Se extrae `kmzSvgRenderer.tsx` (`buildKmzSvgPath`, `renderKmzPlacemark`) con `<path fillRule="evenodd" />`
     compartido por `InteractiveWellMap.tsx` y `ContinuousGeoMap.tsx` (soporte completo de `holes_xy` en EUR/GOR).
   - Áreas KMZ fuerza relleno transparente (`rgba(0,0,0,0)`) y aplica `mapConfig.kmzLineWidth`.
5. **Filtrado de coordenadas `(0, 0)` con trazabilidad:**
   - Se mantiene la exclusión de `(0, 0)` en ambas ramas de `hasValidWellGeometry` para proteger el encuadre
     isotrópico y se agrega `countInvalidWellGeometries` con un indicador visible en la barra del mapa cuando
     existan pozos omitidos.

## Consecuencias

- **Pro:** Arranque sin tráfico KMZ innecesario; cero truncamiento silencioso por encima de 20.000 pozos;
  paridad visual y funcional con Streamlit en Áreas KMZ, huecos EUR/GOR y controles de detalle/EPSG/grosor;
  contrato HTTP honesto (`422` cliente vs. `503` servidor); cero cambios DDL en base de datos.
- **Con:** Si el inventario no-UPS supera varios decenas de miles de pozos simultáneos sin filtros, el costo de
  serialización JSON y nodos SVG crece linealmente; queda habilitado el campo `limit` explícito y la señal
  `truncated` si en el futuro se requiere un modo degradado o renderizado `<canvas>`.

## Trazabilidad en Código

- `docs/planes/plan_paridad_react_streamlit_mapas.md`
- `backend/src/domain/services/kmz_geometry_service.py`
- `backend/src/bootstrap/container.py` (`load_kmz`)
- `backend/src/interfaces/http/kmz_pa_router.py`, `inventory_router.py`, `masters_schemas.py`
- `backend/tests/test_kmz_geometry_and_limit.py`
- `frontend/mapeo-frontend/src/App.tsx`, `src/api/mastersApi.ts`, `src/api/inventoryDtos.ts`,
  `src/api/mastersMappers.ts`
- `frontend/mapeo-frontend/src/infrastructure/storage/LocalStoragePreferencesAdapter.ts`
- `frontend/mapeo-frontend/src/components/map/kmzSvgRenderer.tsx`, `InteractiveWellMap.tsx`,
  `ContinuousGeoMap.tsx`
- `frontend/mapeo-frontend/src/domain/geo/mapGeometry.ts`
