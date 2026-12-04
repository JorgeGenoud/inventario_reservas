# ADR-015 — Proyección Gauss-Krüger Faja 2 (EPSG:22182) como CRS Unificado del Proyecto

- **Binds:** `WellTrajectory`, `KmzPlacemarkEntity`, `mapGeometry.ts`, `SpatialKmzDomainService`, todos los endpoints de mapa
- **Prevents:** inconsistencias entre coordenadas del inventario (ya en GK) y polígonos KMZ (WGS84 Lon/Lat); errores de proyección en Point-in-Polygon; distorsión visual en mapa
- **Rule:** El **CRS de trabajo unificado** del proyecto es **Gauss-Krüger Faja 2 (EPSG:22182)** — proyección métrica plana usada en Argentina (Vaca Muerta). Todas las coordenadas del inventario (`boca_x/y`, `lp_x/y`, `ep_x/y`) ya vienen en este CRS. Los polígonos KMZ (WGS84 Lon/Lat) **deben reproyectarse a EPSG:22182** al cargarse (`pyproj.Transformer.from_crs("EPSG:4326", "EPSG:22182", always_xy=True)`). El mapa frontend trabaja 100% en coordenadas métricas (1 unidad = 1 metro). No se permite mezclar CRS en cálculos espaciales.
- **Status:** [ADOPTED] — verificado en `backend/src/domain/entities/masters.py`, `backend/src/domain/services/join_engines.py`, `frontend/mapeo-frontend/src/domain/geo/mapGeometry.ts`

## Consecuencias

- **Pro:** Cálculos espaciales exactos (distancias en metros, Point-in-Polygon correcto). Mapa 1:1 sin distorsión. Consistencia entre backend y frontend.
- **Con:** Requiere `pyproj` en backend. Frontend no reproyecta (recibe ya en GK).
- **Adopción:** 100% implementado. KMZ reproyectados en `KmzPolygonLoaderAdapter`. Mapa frontend usa coordenadas métricas directas.
- **Evolución (2026-12-02):** Ver [ADR-033](ADR-033-paridad-arranque-mapas-kmz-y-limites-react-streamlit.md) para
  la reproyección bajo demanda desde `EPSG:22182` hacia `target_epsg` en `GET /masters/kmz` mediante
  `kmz_geometry_service.py` (con semántica HTTP `422` ante EPSG inválido y `503` si falta `pyproj`).
