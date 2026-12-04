# ADR-035 — Paridad 1:1 de Actividad por Año (Oil / Gas) y Tablas de Detalle por Categoría

- **Estado:** `ACCEPTED / IMPLEMENTED` — Actualizado: `2026-12-03`
- **Relacionado con:** [ADR-008](ADR-008-frontend-mapa-isotropico-svg.md),
  [ADR-016](ADR-016-selector-2x2-control-vista.md),
  [ADR-033](ADR-033-paridad-arranque-mapas-kmz-y-limites-react-streamlit.md)
- **Previene:** discrepancias de conteo entre Streamlit y React (pozos duplicados, inclusión de `UPS` o desacople con
  `qaqc_solo_mapa`); pérdida de paridad visual en los gráficos de barras apiladas Oil y Gas; desalineación de colores
  y orden de categorías; pérdida de anclas de navegación `#detalle-oil-por-ano-y-categoria` y
  `#detalle-gas-por-ano-y-categoria`.

## Contexto

En el proyecto de referencia (`C:\proyectos\Inventario_Reservas\app.py`), la sección desplegable
`📊 Actividad por Año - Oil / Gas y detalle por categoría` presenta a ancho completo el bloque **Oil** seguido del
bloque **Gas**, cada uno compuesto por un gráfico de barras apiladas de `500px`, una leyenda horizontal custom
(`Oil =>` / `Gas =>`) y una tabla HTML de doble entrada (`Año × Categoría`) con ancla de navegación directa.

La implementación previa en `frontend/mapeo-frontend/src/components/charts/ActivityStackedChart.tsx` presentaba diez
brechas estructurales y de cálculo respecto del legacy: disposición en 2 columnas estrechas, ausencia de guarda para
`colorMode !== 'CAT_RES'`, uso de `wells` sin excluir `UPS` ni respetar `qaqcSoloMapa`, dependencia de `categoryMode`
en lugar de usar siempre la Categoría Nueva del marco activo, conteo de filas crudas en lugar de `Pozo DBU` únicos
(`nunique`), años compartidos con fallback mock `[2024..2028]`, gráfico CSS de `150px` en vez de `500px`, leyenda sin
prefijo de fluido, tabla sin anclas ni estilos legacy, y omisión del filtro `solo_con_cambio` en la tabla.

## Decisión

1. **Cálculo determinista en módulo de dominio puro (`src/domain/activityByYear.ts`):**
   - Operar sobre `mapWells` (ya filtrado por sidebar y `qaqcSoloMapa`) excluyendo `UPS` (y variantes `Oil | UPS` /
     `Gas | UPS`) según la Categoría Nueva del marco activo (`CatRes_Nueva` en SEC, `CatRes_PRMS_Nueva` en PRMS).
   - Normalizar el fluido principal (`Gas` si contiene `"GAS"`, `Oil` en caso contrario) y separar `Oil` y `Gas` de
     forma independiente, calculando los años válidos de cada fluido sin fallback artificial.
   - Deduplicar estrictamente por `pozoDbu` (`nunique`) por `(Año, Categoría Nueva)`, ordenar categorías según
     `CAT_RES_ORDER` y aplicar `soloConCambio` en la tabla de detalle cuando `resaltarCambios` esté activo.
2. **Renderizado en SVG responsivo nativo (sin agregar `plotly.js`):**
   - Mantener la convención arquitectónica de `mapeo-frontend` (SVG puro con `ResizeObserver`, igual que
     `ResRecStackedBarChart.tsx`), evitando ~3.5 MB extra en el bundle.
   - Replicar fielmente la geometría y estética legacy: altura `500px`, márgenes `l=72, r=28, t=42, b=120`, barras con
     ancho relativo `0.72` y borde `rgba(255,255,255,0.65)`, totales superiores con offset adaptativo
     `min(max(maxTotal * 0.035, 0.8), 18)` sin etiquetas internas, eje Y sin ticks ni grilla, eje X con rotación
     `-45°` cuando existan más de 6 años, tooltip flotante sobre el segmento y leyenda custom `Oil =>` / `Gas =>`.
3. **Paridad de anclas y estilos de tablas de detalle:**
   - Renderizar encabezados `<h4>` con `id="detalle-oil-por-ano-y-categoria"` e `id="detalle-gas-por-ano-y-categoria"`
     y soporte de auto-expansión y desplazamiento suave cuando la URL incluya cualquiera de esos hashes.
   - Replicar los estilos legacy de `_build_double_entry_legend_html`: paletas `CAT_RES_COLORS_OIL` /
     `CAT_RES_COLORS_GAS`, `"-"` para ceros, separador de miles coma (`1,234`), encabezado `#EAF3F6`, zebra `#F6F7F9`,
     columna `Total` `#EAF3F6` y fila `Total` `#DDEBF0` con borde superior `2px solid #156082`.

## Consecuencias

- **Pro:** Paridad funcional, numérica y visual 1:1 con `Inventario_Reservas`; consistencia instantánea `O(N)` con el
  mapa sin latencia de red adicional; cero dependencias npm nuevas; soporte de deep-linking por hash.
- **Con:** No incluye la barra `modebar` nativa de Plotly (zoom de caja/descarga PNG); si se requiere exportación de
  imagen en el futuro, podrá añadirse como acción dedicada sin acoplar el bundle a `plotly.js`.

## Trazabilidad en Código

- `docs/specs/SPEC-014-actividad-por-ano-oil-gas-y-detalle-categoria.md`
- `frontend/mapeo-frontend/src/domain/activityByYear.ts`
- `frontend/mapeo-frontend/src/components/charts/ActivityStackedChart.tsx`
- `frontend/mapeo-frontend/src/components/charts/ActivityFluidBarChart.tsx`
- `frontend/mapeo-frontend/src/components/charts/ActivityFluidLegend.tsx`
- `frontend/mapeo-frontend/src/components/charts/ActivityDetailTable.tsx`
- `frontend/mapeo-frontend/src/components/tabs/MapeoTab.tsx`
