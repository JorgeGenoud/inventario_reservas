# Plan de Trabajo Hiperdetallado — ÁREA 4: Confiabilidad e Integridad de Datos (`66 → 100`)

**Fecha:** 2026-12-02  
**Documento base:** [PLAN_IMPLEMENTACION_SCORECARD_CALIDAD.md](PLAN_IMPLEMENTACION_SCORECARD_CALIDAD.md) (L252–L283)  
**Hallazgos cubiertos:** `SOLID-C3`, `SOLID-C4`, `SOLID-L3`, `SOLID-FE-H2`, `SOLID-FE-M3`, `SOLID-FE-L3`  
**Impacto en Scorecard:** Área 4 `66 → 100` (`+34 pts`, peso `15%`)  
**Restricción inviolable:** **NINGUNA tarea modifica estructuras de tablas, columnas ORM ni migraciones Alembic** (`0` cambios DDL).  
**Verificación:** Cada archivo, línea, símbolo y firma listados en este plan fueron verificados directamente sobre el código fuente actual del repositorio.

---

# TAREA 4.1 · `REM-P0-03` (Parte Integridad) — Unit of Work en Rollover, `ValidationFailedError` y Caché Post-Commit (`5 hs` · `Conf +20`)

## Subtarea 4.1.1 — Crear excepciones de dominio (`backend/src/domain/exceptions.py`)
- **Archivo a crear:** `backend/src/domain/exceptions.py`
- **Propósito:** Desacoplar los casos de uso de `fastapi.HTTPException` (hoy `_process_uploaded_excel_high_perf` en `load_inventory.py:66` lanza `HTTPException(422)`, que luego es atrapado y degradado a HTTP `500` en `load_inventory.py:208-214`).
- **Clases exactas a implementar:**
  1. `DomainError(Exception)`: clase base para errores de negocio.
  2. `ValidationFailedError(DomainError)`:
     - Atributos: `message: str`, `errors: List[str]`, `warnings: List[str]`, `total_rows_read: int`, `accepted_rows_count: int`, `filename: str`.
     - Método `to_dict(self) -> Dict[str, Any]` devolviendo la misma estructura esperada por los clientes (`message`, `errors`, `warnings`, `total_rows_read`, `accepted_rows_count`).
  3. `ReleaseConflictError(DomainError)`: error tipado para conflictos de estado o rollover de lotes.

---

## Subtarea 4.1.2 — Implementar `IUnitOfWork` y `SqlAlchemyUnitOfWork` (sin modificar tablas)
- **Archivos a crear:**
  - `backend/src/domain/ports/unit_of_work.py`
  - `backend/src/infrastructure/persistence/sqlalchemy_uow.py`
- **Diseño técnico exacto (100% compatible con MariaDB, SQL Server y SQLite en tests, sin tocar DDL):**
  1. En `unit_of_work.py`, definir el Protocol `IUnitOfWork`:
     - Propiedades: `releases: IReleaseRepositoryPort`, `config: IAppConfigRepositoryPort`.
     - Métodos de contexto: `__enter__(self) -> IUnitOfWork`, `__exit__(self, exc_type, exc, tb) -> None`, `commit(self) -> None`, `rollback(self) -> None`.
  2. En `sqlalchemy_uow.py`:
     - Implementar `_SharedSessionProxy`: envuelve la `Session` única del UoW para que cuando los repositorios existentes ejecuten `with self._open_session() as db: with db.begin():`, `__exit__` **no cierre** la sesión compartida y `begin()` delegue en `self._session.begin_nested()` (savepoint dentro de la transacción única del UoW).
     - Implementar `SqlAlchemyUnitOfWork(session_factory=SyncSessionLocal, dbms=None)`:
       - En `__enter__`: abre **una sola `Session`**, inicia la transacción raíz, e instancia `self.releases` y `self.config` usando `build_repository(target_dbms, key, session_factory=lambda: _SharedSessionProxy(self._session))`.
       - En `commit()`: ejecuta `self._session.commit()`.
       - En `rollback()`: ejecuta `self._session.rollback()`.
       - En `__exit__`: si `exc_type is not None` hace `rollback()`; si no hubo excepción y aún no se hizo commit explícito, hace `commit()`; en `finally` cierra `self._session.close()`.

---

## Subtarea 4.1.3 — Refactorizar `RolloverActualQuarterUseCase` y `config_router.py` con Unit of Work + `on_committed()`
- **Archivos a modificar:**
  - `backend/src/application/use_cases/quarter_rollover.py` (L31–L76)
  - `backend/src/application/use_cases/config_router.py` (L42–L65)
- **Estado actual verificado:**
  - `quarter_rollover.py:60-64` ejecuta `self._release_repo.rollover_drafts_to_actual(...)` (transacción 1, ya commiteada) y luego `self._config_store.actualizar(...)` (transacción 2). Si la segunda falla, los lotes `ACTUAL`/`DRAFT` quedan mutados irreversiblemente pero `q_actual` queda en el trimestre viejo.
- **Modificaciones exactas:**
  1. En `RolloverActualQuarterUseCase.__init__`:
     - Aceptar `uow: Optional[IUnitOfWork] = None` y `on_committed: Optional[Callable[[], None]] = None`, manteniendo compatibilidad con `config_store` y `release_repo` para los tests unitarios existentes (`test_quarter_rollover.py`).
  2. En `RolloverActualQuarterUseCase.execute()`:
     - Cuando `self._uow is not None`:
       - Calcular `q_target`, `q_previous`, `anio_prev`, `anio_next` y construir `nuevo_config = {**self._config_store.to_dict(), "q_actual": q_target, "anio_actual": anio_next}`.
       - Ejecutar dentro de **una única transacción ACID**:
         ```python
         with self._uow:
             rollover_stats = self._uow.releases.rollover_drafts_to_actual(
                 periodic_domains=self._periodic_domains,
                 actor_user=(actor_user or "ui_user").strip() or "ui_user",
             )
             self._uow.config.save_config(nuevo_config, nombre="App_config")
             self._uow.commit()
         ```
       - **Después** del `commit()` exitoso (fuera del bloque `with self._uow:`): invocar `self._config_store.refresh()` (si existe) y `if self._on_committed: self._on_committed()`.
     - Cuando `self._uow is None` (tests unitarios legacy con mocks en memoria): conservar el flujo directo + invocar `on_committed()` al finalizar.
  3. En `config_router.py:57-61` (`rollover_quarter`):
     - Inyectar `uow=SqlAlchemyUnitOfWork()` y `on_committed=lambda: (get_container().invalidate_db_cache(), App_config.refresh())`.
     - En `PATCH /api/v1/config` (`update_config`, L30): tras `App_config.actualizar(payload)`, invalidar caché si cambió `q_actual`/`anio_actual` (`get_container().invalidate_db_cache()`).

---

## Subtarea 4.1.4 — Preservar HTTP 422 (`ValidationFailedError`) y Parquet único en `load_inventory.py`
- **Archivo a modificar:** `backend/src/application/use_cases/load_inventory.py` (L64–L96 y L197–L221)
- **Estado actual verificado:**
  - L66–L75: `_process_uploaded_excel_high_perf()` lanza `HTTPException(status_code=422, detail=...)`.
  - L208–L214: el router `load_inventory()` tiene `except Exception as e:` que **captura `HTTPException(422)` y lo degrada a `HTTPException(status_code=500)`**!
  - L93: `parquet_path = container.polars_cache.cache_dir / f"upload_{Path(original_filename).stem}.parquet"` puede sobrescribirse entre cargas concurrentes del mismo nombre de archivo.
- **Modificaciones exactas:**
  1. En `_process_uploaded_excel_high_perf()` (L64–L75): reemplazar `raise HTTPException(status_code=422, ...)` por:
     ```python
     raise ValidationFailedError(
         message=f"El archivo '{original_filename}' no supera las validaciones obligatorias de estructura.",
         errors=error_msgs,
         warnings=[f"[{w.warning_code}] {w.message}" for w in validation_report.warnings],
         total_rows_read=validation_report.total_rows_read,
         accepted_rows_count=validation_report.accepted_rows_count,
         filename=original_filename,
     )
     ```
  2. En L93: agregar `upload_id: Optional[str] = None` a `_process_uploaded_excel_high_perf` y nombrar el parquet:
     ```python
     safe_uid = upload_id or uuid.uuid4().hex
     parquet_path = container.polars_cache.cache_dir / f"upload_{safe_uid}.parquet"
     ```
  3. En el router `load_inventory()` (L197–L215): capturar explícitamente antes del `except Exception`:
     ```python
     except ValidationFailedError as exc:
         raise HTTPException(status_code=422, detail=exc.to_dict())
     except HTTPException:
         raise
     except Exception as e:
         raise HTTPException(
             status_code=500,
             detail=f"Error al procesar el archivo Excel: {str(e)}",
         )
     ```

---

## Subtarea 4.1.5 — Capturar `ValidationFailedError`, mover `invalidate_db_cache()` post-persistencia y progreso real en `async_ingestion.py`
- **Archivo a modificar:** `backend/src/application/use_cases/async_ingestion.py` (L162–L378)
- **Estado actual verificado:**
  - L201–L216: emite `40%` y `75%` de forma consecutiva sin trabajo real en medio, e invoca `container.invalidate_db_cache()` en L216 **antes** de parsear y persistir en BD (L242–L342) → race condition: una lectura concurrente recachea datos viejos antes de que termine el `INSERT`!
  - No captura `ValidationFailedError` para adjuntar detalle estructurado en `job.result` / `job.error`.
- **Modificaciones exactas:**
  1. En rama `"01-Inventarios"` (L172–L180): pasar `upload_id=job.job_id` a `_process_uploaded_excel_high_perf(...)`.
  2. En rama de los otros 5 maestros (L201–L342):
     - **Eliminar** el `container.invalidate_db_cache()` prematuro de L216.
     - Reordenar eventos de progreso alrededor de etapas reales:
       - `25%` (`stage="Validando estructura"`): antes del hash SHA-256 y validación Nivel 1 (L220–L240); si falla la validación Nivel 1 en L238, lanzar `ValidationFailedError(...)`.
       - `50%` (`stage="Parseando maestro"`): antes de leer y persistir el maestro correspondiente (L242).
       - `85%` (`stage="Actualizando caché"`): **después** de confirmar la persistencia en BD (tras L342), invocar `container.invalidate_db_cache()`.
       - `100%` (`status="COMPLETED"`): emitir resultado final.
  3. En el bloque `except` (L359): capturar `except ValidationFailedError as exc:` **antes** de `except Exception as exc:` para emitir `status="FAILED"`, `stage="Validación rechazada"`, `error=exc.message`, `result=exc.to_dict()`.

---

# TAREA 4.2 · `REM-P1-02` (Parte Resiliencia FE) — Eliminar `.catch(() => {})` Silenciosos, Centralizar Descargas y Boundaries por Pestaña (`Conf +6`)

## Subtarea 4.2.1 — Crear `SectionErrorBoundary.tsx` y `utils/download.ts`
- **Archivos a crear:**
  - `frontend/mapeo-frontend/src/components/ui/SectionErrorBoundary.tsx`
  - `frontend/mapeo-frontend/src/utils/download.ts`
- **Implementación exacta:**
  1. `SectionErrorBoundary.tsx`:
     - Props: `sectionName: string`, `children: React.ReactNode`.
     - Captura errores de render por pestaña sin desmontar el `Sidebar` ni interrumpir `AsyncJobsProgressTray`.
     - Muestra `<Alert severity="error">` con el nombre de la sección, mensaje del error y botón **"Reintentar sección"** (resetea `hasError: false`).
  2. `utils/download.ts`:
     - `downloadBlob(blob: Blob, filename: string): void` (encapsula `URL.createObjectURL`, creación/click/remoción de `<a>` y `URL.revokeObjectURL` en `finally`).
     - `downloadTextFile(content: string, filename: string, mimeType = 'text/csv;charset=utf-8;'): void`.
     - Centralizar las implementaciones duplicadas de `URL.createObjectURL` encontradas en:
       - `mastersApi.ts:730`
       - `MapeoTab.tsx:651, 961`
       - `PozosTipoTab.tsx:292, 308`
       - `ResRecTab.tsx:403`
       - `TecnicosTab.tsx:40`
       - `InteractiveWellMap.tsx:347`

---

## Subtarea 4.2.2 — Eliminar `.catch(() => {})` silenciosos y agregar `<SectionErrorBoundary>` en `App.tsx`
- **Archivo a modificar:** `frontend/mapeo-frontend/src/App.tsx`
- **Puntos exactos verificados con `.catch(...)` silencioso:**
  - L250 (`getFilterOptions`), L287 (`getVersions`), L304 (`getWellEurGorAnalytics`), L358 (`getQaqc`), L362 (`getPaCompare`), L366 (`getClassificationSummary`), L371 (`getTypeWellCurves`), L376 (`getResRec`), L396 (`getLegendsAndBalance`), L409 (`AREAS.kmz`), L421 (`FLUIDOS.kmz`), L450 (capas KMZ incertidumbre).
- **Modificaciones exactas:**
  1. Agregar estado no bloqueante `const [partialWarnings, setPartialWarnings] = useState<string[]>([]);` y helper `reportPartialError(source: string, err: unknown)` que ignora `AbortError` y registra advertencias únicas (evitando duplicados). Limpiar `partialWarnings` cuando cambia `activeFilterDto`, `mainTab` o `refreshTick`.
  2. Reemplazar los `.catch(() => {})` silenciosos por `.catch((err) => mounted && !controller.signal.aborted && reportPartialError('...', err))`.
  3. Renderizar un banner `<Alert severity="warning">` no bloqueante con botón **"Reintentar"** (`setRefreshTick((t) => t + 1)`) cuando `partialWarnings.length > 0`.
  4. Envolver cada una de las 4 pestañas principales en `<SectionErrorBoundary sectionName="...">` (`MapeoTab`, `PozosTipoTab`, `ResRecTab`, `TecnicosTab`).

---

## Subtarea 4.2.3 — Manejo explícito de errores en `MapeoTab.tsx` y `TecnicosTab.tsx`
- **Archivos a modificar:**
  - `frontend/mapeo-frontend/src/components/tabs/MapeoTab.tsx` (L157–L177)
  - `frontend/mapeo-frontend/src/components/tabs/TecnicosTab.tsx` (L515–L520)
- **Modificaciones exactas:**
  1. En `MapeoTab.tsx:157-177` (Gun Barrel): agregar estado `gunBarrelError: string | null`, reemplazo de `.catch(() => { if (active) setLiveGunBarrel(null); })` por mensaje visible + botón "Reintentar" dentro de la sub-pestaña `Gun Barrel`.
  2. En `TecnicosTab.tsx:515-520` (`handleExport`): envolver en `try / catch`, mostrar error mediante `setErrorMsg(...)` si falla la exportación y usar `downloadBlob` desde `../../utils/download`.

---

# VERIFICACIÓN FINAL DE ÁREA 4 (DoD)

| # | Verificación | Comando / Prueba | Criterio de Éxito |
| :-: | :--- | :--- | :--- |
| 1 | Rollover ACID con rollback real | `.\venv\Scripts\pytest.exe -o pythonpath=backend backend/tests/test_reliability_integrity.py -v` | Fallo simulado en `uow.config.save_config()` revierte totalmente `ACTUAL`/`DRAFT` en BD; éxito invoca `on_committed()` post-commit. |
| 2 | Preservación de HTTP 422 y Parquet único | `test_reliability_integrity.py` (`TestClient` en `/api/v1/load-inventory`) | Excel inválido devuelve HTTP `422` (no `500`) con `detail.errors`; parquet usa `upload_{uuid}.parquet`. |
| 3 | Caché post-commit y `ValidationFailedError` en `async_ingestion` | `test_reliability_integrity.py` | `invalidate_db_cache()` se invoca solo tras persistir en BD; `ValidationFailedError` marca el job `FAILED` con detalle estructurado. |
| 4 | Regresión Backend | `.\venv\Scripts\pytest.exe -o pythonpath=backend backend/tests/test_quarter_rollover.py backend/tests/test_qaqc_domain_service.py backend/tests/test_concurrency_performance.py` | 100% en verde; **0 cambios en tablas/DDL**. |
| 5 | Build Frontend | `cd frontend/mapeo-frontend && npm run build` | `tsc -b && vite build` sin errores; `0` `.catch(() => {})` silenciosos en `App.tsx`/`MapeoTab.tsx`; 4 tabs protegidos con `<SectionErrorBoundary>` y descargas centralizadas en `utils/download.ts`. |
