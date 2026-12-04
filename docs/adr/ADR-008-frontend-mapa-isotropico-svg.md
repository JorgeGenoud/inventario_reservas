# ADR-008 — Frontend React: Mapa Isotrópico 1:1 con Pan/Zoom O(1) y WebGL Nativo

- **Binds:** `InteractiveWellMap.tsx`, `ContinuousGeoMap.tsx`, `useMapViewport.ts`, `mapGeometry.ts`
- **Prevents:** distorsión del mapa al redimensionar; pan/zoom lento con miles de trazas; dependencia de `react-plotly.js` pesado y limitado a 16 contextos WebGL
- **Rule:** El mapa principal se renderiza como **SVG nativo** con proyección **isotrópica 1:1** en coordenadas métricas Gauss-Krüger (`EPSG:22182`). El pan/zoom se implementa con `<g transform="translate(x) scale(s)">` + `vectorEffect="non-scaling-stroke"` para O(1) sin re-renderizar geometrías. Se eliminan todos los fallbacks a `react-plotly.js` y Plotly JSON. La capa geoespacial pura vive en `src/domain/geo/mapGeometry.ts` (sin dependencias React). El hook `useMapViewport.ts` encapsula pan/zoom con **zoom centrado en cursor** (`handleWheelAtCursor`). Las 10+ capas KMZ (66 polígonos + 9 de incertidumbre) se cargan bajo demanda con `simplify=false` para vértices completos y `fillRule="evenodd"` para huecos (`innerBoundaryIs`).
- **Status:** [ADOPTED] — verificado en `frontend/mapeo-frontend/src/components/map/InteractiveWellMap.tsx` y `frontend/mapeo-frontend/src/domain/geo/mapGeometry.ts`

## Alternativas Consideradas

1. **`react-plotly.js` (legacy):** Límite de 16 contextos WebGL del navegador, pan/zoom lento con 10k+ trazas, bundle size +200KB, no soporta proyección isotrópica nativa.
2. **Deck.gl:** Potente pero overkill para mapa 2D estático, curva de aprendizaje alta, bundle grande.
3. **SVG nativo + transform CSS:** Control total, sin límite de trazas, bundle mínimo, performance O(1) pan/zoom, proyección 1:1 trivial.

## Consecuencias

- **Pro:** Mapa fluido con 15.000+ pozos y 66 polígonos KMZ. Pan/zoom instantáneo. Sin límites de WebGL. Bundle del mapa ~5KB gzipped. Proyección métrica real preservada.
- **Con:** Implementación manual de zoom/pan/tooltips. Requiere cuidado con `viewBox` y coordenadas SVG.
- **Adopción:** 100% migrado. `ContinuousGeoMap.tsx` reutiliza la misma geometría para mapas de calor (EUR, GOR, Activity).
- **Evolución (2026-12-02):** Ver [ADR-033](ADR-033-paridad-arranque-mapas-kmz-y-limites-react-streamlit.md) para
  el renderer SVG KMZ compartido (`kmzSvgRenderer.tsx` con soporte de `holes_xy` en EUR/GOR), relleno transparente
  forzado en Áreas KMZ, carga bajo demanda de `AREAS.kmz` y `showPolygon: false` al arranque.
