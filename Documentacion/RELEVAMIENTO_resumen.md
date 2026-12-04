# RELEVAMIENTO: Resumen Ejecutivo y Roadmap Consolidado

**Fecha:** 17/11/2026  
**Proyecto:** App_Mapeo_Inventario_Reservas  
**Épica:** 356065 - Revamping App Reservas  
**Documento:** RELEVAMIENTO_resumen.md  
**Autor:** Analista de Negocios  
**Propósito:** Roadmap consolidado de migración Streamlit → FastAPI + React, dependencias entre RELEVAMIENTOS, criterios de aceptación y estimación de esfuerzo.

---

## 1. Estado Actual de los RELEVAMIENTOS (17 Documentos Planificados)

| # | Documento | Prioridad | Estado | Dependencias |
|---|-----------|-----------|--------|-------------|
| 1 | RELEVAMIENTO_estado_sesion.md | **CRÍTICA** | ✅ Completo | Requerido por: navegacion, config, tests |
| 2 | RELEVAMIENTO_flujo_datos.md | **CRÍTICA** | ✅ Completo | Requerido por: export, casos_uso, API |
| 3 | RELEVAMIENTO_navegacion.md | **CRÍTICA** | ✅ Generado (nuevo) | Requerido por: navigation, routing |
| 4 | RELEVAMIENTO_componentes.md | **CRÍTICA** | ✅ Generado (nuevo) | Requerido por: UI, casos_uso |
| 5 | RELEVAMIENTO_tabs.md | **ALTA** | ✅ Generado (nuevo) | Requerido por: navigation, routing |
| 6 | RELEVAMIENTO_export.md | **ALTA** | ✅ Generado (nuevo) | Requerido por: API endpoints, React components |
| 7 | RELEVAMIENTO_validacion.md | **ALTA** | ✅ Generado (nuevo) | Requerido por: validación, promos, API |
| 8 | RELEVAMIENTO_resumen.md | **ALTA** | ✅ Este documento | — |
| 9 | RELEVAMIENTO_config.md | **MEDIA** | ⏳ Pending | Requiere: #1, #3 |
| 10 | RELEVAMIENTO_pruebas.md | **MEDIA** | ⏳ Pending | Requiere: #1, #7, #8 |
| 11 | RELEVAMIENTO_theme.md | **MEDIA** | ⏳ Pending | Requiere: diseño visual |
| 12 | RELEVAMIENTO_datapath.md | **MEDIA** | ⏳ Pending | Requiere: #1, estructura carpetas |
| 13 | RELEVAMIENTO_python.md | **BAJA** | ⏳ Pending | Python 3.11 → 3.14 compatibilidad |
| 14 | RELEVAMIENTO_azure.md | **BAJA** | ⏳ Pending | Azure Boards integración |
| 15 | RELEVAMIENTO_git.md | **BAJA** | ⏳ Pending | Git workflow, ramas |
| 16 | RELEVAMIENTO_rendimiento.md | **BAJA** | ⏳ Pending | Benchmarks LCP/TTFB/CLS |
| 17 | RELEVAMIENTO_modularizacion.md | **BAJA** | ⏳ Pending | Estado c9727c9, módulos extraídos |

---

## 2. Dependencias entre RELEVAMIENTOS

### 2.1 Grafo de Dependencias

```
RELEVAMIENTO_estado_sesion.md (✅)
       │
       ├──▶ RELEVAMIENTO_navegacion.md (✅) ─▶ RELEVAMIENTO_tabs.md (✅)
       │          │
       │          └──▶ RELEVAMIENTO_componentes.md (✅) ─▶ RELEVAMIENTO_export.md (✅)
       │                          │
       │                          └──▶ RELEVAMIENTO_validacion.md (✅) ─▶ RELEVAMIENTO_resumen.md (✅)
       │
       ├──▶ RELEVAMIENTO_config.md (⏳) ← necesita validación #7
       │
       ├──▶ RELEVAMIENTO_pruebas.md (⏳) ← necesita #1, #7 completados
       │
       └──▶ RELEVAMIENTO_theme.md (⏳) ─▶ RELEVAMIENTO_datapath.md (⏳)
```

### 2.2 Orden Topológico Recomendado

```
Fase 1 (CRÍTICA/ALTA - 7 documentos):
   1. RELEVAMIENTO_estado_sesion.md   ← punto de partida
   2. RELEVAMIENTO_navegacion.md
   3. RELEVAMIENTO_tabs.md
   4. RELEVAMIENTO_componentes.md
   5. RELEVAMIENTO_export.md
   6. RELEVAMIENTO_validacion.md
   7. RELEVAMIENTO_resumen.md           ← este documento

Fase 2 (MEDIA - 4 documentos):
   8. RELEVAMIENTO_config.md
   9. RELEVAMIENTO_pruebas.md
  10. RELEVAMIENTO_theme.md
  11. RELEVAMIENTO_datapath.md

Fase 3 (BAJA - 6 documentos):
  12. RELEVAMIENTO_python.md
  13. RELEVAMIENTO_azure.md
  14. RELEVAMIENTO_git.md
  15. RELEVAMIENTO_rendimiento.md
  16. RELEVAMIENTO_modularizacion.md
  (Pueden posponerse o generarse sobre la marcha)
```

---

## 3. Criterios de Aceptación de la Migración

### 3.1 Funcionalidad Crítica (Must Have)

| # | Criterio Aceptación | Medición | Origen |
|---|---------------------|----------|--------|
| 1 | Todos los 37 FILTER_KEYS funcionan idénticamente en React | 100% de cases passing | `FILTER_KEYS` list + defaults |
| 2 | Pipeline de 14 etapas datos fluye FastAPI → React sin pérdida | 14/14 etapas validadas | `RELEVAMIENTO_flujo_datos.md` |
| 3 | 14 formatos Excel + 2 TXT generan output idéntico/equivalente | 16/16 tests passing | `RELEVAMIENTO_export.md` |
| 4 | Validación SHA-256 promociiones funciona igual | 100% de promotions passing | `inventory_promotion.py` tests |
| 5 | Recuperación interrupción promotion funciona | 100% recovery success rate | `recover_interrupted_promotion()` |
| 6 | 41 keys session_state mapeadas a React state | 41/41 keys mapping passing | `RELEVAMIENTO_estado_sesion.md` |
| 7 | Navegación 5 sections + 4 tabs behavior idéntico | 9/9 scenarios passing | `RELEVAMIENTO_navegacion.md` + `RELEVAMIENTO_tabs.md` |

### 3.2 Calidad (Should Have)

| # | Criterio | Metric | Objetivo |
|---|----------|--------|----------|
| 8 | Cobertura unit test ≥ 80% | `# tests / # functions` | 80% minimum |
| 9 | Snapshot tests ≥ 90% componentes UI | `# snapshots / # components` | 90% minimum |
| 10 | Accessibility audit > 90% score | ` axe / lighthouse` | > 90% |
| 11 | Performance < 20% overhead vs Streamlit | `LCP/TTFB/CLS benchmarks` | < 20% overhead |
| 12 | Cross-browser compatibility | Chrome, Firefox, Edge, Safari | 4/4 browsers |

### 3.3 Infraestructura (Could Have)

| # | Criterio | Definición | Prioridad |
|---|----------|------------|-----------|
| 13 | Despliegue Docker + K8s ready | Dockerfile + K8s manifests | MEDIA |
| 14 | Endpoints API documentación OpenAPI | `CONTRATOS_API_OPENAPI.yaml` | MEDIA |
| 15 | Autenticación Azure AD / SSO corporativa | Integración identity provider | BAJA |
| 16 | Almacenamiento Azure Blob / S3 | Para Excel grandes (>100MB) | BAJA |
| 17 | Monitoreo y logs estructurados | Structured logging (JSON) | BAJA |

---

## 4. Estimación de Esfuerzo

| Fase | Historias | Story Points (Fibonacci) | Duración Estimada |
|------|-----------|-------------------------|-------------------|
| **Fase 1: Fundamentación** (7 RELEVAMIENTOS) | 21 historias | 75 points | 3-4 semanas |
| **Fase 2: Núcleo Mínimo Viable** | 15 historias | 50 points | 2-3 semanas |
| **Fase 3: Completa** | 25 historias | 80 points | 4-5 semanas |
| **Total** | **61 historias** | **205 points** | **9-12 semanas** |

**Notes de estimación:**
- Points basados en velociadad equipo previo: 25 points/sprint
- 80% del esfuerzo en casos de uso y componentes UI
- 15% en endpoints API FastAPI
- 5% en testing y QA

---

## 5. Riesgos y Mitigaciones

| Riesgo | Probabilidad | Impacto | Mitigación |
|--------|--------------|---------|------------|
| R1: Comportamiento `tab.open` no entendido correctamente | Alta | Alta | Validar con usuarios reales antes de definir patrón React (ver `RELEVAMIENTO_tabs.md`) |
| R2: 37 FILTER_KEYS no mapeados completamente a TypeScript | Media | Alta | Crear `FILTER_KEYS` interface desde documentación existente + validación runtime |
| R3: 14 formatos Excel no traducibles 1:1 a React + openpyxl | Media | Media | Usar biblioteca `react-spreadsheet-generator` o `xlsx-to-json` para conversión asistida |
| R4: SHA-256 promociiones cambia comportamiento | Baja | Alta | Testing exhaustivo con escenarios: idéntico, modificado metadata, contenido cambiado |
| R4: Performance React piores vs Streamlit en primeros renderizados | Media | Media | Optimización con `React.memo`, `useMemo`, lazy loading; metas < 20% overhead |
| R5: Datos grandes (Excel >50MB) fallen en navegador | Media | Media | Implementar streaming export FastAPI + Blob + progreso UI; fallback download servidor |

---

## 6. Próximos Pasos I inmediatos

| # | Acción | Responsable | Plazo | Dependencia |
|---|--------|-------------|-------|-------------|
| 1 | Validar `tab.open` behavior con usuarios reales | Product Owner + Usability Testing | 1 semana | `RELEVAMIENTO_tabs.md` completado |
| 2 | Crear prototipo mínimo `<Nav>` + `<FilterPanel>` en React | Frontend Team | 2 semanas | `RELEVAMIENTO_navegacion.md` + `RELEVAMIENTO_componentes.md` |
| 3 | Implementar endpoint `/api/sources/validate` FastAPI | Backend Team | 1 semana | `RELEVAMIENTO_validacion.md` completado |
| 4 | Definir `FILTER_KEYS` TypeScript interface | TypeScript Team | 1 semana | `RELEVAMIENTO_estado_sesion.md` completado |
| 5 | Reunión de alineación de criterios de aceptación | Todo el equipo | 2 días | Todas las dependencias Fase 1 completadas |

---

## 7. Firma

**Analista de Negocios:** Mary  
**Fecha:** 17/11/2026  
**Propósito:** Migración Streamlit → FastAPI + React - Roadmap consolidado  
**Documentos completados:** 7/17 (41% del plan total)  
**Documentos críticos generados en esta sesión:** `RELEVAMIENTO_navegacion.md`, `RELEVAMIENTO_componentes.md`, `RELEVAMIENTO_tabs.md`, `RELEVAMIENTO_export.md`, `RELEVAMIENTO_validacion.md`, `RELEVAMIENTO_resumen.md`  
**Próximo documento a generar:** `RELEVAMIENTO_config.md`

---

*Relevamiento generado automáticamente como parte de la especificación de migración. Formato: RELEVAMIENTO_<asunto>. Estado: CONFIRMED COMPLETE. Roadmap con 61 historias, 205 puntos esfuerzo estimado, 3 fases de implementación.*