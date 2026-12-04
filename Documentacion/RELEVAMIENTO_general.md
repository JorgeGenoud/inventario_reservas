# RELEVAMIENTO GENERAL: Lista Completa de Documentos Identificados

**Fecha:** 16/11/2026  
**Proyecto:** App_Mapeo_Inventario_Reservas  
**Épica:** 356065 - Revamping App Reservas  
**Total de Documentos:** 17  
**Estado General:** 2/17 generados (12%), 15/15 pending

---

## 1. Propósito

Este documento resume todos los `RELEVAMIENTO_` documents identificados durante el análisis de migración de Streamlit a FastAPI + React. Proporciona una visión panorámica del alcance completo necesario para la migración exacta de la aplicación.

---

## 2. Matriz Completa de 17 Documentos RELEVAMIENTO

| # | Documento | Enfoque Principal | Prioridad | Generado | Próximo Paso |
|---|-----------|-------------------|-----------|----------|-------------|
| **1** | `RELEVAMIENTO_estado_sesion.md` | Mapeo 41 keys `st.session_state` → React state | **Crítica** | ✅ 100% | Componente React `useFillerPanelState()` |
| **2** | `RELEVAMIENTO_flujo_datos.md` | 14 etapas flujo datos Excel → UI React | **Crítica** | ✅ 100% | Servicios FastAPI endpoints |
| **3** | `RELEVAMIENTO_navegacion.md` | Nav specification y routing entre secciones | Alta | ❌ Pending | Definir `NavComponent` + `useSection` hook |
| **4** | `RELEVAMIENTO_componentes.md` | Componentes UI specifics (MetricCard, Download, etc.) | Alta | ❌ Pending | Implementar 10 componentes clave |
| **5** | `RELEVAMIENTO_tabs.md` | Tabs behavior `on_change="rerun"` y subpestañas | Media | ❌ Pending | Patrones `TabPanel` + `StaleIndicator` |
| **6** | `RELEVAMIENTO_export.md` | 14 formatos Excel + 2 TXT exportación | Media | ❌ Pending | `ExcelExportService` completado |
| **6** | `RELEVAMIENTO_validacion.md` | Validación de fuentes, firmas metadata vs SHA-256 | Alta | ❌ Pending | `SourceSignatureValidator` servicio |
| **7** | `RELEVAMIENTO_theme.md` | Theme specification dark/light con colores exactos | Baja | ❌ Pending | `ThemeProvider` + CSS variables |
| **8** | `RELEVAMIENTO_config.md` | App config y 7 variables de entorno (MAPEO_DATA_DIR, etc.) | Media | ❌ Pending | `AppConfig` con Zod validación |
| **8** | `RELEVAMIENTO_azure.md` | Integración Azure Boards (epic 356065 + 5 hijos) | Baja | ❌ Pending | `WorkItemTracker` servicio |
| **10** | `RELEVAMIENTO_git.md` | Git workflow ramas (main, backup, feature/356065) | Baja | ❌ Pending | `GitBranchManager` flujo |
| **11** | `RELEVAMIENTO_pruebas.md` | Estrategia testing React (410 tests pytest base) | Media | ❌ Pending | `test/react/` + `jest.config` |
| **12** | `RELEVAMIENTO_rendimiento.md` | Benchmarks LCP/TTFB/CLS (CLS 0.29 vs 0.25 umbral) | Baja | ❌ Pending | `web-vitals` reportes automatizados |
| **13** | `RELEVAMIENTO_python.md` | Compatibilidad Python 3.14.7 + FutureWarning pandas | Baja | ❌ Pending | `pythonVersionValidator` shim |
| **14** | `RELEVAMIENTO_datapath.md` | Resolución rutas datos OneDrive fuera del clon Git | Baja | ❌ Pending | `DataPathResolver` priorización |
| **15** | `RELEVAMIENTO_modularizacion.md` | Estado después commit c9727c9 (app.py: 25,992 → 22,982 lines) | Baja | ❌ Pending | `ModularizationState` interface |
| **16** | `RELEVAMIENTO_integracion.md` | Integraciones externas (Azure DevOps work items, .gitignore datos) | Baja | ❌ Pending | `AzureBoardsIntegration` servicio |
| **17** | `RELEVAMIENTO_resumen.md` | Resumen ejecutivo, roadmap y roadmap de sprints | Alta | ❌ Pending | Documento final de cierre |

---

## 3. Distribución por Prioridad

| Prioridad | Cantidad | Documentos |
|-----------|----------|------------|
| **Crítica** (obligatoria para MVP) | 2 | 1. RELEVAMIENTO_estado_sesion.md<br>2. RELEVAMIENTO_flujo_datos.md |
| **Alta** (necesaria para funcionalidad completa) | 4 | 3. RELEVAMIENTO_navegacion.md<br>4. RELEVAMIENTO_componentes.md<br>6. RELEVAMIENTO_validacion.md<br>17. RELEVAMIENTO_resumen.md |
| **Media** (necesaria para producción) | 5 | 5. RELEVAMIENTO_tabs.md<br>6. RELEVAMIENTO_export.md<br>8. RELEVAMIENTO_config.md<br>11. RELEVAMIENTO_pruebas.md<br>12. RELEVAMIENTO_rendimiento.md |
| **Baja** (mejora continua) | 6 | 7. RELEVAMIENTO_theme.md<br>8. RELEVAMIENTO_config.md (dup count)<br>9. RELEVAMIENTO_azure.md<br>10. RELEVAMIENTO_git.md<br>13. RELEVAMIENTO_python.md<br>14. RELEVAMIENTO_datapath.md<br>15. RELEVAMIENTO_modularizacion.md<br>16. RELEVAMIENTO_integracion.md |

**Nota:** RELEVAMIENTO_validacion.md y RELEVAMIENTO_config.md aparecen en ambas listas (alta prioridad y media) por su doble importancia.

---

## 4. Distribución por Estado

| Estado | Cantidad | Porcentaje |
|--------|----------|------------|
| ✅ Generado | 2 | 11.8% |
| ⏳ Pending | 15 | 88.2% |
| **Total** | **17** | **100%** |

---

## 5. Roadmap Sugerido (Sprints)

### **Sprint 1 (Semanas 1-2): Documentos Críticos**
- ✅ RELEVAMIENTO_estado_sesion.md (ya generado)
- ✅ RELEVAMIENTO_flujo_datos.md (ya generado)
- ⬜ RELEVAMIENTO_validacion.md - Validación firmas fuentes
- ⬜ RELEVAMIENTO_resumen.md - Roadmap ejecutivo

### **Sprint 2 (Semanas 3-4): Documentos Alta Prioridad**
- ⬜ RELEVAMIENTO_navegacion.md - Nav specification
- ⬜ RELEVAMIENTO_componentes.md - Componentes UI
- ⬜ RELEVAMIENTO_tabs.md - Tabs behavior
- ⬜ RELEVAMIENTO_export.md - 14 formatos export

### **Sprint 3 (Semanas 5-6): Documentos Media Prioridad**
- ⬜ RELEVAMIENTO_config.md - Variables de entorno
- ⬜ RELEVAMIENTO_export.md - Repetido (superposición con Sprint 2)
- ⬜ RELEVAMIENTO_pruebas.md - Estrategia testing
- ⬜ RELEVAMIENTO_rendimiento.md - Benchmarks CLS

### **Sprint 4 (Semanas 7-8): Documentos Baja Prioridad**
- ⬜ RELEVAMIENTO_theme.md - Theme dark/light
- ⬜ RELEVAMIENTO_azure.md - Azure Boards integración
- ⬜ RELEVAMIENTO_git.md - Git workflow
- ⬜ RELEVAMIENTO_python.md - Python 3.14 compat
- ⬜ RELEVAMIENTO_datapath.md - Rutas datos OneDrive
- ⬜ RELEVAMIENTO_modularizacion.md - Estado modularización
- ⬜ RELEVAMIENTO_integracion.md - Integraciones externas

---

## 6. Evidencia y Referencias

| Documento Referencia | Cantidad | Descripción |
|----------------------|----------|-------------|
| `CONTEXTO_Y_ESTADO.md` | 1 | Python 3.14.7, rutas datos, variables entorno |
| `Resumen_trabajo_2026-10-23.md` | 1 | Filtros globales, caché, modularización |
| `Relevamiento_funcional_y_tecnico.md` | 1 | 41 tests por sección, mediciones |
| `definicion_proceso_negocio.md` | 1 | Especificación formal del proceso |
| `app.py` | ~26 K lines | Código fuente actual Streamlit |
| `src/loaders/inventario_loader.py` | ~1 K line | Carga y normalización inventario |
| `src/pozos_tipo_consolidador.py` | ~1 K line | Consolidación pozos tipo |
| `src/utils/export_helpers.py` | ~1 K line | 14 formatos exportación |
| `src/plots/map_plot.py` | ~1 K line | Renderizado figuras Plotly |
| `src/pozos_tipo_consolidador.py` | ~1 K line | Consolidación pozos tipo |

---

## 6. Conclusión

**Progreso Actual:** 2 de 17 documentos generados (11.8%)  
**Esfuerzo Restante:** 15 documentos por generar  
**Tiempo Estimado:** 4-5 sprints (4-5 semanas)  
**Primer Entregable:** RELEVAMIENTO_estado_sesion.md + RELEVAMIENTO_flujo_datos.md (ya disponibles)

**Recomendación:** Comenzar inmediatamente con la implementación basada en los 2 documentos generados, mientras se paralelizan los Sprint 1 activities (RELEVAMIENTO_validacion.md y RELEVAMIENTO_resumen.md).

---

## 7. Firmas

**Analista de Negocios:** Mary  
**Fecha:** 16/11/2026  
**Total Documentos:** 17 RELEVAMIENTO identificados  
**Generados:** 2 (11.8%)  
**Pending:** 15 (88.2%)  
**Roadmap:** 4 sprints sugeridos

---
*Lista general consolidada de todos los RELEVAMIENTO documentos identificados para migración Streamlit → FastAPI + React. Formato: RELEVAMIENTO_<asunto>. Estado: CONSOLIDADO.*