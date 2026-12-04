---
id: SPEC-015
title: Paridad 1:1 del Resumen de Clasificación de Pozos SEC / PRMS
status: IMPLEMENTED
updated_at: "2026-12-03"
related_adrs:
  - ADR-036
  - ADR-008
  - ADR-016
  - ADR-035
---

# SPEC-015 — Resumen de Clasificación de Pozos SEC / PRMS

## 1. Alcance y Referencia Canónica

Reproducir exactamente el comportamiento de cálculo, controles, tablas, notas y gráficos de la sección
`📋 Resumen de clasificación de pozos SEC / PRMS` de `C:\proyectos\Inventario_Reservas`:
- `src/visualization/classification_summary.py` (`L1-163`)
- `src/ui/sections/classification_summary.py` (`L1-761`)
- `app.py` (`L16510-16538`)

## 2. Contrato de Dominio (`src/domain/classificationSummary.ts`)

### 2.1 Normalización y columna fuente
- `classificationSourceColumn(marco, categoryMode)`:
  - `PRMS` + `PREVIA` → `"CatRes_PRMS_Previa"`
  - `PRMS` + `NUEVA` → `"CatRes_PRMS_Nueva"`
  - `SEC` + `PREVIA` → `"CatRes_Previa"`
  - `SEC` + `NUEVA` → `"CatRes_Nueva"`
- `normalizeReserveResourceCategory(value)`:
  - Quita prefijo antes de `|`, recorta espacios, pasa a mayúsculas, elimina espacios internos y convierte `_` en `-`.
  - Mapea aliases sin guion: `C1P→C1-P`, `C2P→C2-P`, `C3P→C3-P`, `C1SD→C1-SD`, `C2SD→C2-SD`, `C3SD→C3-SD`.

### 2.2 Preparación y conteo único
- `prepareClassificationSummaryData(wells, marco, categoryMode)`:
  - Normaliza categoría y fluido (`Oil`, `Gas`, `Otros` en ese orden).
  - Cuenta `upsRows` (filas con categoría `"UPS"`) y las excluye de `work`.
  - Calcula `visibleFluids` presentes en `work` en orden `["Oil", "Gas", "Otros"]`.
  - Calcula `totalUnique` como `nunique` de `pozoDbu` no vacío en `work`.
- `summaryUniqueCount(work, categories, fluid?)`:
  - Cuenta `pozoDbu` distintos no vacíos cuyas filas pertenezcan a `categories` (y al `fluid` opcional).
- Conjuntos canónicos:
  - Reservas: `provedDeveloped = {"CDEP", "CDNP"}`, `provedUndeveloped = {"CND"}`, `probable = {"PRO"}`,
    `possible = {"POS"}`.
  - PRMS: Contingentes `{"C1-P"}`, `{"C2-P"}`, `{"C3-P"}`; Prospectivos `{"U1"}`, `{"U2"}`, `{"U3"}`; Fuera de
    proyecto `{"C1-SD"}`, `{"C2-SD"}`, `{"C3-SD"}`.
- Categorías no clasificadas: categorías no vacías en `work` fuera de `classifiedCategories` (`provedTotal | probable
  | possible` en SEC; más `C1-P..C3-P`, `U1..U3`, `C1-SD..C3-SD` en PRMS).

## 3. Contrato Visual y de Interacción

### 3.1 Encabezado, Metadatos y Controles
- Expander externo `📋 Resumen de clasificación de pozos SEC / PRMS` (`defaultExpanded={false}`).
- Toggle `Calcular y mostrar resumen` (`false` por defecto); caption apagado:
  `"Activá el cálculo para generar KPI, gráfico Oil/Gas y tablas auditables."`
- Encabezado `_section_title`: `📋 Resumen {marco} de pozos por clasificación` + subtítulo
  `"Conteo de pozos. Respeta Nueva/Previa, filtros y Fluido Principal."`
- Caption exacto:
  `Categoría: {Nueva|Previa} | Fuente: {sourceCol} | Fluidos visibles: {lista} | Base: {totalUnique} pozos | UPS excluidos: {upsRows}.`
- Alerta informativa de que todos los valores representan cantidad de pozos o posiciones, no volúmenes.
- 2 checkboxes:
  - `Incluir Probadas desarrolladas` (`true` por defecto).
  - `Mostrar desglose de Probadas` (`false` por defecto).
- 3 KPIs: `1P`, `2P`, `3P` con formato `formatIntComma`.

### 3.2 Tablas Corporativas (`ClassificationSummaryTable.tsx`)
- Columnas: `Clasificación` | `N° de Pozos` | `{fluid} · N° de Pozos` por cada fluido visible.
- Estilos exactos `_render_summary_table`: header `#156082` blanco bold, borde `#C9D8DE` `radius: 10px`, zebra
  `#FFFFFF` / `#F3F8FA`, hover `#E7F1F5`, números `#156082` `font-weight: 800` con coma de miles.

### 3.3 Notas Destacadas (`ClassificationSummaryNote.tsx`)
- Tono `info`: fondo `#EAF3F6`, borde izquierdo `5px solid #156082`, texto `#1F2937`, ícono `ℹ️`.
- Tono `warning`: fondo `#FFF4E5`, borde izquierdo `5px solid #E67E22`, texto `#7C2D12`, ícono `⚠️` (cuando
  `Incluir Probadas desarrolladas` está desmarcado).

### 3.4 Gráficos de Barras Verticales (`ClassificationVerticalBarChart.tsx`)
- Variante principal (`_render_vertical_total_chart`): altura `470px`, márgenes `l=78, r=78, t=110, b=90`, eje Y
  `"N° de Pozos"` con grid `#E5E7EB` y techo `max * 1.25`, eje X con línea `#9CA3AF` y labels `16px`.
  - Si coexisten `Oil` y `Gas`: 3 paneles en fila (`Total`, `Oil`, `Gas`). Si hay 1 fluido: 1 panel con el título
    completo (`"Cantidad de pozos por clasificación"` o `"Cantidad de pozos acumulada: 1P / 2P / 3P"`).
  - Sin desglose: barras `#156082` (borde `#000000`), valores bold afuera arriba con coma de miles.
  - Con desglose (`Mostrar desglose de Probadas`): barra `Probadas` apilada en `Probadas Desarrolladas` (abajo) y
    `Probadas No Desarrolladas` (arriba), leyenda horizontal superior, valores internos (`#111827` / `#FFFFFF`),
    callouts con flecha cuando un segmento `< 18%` de `Probadas`, colores `#8FB6C3`/`#156082` en `Total` y
    `CAT_RES_COLORS_OIL`/`CAT_RES_COLORS_GAS` en `Oil`/`Gas`, tooltip flotante.
- Variante por fluido PRMS (`_render_vertical_fluid_charts`): altura `350px`, 1 panel por fluido (`Oil`, `Gas`),
  colores por categoría de la paleta del fluido, `tickangle=-25`, eje Y `"Pozos únicos"`, valores afuera.

### 3.5 Acumulado 1P/2P/3P, Bloques PRMS y No Clasificadas
- Expander `Resumen acumulativo 1P / 2P / 3P` (`defaultExpanded={true}`): tabla + nota `1P = Probadas // 2P = 1P +
  Probables // 3P = 2P + Posibles` + gráficos `Total / Oil / Gas`.
- Solo `PRMS`:
  - `🟤 Recursos contingentes`: 3 KPIs (`1C/2C/3C`) + gráfico total + expanders `Detalle de recursos contingentes` y
    `Resumen acumulativo 1C / 2C / 3C`.
  - `🔎 Recursos prospectivos`: gráfico total (`U1/U2/U3`) + expander `Detalle de recursos prospectivos`.
  - `◻️ Fuera de proyecto`: gráfico total (`C1-SD/C2-SD/C3-SD`) + expander `Detalle de pozos fuera de proyecto`.
- Ambos marcos: expander `⚠️ Categorías {marco} no clasificadas` (`defaultExpanded={false}`).

## 4. Criterios de Verificación

1. `tsc -b && vite build` sin errores.
2. Pruebas deterministas sobre `classificationSummary.ts` verificando normalización/aliases, `UPS excluidos`,
   `nunique` en uniones `1P/2P/3P` y `1C/2C/3C`, toggle `includeProvedDeveloped`, PRMS completo y no clasificadas.
