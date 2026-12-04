# Plan de Trabajo Hiperdetallado — ÁREA 5: Mantenibilidad y SOLID (`56 → 100`)

**Fecha:** 2026-12-02  
**Documento base:** [PLAN_IMPLEMENTACION_SCORECARD_CALIDAD.md](PLAN_IMPLEMENTACION_SCORECARD_CALIDAD.md) (L286–L335)  
**Hallazgos cubiertos:** `SOLID-H1`, `SOLID-H2`, `SOLID-H3`, `SOLID-H4`, `SOLID-C2`, `SOLID-L1`, `SOLID-M1`, `SOLID-M3`, `SOLID-M4`, `SOLID-M5`, `SOLID-FE-C1`, `SOLID-FE-C3`, `SOLID-FE-H1`, `SOLID-FE-H3`, `SOLID-FE-M1`, `SOLID-FE-L1`  
**Impacto en Scorecard:** Área 5 `56 → 100` (`+44 pts`, peso `15%`)  
**Restricción inviolable:** **NINGUNA tarea modifica estructuras de tablas, columnas ORM ni migraciones Alembic** (`0` cambios DDL).  
**Verificación:** Cada archivo, conteo de líneas (LOC), clase y método citado abajo fue verificado directamente en el código actual del repositorio.

---

## 0. Inventario Real Verificado en el Workspace

- **Backend (monolitos y duplicación actuales):**
  - `backend/src/application/use_cases/masters_pipeline.py`: `1.321 LOC`
  - `backend/src/domain/services/calculation_engines.py`: `971 LOC` *(ya reducido desde `1.119 LOC` al eliminar las 6 clases muertas QA/QC en Área 2)*
  - `backend/src/infrastructure/loaders/masters_filesystem_adapters.py`: `1.442 LOC`
  - `backend/src/infrastructure/persistence/mariadb_repositories.py`: `1.915 LOC`
  - `backend/src/infrastructure/persistence/sqlserver_repositories/`: 10 archivos (`2.138 LOC` totales)
  - `backend/src/infrastructure/persistence/__init__.py`: usa `_import_model()` dinámico en 16 modelos
  - `backend/src/infrastructure/deduplication.py:17`: `Sha256DeduplicationService` **no** hereda de `IDeduplicationService` (`deduplication_port.py:11`)
  - `backend/src/domain/ports/repository_port.py:10`: `RepositoryPort(Protocol[T])` muerto
- **Frontend (God Components y duplicación `mapeo-frontend` vs `loader`):**
  - `PozosTipoTab.tsx`: `2.217 LOC` · `MapeoTab.tsx`: `1.015 LOC` · `mastersApi.ts`: `928 LOC` · `Sidebar.tsx`: `836 LOC` · `ResRecCharts.tsx`: `716 LOC`
  - `frontend/mapeo-frontend/package.json` y `frontend/loader/package.json` tienen el mismo `"name": "mapeo-inventario-mockup-react"`
  - 10+ módulos duplicados entre `frontend/loader/src` y `frontend/mapeo-frontend/src`: `IngestionJobPort.ts`, `DataSectionPanel.tsx`, `DataUploadModal.tsx`, `AsyncJobsProgressTray.tsx`, `StreamlitWidgets.tsx`, `asyncJob.ts`, `useAsyncFileIngestion.ts`, `XhrSseIngestionAdapter.ts`, `mapeoTheme.ts`, `fileValidation.ts` (+ `AppErrorBoundary`, `useContainerWidth`).
  - **Ya limpios en este workspace:** `frontend/mapeo-frontend/src_legacy_backup/` no existe y `backend/` solo contiene `main.py` (no quedan `diag*.py`, `fix_main.py`, `main.py.bak`, etc.).

---

# TAREA 5.1 · `REM-P2-01` — Límites Hexagonales y Descomposición de Monolitos Backend (`24 hs` · `Mant +16`, `Conf +2`)

## Subtarea 5.1.1 — Composition Root único en `backend/src/bootstrap/container.py`
- **Crear:** `backend/src/bootstrap/__init__.py`, `backend/src/bootstrap/container.py`
- **Modificar:** `backend/main.py` (`lifespan`), `backend/src/application/use_cases/masters_pipeline.py`
- **Acciones exactas:**
  1. Mover `DataFoldersConfig` y `MastersDependencyContainer` fuera de `masters_pipeline.py` hacia `backend/src/bootstrap/container.py`.
  2. Eliminar la instanciación global en import-time (`_CONTAINER = MastersDependencyContainer()`).
  3. Inicializar `app.state.container = MastersDependencyContainer()` dentro del `lifespan` de `backend/main.py` y proveer `get_container(request: Request) -> MastersDependencyContainer` vía `Depends(get_container)` (manteniendo fallback lazy para tests directos sin `lifespan`).

## Subtarea 5.1.2 — Mover routers FastAPI y DTOs Pydantic a `backend/src/interfaces/http/`
- **Crear:** `backend/src/interfaces/http/` con routers cohesivos (< 450 LOC cada uno):
  - `inventory_router.py` (UC-01, UC-02, UC-03, UC-13, UC-14, UC-15, `inventory_data.py`, `filter_data.py`)
  - `pozos_tipo_router.py` (UC-04, UC-12)
  - `tecnicos_router.py` (UC-05, UC-05b)
  - `resrec_router.py` (UC-06)
  - `kmz_pa_router.py` (UC-07, UC-08)
  - `analytics_router.py` (UC-09, UC-10, UC-11, UC-17)
  - `export_router.py` (UC-16, UC-19, `export_data.py`)
  - `config_router.py`, `async_jobs_router.py`, `validation_router.py`, `promote_router.py`, `load_inventory_router.py`
- **Modificar:** `backend/main.py` para importar los routers desde `src.interfaces.http.*`.
- **Regla de compatibilidad:** Mantener exactamente las mismas rutas `/api/v1/*`, métodos HTTP y contratos JSON.

## Subtarea 5.1.3 — Dividir `masters_pipeline.py` (`1.321 LOC`) en servicios de aplicación cohesivos
- **Crear en `backend/src/application/services/`** (< 450 LOC por archivo, **0 imports de `fastapi` ni `src.infrastructure`**):
  - `inventory_query_service.py` (filtrado multi-criterio, inventario enriquecido, KPIs, centroides, actividad por año, versiones)
  - `pozos_tipo_service.py` (curvas PoTi P50/P90 + analytics EUR/GOR)
  - `tecnicos_service.py` (orquestación de consulta y exportación de volúmenes técnicos)
  - `resrec_service.py` (balances volumétricos RES-REC)
  - `export_service.py` (generación de reportes multi-hoja Excel/TSV)
- **Retirar** la lógica monolítica de `masters_pipeline.py` una vez migrados los routers y tests.

## Subtarea 5.1.4 — Dividir `calculation_engines.py` (`971 LOC`) en `domain/services/analytics/`
- **Crear en `backend/src/domain/services/analytics/`:**
  - `classification_summary.py` (`ClassificationSummaryDomainService`)
  - `gun_barrel.py` (`GunBarrelDomainService`)
  - `legends_balance.py` (`LegendAndCategoryBalanceDomainService`)
  - `activity_by_year.py` (`ActivityByYearDomainService`)
  - `__init__.py` (re-exportando las clases para compatibilidad de imports)
- Retirar implementaciones Python fila-a-fila duplicadas que ya fueron reemplazadas por `polars_vector_engines.py`.

## Subtarea 5.1.5 — Dividir `masters_filesystem_adapters.py` (`1.442 LOC`) por maestro
- **Crear en `backend/src/infrastructure/loaders/`** (< 450 LOC por archivo):
  - `file_signature_cache.py` (`FileSignatureCacheDecorator`)
  - `geodesy.py` (transformaciones Gauss-Krüger / WGS84)
  - `inventory_excel_loader.py` (`ExcelInventoryLoaderAdapter`)
  - `pivot_excel_loader.py` (`ExcelPivotLoaderAdapter`)
  - `agrupa_pozos_excel_loader.py` (`ExcelAgrupaPozosLoaderAdapter`)
  - `resrec_excel_loader.py` (`ExcelResRecLoaderAdapter`)
  - `kmz_polygon_loader.py` (`KmzPolygonLoaderAdapter`)
  - `pa_excel_loader.py` (`ExcelAnnualPlanLoaderAdapter`)
- Dejar `masters_filesystem_adapters.py` como módulo fachada de re-exportación (o retirar tras actualizar imports en tests).

## Subtarea 5.1.6 — ISP en puertos (`master_repositories.py`) y OCP en `async_ingestion.py`
- **Modificar `backend/src/domain/ports/master_repositories.py`:**
  - Segregar `IReleaseRepositoryPort` (11 métodos) en 3 protocolos cohesivos:
    1. `IReleaseQueryPort` (`get_release`, `get_active_actual`, `resolve_effective_releases`, `list_historical_tree`, `list_releases`)
    2. `IReleaseLifecyclePort` (`create_draft_release`, `upsert_period_release`, `promote_draft_to_actual`, `reject_draft`, `rollover_drafts_to_actual`)
    3. `IPromotionAuditPort` (`list_promotion_audit`)
  - Mantener `class IReleaseRepositoryPort(IReleaseQueryPort, IReleaseLifecyclePort, IPromotionAuditPort, Protocol): ...` para backward compatibility.
- **Limpiar `backend/src/domain/ports/repository_port.py`:** eliminar `RepositoryPort(Protocol[T])` muerto (conservando `IAppConfigRepositoryPort`).
- **Modificar `backend/src/application/use_cases/async_ingestion.py` y `backend/src/application/ports/async_jobs.py`:**
  - Agregar `delete(self, path: str) -> None` a `FileStoragePort` (e implementarlo en `LocalTempFileStorageAdapter`).
  - Definir `IMasterIngestionHandler` (`Protocol`) y reemplazar la cadena `if/elif` de los 6 maestros en `ProcessMasterIngestionUseCase.execute()` por un registro `Dict[str, IMasterIngestionHandler]` inyectado por constructor (OCP).

---

# TAREA 5.2 · `REM-P2-02` — Unificar Repositorios MariaDB/SQL Server, Alinear LSP y Cablear Deduplicación SHA-256 (`18 hs` · `Mant +10`)

## Subtarea 5.2.1 — Crear `IDialectWriteStrategy` y repositorios unificados `sqlalchemy_repositories/` (sin cambios DDL)
- **Crear en `backend/src/infrastructure/persistence/sqlalchemy_repositories/`:**
  - `dialect_strategy.py`: `IDialectWriteStrategy` con 2 implementaciones:
    - `MariaDbWriteStrategy`: encapsula `ON DUPLICATE KEY UPDATE` para `app_config` y cascada segura de borrado.
    - `SqlServerWriteStrategy`: encapsula `MERGE INTO dbo.[app_config] WITH (HOLDLOCK)` y `delete_release_cascade_safe`.
  - `_base.py`: base común con `chunked_insert` seguro (`sqlserver_safe_chunk_size`), `chunked_ids` y `strip_fixed_char` (ambos compatibles 100% con MariaDB, SQL Server y SQLite).
  - 9 repositorios modulares (< 450 LOC cada uno, usando **exactamente los mismos modelos ORM de `models.py` sin tocar ninguna tabla**):
    1. `release_repository.py`
    2. `inventory_repository.py`
    3. `type_well_repository.py`
    4. `technical_volume_repository.py`
    5. `resrec_repository.py`
    6. `kmz_repository.py`
    7. `pa_repository.py`
    8. `pivot_repository.py`
    9. `config_repository.py`
- **Actualizar `sqlserver_container.py` y `container.py`** para instanciar los repositorios unificados inyectando `MariaDbWriteStrategy()` o `SqlServerWriteStrategy()`.
- **Retirar duplicados:** una vez que `test_repository_contracts.py`, `test_portable_ddl_parity.py`, `test_quarter_rollover.py` y `test_reliability_integrity.py` pasen 100% en ambos dialectos, eliminar `mariadb_repositories.py` (`1.915 LOC`) y los 9 archivos duplicados de `sqlserver_repositories/`.

## Subtarea 5.2.2 — Corregir violaciones LSP en loaders y repositorios
- **Archivos:** `backend/src/domain/ports/master_loaders.py`, `backend/src/domain/ports/master_repositories.py`, `backend/src/application/use_cases/load_inventory.py`
- **Cambios exactos:**
  1. Reemplazar `container.inventory_loader._parse_single_workbook(tmp_path)` en `load_inventory.py:81` por método público `load_from_path(tmp_path: Path) -> List[InventarioPozo]` declarado en `PuertoCargaInventarios`.
  2. Declarar explícitamente `load_nivel_equivalences(path: Path)` y `load_reference_pd_wells(path: Path)` en `PuertoCargaArchivosPivot`.
  3. Reemplazar la firma genérica `save_technical_volumes(self, release_id, *args, **kwargs)` por firma tipada explícita `(self, release_id: int, records: List[TechnicalVolumeRecord], nombre_archivo: Optional[str] = None) -> int`.

## Subtarea 5.2.3 — Cablear `Sha256DeduplicationService` y limpiar `persistence/__init__.py`
- **Archivos:**
  - `backend/src/infrastructure/deduplication.py:17`: hacer que `class Sha256DeduplicationService(IDeduplicationService):` herede explícitamente del puerto `IDeduplicationService` (`deduplication_port.py:11`).
  - `backend/src/application/use_cases/load_inventory_deduplicated.py` (`220 LOC`): evaluar si sus tests (`test_deduplication.py`, `test_deduplication_phase3.py`) lo usan directamente; mantenerlo cableado con `IDeduplicationService` o consolidarlo en `load_inventory.py`.
  - `backend/src/infrastructure/persistence/__init__.py`: eliminar el hack `_import_model()` (L30-56) y usar importaciones directas desde `src.infrastructure.persistence.models`.

---

# TAREA 5.3 · `REM-P2-03` — Workspace `frontend/packages/shared`, Romper Ciclos y Descomponer God Components (`20 hs` · `Mant +12`)

## Subtarea 5.3.1 — Configurar npm workspaces y `frontend/packages/shared`
- **Crear:**
  - `frontend/package.json` con `"private": true`, `"workspaces": ["packages/*", "mapeo-frontend", "loader"]`.
  - `frontend/packages/shared/package.json` (`"name": "@mapeo/shared"`), `tsconfig.json` y `src/index.ts`.
- **Modificar:**
  - `frontend/mapeo-frontend/package.json`: cambiar `"name"` a `"@mapeo/analytics-web"` y referenciar `"@mapeo/shared": "*"`.
  - `frontend/loader/package.json`: cambiar `"name"` a `"@mapeo/loader-web"` y referenciar `"@mapeo/shared": "*"`.
- **Migrar los módulos duplicados a `frontend/packages/shared/src/`:**
  - `IngestionJobPort.ts`, `AsyncJobsProgressTray.tsx`, `asyncJob.ts`, `useAsyncFileIngestion.ts`, `XhrSseIngestionAdapter.ts`, `mapeoTheme.ts`, `fileValidation.ts`, `StreamlitWidgets.tsx`, `DataUploadModal.tsx`, `DataSectionPanel.tsx`, `AppErrorBoundary.tsx`, `useContainerWidth.ts`.
- Eliminar las copias duplicadas en `frontend/loader/src/` y `frontend/mapeo-frontend/src/` y re-apuntar los imports a `@mapeo/shared`.

## Subtarea 5.3.2 — Romper dependencias circulares y desacoplar `mastersApi.ts` (`928 LOC`)
- **Crear en `frontend/mapeo-frontend/src/domain/models/`:**
  - `well.ts` (`WellRecord`, `MarcoType`, `CategoryMode`, `ColorMode`, `LabelMode`)
  - `filters.ts` (`FilterState`, `MapConfigState`)
  - Romper ciclos `mastersApi.ts ↔ Sidebar.tsx` y `domain/* ↔ mockData.ts`.
- **Partir `mastersApi.ts` (`928 LOC`) en puertos y adaptadores:**
  - `application/ports/InventoryApiPort.ts`, `MastersApiPort.ts`, `AppConfigPort.ts`
  - `infrastructure/api/httpClient.ts` (`fetchJson`, `triggerBlobDownload`)
  - `infrastructure/api/inventoryApiAdapter.ts`, `pozosTipoApiAdapter.ts`, `resRecApiAdapter.ts`, `tecnicosApiAdapter.ts`, `kmzApiAdapter.ts`, `appConfigApiAdapter.ts`
  - Conectar `AppConfigContext.tsx` a `AppConfigPort` (sin `fetch()` hardcodeado dentro del contexto).

## Subtarea 5.3.3 — Descomponer los 4 God Components y extraer `<KmzLayer />`
- **`PozosTipoTab.tsx` (`2.217 LOC`):** dividir en:
  - `frontend/mapeo-frontend/src/components/tabs/pozos-tipo/PtCurvesSubTab.tsx`
  - `frontend/mapeo-frontend/src/components/tabs/pozos-tipo/PtGorMapSubTab.tsx`
  - `frontend/mapeo-frontend/src/components/tabs/pozos-tipo/PtEurMapSubTab.tsx`
  - `PozosTipoTab.tsx` queda como contenedor coordinador (< 200 LOC).
- **`MapeoTab.tsx` (`1.015 LOC`):** dividir en:
  - `frontend/mapeo-frontend/src/components/tabs/mapeo/InventoryMapSubTab.tsx`
  - `frontend/mapeo-frontend/src/components/tabs/mapeo/GunBarrelSubTab.tsx`
  - `frontend/mapeo-frontend/src/components/tabs/mapeo/EurMapSubTab.tsx`
  - `frontend/mapeo-frontend/src/components/tabs/mapeo/InventoryDataSubTab.tsx`
- **`Sidebar.tsx` (`836 LOC`, 52 props):** dividir en:
  - `sidebar/VersionSelectorPanel.tsx`, `sidebar/MapConfigPanel.tsx`, `sidebar/ChartConfigPanel.tsx`, `sidebar/QaqcPanel.tsx` + contextos `FilterContext` / `MapConfigContext`.
- **`ResRecCharts.tsx` (`716 LOC`):** separar en `ResRecStackedBarChart.tsx` y `ResRecWaterfallChart.tsx` usando `useContainerWidth` compartido.
- **Extraer `<KmzLayer />`** en `frontend/mapeo-frontend/src/components/map/KmzLayer.tsx` reutilizado por `ContinuousGeoMap.tsx` e `InteractiveWellMap.tsx`.

## Subtarea 5.3.4 — Eliminar `any` restantes y limpieza de scripts sueltos
- Reemplazar todos los `any` en `AppConfig.ts`, callbacks de progreso y bloques `catch (err: unknown)` en `mapeo-frontend` y `loader`.
- Revisar y depurar scripts sueltos de depuración en la raíz (`perfiles_debug.py`, `test_import.py`, `arranque.txt`) que no formen parte del arranque documentado en `MANUAL_ARRANQUE_APAGADO.md`.

---

# VERIFICACIÓN FINAL DE ÁREA 5 (DoD)

| # | Verificación | Comando / Prueba | Criterio de Éxito |
| :-: | :--- | :--- | :--- |
| 1 | Límites hexagonales Backend | `Get-ChildItem backend/src/domain, backend/src/application -Recurse -Filter *.py \| Select-String "from fastapi\|from src\.infrastructure"` | **`0` coincidencias.** |
| 2 | Tamaño acotado de módulos Backend | Conteo LOC en `backend/src/**/*.py` | Ningún módulo de aplicación/dominio/infra supera `450 LOC`. |
| 3 | Paridad MariaDB / SQL Server | `.\venv\Scripts\pytest.exe -o pythonpath=backend backend/tests/test_repository_contracts.py backend/tests/test_portable_ddl_parity.py backend/tests/test_quarter_rollover.py backend/tests/test_reliability_integrity.py` | 100% tests de contratos y paridad en verde en ambos dialectos (**0 cambios en tablas/DDL**). |
| 4 | Build Frontend dual sin errores `tsc` | `npm run build` en `frontend/mapeo-frontend` y `frontend/loader` | `0` errores TypeScript ni Vite. |
| 5 | Cero dependencias circulares FE | `npx madge --circular src/` en `frontend/mapeo-frontend` y `frontend/loader` | **`0` ciclos detectados.** |
