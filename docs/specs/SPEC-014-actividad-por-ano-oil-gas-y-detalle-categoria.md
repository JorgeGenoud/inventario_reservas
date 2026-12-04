---
id: SPEC-014
title: Paridad 1:1 de Actividad por Año (Oil / Gas) y Detalle por Categoría
status: IMPLEMENTED
updated_at: "2026-12-03"
related_adrs:
  - ADR-035
  - ADR-008
  - ADR-016
  - ADR-033
---

# SPEC-014 — Actividad por Año (Oil / Gas) y Detalle por Categoría

## 1. Alcance y Referencia Canónica

Reproducir exactamente el comportamiento de cálculo, estructura, estilos y navegación del módulo
`📊 Actividad por Año - Oil / Gas y detalle por categoría` de `C:\proyectos\Inventario_Reservas\app.py`
(`L16348-16507`, `L5348-5699`, `L5128-5340`, `L4741-5058`, `L15059-15094`) dentro de
`frontend/mapeo-frontend`.

## 2. Contrato de Datos y Reglas de Dominio (`src/domain/activityByYear.ts`)

### 2.1 Base de entrada y exclusión de `UPS`
- Entrada: `mapWells` de `MapeoTab` (inventario filtrado por sidebar + `qaqcSoloMapa` si aplica).
- Exclusión de `UPS` (`excludeUpsForMapeo(wells, marco)`):
  - Evalúa la **Categoría Nueva** del marco activo: `catSecNueva` en `SEC`, `catPrmsNueva` en `PRMS`.
  - Excluye registros cuyo valor normalizado (`trim().toUpperCase()`) sea `"UPS"` o coincida con
    `/^(OIL|GAS)\s*\|\s*UPS$/`.

### 2.2 Separación por fluido, años y conteo único
- Normalización de fluido: contiene `"GAS"` → `"Gas"`; cualquier otro valor → `"Oil"`.
- Categoría de agrupación: **siempre** Categoría Nueva del marco activo (`catSecNueva` o `catPrmsNueva`), con
  fallback `"(vacío)"`.
- Años: se toma `anioReal !== undefined ? anioReal : anio`, descartando valores nulos, `NaN` o `<= 0`. Cada fluido
  calcula su propio conjunto ordenado ascendente de años enteros.
- Conteo: `Pozo DBU` únicos (`Set` sobre `pozoDbu.trim()`, fallback al índice de fila solo si `pozoDbu` está vacío)
  agrupados por `(Año, Categoría)`.
- Orden de categorías: `CAT_RES_ORDER` (`PD`, `CDEP`, `PDNP`, `CDNP`, `PND`, `CND`, `PRO`, `POS`, `PND_J`, `PRO_J`,
  `POS_J`, `C1`..`C3`, `C1_P`..`C3-P`, `C1_E`..`C3_E`, `C1_NV`/`U1`..`U3`, `C1_SD`..`C3-SD`, `UPS`, `RecProsp`),
  con categorías no listadas al final ordenadas alfabéticamente.
- Filtro `soloConCambio`: aplicado exclusivamente en la tabla de detalle (`buildFluidActivityDataset` con
  `soloConCambio = true`), filtrando pozos con `cambioCategoria` distinto de `"Sin cambio"` (o cambio efectivo en
  el marco activo).
- Formateo numérico (`formatIntComma`): entero redondeado con coma de miles (ej. `1,234`), idéntico a
  `_format_int_comma` de Python.

## 3. Contrato Visual y de Interacción

### 3.1 Estructura del Expander y Guarda `colorMode`
- Expander: `📊 Actividad por Año - Oil / Gas y detalle por categoría` (`defaultExpanded={false}`).
- Encabezado de sección (`_section_title`):
  - `📊 Actividad por Año y Categoría Nueva {marco}`
  - Subtítulo: `"La actividad se divide por fluido. Cada fluido tiene su propio gráfico y su propia tabla de detalle
    por año y categoría."`
  - Borde izquierdo `6px solid #156082`, fondo `linear-gradient(90deg, #EAF3F6 0%, #FFFFFF 85%)`, `radius: 10px`.
- Si `colorMode !== 'CAT_RES'`: mostrar aviso informativo
  `"La vista separada Oil / Gas aplica cuando 'Color por' está configurado como CAT_RES."` y no renderizar bloques.
- Si `colorMode === 'CAT_RES'`: renderizar en flujo vertical de ancho completo primero **Oil** y luego **Gas**.
  Si un fluido no tiene pozos, mostrar aviso `"Sin datos para {Oil|Gas}."`.

### 3.2 Gráfico de Barras Apiladas (`ActivityFluidBarChart.tsx`)
- Subtítulo del bloque: `🛢️ Actividad por Año - Oil` / `🔥 Actividad por Año - Gas` con subtítulo
  `"Gráfico y tabla de detalle para {Oil|Gas}."` (`border-left: 4px solid #8FB6C3`, fondo `#FFFFFF`).
- SVG responsivo (`ResizeObserver`), altura fija `500px`, márgenes `l=72, r=28, t=42, b=120`.
- Barras apiladas (`barmode="stack"`): ancho relativo `0.72` sobre el slot del año, borde de segmento
  `rgba(255,255,255,0.65)` de `0.7px`, paleta `CAT_RES_COLORS_OIL` para Oil y `CAT_RES_COLORS_GAS` para Gas
  (fallback `#A5A5A5`).
- Etiquetas: sin números internos en los segmentos; total por año arriba de cada barra (`Arial 15px bold #111827`),
  formateado con `formatIntComma`.
- Escala Y: `yOffset = min(max(maxTotal * 0.035, 0.8), 18)`, `topRange = (maxTotal + yOffset) * 1.08`. Título
  `"N° Pozos"` (`17px Arial #111827`), sin ticks, sin grilla y sin línea de eje.
- Eje X: título `"Año"` (`17px Arial #111827`), línea `rgba(80,80,80,0.55)`, ticks exteriores, fuente `14px #374151`,
  rotación `-45°` cuando `years.length > 6` y `0°` en caso contrario.
- Tooltip flotante al pasar sobre cada segmento:
  - `Año: {año}`
  - `Categoría Nueva {marco}: {Fluido} | {Cat}`
  - `Pozos: {formatIntComma(n)}`

### 3.3 Leyenda Custom (`ActivityFluidLegend.tsx`)
- Centrada horizontalmente debajo del gráfico.
- Prefijo `{Oil|Gas} =>` (`12px`, `font-weight: 900`, `#156082`, `min-width: 52px`).
- Ítems en orden `CAT_RES_ORDER` (solo categorías presentes): cuadrado `12x12px` con borde
  `1px solid rgba(0,0,0,0.35)` y nombre corto sin prefijo (`Arial 11px #374151`).

### 3.4 Tabla de Detalle (`ActivityDetailTable.tsx`)
- Encabezado `<h4>` con texto `📋 Detalle {Oil|Gas} por Año y Categoría` y atributo `id` exacto:
  - Oil: `id="detalle-oil-por-ano-y-categoria"`
  - Gas: `id="detalle-gas-por-ano-y-categoria"`
- Deep-link: si `window.location.hash` coincide con alguno de estos IDs, el expander se abre automáticamente y hace
  `scrollIntoView({ behavior: 'smooth', block: 'start' })`.
- Tabla HTML (`Arial 12px #1f2937`, `border: 1px solid #D8DDE3`, `padding: 6px 7px`, `white-space: nowrap`):
  - Columnas: `Año` | categorías presentes con swatch `13x13px` (`border: 1px solid #444`) | `Total`.
  - Ceros mostrados como `"-"`; valores positivos con `formatIntComma`.
  - Encabezado `#EAF3F6`, filas pares `#F6F7F9`, columna `Total` `#EAF3F6` (`font-weight: 900`), fila `Total`
    `#DDEBF0` (`font-weight: 900`, `border-top: 2px solid #156082`).
  - Contenedor con `max-height: min(620px, 90 + totalFilas * 34px)` y `overflow: auto`.

## 4. Criterios de Verificación

1. `npm run build` (`tsc -b && vite build`) finaliza con código 0 y cero errores de TypeScript.
2. Validación determinista de casos borde en `activityByYear.ts`:
   - Exclusión de `UPS`, `Oil | UPS` y `Gas | UPS` por marco (`SEC` vs `PRMS`).
   - Deduplicación por `pozoDbu` (`nunique`).
   - Uso estricto de Categoría Nueva independientemente de `categoryMode`.
   - Separación de años Oil vs Gas sin años fantasma.
   - Aplicación de `soloConCambio` en la tabla de detalle.
3. Verificación de anclas DOM `#detalle-oil-por-ano-y-categoria` y `#detalle-gas-por-ano-y-categoria`.
