# Plan de Trabajo: Paridad de Fluidos KMZ (`MultiGeometry`, Simplificación y Estilos)

- **Fecha:** 2026-12-02
- **Autor:** Winston (Arquitecto de Sistemas)
- **Alcance:** `backend/src/infrastructure/loaders/kmz_polygon_loader.py`, `frontend/mapeo-frontend` y pruebas
  unitarias en `backend/tests/`.
- **Restricción crítica:** **PROHIBIDO ejecutar ingesta o modificar la base de datos.** Toda verificación se
  realiza exclusivamente en memoria mediante pruebas unitarias deterministas y compilación de frontend.

---

## 1. Diagnóstico verificado en código real

La inspección del archivo real `04-Poligonos KMZ/FLUIDOS_Jul-26.kmz` y la comparación entre `mapeo-frontend` (+
FastAPI) y `C:\proyectos\Inventario_Reservas\app.py` evidenciaron tres brechas en el tratamiento de Fluidos KMZ:

1. **Pérdida del 99,27 % de segmentos `LineString` en `MultiGeometry` (crítico):**
   - `FLUIDOS_Jul-26.kmz` contiene 4 `<Placemark>` con **546 `<LineString>`** (`Faja Plegada`: 1, `GAS Play VM`:
     300, `OIL Play VM`: 1, `GAS & COND Play VM`: 244).
   - `KmzPolygonLoaderAdapter.load_kmz_geometries` (`kmz_polygon_loader.py:294-311`) ejecutaba un único
     `re.search(r"<coordinates>...</coordinates>", blk)` cuando el placemark no contenía `<Polygon>`,
     descartando 542 de los 546 segmentos.
   - Además, el uso de `if poly_blocks: ... else: ...` impedía procesar placemarks mixtos que contengan tanto
     `<Polygon>` como `<LineString>`.
2. **Ausencia de fallback de color por nombre de fluido:**
   - En `C:\proyectos\Inventario_Reservas\app.py`, `_fluidos_color_by_name` asigna colores semánticos por nombre
     (`FAJA`/`PLEGADA` -> `#E31A1C`, `GAS & COND`/`COND` -> `#FF7F00`, `GAS` -> `#D62728`, `OIL`/`PETRÓLEO` ->
     `#2CA02C`, default `#D55E00`) cuando el KML no trae un estilo explícito usable.
   - `kmz_polygon_loader.py` caía en un gris genérico `#64748B` sin distinguir fluidos.
3. **Desalineación de simplificación y grosor en frontend:**
   - `App.tsx` solicitaba `FLUIDOS.kmz` con `simplify=false`, ignorando el control `kmzDetail` (`max_points`),
     mientras Streamlit aplica `area_polygons_max_points` (1000 por defecto).
   - `InteractiveWellMap.tsx` y `ContinuousGeoMap.tsx` sobreescribían `strokeWidth` de forma fija (`1.8` y `1.5`),
     ignorando `pm.line_width` cuando viene informado desde el KML/backend.

---

## 2. Plan de ejecución por fases

### Fase 1 — Parser `MultiGeometry` completo y fallback semántico en backend

- **Archivo:** `backend/src/infrastructure/loaders/kmz_polygon_loader.py`
- **Tareas:**
  1. Desacoplar la extracción de `<Polygon>` y `<LineString>` (sin `else` excluyente) para soportar placemarks
     mixtos y `MultiGeometry`.
  2. Reemplazar el `re.search` único de `LineString` por `re.findall(r"<LineString\b[^>]*>.*?</LineString>", blk)`
     iterando sobre todos los `<coordinates>` de cada línea, igual que `C:\proyectos\Inventario_Reservas\app.py`.
  3. Generar nombres deterministas (`pm_name` si hay un único segmento, `f"{pm_name} #{line_idx}"` o
     `f"{pm_name} #{line_idx}.{coord_idx}"` si hay múltiples) respetando el límite de longitud de columna.
  4. Implementar `_fluidos_color_by_name(pm_name)` y aplicarlo únicamente cuando el KML no define color/ancho
     explícito (`inline_l_col` ni `st_info["line_color"]`) y el archivo/placemark corresponda a Fluidos.
  5. Decodificar entidades HTML básicas en `<name>` (ej. `GAS &#38; COND Play VM` -> `GAS & COND Play VM`) usando
     `html.unescape`, garantizando nombres limpios y consistentes con Streamlit.
  6. Mantener fallback legacy si un placemark no tiene ni `<Polygon>` ni `<LineString>` pero sí `<coordinates>`.

### Fase 2 — Alineación de simplificación y grosor en frontend

- **Archivos:**
  - `frontend/mapeo-frontend/src/App.tsx`
  - `frontend/mapeo-frontend/src/components/map/InteractiveWellMap.tsx`
  - `frontend/mapeo-frontend/src/components/map/ContinuousGeoMap.tsx`
- **Tareas:**
  1. En `App.tsx`, cambiar la llamada de `FLUIDOS.kmz` de `simplify=false` a `simplify=true` pasando
     `kmzQueryParams.maxPoints` y `kmzQueryParams.targetEpsg` para que el slider `kmzDetail` actúe en tiempo real
     igual que en Streamlit.
  2. En `InteractiveWellMap.tsx`, usar `pm.line_width || 1.8` en lugar del literal fijo `1.8`.
  3. En `ContinuousGeoMap.tsx`, usar `pm.line_width || 1.5` en lugar del literal fijo `1.5`.

### Fase 3 — Documentación arquitectónica (ADRs)

- **Archivos:**
  - `docs/adr/ADR-034-ingesta-multigeometry-linestring-y-render-fluidos-kmz.md` (nuevo)
  - `docs/adr/README.md` (actualización de índice a 34 ADRs)
  - `docs/adr/ADR-033-paridad-arranque-mapas-kmz-y-limites-react-streamlit.md` (referencia cruzada)
- **Tareas:**
  1. Formalizar la regla de extracción completa de `MultiGeometry` (`LineString` + `Polygon`), normalización de
     entidades HTML en nombres KML, fallback semántico de Fluidos y simplificación parametrizada.

### Fase 4 — Blindaje con pruebas unitarias y compilación (sin ingesta)

- **Archivos:**
  - `backend/tests/test_kmz_multigeometry_fluidos.py` (nuevo)
- **Tareas:**
  1. Test contra `04-Poligonos KMZ/FLUIDOS_Jul-26.kmz` (solo lectura en memoria, sin BD) verificando:
     - Extracción exacta de **546 `LineString`** (1 `Faja Plegada`, 300 `GAS Play VM`, 1 `OIL Play VM`, 244
       `GAS & COND Play VM`).
     - Decodificación de `GAS &#38; COND Play VM` a `GAS & COND Play VM`.
     - Color y ancho extraídos de `#LineStyle00` (`#87415e`, `1.0`).
  2. Test sintético en memoria verificando:
     - Fallback `_fluidos_color_by_name` cuando el KML no trae `<Style>`.
     - Soporte de placemarks mixtos (`Polygon` + `LineString`).
  3. Ejecutar `venv\Scripts\pytest.exe` en `backend/` y `npm run build` en `frontend/mapeo-frontend/`.

---

## 3. Nota operativa post-implementación (acción manual diferida)

Una vez que el usuario decida y autorice explícitamente ejecutar una nueva ingesta de `04-Poligonos KMZ`
(`FLUIDOS_Jul-26.kmz`), la base de datos reemplazará los 4 registros previos por los 546 segmentos completos.
Este plan **no ejecuta ni dispara ninguna ingesta**.
