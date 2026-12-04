# ADR-036 — Paridad 1:1 del Resumen de Clasificación de Pozos SEC / PRMS

- **Estado:** `ACCEPTED / IMPLEMENTED` — Actualizado: `2026-12-03`
- **Relacionado con:** [ADR-008](ADR-008-frontend-mapa-isotropico-svg.md),
  [ADR-016](ADR-016-selector-2x2-control-vista.md),
  [ADR-035](ADR-035-paridad-actividad-por-ano-oil-gas-y-detalle-categoria.md)
- **Previene:** discrepancias de conteo entre Streamlit y React en el resumen SEC/PRMS (mezcla indebida de códigos
  `PD`/`PND`/`C1-SD`, conteo de filas crudas en lugar de `Pozo DBU` únicos `nunique`, sumas aritméticas en lugar de
  unión de conjuntos para `1P/2P/3P` y `1C/2C/3C`); pérdida de metadatos (`Fuente: CatRes_...` y `UPS excluidos`);
  ausencia de callouts `< 18%` en el desglose de Probadas; ausencia de bloques PRMS (Prospectivos, Fuera de proyecto)
  y de categorías no clasificadas.

## Contexto

En `C:\proyectos\Inventario_Reservas` (`src/visualization/classification_summary.py` y
`src/ui/sections/classification_summary.py`), el expander `📋 Resumen de clasificación de pozos SEC / PRMS` calcula
bajo demanda conteos de pozos únicos (`Pozo DBU`) sobre el inventario filtrado (`filtered_df`), excluyendo `UPS`
después de contabilizarlo, y respetando marco (`SEC` / `PRMS`), momento (`Nueva` / `Previa`) y `Fluido Principal`.

La implementación anterior en `frontend/mapeo-frontend/src/components/sections/ClassificationSummarySection.tsx`
divergía en ocho aspectos: incluía códigos fuera del contrato (`PD`, `PDNP`, `PND`, `PRO_J`, `POS_J`, y mezclaba
`C1-SD` dentro de contingentes), no aplicaba el diccionario de aliases (`C1P→C1-P`, `C1SD→C1-SD`), contaba filas
crudas en lugar de `nunique` sobre uniones de conjuntos, omitía `Fuente` en el caption, usaba un mini-SVG `320×260`
sin callouts `< 18%` ni tooltips, omitía tono `warning` en notas y carecía de los bloques PRMS de Recursos
prospectivos, Fuera de proyecto y Categorías no clasificadas.

## Decisión

1. **Motor de dominio puro en frontend (`src/domain/classificationSummary.ts`):**
   - Implementar `normalizeReserveResourceCategory`, `classificationSourceColumn`, `prepareClassificationSummaryData`,
     `summaryUniqueCount` (`nunique` sobre `pozoDbu` no vacío), `buildSummaryTable` y `buildUnclassifiedTable` con
     paridad exacta respecto a `src/visualization/classification_summary.py`.
   - Mantener estrictamente los conjuntos canónicos legacy: `Probadas desarrolladas = {CDEP, CDNP}`,
     `Probadas no desarrolladas = {CND}`, `Probables = {PRO}`, `Posibles = {POS}`; en PRMS, Contingentes
     `{C1-P, C2-P, C3-P}`, Prospectivos `{U1, U2, U3}` y Fuera de proyecto `{C1-SD, C2-SD, C3-SD}`.
   - Recibir `wells` (inventario filtrado con `UPS` aún presente) para reportar `UPS excluidos` con exactitud y luego
     excluir `UPS` del universo `work`.
2. **Subcomponentes modulares en SVG responsivo nativo (`src/components/sections/classification/`):**
   - Reproducir el estilo corporativo `#156082` de `_render_summary_table`, las notas con tonos `info` (`#156082`) y
     `warning` (`#E67E22`) de `_render_summary_note`, y los gráficos verticales en SVG responsivo (`470px` para
     reservas y totales PRMS; `350px` con `tickangle=-25` para gráficos por fluido PRMS).
   - Implementar en `ClassificationVerticalBarChart.tsx` el apilado de `Probadas` con etiquetas internas, callouts con
     flecha cuando un segmento ocupa `< 18%` de `Probadas`, leyenda superior y tooltip interactivo.
3. **Cobertura completa SEC y PRMS + Categorías no clasificadas:**
   - Renderizar todos los bloques PRMS (Contingentes, Prospectivos, Fuera de proyecto) y el expander
     `⚠️ Categorías {SEC|PRMS} no clasificadas` en ambos marcos.

## Consecuencias

- **Pro:** Paridad 100 % numérica y visual con `Inventario_Reservas`; eliminación de doble conteo y falsos positivos
  en categorías; arquitectura modular y testeable sin sumar dependencias externas al bundle.
- **Con:** Si un dataset usa códigos legacy distintos (`PD`/`PND` en lugar de `CDEP`/`CDNP`/`CND`), estos aparecerán
  explícitamente auditados en `⚠️ Categorías {marco} no clasificadas`, igual que en Streamlit.

## Trazabilidad en Código

- `docs/specs/SPEC-015-resumen-clasificacion-sec-prms.md`
- `frontend/mapeo-frontend/src/domain/classificationSummary.ts`
- `frontend/mapeo-frontend/src/components/sections/classification/ClassificationSummaryTable.tsx`
- `frontend/mapeo-frontend/src/components/sections/classification/ClassificationSummaryNote.tsx`
- `frontend/mapeo-frontend/src/components/sections/classification/ClassificationVerticalBarChart.tsx`
- `frontend/mapeo-frontend/src/components/sections/classification/ClassificationPrmsResources.tsx`
- `frontend/mapeo-frontend/src/components/sections/ClassificationSummarySection.tsx`
