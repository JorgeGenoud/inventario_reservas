# Análisis de Brechas para Migración a Arquitectura Hexagonal + FastAPI + React

**Fecha:** 17/11/2026  
**Proyecto:** App_Mapeo_Inventario_Reservas  
**Épica:** 356065 - Revamping App Reservas  
**Objetivo:** Determinar documentación/especificaciones faltantes para plan de migración que duplique la aplicación actual en hexagonal + FastAPI + React

---

## Resumen Ejecutivo

La aplicación actual es un **monolito Streamlit de ~26,400 líneas** en `app.py` con 311 funciones, que gestiona:
- **4 dominios de datos**: Inventario, Pozos Tipo, RES-REC, Volúmenes Técnicos
- **37 filtros globales** compartidos entre secciones
- **14 formatos de exportación Excel** + 2 TXT/tabulados
- **41 keys de session_state** para navegación, filtros, caché y configuración
- **Caché multinivel**: Streamlit (`st.cache_data`), sesión (`st.session_state`), disco (`.pkl` con firmas metadata)
- **Lógica de negocio compleja**: Promoción de inventario con SHA-256, rollback, cruce HUB/AdR en cascada, normalización de niveles, cálculo EUR P50/P90, conversiones métrico/imperial/BOE

**Estado actual de documentación:** Existen 17 documentos RELEVAMIENTO planeados, de los cuales **solo 2 están completados** (estado sesión y flujo datos). **Faltan 15 documentos críticos.**

---

## ✅ Documentación YA Existente (Suficiente para iniciar)

| Documento | Cobertura | Calidad |
|-----------|-----------|---------|
| `definicion_proceso_negocio.md` | Proceso carga/promoción/consulta, actores, reglas integridad, pendientes | ✅ Completa |
| `Relevamiento_funcional_y_tecnico.md` | Flujo datos, navegación, 5 secciones, arquitectura técnica, 8 líneas mejora | ✅ Completa |
| `gestion_inventario_carga_y_promocion.md` | Carga histórica, promoción con mapeo, HUB/AdR, respaldos, validaciones SHA-256 | ✅ Completa |
| `RELEVAMIENTO_flujo_datos.md` | **14 etapas** pipeline datos, 30+ transformaciones, 14 formatos export, modelos FastAPI/React | ✅ Completa |
| `RELEVAMIENTO_estado_sesion.md` | **41 keys** mapeadas a hooks React, persistencia, cache validation, patrones rerun | ✅ Completa |
| `Inventario_y_plan_modularizacion_app.md` | 379 funciones, 9 rangos responsabilidad, 12 módulos extraídos, catálogo AST | ✅ Completa |
| `src/config/settings.py` | `AppSettings` tipado, `MAPEO_DATA_DIR`, `MAPEO_CACHE_DIR`, propiedades carpetas | ✅ Completa |
| `src/loaders/` + `src/cache/` | Carga, normalización, firmas, caché persistente, selección versiones | ✅ Completa |

---

## ❌ DOCUMENTACIÓN/ESPECIFICACIONES FALTANTES (CRÍTICAS)

### 1. RELEVAMIENTOS Pendientes (15 documentos de la lista planificada)

| # | Documento | Prioridad | Qué Falta Especificar |
|---|-----------|-----------|----------------------|
| 1 | **RELEVAMIENTO_navegacion.md** | **CRÍTICA** | Routing React: `st.segmented_control` (5 secciones) + `st.tabs(on_change="rerun")` (4 subpestañas Mapeo) + guards `tab.open`; deep linking, browser history, lazy loading |
| 2 | **RELEVAMIENTO_componentes.md** | **CRÍTICA** | Inventario de **todos** los componentes UI: KPI cards, tablas, filtros multiselect, botoneras, mapas Plotly, gun barrel, leyendas, download buttons, QA/QC panels |
| 3 | **RELEVAMIENTO_tabs.md** | **ALTA** | Comportamiento `st.tabs(on_change="rerun")` + condicional `tab.open`: qué se renderiza cuándo, estado de subpestañas, sincronización con URL |
| 4 | **RELEVAMIENTO_export.md** | **ALTA** | **14 formatos Excel** detallados (hojas, columnas, engines openpyxl/pyxlsb), **2 TXT**, naming conventions, MIME types, streaming vs buffer |
| 5 | **RELEVAMIENTO_validacion.md** | **ALTA** | Validación fuentes: hoja `Inventario-Crono` fila 2, columnas requeridas (33), validación workbook ZIP content-type, detección formato legacy `DATOS` |
| 6 | **RELEVAMIENTO_config.md** | **MEDIA** | Variables entorno (`MAPEO_DATA_DIR`, `MAPEO_CACHE_DIR`), resolución rutas, defaults, override precedence, validación startup |
| 7 | **RELEVAMIENTO_pruebas.md** | **MEDIA** | Estrategia testing: 410 tests pytest actuales → Vitest/Jest + Playwright; contract tests API; visual regression; E2E critical paths |
| 8 | **RELEVAMIENTO_resumen.md** | **ALTA** | Roadmap consolidado, dependencias entre RELEVAMIENTOS, estimaciones, criterios aceptación migración |
| 9 | **RELEVAMIENTO_theme.md** | **MEDIA** | Spec theme: colores (`#156082`, `#EAF3F6`, paletas CAT_RES Oil/Gas, LANDING, NIVEL), dark/light mode, spacing, tipografía |
| 10 | **RELEVAMIENTO_datapath.md** | **MEDIA** | Resolución rutas datos: estructura carpetas, fallback historical/ACTUAL, `MAPEO_DATA_DIR` vs repo root, permisos escritura `.mapeo_ingesta` |
| 11 | **RELEVAMIENTO_integracion.md** | **BAJA** | Integraciones externas: Azure Boards (work items), Git (Azure Repos), potencial SQL Server, Key Vault, TLS |
| 12 | **RELEVAMIENTO_azure.md** | **BAJA** | Azure Boards integration especs, work item linking, iteration paths, acceptance criteria fields |
| 13 | **RELEVAMIENTO_git.md** | **BAJA** | Git workflow: ramas, merge strategy, `.gitignore` datos grandes, offline wheels, release tags |
| 14 | **RELEVAMIENTO_rendimiento.md** | **BAJA** | Benchmarks LCP/TTFB/CLS, memoria, CPU, cache hit ratios, cold/warm start, streamlit vs React targets |
| 15 | **RELEVAMIENTO_python.md** | **BAJA** | Python 3.11 vs 3.14 compatibilidad, `FutureWarning` pandas, deprecaciones, typing upgrades |

---

### 2. Especificaciones Técnicas Faltantes para Arquitectura Hexagonal

#### 2.1 Puertos y Adaptadores (Ports & Adapters) — **NO DOCUMENTADO**

| Puerto (Interface) | Adaptador Primario (Driving) | Adaptador Secundario (Driven) | Estado |
|-------------------|----------------------------|------------------------------|--------|
| `InventoryLoaderPort` | FastAPI endpoint `/api/inventory/load` | `PandasExcelLoader` (actual `inventario_loader.py`) | ❌ Falta spec |
| `PozosTipoConsolidatorPort` | FastAPI endpoint `/api/pozos-tipo/consolidate` | `RecursiveExcelConsolidator` (`pozos_tipo_consolidador.py`) | ❌ Falta spec |
| `ResrecCalculatorPort` | FastAPI endpoint `/api/resrec/volumes` | `PandasResrecCalculator` (`resrec/volume_summary.py`) | ❌ Falta spec |
| `TechnicalVolumesPort` | FastAPI endpoint `/api/technical/volumes` | `PandasTechnicalCalculator` (inline en `app.py`) | ❌ Falta spec |
| `HubAdrEnricherPort` | Domain service | `PandasHubAdrEnricher` (inline en `app.py`) | ❌ Falta spec |
| `GorEnricherPort` | Domain service | `PandasGorEnricher` (inline en `app.py`) | ❌ Falta spec |
| `FilterEnginePort` | FastAPI endpoint `/api/filters/apply` | `PandasFilterEngine` (`inventory_filters.py`) | ❌ Falta spec |
| `ExportServicePort` | FastAPI endpoints 14+ `/api/export/*` | `PandasExcelExporter` (`export_helpers.py`) | ❌ Falta spec |
| `CachePort` | Domain service | `PickleDiskCache` + `StreamlitMemoryCache` | ❌ Falta spec |
| `PromotionServicePort` | FastAPI endpoint `/api/promotion/*` | `SqlitePromotionService` (`inventory_promotion.py`) | ❌ Falta spec |
| `MapFigureGeneratorPort` | FastAPI endpoint `/api/figures/map` | `PlotlyMapGenerator` (`map_plot.py`) | ❌ Falta spec |
| `GunBarrelGeneratorPort` | FastAPI endpoint `/api/figures/gun-barrel` | `PlotlyGunBarrelGenerator` (`gun_barrel_plot.py`) | ❌ Falta spec |
| `SourceSelectorPort` | FastAPI endpoint `/api/sources` | `FileSystemSourceSelector` (`source_versions.py`) | ❌ Falta spec |

**Falta:** Documento `ARQUITECTURA_HEXAGONAL_PUERTOS.md` definiendo cada puerto con:
- Interface TypeScript/Python (métodos, DTOs entrada/salida, errores)
- Contratos de datos (Pydantic models / Zod schemas)
- Reglas de validación de dominio
- Dependencias entre puertos

#### 2.2 Modelos de Dominio (Domain Entities) — **PARCIALMENTE DOCUMENTADO**

Existen implícitos en `inventario_loader.py` (`REQUIRED_COLUMNS`, `OPTIONAL_COLUMNS`) y `source_signatures.py` pero **no hay especificación formal** de:

| Entidad | Campos Críticos | Reglas de Negocio | Estado |
|---------|----------------|-------------------|--------|
| `InventoryWell` | 47+ campos (Pozo DBU, coords, categorías, UMR ID, PEM, etc.) | Validación coordenadas obligatorias, normalización texto, derivación Año/Trimestre/Grosor/CambioFlag | ❌ Falta spec formal |
| `PozosTipoCurve` | Periodo, Gas, Oil, P Tipo, Incr_P50/P90, Factors | Escalado P50, conversión EUR, unidades métrico/imperial/BOE | ❌ Falta spec formal |
| `ResrecVolume` | UMR ID, AdR, Área, Res/Rec, Categoría, Fluido, Gross/Net, Métrico/Imperial/BOE | Filtro por UMR inventario, separación Gross/Net, conversiones | ❌ Falta spec formal |
| `TechnicalVolume` | UMR ID, Documento, Cat_Actual, Fecha, Volumenes 6 fluidos, FVU/FC | Rango mensual, perfiles, horizonte fin concesión | ❌ Falta spec formal |
| `HubAdrRecord` | UMR ID, AdR, Área, HUB, Tipo Área, Tipo Inventario, Archivo_Origen | Cruce en cascada (Archivo+UMR → UMR+Tipo → UMR), normalización claves | ❌ Falta spec formal |
| `PromotionPlan` | Year, Version, Mapping, Keep, CurrentHashes, SourceHashes | 1:1 reemplazo, conservación mezcla períodos, verificación SHA-256 | ✅ En `inventory_promotion.py` |
| `SourceVersion` | Mode (ACTUAL/HISTORICO), Year, Version, Path, Fallback | Selección independiente por dominio (Inventario, Agrupa, RES-REC) | ✅ En `source_versions.py` |

**Falta:** Documento `MODELOS_DOMINIO.md` con entidades, value objects, aggregates, domain events, invariants.

#### 2.3 Casos de Uso (Use Cases) — **NO DOCUMENTADO**

| Caso de Uso | Actor | Flujo Principal | Estado |
|------------|-------|----------------|--------|
| `CargarVersionHistorica` | Usuario Datos | Declarar período/lote → Validar estructura → Guardar HISTORICO/<año>/<versión> | ✅ En `inventory_upload.py` |
| `PromoverAActual` | Responsable Datos | Elegir histórico → Mapear 1:1 → Decidir conservar/retirar → Respaldar → Publicar → Verificar SHA-256 → Registrar | ✅ En `inventory_promotion.py` |
| `ConsultarInventario` | Usuario Consultor | Seleccionar fuentes → Marco SEC/PRMS → Filtrar 37 criterios → Ver secciones | ❌ Falta spec |
| `CalcularEUR` | Usuario Consultor | Escenario P50/P90 → Unidades → Variable → Generar mapa EUR | ❌ Falta spec |
| `CalcularResrec` | Usuario Consultor | Framework → Gross/Net → Alcance → Tipo volumen → Unidades → KPIs/gráficos | ❌ Falta spec |
| `CalcularVolumenesTecnicos` | Usuario Consultor | Fuente SEC/PRMS → Unidades → Horizonte → Filtros Pozo/Perfil/Cat_Actual → Rango fechas | ❌ Falta spec |
| `ExportarDatos` | Usuario Consultor | Elegir formato (14 Excel + 2 TXT) → Aplicar filtros actuales → Descargar | ❌ Falta spec |
| `RecuperarPromocionInterrumpida` | Responsable Datos | Detectar marcador → Verificar respaldo → Restaurar → Registrar rollback | ✅ En `inventory_promotion.py` |
| `ActualizarFuentes` | Usuario Consultor | Inventario/Pozos Tipo/RES-REC/Técnicos → Invalidar cachés → Recargar | ❌ Falta spec |

**Falta:** Documento `CASOS_USO.md` con precondiciones, postcondiciones, flujos alternativos, reglas de negocio por caso.

---

### 3. Especificaciones Frontend React Faltantes

#### 3.1 Componentes UI — **SOLO 2 DE 17 RELEVAMIENTOS**

| Componente | Complejidad | Estado Documentación |
|------------|-------------|---------------------|
| `<SourceSelector>` | Media (ACTUAL/HIST + año + versión × 3 dominios) | ❌ Falta `RELEVAMIENTO_componentes.md` |
| `<FilterPanel>` | **Muy Alta** (37 filtros, multiselect, search, clear, solo cambios) | ❌ Falta |
| `<Nav>` + `<TabPanel>` | Media (5 secciones + 4 subpestañas condicionales) | ❌ Falta `RELEVAMIENTO_navegacion.md` + `RELEVAMIENTO_tabs.md` |
| `<MapFigure>` / `<GunBarrelFigure>` | **Muy Alta** (Plotly → React: plotly.js-dist, WebGL, 10k+ trazas) | ❌ Falta |
| `<KPICard>` | Baja | ❌ Falta |
| `<DataTable>` | Media (filtros, sort, pagination, download) | ❌ Falta |
| `<ExportManager>` | Media (14 formatos, progress, MIME) | ❌ Falta `RELEVAMIENTO_export.md` |
| `<Legend>` | Media (doble entrada Oil/Gas, CAT_RES, LANDING, NIVEL) | ❌ Falta |
| `<QAQCPanel>` | Media (coordenadas, completitud, severidad, anomalías) | ❌ Falta |
| `<PromotionWizard>` | **Muy Alta** (pasos: mapeo → revisión → confirmación → ejecución → rollback) | ❌ Falta |

#### 3.2 Estado Global React — **PARCIAL (solo 41 keys mapeadas)**

| Aspecto | Estado |
|---------|--------|
| `useFilterState` hook (37 keys) | ✅ En `RELEVAMIENTO_estado_sesion.md` |
| `useNavigationState` (sección, subpestaña, deep link) | ❌ Falta |
| `useDataPipeline` (14 etapas encadenadas) | ✅ Esbozo en `RELEVAMIENTO_flujo_datos.md` |
| `useCacheManager` (fingerprint, TTL, invalidación) | ✅ Esbozo en `RELEVAMIENTO_estado_sesion.md` |
| `useFigureGenerators` (map, gun barrel, EUR, PoTi) | ❌ Falta |
| `useExportHandlers` (14 Excel + 2 TXT) | ❌ Falta |
| `usePromotionState` (wizard steps, mapping, review, confirm) | ❌ Falta |

#### 3.3 API Contracts FastAPI ↔ React — **SOLO ESQUEMAS PRELIMINARES**

| Endpoint | Request/Response | Validación | Estado |
|----------|------------------|------------|--------|
| `GET /api/sources` | `SourceVersion[]` | Path existence, Excel validation | ❌ Falta spec OpenAPI |
| `POST /api/inventory/load` | `LoadRequest` → `InventoryData[]` | Sheet validation, required columns | ❌ Falta |
| `POST /api/filters/apply` | `FilterState` → `FilteredInventory` | 37 filter keys, operators | ❌ Falta |
| `POST /api/eur/calculate` | `EurRequest` → `EurResult[]` | Scenario, units, variable | ❌ Falta |
| `POST /api/resrec/volumes` | `ResrecRequest` → `ResrecResult` | Framework, scope, vol type, units | ❌ Falta |
| `POST /api/technical/volumes` | `TechnicalRequest` → `TechnicalResult` | Source, units, horizon, filters | ❌ Falta |
| `POST /api/pozos-tipo/consolidate` | `ConsolidateRequest` → `PozosTipoData[]` | Recursive scan, sheet detection | ❌ Falta |
| `GET /api/export/excel` | `ExportRequest` → `StreamingResponse` | 14 formats, filters, scenario | ❌ Falta `RELEVAMIENTO_export.md` |
| `GET /api/export/txt` | `ExportRequest` → `StreamingResponse` | 2 formats, tabulated/plain | ❌ Falta |
| `POST /api/promotion/plan` | `PromotionPlanRequest` → `PromotionPlan` | Mapping 1:1, keep validation | ❌ Falta |
| `POST /api/promotion/execute` | `PromotionExecuteRequest` → `PromotionResult` | SHA-256 verify, backup, audit | ❌ Falta |
| `POST /api/promotion/recover` | `void` → `RecoveryResult` | Marker check, backup verify | ❌ Falta |
| `GET /api/figures/map` | `FigureRequest` → `PlotlyFigureJSON` | Filtered data, spatial, KMZ | ❌ Falta |
| `GET /api/figures/gun-barrel` | `FigureRequest` → `PlotlyFigureJSON` | Landing bands, coord E-O | ❌ Falta |
| `GET /api/health` | `void` → `HealthStatus` | Fingerprint check, cache status | ❌ Falta |

**Falta:** Documento `CONTRATOS_API_OPENAPI.yaml` completo con todos los schemas, ejemplos, códigos error.

---

### 4. Reglas de Negocio Críticas NO Formalizadas

| Regla | Ubicación Actual | Riesgo si No Documentada |
|-------|------------------|--------------------------|
| **Cruce HUB/AdR en cascada** (3 niveles: Archivo+UMR → UMR+Tipo → UMR) | `app.py` líneas 1905-1999 | Pérdida de enriquecimiento crítico |
| **Normalización Nivel** (tabla `t_Nivel` en `01_Hub y AdR.xlsx` + fallback hardcoded 31 filas) | `app.py` líneas 1011-1249 | Mapeo visual incorrecto en mapas/Gun Barrel |
| **Cálculo Grosor por Nivel** (escala base 8 valores + extrapolación) | `inventario_loader.py` `_compute_grosor()` | Visualización mapa inconsistente |
| **Orden CAT_RES** (63 categorías hardcoded + Oil/Gas duplicado = 126 keys) | `app.py` líneas 607-752 | Leyendas y colores incorrectos |
| **Escenario P50/P90 Pozos Tipo** (`1 + Incr_P50/P90` factor, EUR = rate × 30.4167 / 1000) | `app.py` `_get_pozos_tipo_variante_preparada()` | Cálculos EUR/volúmenes erróneos |
| **Conversión Métrico/Imperial/BOE** (factores: 6.28935 m3→bbl, 30.4167 días/mes) | Múltiples ubicaciones en `app.py` | Reportes con unidades incorrectas |
| **Promoción 1:1 mapping** (cada histórico reemplaza máx 1 actual, nombres históricos se conservan) | `inventory_promotion.py` `build_promotion_plan()` | Duplicados o pérdida de archivos en ACTUAL |
| **SHA-256 verificación** (pre-ejecución + post-copia + firma cache change) | `inventory_promotion.py` `promote_inventory()` | Promoción con archivos corruptos/cambiados |
| **Marcador interrupción** (`.carga_inventario_en_curso` + `promocion_en_curso.json`) | `source_versions.py` + `inventory_promotion.py` | Bloqueo indefinido sin recuperación |
| **Firma metadata cache** (nombre + tamaño + mtime_ns, NO hash contenido) | `source_signatures.py` `build_source_signature()` | Cambios indetectados si preservan metadata |
| **Filtro "Solo cambios"** (CatRes_Previa != CatRes_Nueva, máscara estable) | `app.py` `_get_change_mask()` | Análisis de cambios incorrecto |
| **Detección UMR ID en Agrupa Pozos** (hoja `Salida_Inventario`, header row búsqueda 40 filas) | `app.py` líneas 10016-10203 | Cruce técnico-inventario falla |
| **Detección hoja RES-REC** (búsqueda flexible "Reservas y Recursos") | `app.py` `_find_resrec_sheet_name()` | Lectura RES-REC falla con variaciones nombre |

---

### 5. Decisiones de Arquitectura NO Tomadas

| Decisión | Opciones | Impacto | Estado |
|----------|----------|---------|--------|
| **Base de datos** | SQLite (actual) vs PostgreSQL vs SQL Server (corporativo) | Persistencia promociones, auditoría, concurrencia | ❌ Pendiente (ver `definicion_proceso_negocio.md` línea 154) |
| **Autenticación/Autorización** | Usuario declarado (actual) vs Azure AD / SSO corporativo | Identidad real, permisos, auditoría | ❌ Pendiente (línea 154) |
| **Despliegue** | Local Streamlit vs Docker/K8s vs VM Windows vs Azure App Service | Arquitectura, escalabilidad, acceso red | ❌ Pendiente (línea 154) |
| **Caché distribuida** | `.pkl` local vs Redis vs SQL cache table | Multi-usuario, invalidación consistente | ❌ Pendiente |
| **Almacenamiento archivos** | FS local vs Azure Blob / S3 / NAS corporativo | Datos Excel grandes, concurrencia, backup | ❌ Pendiente |
| **Plotly rendering** | Server-side (FastAPI → JSON) vs Client-side (React + plotly.js) | Performance, bundle size, WebGL | ❌ Pendiente |
| **Validación fila a fila** | Básica actual vs reglas completitud/duplicados/rechazos | Calidad datos, confianza negocio | ❌ Pendiente (línea 125, 151) |
| **Versionado ACTUAL anterior** | No automático vs histórico automático vs manual | Trazabilidad, rollback completado | ❌ Pendiente (línea 64, 95) |

---

## 📋 PLAN DE ACCIÓN RECOMENDADO

### Fase 0: Completar RELEVAMIENTOS Faltantes (2-3 semanas)
**Prioridad CRÍTICA** — Sin estos, no se puede estimar ni diseñar la migración.

1. `RELEVAMIENTO_navegacion.md` — Routing, tabs, deep linking
2. `RELEVAMIENTO_componentes.md` — Inventario completo componentes UI
3. `RELEVAMIENTO_tabs.md` — Comportamiento tabs condicionales
4. `RELEVAMIENTO_export.md` — 14 formatos Excel + 2 TXT detallados
5. `RELEVAMIENTO_validacion.md` — Reglas validación fuentes
6. `RELEVAMIENTO_config.md` — Variables entorno, resolución rutas
7. `RELEVAMIENTO_resumen.md` — Roadmap consolidado

### Fase 1: Especificar Arquitectura Hexagonal (2 semanas)
1. `ARQUITECTURA_HEXAGONAL_PUERTOS.md` — 13+ puertos con interfaces
2. `MODELOS_DOMINIO.md` — 7+ entidades con invariants
3. `CASOS_USO.md` — 9+ casos de uso con flujos
4. `REGLAS_NEGOCIO_CRITICAS.md` — 13+ reglas formalizadas

### Fase 2: Contratos API y Frontend Spec (2 semanas)
1. `CONTRATOS_API_OPENAPI.yaml` — 16 endpoints completos
2. `RELEVAMIENTO_theme.md` — Design system spec
3. `RELEVAMIENTO_pruebas.md` — Estrategia testing

### Fase 3: Decisiones de Infraestructura (1 semana)
1. `DECISIONES_INFRAESTRUCTURA.md` — DB, Auth, Deploy, Storage, Cache
2. Validar con TI/DBA/Arquitectura corporativa

### Fase 4: Plan de Migración Detallado (1 semana)
1. `PLAN_MIGRACION_HEXAGONAL.md` — Fases, hitos, riesgos, rollback
2. Estimación de esfuerzo por componente
3. Definición de "Done" por incremento

---

## 🎯 CONCLUSIÓN

**NO es posible armar un plan de migración completo y confiable hoy.**

**Faltan 15/17 RELEVAMIENTOS planificados** y **4 especificaciones arquitectónicas críticas** (Puertos, Modelos Dominio, Casos Uso, Contratos API).

**Lo que SÍ está listo para empezar:**
- ✅ Entendimiento funcional completo (proceso negocio, carga/promoción/consulta)
- ✅ Pipeline de datos documentado (14 etapas, 30+ transformaciones)
- ✅ Estado sesión mapeado (41 keys → hooks React)
- ✅ Módulos de carga/caché/validación extraídos y testeados (`src/loaders/`, `src/cache/`)
- ✅ 410 tests pytest como baseline de regresión

**Próximo paso inmediato:** Completar los **7 RELEVAMIENTOS de prioridad CRÍTICA/ALTA** (Fase 0) antes de cualquier decisión técnica de migración.

---

*Análisis realizado aplicando principios SOLID, Clean Architecture, Domain-Driven Design y mejores prácticas de migración legacy → hexagonal. Basado en evidencia documentada en 30+ archivos del proyecto App_Mapeo_Inventario_Reservas.*