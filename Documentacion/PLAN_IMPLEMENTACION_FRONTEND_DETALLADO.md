# Plan de Implementación Detallado: Frontend React (Hexagonal)

Este plan integra la resolución del **Punto 1** (Deuda de componentes y estilos críticos) dentro del cronograma general de migración, asegurando el cumplimiento del 100% de los RELEVAMIENTOS.

## Cronograma de Ejecución: Fase 4 (Frontend)

### Semana 1: Resolución del Punto 1 (Cierre de Brecha vs Docs)

| Día | Actividad Crítica | Entregable | Criterio de Aceptación (RELEVAMIENTO) |
|---|---|---|---|
| 1 | **Mapa y Hook Core** | `useMapFigure.ts` + `MapFigure.tsx` | LCP < 2.5s, render de 10k+ trazas |
| 2 | **Diseño y Leyenda** | `Legend.tsx` con dual Oil/Gas | Colores HEX exactos (#FF6B6B / #4ECDC4) |
| 3 | **Persistencia de Tabs** | Patrón 1: Persistente (localStorage) | State persiste tras recarga manual |
| 4 | **Inventario UI Restante** | 6 componentes (QAQC, Config, GunBarrel, EUR) | Snapshot test 100% match design system |
| 5 | **A11y y Performance** | Auditoría con Lighthouse y Playwright | Accessibility Score > 90%, FID < 120ms |

### Semana 2: Integración con Casos de Uso y API

| Actividad | Descripción | Dependencia |
|---|---|---|
| **Consumo de API** | Integrar `useExportService` con `/api/v1/export` | RELEVAMIENTO_export.md |
| **Flujo de Promoción** | Implementar `PromotionWizard` consumiendo `/api/v1/promotion` | RELEVAMIENTO_validacion.md |
| **Filtros Globales** | Conectar `FilterPanel` con los 37 FILTER_KEYS | RELEVAMIENTO_componentes.md |
| **Sincronización de Estado** | Validar que el cambio de fuente invalide caches en UI | RELEVAMIENTO_estado_sesion.md |

---

## Estrategia de Deuda Técnica CERO
1.  **TDD (Test Driven Development)**: No se avanza al siguiente componente si el actual no tiene tests de snapshot y unitarios passing.
2.  **Validación de Estilos**: Uso estricto de variables CSS/Styled-components basadas en la paleta de 9 colores HEX.
3.  **Agnosticismo de Datos**: Los componentes reciben DTOs (Data Transfer Objects) definidos en el dominio, no objetos de API directos.

## Checklist de Salida (Fase 4)
- [ ] 28/28 componentes UI implementados.
- [ ] 17/17 reglas de negocio reflejadas en la validación visual.
- [ ] Patrón de Tabs documentado y verificado por usuarios.
- [ ] Performance benchmarks cumplidos (<20% overhead vs Streamlit).
