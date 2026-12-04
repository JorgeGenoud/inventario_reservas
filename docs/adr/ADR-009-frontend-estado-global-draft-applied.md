# ADR-009 — Separación Estricta Estado Global React: `draftFilters` vs `appliedFilters` + `useReducer` para Wizard Promoción

- **Binds:** `App.tsx`, `Sidebar.tsx`, `MapeoTab.tsx`, `PromotionWizard.tsx`, `AppConfigContext.tsx`, `DataSectionPanel.tsx`, `ActualQuarterModal.tsx`
- **Prevents:** parpadeo de UI al escribir en filtros; filtros aplicados parcialmente sin confirmación; estado de promoción inconsistente entre pasos; dispersión o valores desincronizados de configuración global (`q_actual`) entre componentes
- **Rule:**
  1. El estado de filtros del Sidebar se separa en dos objetos inmutables: `draftFilters` (edición en tiempo real, sin afectar al tablero) y `appliedFilters` (aplicados al presionar **Aplicar filtros**). El botón **Limpiar filtros** resetea `draftFilters` a vacíos.
  2. El Wizard de Promoción (`PromotionWizard.tsx`) usa `useReducer` con 5 pasos explícitos (`mapping → review → confirm → execute → rollback`) y transiciones validadas, persistiendo el `mappingPlan` entre pasos para recuperación ante fallo.
  3. **Configuración Global Compartida (`AppConfigProvider` - ADR-024):** El árbol de componentes se envuelve en `AppConfigProvider` en `main.tsx`. Al arrancar, el cliente recupera `q_actual` del backend (`GET /api/v1/config`). En el panel de datos (`DataSectionPanel`), el botón inferior "Actual" muestra dicho valor (ej. `Actual: Q3`). Al presionarlo se despliega `ActualQuarterModal` con la leyenda *"Seleccionar Trimestre"*. Si se selecciona un Q distinto de `q_actual`, un Alert rojo advierte que el dato actual pasará a histórico requiriendo confirmación `[ Sí ]` / `[ No ]`. Al confirmar `[ Sí ]`, se actualiza el backend vía `POST /api/v1/config/rollover-quarter` (ver ADR-025) y se propaga el nuevo `q_actual` reactivamente en todo el frontend.
- **Status:** [ADOPTED / UPDATED] — verificado en `frontend/mapeo-frontend/src/App.tsx`, `Sidebar.tsx`, `application/context/AppConfigContext.tsx` y `DataSectionPanel.tsx`

## Alternativas Consideradas

1. **`useState` único para filtros:** Cada cambio dispara recálculo del tablero. Muy lento y confuso para el usuario.
2. **`useReducer` para filtros:** Overhead para estado simple de 17 claves. `useState` separado es más claro.
3. **URL como fuente de verdad (deep linking):** Se deja como `Deferred` para fase futura. Requiere sincronizar 37+ parámetros en URL.

## Consecuencias

- **Pro:** UX fluida: el usuario edita filtros sin que el mapa parpadee. Confirmación explícita = acción deliberada. Wizard de promoción seguro con rollback automático.
- **Con:** Duplicación de estado (`draft` + `applied`). Requiere sincronización manual.
- **Adopción:** 100% implementado. `Sidebar.tsx` gestiona `draftFilters`, `App.tsx` gestiona `appliedFilters` y dispara `fetchMapWells`, `fetchKpis`, `fetchInventoryTable` en paralelo al aplicar.
