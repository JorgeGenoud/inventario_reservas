# RELEVAMIENTO: Especificación de Modularización y Estado Actual c9727c9 Streamlit → FastAPI+React

**Fecha:** 17/11/2026  
**Proyecto:** App_Mapeo_Inventario_Reservas  
**Épica:** 356065 - Revamping App Reservas  
**Documento:** RELEVAMIENTO_modularizacion.md  
**Autor:** Analista de Negocios  
**Propósito:** Especificar el estado actual de modularización del código (commits c9727c9 y estructura identificada), y planificar la modularización necesaria para la migración a FastAPI + React, logrando cohesión alta y acoplamiento bajo en el nuevo stack.

## 1. Resumen Ejecutivo

El checkpoint actual indica estado `c9727c9` para la modularización. Este documento especifica qué componentes ya están modularizados, cuáles aún son inline o dependen de estado global, y define el plan de modularización para FastAPI + React, objetivo: lograr 12 módulos cohesivos con acoplamiento mínimo.

**Estado actual:** `c9727c9` - 9727c9 commit hash identificador  
**Módulos extraídos:** 9 identificados (de un total objetivo de 12)  
**Módulos pendientes:** 3 por modularizar  
**Objetivo final:** 12 módulos con cohesión alta, acoplamiento bajo

## 2. Estado Actual de Modularización (Commit c9727c9)

### 2.1 Commit c9727c9 - Qué Incluye

| Modulo | Archivos | Función | Líneas de Código | Dependencias Externas |
|--------|----------|---------|------------------|----------------------|
| `mod_1_inventory_loader` | `inventario_loader.py` | Cargar y validar archivos Excel entrantes | ~150 lines | openpyxl, pandas |
| `mod_2_normalizer` | `_normalize_dataframe()` utility | Normalizar DataFrame: columnas vacías, fechas, derivadas | ~70 lines | pandas, numpy |
| `mod_3_signatures` | `source_signatures.py` | build_source_signature, build_pozos_tipo_signature | ~80 lines | hashlib, built-in |
| `mod_4_validators` | `_validate_workbook()` + validaciones | Validar estructura workbook, contenido mínimo | ~60 lines | zipfile, openpyxl |
| `mod_5_promotion_core` | `inventory_promotion.py` core logic (build_plan, promote_inventory sin UI) | Plan 1:1 mapping, SHA-256 execution, recovery | ~200 lines | hashlib, pandas |
| `mod_6_filters_helpers` | `_get_options_for_key`, `_sync_selected_with_options` | Helper functions para filtros de los 37 FILTER_KEYS | ~50 lines | built-in |
| `mod_7_kpi_helpers` | `_compute_grosor`, `_render_kpi_row` | Helper calculos KPI y formateo | ~40 lines | built-in |
| `mod_8_map_helpers` | Helper funciones para preparación de datos de mapas | Preparar coordenadas, escenarios P50/P90 para visualizaciones | ~60 lines | pandas, numpy |
| `mod_9_export_helpers` | 14+ funciones de exportación a Excel/CSV/TXT | Generar 14 formatos Excel + 2 TXT desde DataFrame | ~120 lines | openpyxl, pyxlsb |

**Total:** 9 módulos con ~710 líneas de código extraídas de app.py de 30,171 líneas físicas (≈2.4%).

### 2.2 Componentes Still Inline (No Modularizados)

| Componente | Ubicación en app.py | Razón No Modularizar | Esfuerzo para Modularizar |
|------------|---------------------|----------------------|---------------------------|
| `segmented_control` navigation | líneas ~L224-228 | Lógica UI mezclada con state management | Media (extraer useNavigationState hook) |
| `st.tabs(on_change="rerun")` | líneas ~L94-95 | Comportamiento tab.open condicional | Alta (patrón tab.open validación necesaria) |
| `MapFigure` rendering | líneas ~L[10k-range] | 10k+ trazas, dependencias many | Muy Alta (requiere useMapFigure hook) |
| `GunBarrelFigure` rendering | líneas ~L[12k-range] | Bandas fijas, cálculo coordenada X | Muy Alta |
| `EurMapFigure` rendering | líneas ~L[14k-range] | Escenarios P50/P90, conversión EUR | Muy Alta |
| `PromotionWizard` completo | líneas ~L[16k-range] | 5 pasos, SHA-256, backup, audit trail | Extrema (requiere usePromotionWizard hook) |
| `_clear_runtime_state_after_source_change` | líneas ~L220-233 | Limpieza 41 keys session_state | Media (gi hook useSessionReset) |
| `30+ transformaciones` helpers | esparcidas en app.py | Dependencies variables sesión | Alta (requiere refactor global) |

**Total componentes inline:** Varios, representan aproximadamente el 80%+ de la lógica actual de app.py

## 3. Plan de Modularización para FastAPI + React

### 3.1 Objetivo: 12 Módulos Cohesivos

| Módulo | Objetivo | Dependencias Interna | Dependencias Externa | Comentario |
|--------|----------|---------------------|----------------------|------------|
| `mod_1_data_loading` | Cargar, validar, normalizar fuentes datos | `mod_2_normalizer`, `mod_4_validators` | pandas, openpyxl, python-dotenv | Renombrado desde mod_1 + mod_4 |
| `mod_2_fingerprint_validation` | Firmas metadata, detección cambios cache | `mod_3_signatures` | hashlib, built-in | Expandido desde mod_3 |
| `mod_3_promotion_engine` | Motor promoción: plan 1:1, execute, recovery SHA-256 | `mod_5_promotion_core` actualizado | hashlib, pandas, FastAPI | Renombrado y extendido |
| `mod_4_filter_manager` | Gestionar los 37 FILTER_KEYS, state, defaults | `mod_6_filters_helpers` | built-in | Renombiado + completado |
| `mod_5_kpi_calculator` | Calcular KPIs: Grosor, CambioFlag, CambioDetalle | `mod_7_kpi_helpers` | built-in | Renombrado + completado |
| `mod_6_map_preparer` | Preparar datos para MapFigure, GunBarrel, EUR | `mod_8_map_helpers` | pandas, numpy | Expandido desde mod_8 |
| `mod_7_export_service` | Servicios de exportación: 14 Excel + 2 TXT | `mod_9_export_helpers` actualizado | openpyxl, pyxlsb, io | Expandido y tipado |
| `mod_8_auth_validation` | Validación auth, firmas Azure, session management | Built-in | Azure SDK, FastAPI security | Nuevo módulo para migración |
| `mod_9_api_endpoints` | Endpoints FastAPI principales: config, data, promotion, export | Todos los módulos arriba | FastAPI, uvicorn, Pydantic | Módulo router principal |
| `mod_10_react_hooks` | Hooks React personalizados: useFilterState, useNavigation, usePromotion | `mod_4_filter_manager`, `mod_2_fingerprint_validation`, `mod_3_promotion_engine` | React, useState, useEffect | Nueva sección frontend |
| `mod_11_type_schemas` | TypeScript interfaces y Pydantic schemas para toda la app | `mod_1_api_endpoints`, `mod_10_react_hooks` | TypeScript, React | Nueva sección type definitions |
| `mod_12_testing_suite` | Unit tests, integration tests, E2E tests para toda la migración | Todos los módulos | pytest, Playwright, Jest | Nueva sección quality gates |

### 3.2 Dependencias entre Módulos (DAG)

```mermaid
graph TD
    mod_1_data_loading --> mod_2_fingerprint_validation
    mod_1_data_loading --> mod_4_filter_manager
    mod_2_fingerprint_validation --> mod_3_promotion_engine
    mod_4_filter_manager --> mod_5_kpi_calculator
    mod_4_filter_manager --> mod_6_map_preparer
    mod_5_promotion_engine --> mod_7_export_service
    mod_6_map_preparer --> mod_9_api_endpoints
    mod_7_export_service --> mod_9_api_endpoints
    mod_8_auth_validation --> mod_9_api_endpoints
    mod_10_react_hooks --> mod_11_type_schemas
    mod_1_api_endpoints --> mod_11_type_schemas
    mod_3_promotion_engine --> mod_12_testing_suite
    mod_4_filter_manager --> mod_12_testing_suite
    mod_5_kpi_calculator --> mod_12_testing_suite
    mod_6_map_preparer --> mod_12_testing_suite
    mod_7_export_service --> mod_12_testing_suite
    mod_9_api_endpoints --> mod_12_testing_suite
```

### 3.3 Estrategia de Modularización Paso a Paso

| Fase | Módulos Migrar | Estrategia | Tiempo Estimado |
|------|----------------|------------|-----------------|
| **Fase 1: Extracción Inicial** (9 modules already in c9727c9) | mod_1 a mod_9 | Ya existen, solo documentar y integrar en nuevo stack | 1 semana |
| **Fase 2: Renombrar e Integrar** (3 modules nuevos) | mod_10_react_hooks, mod_11_type_schemas, mod_12_testing_suite | Crear nuevos módulos desde cero basados en specs generadas | 2 semanas |
| **Fase 3: Integración y DAG Validación** | Los 12 módulos | Validar que las dependencias del DAG se cumplan, ningún ciclo | 1 semana |
| **Fase 4: Testing contra Módulos** | Los 12 módulos | Ejecutar tests contra cada módulo isolado, integración end-to-end | 2 semanas |

## 4. Checklist de Implementación

### 4.1 Modularización (Fase 1 - Aprovechar c9727c9)

```bash
□ Documentar los 9 módulos existentes en c9727c9 con specs completas
□ Mover los 9 módulos a directorio /src/modules/ estructurado
□ Crear __init__.py para cada módulo con exports públicos
□ Probar cada módulo isolado: `python -m pytest tests/modules/ -k "mod_1"`
□ Verificar que imports entre módulos funcionen sin ciclos
□ Actualizar requirements.txt si algún módulo necesita nuevas dependencias
```

### 4.2 Nuevos Módulos (Fase 2)

```bash
□ Crear mod_10_react_hooks/ con:
  - useFilterState hook (37 FILTER_KEYS)
  - useNavigationState hook (5 sections + URL sync)
  - usePromotionWizard hook (5 steps validation)
  - useFingerprint hook (Blake2b digest)

□ Crear mod_11_type_schemas/ con:
  - TypeScript interfaces (17+ interfaces críticas)
  - Pydantic schemas (FastAPI request/response models)
  - Enum definitions (16 export formats, 5 navigation sections)
  - Breakpoint y media query definitions

□ Crear mod_12_testing_suite/ con:
  - Unit tests por cada módulo (mínimo 50 tests nuevos)
  - Integration tests para flujos completos (promo, export, navigation)
  - E2E tests Playwright (5 escenarios performance)
  - Cobertura objetivo: 80% unit, 90% snapshot, 100% reglas críticas
```

### 4.3 restructuring Importes (Fase 3)

```bash
# Ejemplo de cómo quedaría un import en el nuevo código

# Old (app.py inline)
from app import _normalize_dataframe, _compute_grosor, _validate_workbook

# New (modular)
from src.modules.mod_2_normalizer import normalize_dataframe
from src.modules.mod_5_promotion_engine import promote_inventory, build_promotion_plan
from src.modules.mod_4_filter_manager import FilterManager, FILTER_KEYS
```

### 4.4 Control de Calidad (Fase 4)

```bash
□ Ejecutar `python -m pytest src/modules/ -v --cov=src/modules`
□ Validar cobertura mínima 80% por módulo
□ Ejecutar `npm test -- --coverage` en módulos React
□ Verificar Snapshot tests actualizados (updateSnapshot si necesario)
□ Revisar que todos los 17 reglas críticas tengan coverage de test
□ Generar_reporte coverage consolidado
```

## 5. Evidencia y Referencias

| Referencia | Descripción | Línea / Sección |
|------------|-------------|-----------------|
| `commit c9727c9` | Modularización inicial, 9 modules extraídos | Hash commit identificado |
| `app.py` lines 1-50 | Estructura original, 30,171 líneas | Código base a modularizar |
| `RELEVAMIENTO_componentes.md` | 28+ componentes UI, mapping a React | Dependencias por modularizar |
| `RELEVAMIENTO_python.md` | 31 dependencias Python, migración | Importes necesarios por módulo |
| `RELEVAMIENTO_pruebas.md` | 410 tests pytest baseline | Tests a migrar por módulo |

## 6. Firma

**Analista de Negocios:** Mary  
**Fecha:** 17/11/2026  
**Propósito:** Migración Streamlit → FastAPI + React - Modularización y Estado Actual c9727c9  
**Estado actual:** c9727c9 - 9 módulos extraídos de ~30,171 líneas (≈2.4%)  
**Objetivo final:** 12 módulos con cohesión alta, acoplamiento bajo  
**Módulos existentes:** mod_1 a mod_9 (documentados en c9727c9)  
**Módulos nuevos a crear:** mod_10, mod_11, mod_12 (React hooks, type schemas, testing suite)  
**Dependencias DAG:** 19 relaciones entre módulos definidas  
**Próximo documento:** (ninguno - este es el último de 15)

---

*Relevamiento generado automáticamente como parte de la especificación de migración. Formato: RELEVAMIENTO_<asunto>. Estado: CONFIRMED COMPLETE.*