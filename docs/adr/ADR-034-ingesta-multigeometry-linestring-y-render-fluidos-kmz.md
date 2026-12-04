# ADR-034 — Extracción Completa `MultiGeometry` (`LineString`) y Paridad de Fluidos KMZ

- **Estado:** `ACCEPTED / IMPLEMENTED` — Actualizado: `2026-12-02`
- **Relacionado con:** [ADR-008](ADR-008-frontend-mapa-isotropico-svg.md),
  [ADR-015](ADR-015-crs-gauss-kruger.md),
  [ADR-033](ADR-033-paridad-arranque-mapas-kmz-y-limites-react-streamlit.md)
- **Previene:** pérdida silenciosa de segmentos `LineString` dentro de `<MultiGeometry>` al parsear archivos KMZ;
  nombres KML con entidades HTML sin decodificar (`&#38;`); inconsistencias de grosor y simplificación entre
  `mapeo-frontend` y `C:\proyectos\Inventario_Reservas`.

## Contexto

El archivo real `04-Poligonos KMZ/FLUIDOS_Jul-26.kmz` contiene 4 `<Placemark>` con **546 `<LineString>`**
agrupados en `<MultiGeometry>` (`Faja Plegada`: 1, `GAS Play VM`: 300, `OIL Play VM`: 1, `GAS & COND Play VM`:
244). El adaptador `KmzPolygonLoaderAdapter` (`kmz_polygon_loader.py`) utilizaba un único `re.search` para
`<coordinates>` en la rama sin `<Polygon>`, descartando 542 de los 546 segmentos (99,27 % de pérdida).

Adicionalmente, el frontend solicitaba `FLUIDOS.kmz` con `simplify=false` (ignorando `kmzDetail`) y fijaba el
grosor de línea en `1.8` / `1.5` sin respetar `pm.line_width` del KML.

## Decisión

1. **Extracción exhaustiva de `MultiGeometry` en `KmzPolygonLoaderAdapter`:**
   - Iterar sobre **todos** los bloques `<Polygon>` y **todos** los bloques `<LineString>` de cada `<Placemark>`
     de forma independiente (soportando placemarks mixtos).
   - Asignar nombres deterministas cuando existan múltiples segmentos (`f"{pm_name} #{line_idx}"` o
     `f"{pm_name} #{line_idx}.{coord_idx}"`).
   - Decodificar entidades HTML en `<name>` mediante `html.unescape` (ej. `&#38;` -> `&`).
2. **Paleta semántica legacy para Fluidos KMZ (paridad 1:1 con `C:\proyectos\Inventario_Reservas`):**
   - Aplicar siempre la paleta `_fluidos_color_by_name` (`FAJA`/`PLEGADA` -> `#E31A1C` ancho `2.2`,
     `GAS & COND`/`COND` -> `#FF7F00` ancho `2.2`, `GAS` -> `#D62728` ancho `2.0`, `OIL`/`PETRÓLEO` -> `#2CA02C`
     ancho `2.0`, default `#D55E00` ancho `1.8`) tanto en el loader backend como en `resolveFluidosLegacyStyle`
     del frontend (`kmzSvgRenderer.tsx`).
3. **Orden de capas (Z-order) y simplificación en frontend:**
   - `App.tsx` consulta `FLUIDOS.kmz` con `simplify=true` para responder a `kmzDetail` (`max_points`) y
     `target_epsg`.
   - En `InteractiveWellMap.tsx` y `ContinuousGeoMap.tsx`, las líneas de Fluidos KMZ se renderizan **por encima
     de todas las geometrías, polígonos, pozos y overlays** (con `pointerEvents="none"` para no bloquear
     tooltips) y **estrictamente debajo de todas las etiquetas** (pozos/pads, AdR vecinas y etiquetas grupales).

## Consecuencias

- **Pro:** Extracción 100 % fiel de los 546 segmentos de `FLUIDOS_Jul-26.kmz`; soporte general para cualquier
  KMZ con `<MultiGeometry>` o placemarks mixtos; paridad de simplificación y estilos con Streamlit; cero cambios
  de esquema en base de datos.
- **Con:** Los registros ya persistidos en BD no se actualizan automáticamente hasta que el usuario autorice y
  ejecute una reingesta de `FLUIDOS_Jul-26.kmz`.

## Trazabilidad en Código

- `docs/planes/plan_paridad_fluidos_kmz_multigeometry.md`
- `backend/src/infrastructure/loaders/kmz_polygon_loader.py`
- `backend/tests/test_kmz_multigeometry_fluidos.py`
- `frontend/mapeo-frontend/src/App.tsx`
- `frontend/mapeo-frontend/src/components/map/InteractiveWellMap.tsx`
- `frontend/mapeo-frontend/src/components/map/ContinuousGeoMap.tsx`
