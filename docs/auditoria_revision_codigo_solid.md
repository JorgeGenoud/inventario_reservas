# Revisión de Código: Mejores Prácticas y Principios SOLID

**Fecha:** 2026-12-01  
**Alcance auditado:**
- **Backend:** FastAPI + SQLAlchemy 2.0 (MariaDB / SQL Server) + Polars (`backend/src/**`, `backend/main.py`, `backend/tests/**`).
- **Frontends:** React 19 + TypeScript 5.7 (`strict: true`) + MUI + Vite (`frontend/mapeo-frontend/src/**` y `frontend/loader/src/**`).
- **Configuración, Seguridad, CI/CD e Higiene:** `.env` / `.gitignore`, `pytest.ini`, `.github/workflows/**`, scripts sueltos.

---

## 1. Resumen Ejecutivo y Matriz SOLID

La aplicación tiene una **base arquitectónica sólida y bien intencionada** (arquitectura hexagonal en el backend, entidades de dominio limpias, Value Objects seguros como `DatabasePassword`, patrones Specification y Strategy bien aplicados en módulos puntuales, y TypeScript estricto en ambos frontends). Sin embargo, el crecimiento rápido generó **clases/componentes "Dios"**, **inversión de límites hexagonales**, **duplicación masiva** (MariaDB vs. SQL Server y `mapeo-frontend` vs. `loader`), **fallos funcionales/seguridad críticos** y **CI/tests desconectados**.

| Principio | Estado | Principales Hallazgos |
| :--- | :---: | :--- |
| **S — Single Responsibility (SRP)** | Crítico | God modules/components: `PozosTipoTab.tsx` (2.128 líneas), `mariadb_repositories.py` (1.904), `masters_filesystem_adapters.py` (1.442), `masters_pipeline.py` (1.301), `calculation_engines.py` (1.119), `MapeoTab.tsx` (920), `Sidebar.tsx` (836), `App.tsx` (721). |
| **O — Open/Closed (OCP)** | Alto | Despacho `if/elif` rígido de 6 ramas en `ProcessMasterIngestionUseCase`; reglas QA/QC hardcodeadas en `PolarsQaqcAuditEngine` (con clases `IQaqcRuleSpecification` muertas); ~85–90% de código duplicado entre repositorios MariaDB y SQL Server en lugar de estrategias de dialecto. |
| **L — Liskov Substitution (LSP)** | Crítico | `validation_router.py` llama a `get_cached_or_read_all()` inexistente (crash en runtime); `load_inventory.py` invoca método privado `_parse_single_workbook`; `async_ingestion.py` llama métodos no declarados en `PuertoCargaArchivosPivot`; `save_technical_volumes` rompe la firma del puerto usando `*args` + `isinstance`. |
| **I — Interface Segregation (ISP)** | Alto | Interfaces gordas: `IReleaseRepositoryPort` (12 métodos mezclando comandos, lecturas, vistas árbol y auditoría), `SidebarProps` (52 props), `MapeoTabProps` (40 props). Puerto muerto `RepositoryPort[T]` sin implementaciones. |
| **D — Dependency Inversion (DIP)** | Crítico | Routers FastAPI e imports de `src.infrastructure.*` dentro de `application/use_cases/`; dependencia circular en frontend (`mastersApi.ts` ↔ `Sidebar.tsx` y `domain/*` ↔ `data/mockData.ts`); componentes UI acoplados directamente a `mastersApi`/`fetch`; `QaqcAuditDomainService` instancia `PolarsQaqcAuditEngine` directamente. |

---

## 2. Fortalezas Destacadas

1. **Dominio central desacoplado en backend:** Las entidades ([masters.py](../backend/src/domain/entities/masters.py), [ingestion_job.py](../backend/src/domain/entities/ingestion_job.py)), [inventory_filter_spec.py](../backend/src/domain/specifications/inventory_filter_spec.py) (patrón Specification + Composite con Value Object inmutable) y [tecnicos_domain_service.py](../backend/src/domain/services/tecnicos_domain_service.py) (Strategy para conversión de unidades) no importan FastAPI ni SQLAlchemy.
2. **Persistencia dual MariaDB / SQL Server bien pensada a nivel de tipos:** [types.py](../backend/src/infrastructure/persistence/types.py), [models.py](../backend/src/infrastructure/persistence/models.py) (índices filtrados `mssql_where`, `ON DELETE NO ACTION`) y [_base.py](../backend/src/infrastructure/persistence/sqlserver_repositories/_base.py) (chunking seguro para el límite de 2.100 parámetros de SQL Server) previenen errores reales de producción.
3. **Value Object de credenciales seguro:** `DatabasePassword` en [database_port.py](../backend/src/domain/ports/database_port.py#L11-L90) evita fuga de contraseñas en `repr`/logs y escapa ODBC correctamente.
4. **Semillas hexagonales correctas en frontend:** `IngestionJobPort` + `XhrSseIngestionAdapter` + `useAsyncFileIngestion` (con cleanup de SSE) y `PreferencesPort` + `LocalStoragePreferencesAdapter` + `useSelectorAndFilters`, además de `strict: true` en TypeScript sin `@ts-ignore`, y lógica pura en [viewProjection.ts](../frontend/mapeo-frontend/src/domain/viewProjection.ts) y [mapGeometry.ts](../frontend/mapeo-frontend/src/domain/geo/mapGeometry.ts).

---

## 3. Hallazgos Críticos (Corregir de Inmediato)

### Seguridad y Datos

1. **Contraseña real de base de datos hardcodeada en el código fuente**
   - **Ubicación:** [settings.py](../backend/src/config/settings.py#L56) (y literal repetido en [test_database_url_builder.py](../backend/tests/test_database_url_builder.py#L28)).
   - **Problema:** `database_password` tiene un `default` con una credencial real commiteada en Git.
   - **Acción:** Eliminar el `default` (obligar a que venga de variable de entorno), rotar la contraseña inmediatamente y usar un placeholder sintético en tests.

2. **Ausencia total de autenticación/autorización y mutación arbitraria de configuración**
   - **Ubicación:** [main.py](../backend/main.py#L135-L143), [config_router.py](../backend/src/application/use_cases/config_router.py#L19-L65), [app_config.py](../backend/src/config/app_config.py#L101-L126).
   - **Problema:** Los 9 routers están abiertos sin autenticación ni RBAC, incluyendo operaciones destructivas (`rollover-quarter`, `promote_inventory`, `load_inventory`). `config_router.py` confía ciegamente en `actor_user` enviado en el body, y `PATCH /api/v1/config` acepta y persiste claves arbitrarias sin validación.
   - **Acción:** Incorporar autenticación/RBAC (JWT/OIDC corporativo o API Key), derivar `actor_user` del usuario autenticado y restringir `PATCH /api/v1/config` con un esquema Pydantic estricto (`extra="forbid"`).

### Bugs Funcionales y Contratos Rotos en Backend

3. **Endpoint QA/QC roto en tiempo de ejecución (`AttributeError`)** *(LSP)*
   - **Ubicación:** [validation_router.py](../backend/src/application/use_cases/validation_router.py#L85-L86).
   - **Problema:** Llama a `container.inventory_loader.get_cached_or_read_all()`, método inexistente en `PuertoCargaInventarios` y en `ExcelInventoryLoaderAdapter`.
   - **Acción:** Consultar el inventario activo vía `container.load_enriched_inventory()` (o un puerto de lectura dedicado) y cubrir el endpoint con test.

4. **Router muerto con import roto (`load_inventory_deduplicated.py`)** *(DIP)*
   - **Ubicación:** [load_inventory_deduplicated.py](../backend/src/application/use_cases/load_inventory_deduplicated.py#L23-L31), [deduplication.py](../backend/src/infrastructure/deduplication.py#L17).
   - **Problema:** Importa `src.application.ports.deduplication_port` (inexistente; el puerto está en `src.domain.ports`), instancia `Sha256DeduplicationService` a nivel de módulo (que además no hereda de `IDeduplicationService`) y nunca se monta en `main.py`.
   - **Acción:** Consolidar la deduplicación en el flujo único de ingesta o eliminar el archivo muerto.

5. **Rollover de trimestre no atómico (aunque documentado como atómico) y sin invalidación de caché** *(ACID / Consistencia)*
   - **Ubicación:** [quarter_rollover.py](../backend/src/application/use_cases/quarter_rollover.py#L60-L64), [config_router.py](../backend/src/application/use_cases/config_router.py#L42-L65).
   - **Problema:** `rollover_drafts_to_actual` y `config_store.actualizar` ejecutan transacciones independientes; un fallo en la segunda deja los releases promovidos con `q_actual` desfasado. Además nunca llama a `invalidate_db_cache()`.
   - **Acción:** Introducir un patrón **Unit of Work** (sesión compartida) para commitear ambos cambios juntos e invalidar caché post-commit.

6. **Fuga de `HTTPException` en lógica de aplicación/worker y conversión errónea a HTTP 500** *(Clean Architecture / SRP)*
   - **Ubicación:** [load_inventory.py](../backend/src/application/use_cases/load_inventory.py#L66-L75), [load_inventory.py](../backend/src/application/use_cases/load_inventory.py#L208-L214), [async_ingestion.py](../backend/src/application/use_cases/async_ingestion.py#L172-L180).
   - **Problema:** `_process_uploaded_excel_high_perf` lanza `fastapi.HTTPException(422)`. En la ruta HTTP, `except Exception` la atrapa y la degrada a `500`; en el worker asíncrono se ejecuta fuera de contexto HTTP.
   - **Acción:** Lanzar una excepción de dominio/aplicación (`ValidationFailedError`) y traducirla a `422` solo en la capa HTTP.

7. **Motor QA/QC omite silenciosamente outliers EUR y percentil P1 + reglas muertas** *(OCP / DIP)*
   - **Ubicación:** [qaqc_domain_service.py](../backend/src/domain/services/qaqc_domain_service.py#L157-L184), [polars_vector_engines.py](../backend/src/domain/services/polars_vector_engines.py#L29-L121), [calculation_engines.py](../backend/src/domain/services/calculation_engines.py#L45-L250).
   - **Problema:** `PolarsQaqcAuditEngine` busca columnas `eur_oil`/`eur_gas` que `PolarsDomainConverter.wells_to_polars()` nunca emite; calcula `p1` y nunca lo evalúa; y las 6 clases `IQaqcRuleSpecification` en `calculation_engines.py` son código muerto mientras `QaqcAuditDomainService` acopla directamente `PolarsQaqcAuditEngine`.
   - **Acción:** Inyectar reglas `IQaqcSpecification` componibles (OCP), corregir la evaluación `< p1` e incluir EUR en el DataFrame de entrada.

### Frontend Crítico

8. **Tabs `PozosTipoTab` y `ResRecTab` ignoran datos vivos del backend y empaquetan 1,94 MB de JSON estático** *(SRP / Integridad / Performance)*
   - **Ubicación:** [PozosTipoTab.tsx](../frontend/mapeo-frontend/src/components/tabs/PozosTipoTab.tsx#L9-L10), [PozosTipoTab.tsx](../frontend/mapeo-frontend/src/components/tabs/PozosTipoTab.tsx#L266-L290), [ResRecTab.tsx](../frontend/mapeo-frontend/src/components/tabs/ResRecTab.tsx#L5-L6), [App.tsx](../frontend/mapeo-frontend/src/App.tsx#L358-L359).
   - **Problema:** `App.tsx` consulta `getTypeWellCurves` y `getResRec` en cada cambio de filtro y pasa `liveCurves`/`liveResRec`, pero ninguna de las dos pestañas los desestructura ni usa: renderizan 1,94 MB de JSON estático y KPIs hardcodeados (`14899`, `3530`, `4774`, `1353`).
   - **Acción:** Conectar ambas pestañas a los datos reales de la API y eliminar los JSON estáticos del bundle principal.

9. **Componentes "Dios" extremos** *(SRP / ISP)*
   - **Ubicación:** [PozosTipoTab.tsx](../frontend/mapeo-frontend/src/components/tabs/PozosTipoTab.tsx) (2.128 líneas, 24 `useState`), [MapeoTab.tsx](../frontend/mapeo-frontend/src/components/tabs/MapeoTab.tsx) (920 líneas, **40 props**), [TecnicosTab.tsx](../frontend/mapeo-frontend/src/components/tabs/TecnicosTab.tsx) (883 líneas), [Sidebar.tsx](../frontend/mapeo-frontend/src/components/Sidebar.tsx) (836 líneas, **52 props**), [App.tsx](../frontend/mapeo-frontend/src/App.tsx) (721 líneas, 33+ `useState`), [ContinuousGeoMap.tsx](../frontend/mapeo-frontend/src/components/map/ContinuousGeoMap.tsx) (768 líneas), [InteractiveWellMap.tsx](../frontend/mapeo-frontend/src/components/map/InteractiveWellMap.tsx) (761 líneas).
   - **Acción:** Descomponer por sub-tab y dominio visual, y reemplazar prop drilling de 40–52 props por contextos/stores cohesivos (`FilterContext`, `MapConfigContext`, `VersionsContext`).

10. **Duplicación exacta de código entre `frontend/loader` y `frontend/mapeo-frontend`** *(DRY / SRP)*
    - **Ubicación:** 7 archivos idénticos byte a byte (`IngestionJobPort.ts`, `AsyncJobsProgressTray.tsx`, `asyncJob.ts`, `useAsyncFileIngestion.ts`, `XhrSseIngestionAdapter.ts`, `mapeoTheme.ts`, `fileValidation.ts`) + 4 copias ya divergentes (`StreamlitWidgets.tsx`, `DataUploadModal.tsx`, `DataSectionPanel.tsx`, `streamlit.css`) + `AppErrorBoundary` duplicado.
    - **Acción:** Extraer un paquete compartido en workspace (`frontend/packages/shared`).

---

## 4. Hallazgos Altos (Arquitectura, Rendimiento y Calidad)

### Backend
- **Inversión de límites hexagonales (DIP):** Los 9 routers FastAPI (`APIRouter`, `UploadFile`, `StreamingResponse`) e imports de `src.infrastructure.*` viven dentro de `backend/src/application/use_cases/`. **Acción:** Mover routers y DTOs HTTP a `backend/src/interfaces/http/` y centralizar el cableado en un único Composition Root (`lifespan` + `Depends`).
- **Módulo y contenedor "Dios" en [masters_pipeline.py](../backend/src/application/use_cases/masters_pipeline.py) (1.301 líneas):** Mezcla rutas Windows hardcodeadas (`C:/proyectos/App_Mapeo_Inventario_Reservas`), singleton instanciado en import-time (`_CONTAINER`), caché en RAM sin límite ni TTL (riesgo de memory leak) y 19 endpoints. **Acción:** Dividir en servicios de aplicación por contexto, usar `TTLCache` acotada e inyectar rutas desde `Settings`.
- **~85–90% de duplicación entre [mariadb_repositories.py](../backend/src/infrastructure/persistence/mariadb_repositories.py) (1.904 líneas) y [sqlserver_repositories/](../backend/src/infrastructure/persistence/sqlserver_repositories/):** Duplican casi todas las queries ORM, mapeos y transiciones de estado. **Acción:** Unificar en un paquete modular `sqlalchemy_repositories/` (un archivo por agregado) con una pequeña estrategia `IDialectWriteStrategy` (OCP) para los 1–2 puntos específicos de dialecto (`MERGE` en `app_config`).
- **Violaciones de LSP en loaders y repositorios:** `load_inventory.py:81` llama `_parse_single_workbook` (privado); `async_ingestion.py:245-246` llama métodos no declarados en `PuertoCargaArchivosPivot`; `save_technical_volumes` usa `*args` + `isinstance`. **Acción:** Alinear las implementaciones con firmas tipadas exactas en los puertos.
- **I/O síncrono bloqueando el event loop de FastAPI:** `check_db_connection()` en [database.py](../backend/src/config/database.py#L82-L89) ejecuta `sync_engine.connect()` en un `async def`; los `@property` de [app_config.py](../backend/src/config/app_config.py#L65-L99) disparan queries SQL síncronas ocultas cada 3 s. **Acción:** Usar `run_in_threadpool` / `async_engine` y eliminar I/O implícito en getters.

### Frontend
- **Dependencias circulares y violaciones de DIP:** [mastersApi.ts](../frontend/mapeo-frontend/src/api/mastersApi.ts#L1-L2) ↔ [Sidebar.tsx](../frontend/mapeo-frontend/src/components/Sidebar.tsx#L25-L28); `domain/*` ↔ [mockData.ts](../frontend/mapeo-frontend/src/data/mockData.ts#L1-L5) (20 archivos importan tipos desde `mockData.ts`). Además, múltiples tabs/secciones y [AppConfigContext.tsx](../frontend/mapeo-frontend/src/application/context/AppConfigContext.tsx#L34) llaman directamente a `mastersApi`/`fetch`. **Acción:** Mover modelos a `domain/models/`, partir `mastersApi.ts` (847 líneas) en puertos/adaptadores y consumir vía hooks o TanStack Query.
- **Fan-out de 9 requests por filtro, doble fetch, sin `AbortController` y bug de `colorMode`:** [App.tsx](../frontend/mapeo-frontend/src/App.tsx#L293-L365) dispara 9 llamadas simultáneas sin importar el tab activo; [TecnicosTab.tsx](../frontend/mapeo-frontend/src/components/tabs/TecnicosTab.tsx#L464-L491) refetchea una segunda vez; ninguna petición recibe `AbortSignal`; `colorMode` falta en las dependencias de `getLegendsAndBalance`; y 7+ llamadas silencian errores con `.catch(() => {})`. **Acción:** Carga lazy por tab con `AbortController` (o TanStack Query), incluir `colorMode` en dependencias y mostrar errores en UI.
- **Código muerto legacy:** `frontend/mapeo-frontend/src_legacy_backup/` mantiene 36 archivos obsoletos.

### Seguridad, Datos en Git, CI y Tests
- **Datos de negocio y backup trackeados en Git:** 133 archivos en `backend/.cache_polars_parquet/` (2,11 MB) y `backend/backups/backup_pre_der_v1.json` (3,28 MB) están versionados en Git y faltan en [.gitignore](../.gitignore).
- **CORS permisivo y TLS SQL Server deshabilitado por defecto:** [main.py](../backend/main.py#L69-L75) combina `allow_credentials=True` con `["*"]`; [settings.py](../backend/src/config/settings.py#L73) fija `database_trust_server_certificate=True`.
- **Suite de tests y CI rotos:**
  - [pytest.ini](../pytest.ini) apunta a `tests/` (5 tests legacy rotos) y omite los 12 tests reales de `backend/tests/`.
  - [sqlserver-migrations.yml](../.github/workflows/sqlserver-migrations.yml#L50) referencia `backend/requirements.txt` (inexistente) y scripts dentro de `.agents/` (gitignored).
  - **0 tests activos en frontend** (`vitest.config.ts` y `playwright.config.ts` apuntan a paquetes/rutas inexistentes) y brecha grande en backend (`masters_pipeline`, `calculation_engines`, repositorios y routers sin cobertura).

---

## 5. Hallazgos Medios y Bajos

### Medios
- **ISP en puertos:** Dividir `IReleaseRepositoryPort` (12 métodos en [master_repositories.py](../backend/src/domain/ports/master_repositories.py#L26-L122)) en `IReleaseQueryPort`, `IReleaseLifecyclePort` y `IPromotionAuditPort`; eliminar `RepositoryPort[T]` sin uso.
- **Instanciación desperdiciada en [container.py](../backend/src/infrastructure/persistence/container.py#L15-L60):** Cada `get_*_repository()` instancia los 9 repositorios para usar 1. Cachear o instanciar por clave.
- **Monolitos de dominio e infraestructura:** Dividir [calculation_engines.py](../backend/src/domain/services/calculation_engines.py) (1.119 líneas, con duplicación Python vs Polars) y [masters_filesystem_adapters.py](../backend/src/infrastructure/loaders/masters_filesystem_adapters.py) (1.442 líneas).
- **OCP en [async_ingestion.py](../backend/src/application/use_cases/async_ingestion.py#L162-L342):** Reemplazar `if/elif` de 6 maestros por un registro de estrategias (`Dict[str, IMasterIngestionHandler]`) y mover `invalidate_db_cache()` **después** del commit en DB (hoy invalida antes de escribir, L216).
- **Mutación de `sys.modules` en [main.py](../backend/main.py#L12-L20):** Purga `src.*` al importar; sustituir por empaquetado estándar (`pyproject.toml` / `PYTHONPATH=backend`) y añadir manejador global de excepciones (ocultando `/docs` y stack traces en producción).
- **Bugs de renderizado y tipado en frontend:**
  - Colisión de IDs SVG globales (`mapAreaClip`, `colorbarGradientVertical`) y ticks hardcodeados `0–20k` + `Math.min(...vals)` sin `useMemo` en [ContinuousGeoMap.tsx](../frontend/mapeo-frontend/src/components/map/ContinuousGeoMap.tsx#L180-L275).
  - Brechas de `any` en `AppConfig` (`[key: string]: any`), callbacks de progreso de ingesta y `catch (err: any)`.
  - Lógica de descarga Blob/CSV duplicada en 5 sitios y `handleExport` sin `try/catch` en [TecnicosTab.tsx](../frontend/mapeo-frontend/src/components/tabs/TecnicosTab.tsx#L513-L518).
  - Cálculos sin `useMemo` en `MapeoTab`, `value` de `AppConfigContext` recreado en cada render y `setTimeout` sin cleanup en `notify`.
- **Sin linters ni type-checkers en Python/TS:** Agregar `ruff` + `mypy` en `pyproject.toml` y ESLint/Biome en frontend.

### Bajos e Higiene del Repositorio
- **Archivos muertos/temporales trackeados en Git:** Eliminar `viteerror.txt`, `noproxy.txt`, `backend/diag*.py`, `backend/fix_main.py`, `backend/main.py.bak`, `backend/check_models.py`, `backend/clear_cache.py`, `backend/ddl_prueba.sql`, `*.tsbuildinfo`; consolidar `create_sqlserver_models.py` (duplicado en raíz y `migrate/`); alinear o retirar el shim raíz [main.py](../main.py).
- **Binarios grandes en Git:** `packages/*.whl` (75 wheels, 161,55 MB) conviene moverlos a Git LFS o artefactos de release.
- **Detalles menores:** `AppErrorBoundary` expone `error.stack` en producción (restringir a `import.meta.env.DEV`) y conviene añadir boundaries por pestaña; extraer `useContainerWidth` para evitar duplicar `ResizeObserver`; `SqlServerDialectStrategy` combina `NullPool` con `pool_pre_ping`/`pool_recycle` (inertes) y hardcodea el nombre del driver ODBC; limpiar imports muertos en `persistence/__init__.py` y validar identificadores SQL en helpers DDL de `types.py`.

---

## 6. Hoja de Ruta Priorizada

### Fase 1 — Seguridad y Correcciones Críticas (1–2 días)
1. Quitar contraseña default de `settings.py`, rotar credencial, agregar `.cache_polars_parquet/` y `backups/` a `.gitignore` y des-trackearlos de Git.
2. Agregar autenticación/RBAC y validación estricta en `PATCH /api/v1/config` + manejador global de excepciones.
3. Corregir los 4 bugs de runtime/consistencia del backend: `validation_router.py`, `quarter_rollover.py` (Unit of Work + invalidación de caché), `ValidationFailedError` en `load_inventory.py`/`async_ingestion.py`, y QA/QC (`p1` + EUR).
4. Arreglar `pytest.ini` (`testpaths = backend/tests`) y `.github/workflows/sqlserver-migrations.yml`.

### Fase 2 — Desacoplamiento SOLID en Backend (1 semana)
1. Separar capa HTTP (`src/interfaces/http/`) de `src/application/use_cases/` y dividir `masters_pipeline.py` en servicios de aplicación + `TTLCache`.
2. Unificar `mariadb_repositories.py` y `sqlserver_repositories/` en `sqlalchemy_repositories/` + `IDialectWriteStrategy` (elimina ~1.800 líneas duplicadas).
3. Segregar `IReleaseRepositoryPort` (ISP), alinear contratos de loaders/repositorios (LSP), reemplazar `if/elif` en `async_ingestion.py` por Strategy Registry (OCP) y sacar I/O síncrono de getters/rutas async.

### Fase 3 — Refactorización Frontend y Paquete Compartido (1–2 semanas)
1. Conectar `PozosTipoTab` y `ResRecTab` a la API real y retirar los 1,94 MB de JSON estáticos; eliminar `src_legacy_backup/`.
2. Crear `frontend/packages/shared` para unificar los 11 archivos duplicados entre `loader` y `mapeo-frontend`.
3. Romper ciclos (`domain/models/*`), adoptar TanStack Query (o hooks lazy por tab con `AbortController`) para eliminar el fan-out de 9 requests, y partir `PozosTipoTab`, `MapeoTab`, `Sidebar` y `App.tsx`.
4. Corregir SVG IDs (`useId()`) y escala en `ContinuousGeoMap`, agregar linters (`ruff`, `mypy`, ESLint/Biome) y tests unitarios/E2E.
