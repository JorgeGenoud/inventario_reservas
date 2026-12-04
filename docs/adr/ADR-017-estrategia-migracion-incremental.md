# ADR-017 — Estrategia de Migración Incremental (Fase 0→4) sin Big Bang

- **Binds:** `PLAN_MIGRACION_HEXAGONAL.md`, `REPORTE_PARIDAD_FRONTEND_HEXAGONAL.md`, `ANALISIS_MIGRACION_HEXAGONAL_FASTAPI_REACT.md`
- **Prevents:** reescritura completa en un solo paso (riesgo alto); migración parcial que rompe funcionalidad; falta de criterios de aceptación por fase
- **Rule:** La migración de Streamlit monolítico (~33.200 líneas) a Hexagonal + FastAPI + React se ejecuta en **4 fases incrementales** con layout congelado (paridad 1:1):

**Fase 0 — Validación del Mockup (Completada)**
- `mockup-react/` reproduce fielmente layout, jerarquía visual, paleta y controles de Streamlit
- 7 expanders Sidebar, Selector 2×2, 17 MultiSelect, 4 tabs principales, 4 sub-tabs Mapeo, KPI cards, barra rápida 6 capas, mapa SVG, animación, leyendas
- Validación con usuarios finales

**Fase 1 — Contrato API FastAPI (Completada)**
- Endpoints JSON reutilizando `src/loaders/`, `src/filters/`, `src/plots/` directamente
- 19 UC expuestos bajo `/api/v1/masters/*` + `/api/v1/load-inventory` + `/api/v1/releases/*`
- DTOs multi-valor para 17 filtros

**Fase 2 — Conexión Tab por Tab (Completada)**
- `MapeoTab` → `/map/wells`, `/gunbarrel`, `/eur/data`, `/inventory/data`, `/kpis`, `/filter/options`
- `PozosTipoTab` → `/pozos-tipo`, `/well-eur-gor-analytics`
- `ResRecTab` → `/resrec`
- `TecnicosTab` → `/tecnicos`
- Lazy fetch por pestaña activa

**Fase 3 — Paridad Completa (Completada)**
- Exportación Excel/TXT (14+2 formatos) streaming
- QA/QC, Clasificación, Balance, PA Compare
- Versiones históricas (UC-13), Animación export (UC-18)
- Gun Barrel 2D interactivo (UC-17)

**Criterio de aceptación por fase:** `npm run build` (exit 0) + `ast.parse` backend (AST_OK) + E2E manual vs Streamlit.

**No hay Fase 4** — migración completada y verificada 19/11/2026.
- **Status:** [ADOPTED] — 100% ejecutado y verificado

## Consecuencias

- **Pro:** Riesgo mínimo. Cada fase entrega valor usable. Rollback trivial (volver a Streamlit).
- **Con:** Tiempo total mayor (~8 semanas). Requiere mantener dos stacks paralelos durante migración.
- **Adopción:** Completada. `REPORTE_PARIDAD_FRONTEND_HEXAGONAL.md` documenta paridad 100%.
