# ADR-016 — Selector 2×2 (Marco × Categoría × Color × Etiqueta) como Control de Vista Central

- **Binds:** `build_view_dataframe()`, `_unify_nivel_column()`, `Sidebar.tsx` (`Selector` grid 2×2), `MapeoTab.tsx`
- **Prevents:** proliferación de parámetros de vista dispersos; inconsistencia entre selector y renderizado; estado de vista no serializable
- **Rule:** El **Selector 2×2** (`🎛️ Selector` en Sidebar) es el **único control de vista** que define cómo se renderiza el inventario. Sus 4 dimensiones son **independientes y ortogonales**:

| Posición | Control | Opciones | Clave estado | Impacto |
|----------|---------|----------|--------------|---------|
| Fila 1, Col 1 | **Marco** | `SEC`, `PRMS` | `clasificacion_mode_ui` | Columnas de categoría, exclusión UPS, RES-REC, Técnicos |
| Fila 1, Col 2 | **Ver categoría** | `NUEVA`, `PREVIA` | `category_mode_ui` | `Categoria_Activa` = Nueva o Previa |
| Fila 2, Col 1 | **Color por** | `CAT_RES`, `LANDING`, `AREA`, `POTI`, `AÑO` | `color_mode_ui` | `GrupoColor` en mapa, leyendas, Gun Barrel, animación |
| Fila 2, Col 2 | **Etiqueta por** | `PAD`, `POZO`, `NINGUNA` | `label_mode_ui` | `TextoEtiqueta` en mapa y Gun Barrel |

El estado se persiste en `session_state` (Streamlit) / `localStorage` (React) y se propaga a todos los casos de uso via `MultiFilterInventoryRequest`. Cambiar cualquier dimensión dispara recálculo de `view_df` y re-render completo.
- **Status:** [ADOPTED] — verificado en `app.py` (L2243–2259, L22062–22139), `build_view_dataframe()`, `Sidebar.tsx`, `App.tsx`

## Consecuencias

- **Pro:** Vista única y predecible. Estado serializable. Fácil testeo (4×2×5×3 = 120 combinaciones).
- **Con:** Acopla lógica de renderizado a 4 dimensiones. Cambiar una afecta múltiples visualizaciones.
- **Adopción:** 100% implementado. `build_view_dataframe()` resuelve todas las combinaciones. React replica exactamente el comportamiento Streamlit.
