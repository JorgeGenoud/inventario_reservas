# Plan de Trabajo: Paridad React + FastAPI vs. Streamlit en Mapas y Arranque

- **Fecha:** 2026-12-02
- **Autor:** Winston (Arquitecto de Sistemas)
- **Alcance:** `frontend/mapeo-frontend` y `backend/src`
- **Impacto en base de datos:** Ninguno (sin cambios DDL ni migraciones).

---

## 1. Contexto y brechas verificadas en código real

El análisis comparativo entre la aplicación React + FastAPI (`frontend/mapeo-frontend`, `backend/`) y la
aplicación Streamlit original (`app.py`, `map_enhancements.py`, `src/plots/map_plot.py`) arrojó las siguientes
diferencias funcionales y arquitectónicas:

1. **Arranque (`App.tsx`, `useSelectorAndFilters.ts`)**:
   - `AREAS.kmz` se precargaba en el montaje aunque `showAreaPolygonsKmz` y `showNeighborAdrNames` inician en
     `false`.
   - El marco (`SEC` / `PRMS`) se persistía en `localStorage`, haciendo que sesiones nuevas no volvieran a `PRMS`
     como en Streamlit (`session_state -> ?marco= -> PRMS`).
2. **Polígono inicial (`showPolygon`)**:
   - React iniciaba `showPolygon: true` dibujando un Convex Hull sobre los Ending Points de los pozos visibles.
     Streamlit moderno (`Inventario-Crono`) no dibuja polígono envolvente al abrir.
3. **Límite de pozos al abrir (`limit = 20000`)**:
   - `POST /masters/inventory/enriched` aplicaba un corte fijo `[: req.limit]` (20.000 desde React) sin informar
     truncamiento, mientras Streamlit muestra el universo completo filtrado no-UPS.
4. **Parámetros `kmzDetail`, `kmzEpsg` y `kmzLineWidth`**:
   - Los controles existían en `MapConfigPanel.tsx`, pero `mastersApi.getKmzLayers` no enviaba `max_points` ni
     `target_epsg`.
   - `container.load_kmz(kmz_file, simplify=True)` ignoraba `simplify`.
   - `InteractiveWellMap.tsx` ignoraba `mapConfig.kmzLineWidth`.
5. **Estilo de relleno de Áreas KMZ**:
   - React pintaba `pm.fill_color` en el mapa principal y un relleno fijo en EUR/GOR; Streamlit fuerza relleno
     transparente (`rgba(0,0,0,0)`) y borde gris `#808080`.
6. **Huecos KMZ (`holes_xy`) en mapas EUR/GOR**:
   - `ContinuousGeoMap.tsx` renderizaba con `<polyline>` sin procesar `pm.holes_xy` ni `fillRule="evenodd"`.
7. **Filtrado de coordenadas `(0, 0)`**:
   - `mapGeometry.ts` excluía `(0, 0)` en `rawBoca/rawLp/rawEp`, pero no en el fallback numérico ni informaba
     cuántos pozos fueron omitidos por geometría inválida.

---

## 2. Decisiones arquitectónicas adoptadas

- **Polígono inicial:** `showPolygon: false` al abrir; el checkbox conserva el Convex Hull bajo demanda.
- **Coordenadas `(0, 0)`:** conservar exclusión de `(0, 0)` para proteger el encuadre, completar el fallback en
  `mapGeometry.ts` y exponer conteo de pozos omitidos.
- **Persistencia de marco:** migrar de `localStorage` a `sessionStorage` (`?marco= -> sessionStorage -> PRMS`).

---

## 3. Fases de ejecución

### Fase 1 — Comportamiento al arranque (Puntos 1 y 2)

- **Archivos:**
  - `frontend/mapeo-frontend/src/App.tsx`
  - `frontend/mapeo-frontend/src/infrastructure/storage/LocalStoragePreferencesAdapter.ts`
  - `frontend/mapeo-frontend/src/hooks/useSelectorAndFilters.ts`
- **Tareas:**
  1. Convertir la carga de `AREAS.kmz` a carga bajo demanda (solo cuando `showAreaPolygonsKmz` o
     `showNeighborAdrNames` estén activos).
  2. Migrar la persistencia del marco a `sessionStorage` para que nuevas pestañas/sesiones sin `?marco=` arranquen
     en `PRMS`.
  3. Validar que los 17 filtros arranquen vacíos, sin pozos UPS, con etiquetas por AdR en estilo Destacado y las
     11 capas KMZ en `false`.

### Fase 2 — Polígono inicial (`showPolygon`)

- **Archivos:**
  - `frontend/mapeo-frontend/src/App.tsx`
- **Tareas:**
  1. Cambiar el valor inicial `showPolygon: false` en `mapConfig`.
  2. Mantener la lógica de `computeConvexHull` en `InteractiveWellMap.tsx` operativa si el usuario activa el
     checkbox.

### Fase 3 — Límite de pozos al abrir (`limit`)

- **Archivos:**
  - `backend/src/interfaces/http/masters_schemas.py`
  - `backend/src/interfaces/http/inventory_router.py`
  - `frontend/mapeo-frontend/src/api/inventoryDtos.ts`
  - `frontend/mapeo-frontend/src/api/mastersMappers.ts`
  - `frontend/mapeo-frontend/src/App.tsx`
- **Tareas:**
  1. Permitir `limit: Optional[int] = Field(default=None, ge=1, le=200000)` en `MultiFilterInventoryRequest`.
  2. En `uc03_get_enriched_inventory`, aplicar corte solo cuando `req.limit is not None` y devolver
     `total_visible_count`, `count` y `truncated`.
  3. Cambiar `buildMultiFilterDto` y `App.tsx` para enviar `limit: null` por defecto y mostrar aviso si
     `truncated === true`.

### Fase 4 — Parámetros `kmzDetail`, `kmzEpsg` y `kmzLineWidth`

- **Archivos:**
  - `backend/src/interfaces/http/kmz_pa_router.py`
  - `backend/src/bootstrap/container.py`
  - `backend/src/domain/services/kmz_geometry_service.py` (nuevo servicio puro de dominio)
  - `frontend/mapeo-frontend/src/api/mastersApi.ts`
  - `frontend/mapeo-frontend/src/App.tsx`
  - `frontend/mapeo-frontend/src/components/map/InteractiveWellMap.tsx`
- **Tareas:**
  1. Agregar query params `max_points` (100..20000, default 1000) y `target_epsg` (default `EPSG:22182`) en
     `GET /masters/kmz`.
  2. Implementar diezmado de anillos (exterior y `holes_xy`) preservando cierre cuando `simplify=True` y
     reproyección bajo demanda con `pyproj.Transformer` desde `EPSG:22182` hacia `target_epsg` (HTTP 422 si el
     código EPSG es inválido).
  3. Incluir `(kmz_file, simplify, max_points, target_epsg)` en la clave de caché de `container.load_kmz`.
  4. Enviar `max_points` y `target_epsg` desde `mastersApi.getKmzLayers` con debounce de 300 ms en `App.tsx` para
     recargar solo capas KMZ activas.
  5. Conectar `mapConfig.kmzLineWidth` en `InteractiveWellMap.tsx`.

### Fase 5 — Estilo de relleno de Áreas KMZ y huecos (`holes_xy`) en EUR/GOR

- **Archivos:**
  - `frontend/mapeo-frontend/src/components/map/kmzSvgRenderer.tsx` (nuevo módulo compartido)
  - `frontend/mapeo-frontend/src/components/map/InteractiveWellMap.tsx`
  - `frontend/mapeo-frontend/src/components/map/ContinuousGeoMap.tsx`
- **Tareas:**
  1. Extraer `renderKmzPlacemark` y `buildKmzSvgPath` a `kmzSvgRenderer.tsx` soportando anillos exteriores,
     `holes_xy` con `fillRule="evenodd"` y `LineString`.
  2. Forzar `fillOverride = 'rgba(0,0,0,0)'` para Áreas KMZ en `InteractiveWellMap.tsx` y `ContinuousGeoMap.tsx`.
  3. Reemplazar los `<polyline>` de `ContinuousGeoMap.tsx` por `renderKmzPlacemark`.

### Fase 6 — Filtrado de coordenadas `(0, 0)` y trazabilidad

- **Archivos:**
  - `frontend/mapeo-frontend/src/domain/geo/mapGeometry.ts`
  - `frontend/mapeo-frontend/src/components/map/InteractiveWellMap.tsx`
- **Tareas:**
  1. Completar la exclusión de `(0, 0)` en la rama fallback de `hasValidWellGeometry`.
  2. Exportar `countInvalidWellGeometries(wells)` y mostrar un indicador discreto en `InteractiveWellMap.tsx`
     cuando existan pozos omitidos por coordenadas inválidas o `(0, 0)`.

---

## 4. Criterios de verificación (DoD)

1. Pruebas unitarias en `backend` (`pytest`) para `/masters/inventory/enriched` sin corte y `/masters/kmz` con
   simplificación, reproyección y validación de EPSG.
2. Pruebas unitarias en `frontend` (`vitest`), chequeo de tipos (`tsc --noEmit`) y build de producción
   (`npm run build`).
3. Cero regresiones en suites existentes y cero modificaciones en base de datos.
