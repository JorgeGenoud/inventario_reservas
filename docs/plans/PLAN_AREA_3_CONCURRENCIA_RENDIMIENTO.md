# Plan de Trabajo Hiperdetallado — ÁREA 3: Concurrencia y Rendimiento (`68 → 100`)

**Fecha:** 2026-12-02  
**Documento base:** [PLAN_IMPLEMENTACION_SCORECARD_CALIDAD.md](PLAN_IMPLEMENTACION_SCORECARD_CALIDAD.md) (L205–L249)  
**Hallazgos cubiertos:** `SEC-07`, `SOLID-H5`, `SOLID-M2`, `DB-NullPool`, `SOLID-FE-H2`, `SOLID-FE-M4`  
**Impacto en Scorecard:** Área 3 `68 → 100` (`+32 pts`, peso `15%` → supera el umbral no compensable `Concurrencia ≥ 75`)  
**Restricciones de arquitectura respetadas (`ADR-021` / `ADR-022`):**
- 1 único usuario `admin` cargando lotes secuencialmente (`submitBatch` 1 a 1) → **no** se agrega tope artificial a la cola ni RabbitMQ obligatorio ni rate-limiting sobre ingesta.
- `Redis` permanece como `Deferred (Multi-worker)` (`ADR-022` L21).
- Cada archivo, número de línea, símbolo y estado citado fue verificado directamente en el código actual del repositorio.

---

## 0. Dependencias a Agregar

- **Backend ([requirements.txt](../../requirements.txt)):**
  - `cachetools>=5.5.0` (para `TTLCache` acotado en RAM en `MastersDependencyContainer`).
  - `slowapi>=0.1.9` (rate limiting liviano exclusivamente sobre endpoints de lectura/exportación masiva de consultores).
- **Frontend (`frontend/mapeo-frontend`):**
  - **Sin nuevas dependencias obligatorias** (hooks nativos con `AbortController` + `AbortSignal.any` por pestaña activa `mainTab`, evitando sumar paquetes externos en red corporativa).

---

# TAREA 3.1 · `REM-P1-01` — `TTLCache` en RAM, Limpieza de Jobs, Async I/O No Bloqueante y `QueuePool` SQL Server (`12 hs` · `Conc +14`, `Conf +4`)

## Subtarea 3.1.1 — Reemplazar `_db_mem_cache` sin cota por `cachetools.TTLCache`
- **Archivo:** `backend/src/application/use_cases/masters_pipeline.py` (L210–L225)
- **Estado actual verificado:**
  - L210: `self._db_mem_cache: Dict[Tuple[Any, ...], Any] = {}` crece indefinidamente por cada combinación `(dominio, mode, ejercicio_anio, quarter_code, rids, shas)`.
- **Modificaciones exactas:**
  1. Importar `from cachetools import TTLCache`.
  2. En `MastersDependencyContainer.__init__` (L210), reemplazar el diccionario plano por:
     ```python
     self._db_mem_cache: TTLCache = TTLCache(maxsize=128, ttl=300)
     self._db_cache_lock = threading.RLock()
     ```
  3. Mantener `_get_cached_db` (L213–L221) e `invalidate_db_cache` (L223–L225) bajo `with self._db_cache_lock:` (ya compatible con la API `dict`-like de `TTLCache`: `in`, `[]`, `clear()`).

---

## Subtarea 3.1.2 — Purga automática de jobs > 24 h y Heartbeat SSE cada 15 s
- **Archivos:**
  - `backend/src/infrastructure/async_jobs/job_repository_adapter.py` (L12–L88)
  - `backend/src/application/use_cases/async_jobs_router.py` (L98–L122)
- **Estado actual verificado:**
  - `ThreadSafeInMemoryJobRepository` (L12–L52) acumula todos los `IngestionJob` en `self._jobs` indefinidamente sin expiración.
  - `InMemoryProgressBus.subscribe()` (L70–L88) espera indefinidamente en `event = await queue.get()` (L78) sin heartbeat (proxies/firewalls corporativos cortan conexiones SSE inactivas).
- **Modificaciones exactas:**
  1. En `ThreadSafeInMemoryJobRepository`:
     - Agregar parámetro `retention_seconds: int = 86400` (`24 h`) en `__init__`.
     - Agregar método privado `_purge_expired_locked(self) -> int`: elimina entradas cuyo `job.status in ("COMPLETED", "FAILED")` y `(now_utc - datetime.fromisoformat(job.updated_at)).total_seconds() > self._retention_seconds`.
     - Invocar `self._purge_expired_locked()` dentro de `create()` y `update_progress()` (bajo `self._lock`).
     - Exponer `purge_expired() -> int` para tests unitarios.
  2. En `InMemoryProgressBus.subscribe(self, job_id: str, heartbeat_seconds: float = 15.0) -> AsyncIterator[Optional[JobProgressEvent]]`:
     - En el bucle `while True:`, usar:
       ```python
       try:
           event = await asyncio.wait_for(queue.get(), timeout=heartbeat_seconds)
       except asyncio.TimeoutError:
           yield None  # señal de heartbeat keep-alive
           continue
       yield event
       if event.status in ("COMPLETED", "FAILED"):
           break
       ```
  3. En `async_jobs_router.py` (`event_stream`, L111–L112):
     - Si `event is None`, emitir comentario SSE estándar `yield ": heartbeat\n\n"`; en caso contrario, `yield f"data: {json.dumps(asdict(event), ensure_ascii=False)}\n\n"`.

---

## Subtarea 3.1.3 — Limpieza garantizada de archivo temporal de staging en `InMemoryAsyncQueueAdapter`
- **Archivo:** `backend/src/infrastructure/async_jobs/task_queue_adapters.py` (L15–L33)
- **Estado actual verificado:**
  - L27–L32 ejecuta `self._worker_handler(job)` sin `finally` de respaldo si el worker falla antes de limpiar `job.file_path`.
  - **Se mantiene sin tope artificial y sin RabbitMQ obligatorio** (1 solo `admin` cargando lotes secuenciales de ~140 archivos).
- **Modificaciones exactas:**
  1. En `InMemoryAsyncQueueAdapter.publish_ingestion` (`_run`, L28–L30):
     ```python
     def _run() -> None:
         with self._semaphore:
             try:
                 self._worker_handler(job)
             finally:
                 if job.file_path:
                     try:
                         Path(job.file_path).unlink(missing_ok=True)
                     except OSError:
                         pass
     ```

---

## Subtarea 3.1.4 — Rate limiting liviano (`slowapi`) solo en lectura/exportación masiva
- **Archivos:**
  - `backend/main.py` (configuración `Limiter` + `SlowAPIMiddleware` / `RateLimitExceeded` handler)
  - `backend/src/application/use_cases/masters_pipeline.py` (solo en `uc16_export_filtered_inventory_excel`, `uc19_export_filtered_inventory_txt` y `uc05_export_technical_volumes`)
- **Regla estricta:** **NUNCA** aplicar rate limit a `POST /api/v1/jobs/upload`, `POST /api/v1/load-inventory`, `promote` ni `config` (rompería lotes de ~140 archivos del `admin`).
- **Modificaciones exactas:**
  1. Crear instancia compartida `limiter = Limiter(key_func=get_remote_address, default_limits=[])` en `backend/src/interfaces/http/rate_limiter.py` (sin límite global por defecto para no afectar cargas).
  2. Registrar `app.state.limiter = limiter` y `app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)` en `backend/main.py`.
  3. Decorar los 3 endpoints de exportación pesada con `@limiter.limit("30/minute")` añadiendo parámetro `request: Request`.

---

## Subtarea 3.1.5 — Async I/O no bloqueante y logging de `async_engine` en `database.py`
- **Archivo:** `backend/src/config/database.py` (L43–L54 y L82–L89)
- **Estado actual verificado:**
  - L51–L53: `except Exception:` silencia cualquier error al inicializar `async_engine`.
  - L82–L89: `async def check_db_connection()` ejecuta `sync_engine.connect()` de forma bloqueante dentro del event loop de FastAPI.
- **Modificaciones exactas:**
  1. Agregar `logger = logging.getLogger(__name__)` y en L51 loguear `logger.warning("No se pudo inicializar async_engine (%s): %s", settings.active_dbms, exc)`.
  2. En `check_db_connection()` (L82–L89):
     - Si `async_engine is not None`, ejecutar `async with async_engine.connect() as conn: await conn.execute(text("SELECT 1"))`.
     - Fallback síncrono ejecutado fuera del event loop vía `await anyio.to_thread.run_sync(_ping_sync)` (o `run_in_threadpool`).

---

## Subtarea 3.1.6 — Eliminar polling SQL oculto en `App_config` y proteger `_last_check` bajo `_lock`
- **Archivo:** `backend/src/config/app_config.py` (L44–L127)
- **Estado actual verificado:**
  - L65–L76: `_sync_si_es_necesario()` lee/escribe `self._last_check` fuera de `self._lock` y dispara una query SQL síncrona cada 3 s dentro de las propiedades `@property q_actual` (L81), `@property anio_actual` (L87), `get()` (L92) y `to_dict()` (L97).
- **Modificaciones exactas:**
  1. Eliminar `_sync_si_es_necesario()` y su invocación dentro de `q_actual`, `anio_actual`, `get` y `to_dict`.
  2. Proteger la lectura en `q_actual`, `anio_actual`, `get` y `to_dict` con `with self._lock:` (lectura pura O(1) en RAM, 0 queries SQL).
  3. Exponer `def refresh(self) -> Dict[str, Any]:` (invoca `self.cargar()` y actualiza `_last_check` **dentro** de `with self._lock:`).
  4. Verificar que `config_router.py` (`PATCH /api/v1/config` y `POST /api/v1/config/rollover-quarter`) y `backend/main.py` (`lifespan`) llamen a `App_config.cargar()` / `App_config.refresh()` tras mutaciones.

---

## Subtarea 3.1.7 — Reemplazar `NullPool` por `QueuePool` acotado y respetar `creds.driver` en SQL Server
- **Archivos:**
  - `backend/src/infrastructure/config/database_dialects.py` (L183–L192)
  - `backend/src/config/database.py` (L31 y L44)
  - `backend/src/domain/ports/database_port.py` (firma de `engine_kwargs`)
- **Estado actual verificado:**
  - L188: `"poolclass": NullPool` abre y cierra una conexión TCP/ODBC completa por cada query.
  - L190: hardcodea `"ODBC Driver 18 for SQL Server"` ignorando `settings.database_driver` (`creds.driver`).
- **Modificaciones exactas:**
  1. Importar `QueuePool` desde `sqlalchemy.pool` en `database_dialects.py`.
  2. En `SqlServerDialectStrategy.engine_kwargs(self, echo: bool = False, driver: Optional[str] = None) -> Dict[str, Any]`:
     ```python
     resolved_driver = self._resolve_installed_driver(driver or "ODBC Driver 18 for SQL Server")
     kwargs: Dict[str, Any] = {
         "echo": echo,
         "poolclass": QueuePool,
         "pool_size": 10,
         "max_overflow": 20,
         "pool_pre_ping": True,
         "pool_recycle": 1800,
     }
     if not self._supports_modern_tls_attrs(resolved_driver):
         kwargs["use_setinputsizes"] = False
     return kwargs
     ```
  3. En `database.py` (L31), pasar `driver=settings.database_driver` a `_strategy.engine_kwargs(echo=_echo, driver=settings.database_driver)` (y actualizar `MariaDbDialectStrategy.engine_kwargs` para aceptar `driver: Optional[str] = None` sin romper polimorfismo).

---

## Subtarea 3.1.8 — Instanciación lazy cacheada de repositorios en `container.py` y `sqlserver_container.py`
- **Archivos:**
  - `backend/src/infrastructure/persistence/container.py` (L15–L60)
  - `backend/src/infrastructure/persistence/sqlserver_container.py` (L32–L63)
- **Estado actual verificado:**
  - `get_release_repository()`, `get_pivot_repository()`, `get_inventory_repository()` y `get_config_repository()` en `container.py:35-60` llaman a `get_repositories(...)["key"]`, lo que instancia los **9 repositorios nuevos** en cada llamada solo para usar 1.
- **Modificaciones exactas:**
  1. En `sqlserver_container.py`, definir mapas de factories `SQLSERVER_REPO_FACTORIES` y `MARIADB_REPO_FACTORIES` (`Dict[str, Callable]`) y función `build_repository(dbms: str, key: str, session_factory=None)`.
  2. En `container.py`, agregar caché thread-safe `_DEFAULT_REPO_CACHE: Dict[Tuple[str, str], Any] = {}` (protegido por `threading.RLock()`) para llamadas sin `session_factory` custom:
     - `get_repository(key, dbms=None, session_factory=None)` devuelve la instancia cacheada (stateless) si `session_factory is None`, o instancia únicamente el repositorio pedido `key` si viene un `session_factory` custom (ej. tests).
     - `get_release_repository`, `get_pivot_repository`, `get_inventory_repository` y `get_config_repository` delegan en `get_repository(...)` (1 instancia en lugar de 9).
     - Mantener `get_repositories(dbms=None, session_factory=None)` retrocompatible construyendo el dict desde `get_repository(...)`.

---

# TAREA 3.2 · `REM-P1-02` (Parte Rendimiento) — Carga Lazy por Tab, `AbortController` y Memoización Frontend (`6 hs` · `Conc +14`)

## Subtarea 3.2.1 — Propagar `AbortSignal` combinado con timeout en `fetchJson` (`mastersApi.ts`)
- **Archivo:** `frontend/mapeo-frontend/src/api/mastersApi.ts` (L666–L690 y métodos de `mastersApi`)
- **Estado actual verificado:**
  - L666–L677: `fetchJson` crea un `AbortController` interno para el timeout de 45 s y sobreescribe `signal: controller.signal` (L672), ignorando cualquier `init?.signal` externo.
- **Modificaciones exactas:**
  1. En `fetchJson<T>(path: string, init?: RequestInit, timeoutMs = 45000)`:
     - Combinar `timeoutCtrl.signal` con `init?.signal`:
       ```ts
       const timeoutCtrl = new AbortController();
       const timer = setTimeout(
         () => timeoutCtrl.abort(new Error(`Timeout de conexión (${timeoutMs / 1000}s)`)),
         timeoutMs
       );
       const externalSignal = init?.signal;
       let combinedSignal: AbortSignal = timeoutCtrl.signal;
       const onExternalAbort = () => timeoutCtrl.abort(externalSignal?.reason);
       if (externalSignal) {
         if (typeof AbortSignal !== 'undefined' && 'any' in AbortSignal) {
           combinedSignal = AbortSignal.any([timeoutCtrl.signal, externalSignal]);
         } else {
           if (externalSignal.aborted) {
             timeoutCtrl.abort(externalSignal.reason);
           } else {
             externalSignal.addEventListener('abort', onExternalAbort, { once: true });
           }
         }
       }
       ```
     - En `catch`, distinguir cancelación externa (`externalSignal?.aborted`) — relanzar `AbortError` silencioso para que el efecto lo ignore — vs timeout interno (`timeoutCtrl.signal.aborted`) — lanzar el mensaje de timeout.
     - En `finally`, limpiar `clearTimeout(timer)` y `externalSignal?.removeEventListener('abort', onExternalAbort)`.
  2. Agregar parámetro opcional `signal?: AbortSignal` en los métodos de `mastersApi` invocados desde `App.tsx` y `TecnicosTab.tsx` (`getEnrichedInventory`, `getWellEurGorAnalytics`, `getQaqc`, `getPaCompare`, `getClassificationSummary`, `getLegendsAndBalance`, `getTypeWellCurves`, `getResRec`, `getTecnicos`).

---

## Subtarea 3.2.2 — Carga lazy por pestaña activa (`mainTab`) + `AbortController` en `App.tsx`
- **Archivo:** `frontend/mapeo-frontend/src/App.tsx` (L131, L293–L378, L460–L464)
- **Estado actual verificado:**
  - L293–L365 dispara **7 endpoints simultáneos** en cada cambio de filtro (`getEnrichedInventory`, `getWellEurGorAnalytics`, `getQaqc`, `getPaCompare`, `getClassificationSummary`, `getTypeWellCurves`, `getResRec`, `getTecnicos`), sin importar qué pestaña `mainTab` (`'Mapeo de Inventario'`, `'Pozos Tipo'`, `'Volumenes RES-REC'`, `'Volumenes TÉCNICOS'`) esté abierta, y **sin `AbortController`**.
  - L460–L463: `notify` crea `setTimeout(() => setStatusMessage(null), 3200)` sin guardar `timerRef` ni limpiarlo en unmount (posible leak / sobrescritura de toasts rápidos).
- **Modificaciones exactas:**
  1. **Efecto base (`[activeFilterDto, refreshTick]`):** cargar únicamente el núcleo común necesario para el Sidebar y el header (`getEnrichedInventory` + `getWellEurGorAnalytics`) con `const controller = new AbortController()` y `return () => controller.abort()`.
  2. **Efectos lazy por `mainTab` (cada uno con su propio `AbortController`):**
     - Cuando `mainTab === 'Mapeo de Inventario'`: cargar `getQaqc`, `getPaCompare`, `getClassificationSummary` (y `getLegendsAndBalance` en el efecto dependiente de `colorMode`).
     - Cuando `mainTab === 'Pozos Tipo'`: cargar `getTypeWellCurves`.
     - Cuando `mainTab === 'Volumenes RES-REC'`: cargar `getResRec`.
     - Cuando `mainTab === 'Volumenes TÉCNICOS'`: delegar la carga directamente a `TecnicosTab` (elimina la doble llamada inicial de `getTecnicos` en `App.tsx` + `TecnicosTab.tsx`).
  3. **Limpiar `timerRef` en `notify` (L460–L463):**
     - Usar `const notifyTimerRef = useRef<number | null>(null);`, cancelar el timer previo con `window.clearTimeout` antes de crear el nuevo, y limpiar en `useEffect(() => () => { if (notifyTimerRef.current) window.clearTimeout(notifyTimerRef.current); }, [])`.

---

## Subtarea 3.2.3 — Eliminar fetch duplicado y `liveTecnicos` de dependencias en `TecnicosTab.tsx`
- **Archivo:** `frontend/mapeo-frontend/src/components/tabs/TecnicosTab.tsx` (L464–L491)
- **Estado actual verificado:**
  - L491: `}, [queryDto, liveTecnicos]);` incluye `liveTecnicos` en sus dependencias, provocando un segundo `mastersApi.getTecnicos(queryDto)` cada vez que cambia `liveTecnicos`, y no usa `AbortController`.
- **Modificaciones exactas:**
  1. Quitar `liveTecnicos` del array de dependencias del efecto de fetch (`}, [queryDto]);`).
  2. Instanciar `const controller = new AbortController()`, pasar `controller.signal` a `mastersApi.getTecnicos(queryDto, controller.signal)` e ignorar `AbortError` en `catch`; en cleanup ejecutar `controller.abort()`.

---

## Subtarea 3.2.4 — Memoización $O(N)$ en `MapeoTab.tsx` y `AppConfigContext.tsx`
- **Archivos:**
  - `frontend/mapeo-frontend/src/components/tabs/MapeoTab.tsx` (L195–L248, L299–L313, L783–L840)
  - `frontend/mapeo-frontend/src/application/context/AppConfigContext.tsx` (L105–L117)
- **Estado actual verificado:**
  - `MapeoTab.tsx` L195–L198 recalcula `uniqueAreas`, `uniqueAdrs`, `uniqueFluidos`, `uniqueArchivos` en cada render sin `useMemo`.
  - L240–L248 calcula `activityByYear` con `years.map(y => wells.filter(...))` en **$O(Y \times N)$** en cada render sin `useMemo`.
  - L301/L308 y L785/L800/L832 recalculan opciones de `MultiSelect` y filas de `DataTable` en cada render sin `useMemo`.
  - `AppConfigContext.tsx` L106–L113 pasa un literal de objeto nuevo `value={{ ... }}` en cada render, forzando re-render de todos los consumidores del contexto.
- **Modificaciones exactas:**
  1. En `MapeoTab.tsx`:
     - Envolver `uniqueAreas`, `uniqueAdrs`, `uniqueFluidos`, `uniqueArchivos`, `wellDbuOptions` y `padOptions` en `useMemo([wells])`.
     - Reescribir `activityByYear` en `useMemo([wells, years])` con **una sola pasada $O(N)$** acumulando `{ oil, gas, total }` en un `Map<number, { oil: number; gas: number; total: number }>`.
     - Envolver en `useMemo` las filas de las 3 `DataTable`: `eurMapTableRows`, `eurByFluidTableRows` y `fullDataTableRows` (esta última calculada solo cuando `showFullDataTable` es `true`).
  2. En `AppConfigContext.tsx`:
     - Envolver el objeto `value` del `AppConfigContext.Provider` en `useMemo(..., [config, loading, updateConfig, rolloverQuarter, fetchConfig])`.

---

# VERIFICACIÓN FINAL DE ÁREA 3 (DoD)

| # | Verificación | Comando / Prueba | Criterio de Éxito |
| :-: | :--- | :--- | :--- |
| 1 | Tests unitarios Concurrencia Backend | `.\venv\Scripts\pytest.exe -o pythonpath=backend backend/tests/test_concurrency_performance.py -v` | `TTLCache` acotado (`maxsize=128`), purga de jobs `> 24 h`, heartbeat SSE, `App_config` sin SQL en `@property`, `QueuePool(10, 20)` en SQL Server, `container.py` instancia 1 repo (no 9), `check_db_connection()` no bloqueante. |
| 2 | Prueba concurrente 10 VUs | Test `pytest-asyncio` con 10 corrutinas simultáneas contra lectura + `/api/v1/health` | 0 bloqueos de `/health`, 0 race conditions en caché, memoria acotada. |
| 3 | Regresión Backend | `.\venv\Scripts\pytest.exe -o pythonpath=backend backend/tests/test_qaqc_domain_service.py backend/tests/test_repository_contracts.py` | 100% en verde. |
| 4 | Build Frontend | `cd frontend/mapeo-frontend && npm run build` | `tsc -b && vite build` sin errores. |
| 5 | Lazy loading + `AbortController` | Network DevTools al cambiar filtros en `Mapeo de Inventario` | Solo se disparan los endpoints del tab activo; cambiar filtros rápido cancela requests previos (`AbortError`) sin actualizar estado obsoleto. |
