# Plan de Implementación Hiperdetallado por Área del Scorecard de Calidad (`new_mapeo`)

**Fecha:** 2026-12-01 *(Validado contra `docs/adr/ADR-001..031` y `docs/specs/SPEC*.md`)*  
**Baseline Scorecard:** `62,1 / 100` (`Grado C`) · Compuerta Producción: **❌ Bloqueada** (`Seguridad: 40`, `Concurrencia: 68`)  
**Objetivo To-Be:** `99,5 / 100` (`Grado A`) · Compuerta Producción: **✅ Habilitada en Post P0+P1 (`92,1 / 100`, 82 hs)**  
**Artefactos Conciliados:**
- [Scorecard-Calidad-Proyecto.md](../../_bmad-output/Scorecard-Calidad-Proyecto.md)
- [reporte_interactivo_scorecard_calidad_mapeo_inventario.html](../interactivos/reporte_interactivo_scorecard_calidad_mapeo_inventario.html)
- [auditoria_nfr-security-audit-system.md](../auditoria_nfr-security-audit-system.md)
- [auditoria_revision_codigo_solid.md](../auditoria_revision_codigo_solid.md)

---

## 0. Grafo de Dependencias y Orden de Ejecución por Olas

> **Regla de ejecución:** Aunque este plan está organizado por las **7 áreas del Scorecard** para facilitar la asignación por especialidad, la ejecución en sprints debe respetar la secuencia de **Olas (`P0 → P1 → P2`)** para maximizar el ROI y habilitar la compuerta de producción al cerrar `P1`.

```mermaid
flowchart LR
  subgraph P0["Ola P0 · Inmediato (36 hs · 62,1 → 79,7)"]
    P01["REM-P0-01\nSecretos + Git Purge (4h)"]
    P02["REM-P0-02\nAzure AD/SSO + /config (16h)"]
    P03["REM-P0-03\n4 Bugs Críticos BE (10h)"]
    P04["REM-P0-04\npytest.ini + Sec Tests (2h)"]
    P05["REM-P0-05\nTLS + Upload Limits + KMZ (4h)"]
  end

  subgraph P1["Ola P1 · Prod Ready (46 hs · 79,7 → 92,1 ✅ Gate)"]
    P11["REM-P1-01\nTTLCache + Async I/O + QueuePool (12h)"]
    P12["REM-P1-02\nFE Live API + Lazy + Abort (14h)"]
    P13["REM-P1-03\nCSV/XLSX + defusedxml + Headers (12h)"]
    P14["REM-P1-04\nSupply Chain + sys.modules (8h)"]
  end

  subgraph P2["Ola P2 · Estructural SOLID (72 hs · 92,1 → 99,5)"]
    P21["REM-P2-01\nHexagonal + Split Monolitos BE (24h)"]
    P22["REM-P2-02\nUnificar MariaDB/SQLServer (18h)"]
    P23["REM-P2-03\npackages/shared + Split FE (20h)"]
    P24["REM-P2-04\nLinters + Suites Core/FE (10h)"]
  end

  P01 --> P02 --> P04
  P03 --> P04
  P05 --> P11
  P02 --> P13
  P04 --> P14
  P11 --> P21 --> P22 --> P24
  P12 --> P23 --> P24
```

---

## ÁREA 1 — Seguridad OWASP Top 10 / ASVS (Peso 20% · `40 → 100`)

**Objetivo:** Pasar el *Security Gate* BMAD TEA de `❌ FAIL` a `✅ PASS` y superar el umbral no compensable `Seguridad ≥ 75` desde Ola `P0` (`90/100`), cerrando los incumplimientos confirmados y el prerequisito de salida a producción (`ADR-022` L19/30).

### Tarea 1.1 · `REM-P0-01` — Eliminación de Secreto Hardcodeado y Purga de Datos en Git (`4 hs` · `Seg +24`, `Ops +2`)
- **Hallazgos cubiertos:** `SEC-02` (BLOCK), `SEC-03` (BLOCK).
- **Archivos exactos a modificar:**
  - `backend/src/config/settings.py` (línea 56)
  - `backend/tests/test_database_url_builder.py` (línea 28)
  - `.gitignore`
- **Pasos de implementación:**
  1. En `backend/src/config/settings.py:56`, cambiar `database_password: str = Field(default="...", alias="DATABASE_PASSWORD")` por `database_password: str = Field(default="", alias="DATABASE_PASSWORD")` y añadir un `@model_validator(mode="after")` que lance `ValueError("DATABASE_PASSWORD es obligatorio fuera de entornos de test")` si `app_env != "test"` y `not self.database_password`.
  2. Reemplazar el literal en `backend/tests/test_database_url_builder.py:28` por `"TestPass!@#123"`.
  3. Rotar la contraseña real en todos los servidores MariaDB y SQL Server donde se haya utilizado.
  4. Agregar a `.gitignore`:
     ```gitignore
     backend/.cache_polars_parquet/
     backend/backups/
     .env.*
     !.env.example
     ```
  5. Des-trackear los archivos ya versionados sin borrarlos del disco local:
     ```powershell
     git rm -r --cached backend/.cache_polars_parquet backend/backups/backup_pre_der_v1.json
     ```
  6. Si el repositorio se comparte en remoto corporativo, coordinar purga de historial con `git filter-repo --invert-paths --path backend/.cache_polars_parquet --path backend/backups/backup_pre_der_v1.json`.
- **Verificación / DoD:**
  - `git ls-files backend/.cache_polars_parquet backend/backups` devuelve 0 líneas.
  - Arrancar backend sin `DATABASE_PASSWORD` con `APP_ENV=production` falla rápido (`exit != 0`).
  - `pytest backend/tests/test_database_url_builder.py` en verde.
- **Rollback:** Restaurar variable en `.env` local (nunca volver a commitear el default).

### Tarea 1.2 · `REM-P0-02` — Integración Azure AD/SSO + RBAC (`viewer`/`admin`), Allowlist `/config` y Cierre `/step4` (`16 hs` · `Seg +16`, `Conf +2`)
- **Hallazgos cubiertos:** `SEC-01` (BLOCK), `SEC-04` (MITIGATE), `SEC-05` (MITIGATE).
- **Archivos a crear / modificar:**
  - **Crear:** `backend/src/interfaces/http/security.py` (dependencias `get_current_user`, `require_roles(*roles)`, esquema `AuthenticatedUser`).
  - **Modificar:** `backend/src/config/settings.py` (agregar `auth_enabled`, `oidc_issuer`, `oidc_audience`, `jwt_jwks_url` / `jwt_public_key`).
  - **Modificar:** `backend/main.py:135-143` (aplicar `dependencies=[Depends(get_current_user)]` en los 9 routers).
  - **Modificar:** `backend/src/application/use_cases/config_router.py:19-65`
  - **Modificar:** `backend/src/application/use_cases/promote_inventory.py:25,62-204`
  - **Modificar:** `backend/src/application/use_cases/load_inventory.py:168-244`
  - **Modificar:** `backend/src/application/use_cases/async_jobs_router.py:39-122`
  - **Modificar:** `backend/src/domain/entities/ingestion_job.py` (agregar campo `owner_id: str`).
- **Pasos de implementación:**
  1. Implementar `AuthenticatedUser(sub: str, username: str, roles: frozenset[str])` y verificación JWT Bearer (firma RS256/JWKS, `exp`, `iss`, `aud`). Definir **2 roles RBAC acordes a la operación real**: `viewer` (Consultores: solo lectura/export en `mapeo-frontend`) y `admin` (único operador habilitado para cargas en `loader`, `promote`/`reject`, `PATCH /config` y `rollover-quarter`).
  2. En `config_router.py`:
     - Crear `class AppConfigPatchRequest(BaseModel): model_config = ConfigDict(extra="forbid"); q_actual: Optional[Literal["Q1","Q2","Q3","Q4"]] = None; anio_actual: Optional[int] = Field(default=None, ge=2000, le=2100)`.
     - Proteger `PATCH /api/v1/config` y `POST /api/v1/config/rollover-quarter` con `Depends(require_roles("admin"))`.
     - Eliminar lectura de `actor_user` del body y usar `current_user.username`.
  3. En `promote_inventory.py`:
     - Proteger `promote`/`reject` con `Depends(require_roles("admin"))` y usar `current_user.username` para auditoría.
     - Eliminar el endpoint legacy `POST /api/v1/promote/{release_id}/step4` (o exigir que ejecute obligatoriamente el gate QA/QC antes de promover).
  4. En `load_inventory.py` y `async_jobs_router.py`:
     - Proteger con `Depends(require_roles("admin"))` (al restringir la carga y lectura de `/jobs/{job_id}` exclusivamente al rol `admin`, queda cerrado el acceso de consultores/terceros sin necesidad de sobreingeniería multi-tenant en la cola).
     - Reemplazar `created_by: str = Form(...)` por `current_user.username`.
  5. En frontends (`mastersApi.ts` y `XhrSseIngestionAdapter.ts`): adjuntar header `Authorization: Bearer <token>` (y para SSE, usar `fetch` streaming o token efímero de un solo uso para no exponer JWT en query strings/logs).
- **Verificación / DoD:**
  - Requests sin token a cualquiera de los 9 routers devuelven `401 Unauthorized`.
  - Rol `viewer` intentando `PATCH /config`, `rollover-quarter`, `promote` o `load-inventory` recibe `403 Forbidden`.
  - `PATCH /api/v1/config` con clave extra `{"foo": "bar"}` devuelve `422 Unprocessable Entity`.
  - Usuario A consultando `GET /api/v1/jobs/{job_de_B}` recibe `403 Forbidden`.

### Tarea 1.3 · `REM-P0-05` — Hardening TLS SQL Server, CORS Dev Estricto y Límites de Upload / Anti Zip Bomb (`4 hs` · `Seg +10`, `Conc +4`)
- **Hallazgos cubiertos:** `SEC-06` (MITIGATE), `SEC-08` (MITIGATE).
- **Archivos a modificar:**
  - `backend/src/config/settings.py:73` (agregar `max_upload_bytes: int = 100 * 1024 * 1024`, `max_kmz_uncompressed_bytes: int = 50 * 1024 * 1024`, `database_trust_server_certificate: bool = False`).
  - `backend/main.py:69-75`
  - `backend/src/application/use_cases/validation_router.py:54-57`
  - `backend/src/application/use_cases/load_inventory.py:179-195`
  - `backend/src/infrastructure/async_jobs/local_storage_adapter.py:19-24`
  - `backend/src/infrastructure/loaders/masters_filesystem_adapters.py:1265-1272`
- **Pasos de implementación:**
  1. Cambiar `database_trust_server_certificate: bool = False` en `settings.py` (permitir `True` solo vía `.env` local de desarrollo) y documentar instalación del certificado CA corporativo.
  2. En `backend/main.py:69-75`, restringir `allow_methods=["GET", "POST", "PATCH", "OPTIONS"]`, `allow_headers=["Authorization", "Content-Type", "X-Request-ID"]` y validar en arranque que `"*"` nunca coexista con `allow_credentials=True`.
  3. Crear utilitario compartido `backend/src/infrastructure/loaders/upload_guard.py`:
     - Lectura por chunks de 256 KB con contador acumulado; si supera `settings.max_upload_bytes`, eliminar archivo parcial y lanzar `UploadTooLargeError` (HTTP `413`).
     - Validación de magic bytes: `.xlsx`/`.xlsm`/`.xlsb`/`.kmz` deben iniciar con `b"PK\x03\x04"` (ZIP container); `.kml` debe iniciar con `<?xml` o `<kml` (ignorando BOM/espacios).
     - Guardar archivos temporales y staging con nombre `{uuid4()}{safe_ext}` (nunca usar `file.filename` en disco).
  4. Reemplazar `await file.read()` en `validation_router.py:54` y `shutil.copyfileobj` en `load_inventory.py` y `local_storage_adapter.py` por `stream_validated_upload(...)`.
  5. En `masters_filesystem_adapters.py:1265-1272`: antes de leer cada entrada `.kml` del `ZipFile`, verificar `zinfo.file_size <= max_kmz_uncompressed_bytes`, verificar ratio `zinfo.file_size / max(zinfo.compress_size, 1) <= 100` y leer en chunks acotados hasta un tope acumulado global.
- **Verificación / DoD:**
  - Subir archivo > `MAX_UPLOAD_BYTES` devuelve `413`.
  - Subir archivo `.txt` renombrado a `.xlsx` devuelve `400/422` por magic bytes inválidos.
  - Test unitario con ZIP de ratio > 100:1 rechaza la descompresión sin consumir RAM.

### Tarea 1.4 · `REM-P1-03` — Anti Formula Injection, `defusedxml`, Headers HTTP y Error Handler Global (`12 hs` · `Seg +10`, `Ops +7`)
- **Hallazgos cubiertos:** `SEC-09` (MITIGATE), `SEC-10`, `SEC-11`, `SEC-12` (MONITOR).
- **Archivos a crear / modificar:**
  - **Crear:** `backend/src/infrastructure/loaders/export_sanitizer.py`
  - **Crear:** `frontend/mapeo-frontend/src/utils/csvSanitizer.ts`
  - **Modificar:** `backend/src/infrastructure/loaders/polars_excel_adapters.py:103-105, 138-159`
  - **Modificar:** `backend/src/application/use_cases/masters_pipeline.py:833-857, 1223-1297, 160-175`
  - **Modificar:** `backend/src/infrastructure/loaders/masters_filesystem_adapters.py:1250-1334`
  - **Modificar:** `backend/src/infrastructure/persistence/sqlalchemy_schema_provisioner.py:72-76` y `types.py:188-230`
  - **Modificar:** `backend/main.py` (middleware de headers + exception handler global)
  - **Modificar:** `frontend/mapeo-frontend/src/App.tsx:63-67`, `MapeoTab.tsx:530-555`, `PozosTipoTab.tsx:229-257`, `ResRecTab.tsx:286-298`
  - **Modificar:** `requirements.txt` (agregar `defusedxml`).
- **Pasos de implementación:**
  1. **Formula Injection (CWE-1236):** En `export_sanitizer.py` y `csvSanitizer.ts`, prefijar con `'` toda celda string cuyo primer carácter sea `=`, `+`, `-`, `@`, `\t` o `\r`; en `xlsxwriter` pasar `options={"strings_to_formulas": False}`; escapar comillas dobles (`""`) y envolver en `"..."` campos CSV con `,`, `"`, `\n`. Aplicar en `polars_excel_adapters.py`, `uc05_export_technical_volumes`, `MapeoTab`, `PozosTipoTab` y `ResRecTab`.
  2. **Eliminar inyección `sys.path`:** Borrar líneas 103-105 de `polars_excel_adapters.py` (`C:/proyectos/cash_call/...`).
  3. **Reemplazar regex KML por `defusedxml`:** En `masters_filesystem_adapters.py`, parsear KML con `defusedxml.ElementTree.fromstring(...)` (elimina riesgo ReDoS y previene XXE).
  4. **`Content-Disposition` y Path Traversal:** En `masters_pipeline.py:1223-1297`, tipar `report_type: Literal["inventory","qaqc","classification","balance","pa_compare"]` y `marco: Literal["SEC","PRMS"]`, y sanitizar `filename` con `re.sub(r"[^A-Za-z0-9._-]", "_", filename)`. En `resolve_source_folder` (L160-175), validar `candidate.resolve().is_relative_to(base_folder.resolve())`.
  5. **Validación DDL:** En `sqlalchemy_schema_provisioner.py:72-76` y `types.py:188-230`, validar todos los identificadores con `re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,127}", ident)` y usar `DB_ID(:db_name)` parametrizado.
  6. **Headers HTTP y Manejo Global de Errores:** Agregar middleware en `backend/main.py` que inyecte `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy: geolocation=(), camera=(), microphone=()` y `Strict-Transport-Security` (en HTTPS). Agregar `@app.exception_handler(Exception)` que registre el traceback con `request_id` en servidor y devuelva `{"detail": "Error interno del servidor", "request_id": "..."}` sin exponer `str(exc)` ni `parquet_cache`. En `AppErrorBoundary` (`App.tsx:66`), renderizar `error.stack` solo si `import.meta.env.DEV`.
- **Verificación / DoD:**
  - Exportar una celda `"=CMD|'/C calc'!A0"` genera `"'=CMD|'/C calc'!A0"` en `.csv`, `.txt` y `.xlsx`.
  - `curl -I /api/v1/health` incluye los 4 headers de seguridad y no expone nombre de BD en producción.

---

## ÁREA 2 — Adecuación Funcional y Negocio (Peso 20% · `70 → 98`)

**Objetivo:** Reparar los 2 defectos críticos de QA/QC en backend y eliminar los datos estáticos/hardcodeados en `PozosTipoTab` y `ResRecTab`.

### Tarea 2.1 · `REM-P0-03` (Parte Funcional) — Reparar Endpoint QA/QC y Motor de Outliers EUR/`p1` (`5 hs` de las `10 hs` de `REM-P0-03` · `Func +14`)
- **Hallazgos cubiertos:** `SOLID-C1`, `SOLID-C5`.
- **Archivos a modificar:**
  - `backend/src/application/use_cases/validation_router.py:85-86`
  - `backend/src/domain/services/qaqc_domain_service.py:157-184, 212-214`
  - `backend/src/domain/services/polars_vector_engines.py:29-121`
  - `backend/src/domain/services/calculation_engines.py:45-250`
- **Pasos de implementación:**
  1. En `validation_router.py:85-86`, reemplazar `container.inventory_loader.get_cached_or_read_all()` por `wells = await run_in_threadpool(container.load_enriched_inventory)` (o el servicio de consulta inyectado).
  2. En `PolarsDomainConverter.wells_to_polars()` (`polars_vector_engines.py:29-121`), proyectar las columnas numéricas `eur_oil` y `eur_gas` (desde el pozo enriquecido con curvas PoTi o atributos EUR disponibles).
  3. En `PolarsQaqcAuditEngine.audit_inventory()` (`qaqc_domain_service.py:157-184`), corregir el filtro de outliers para evaluar tanto `> p99` **como** `< p1` (`(pl.col(col) > p99) | (pl.col(col) < p1)`), eliminando el cálculo muerto de `p1`.
  4. Inyectar lista de reglas `Sequence[IQaqcSpecification]` en `PolarsQaqcAuditEngine` e inyectar `IQaqcEnginePort` en `QaqcAuditDomainService.__init__`, eliminando las 6 clases muertas `IQaqcRuleSpecification` en `calculation_engines.py:45-204`.
- **Verificación / DoD:**
  - `TestClient` sobre `GET /api/v1/validation/qaqc/audit` devuelve `200` (ya no `AttributeError`).
  - Test unitario verifica detección de outliers tanto `> P99` como `< P1` en `eur_oil` y `eur_gas`.

### Tarea 2.2 · `REM-P1-02` (Parte Funcional) — Conectar `PozosTipoTab` y `ResRecTab` a API Real + Fixes `colorMode` y `ContinuousGeoMap` (`8 hs` de las `14 hs` de `REM-P1-02` · `Func +14`)
- **Hallazgos cubiertos:** `SOLID-FE-C2`, `SOLID-FE-H2`, `SOLID-FE-M2`.
- **Archivos a modificar / eliminar:**
  - `frontend/mapeo-frontend/src/components/tabs/PozosTipoTab.tsx:9-10, 54-63, 146, 266-290`
  - `frontend/mapeo-frontend/src/components/tabs/ResRecTab.tsx:5-6, 86-93`
  - `frontend/mapeo-frontend/src/App.tsx:357-365`
  - `frontend/mapeo-frontend/src/components/map/ContinuousGeoMap.tsx:180-275, 461-473`
  - **Eliminar (o mover a `tests/fixtures/`):** `resrecData.json`, `pozosTipoConsolidado.json`, `resrecChartsData.json`, `resumenGorPoTi.json` (1,94 MB).
- **Pasos de implementación:**
  1. En `PozosTipoTab.tsx`, desestructurar `liveCurves` y consumir datos reales provenientes de `/api/v1/masters/pozos-tipo` y `/api/v1/masters/well-eur-gor-analytics`. Eliminar constantes hardcodeadas (`14899`, `3530`, `4774`, `1353`) y generación sintética `${r['P Tipo']}_P${i + 1}`.
  2. En `ResRecTab.tsx`, desestructurar `liveResRec` y renderizar tablas y gráficos `ResRecCharts` desde `/api/v1/masters/resrec` (con estados explícitos de carga y vacío).
  3. En `App.tsx:357-365`, separar `getLegendsAndBalance` en su propio efecto/query que incluya `colorMode` en sus dependencias para que al cambiar el modo de color se actualice `liveBalance`.
  4. En `ContinuousGeoMap.tsx`:
     - Reemplazar IDs globales `mapAreaClip`, `colorbarGradientVertical`, `colorbarGradientHorizontal` por `const uid = React.useId()` (`${uid}-clip`, etc.) para evitar colisiones en vista comparativa lado a lado.
     - Calcular `minVal`, `maxVal` y `colorbarTicks` dinámicamente dentro de `useMemo` usando un bucle `for` (sin `Math.min(...vals)` para evitar `RangeError` en datasets grandes).
     - Reemplazar `btoa(unescape(encodeURIComponent(svgData)))` (L229) por `new Blob([svgData], { type: "image/svg+xml;charset=utf-8" })` + `URL.createObjectURL`.
- **Verificación / DoD:**
  - `npm run build` en `frontend/mapeo-frontend` reduce el bundle principal en **~1,94 MB**.
  - Cambiar filtros en Sidebar actualiza dinámicamente KPIs y gráficos en `PozosTipoTab`, `ResRecTab` y `liveBalance` al cambiar `colorMode`.

---

## ÁREA 3 — Concurrencia y Rendimiento (Peso 15% · `68 → 100`)

**Objetivo:** Superar el umbral no compensable `Concurrencia ≥ 75` (alcanzar `100/100` en `P1`) para soportar múltiples consultores leyendo simultáneamente sin OOM, bloqueos del event loop ni tormentas de requests (respetando 1 solo `admin` cargando secuencialmente y `Redis` como `Deferred Multi-worker` en `ADR-022` L21).

### Tarea 3.1 · `REM-P1-01` — `TTLCache` en RAM, Limpieza de Jobs, Async I/O No Bloqueante y `QueuePool` SQL Server (`12 hs` · `Conc +14`, `Conf +4`)
- **Hallazgos cubiertos:** `SEC-07`, `SOLID-H5`, `SOLID-M2`, `DB-NullPool`.
- **Archivos a modificar:**
  - `requirements.txt` (agregar `cachetools`, `slowapi`)
  - `backend/src/application/use_cases/masters_pipeline.py:210-221`
  - `backend/src/infrastructure/async_jobs/job_repository_adapter.py:17-75`
  - `backend/src/infrastructure/async_jobs/task_queue_adapters.py:24-32`
  - `backend/src/config/database.py:51-53, 82-89`
  - `backend/src/config/app_config.py:65-99`
  - `backend/src/infrastructure/config/database_dialects.py:179-192`
  - `backend/src/infrastructure/persistence/container.py:15-60` y `sqlserver_container.py:32-63`
  - `backend/main.py` (middleware `slowapi`).
- **Pasos de implementación:**
  1. Reemplazar `_db_mem_cache: Dict = {}` por `cachetools.TTLCache(maxsize=128, ttl=300)` protegido con `threading.RLock()`.
  2. En `ThreadSafeInMemoryJobRepository`: aplicar limpieza automática de jobs finalizados con más de 24 h (para evitar acumulación indefinida de historial en RAM tras múltiples trimestres). En `InMemoryProgressBus`: agregar heartbeat cada `15 s` y cierre limpio al finalizar el job.
  3. En `task_queue_adapters.py`: **mantener la cola sin tope artificial y sin RabbitMQ obligatorio.** Al existir **un único usuario `admin`** cargando secuencialmente (`submitBatch` 1 a 1 en `useAsyncFileIngestion.ts:207`) y con el endpoint protegido por rol `admin`, **no hay concurrencia de escritura ni riesgo de flood multi-usuario** en la cola. Basta con mantener `InMemoryAsyncQueueAdapter` + limpieza garantizada del archivo temporal de staging en `finally`.
  4. Rate limiting (`slowapi`): **NO aplicar sobre los endpoints de carga del `admin`** (rompería lotes de ~140 archivos). Aplicarlo únicamente, si se expone a múltiples consultores en red, como protección liviana en endpoints de lectura/exportación masiva (`mapeo-frontend`).
  5. En `database.py:82-89`: ejecutar `check_db_connection()` mediante `await run_in_threadpool(...)` (o `async_engine` si está disponible) y loguear cualquier error de inicialización de `async_engine`.
  6. En `app_config.py:65-99`: eliminar el polling SQL oculto dentro de `@property q_actual`/`anio_actual`; exponer un método explícito `refresh()` invocado en `lifespan` y tras `PATCH /config` / `rollover-quarter`, protegiendo `_last_check` bajo `_lock`.
  7. En `database_dialects.py:179-192`: reemplazar `poolclass=NullPool` por `QueuePool` acotado (`pool_size=10, max_overflow=20, pool_pre_ping=True, pool_recycle=1800`) y pasar `creds.driver` en lugar del string hardcodeado `"ODBC Driver 18 for SQL Server"`.
  8. En `container.py` / `sqlserver_container.py`: reemplazar `get_repositories()[key]` (que instancia 9 repositorios para usar 1) por un mapa lazy de factories o caché de instancias stateless por `(dbms, key)`.
- **Verificación / DoD:**
  - Prueba de carga concurrente (10 usuarios simultáneos con `k6` o `pytest-asyncio`) sin crecimiento ilimitado de RAM ni bloqueo de `/health`.

### Tarea 3.2 · `REM-P1-02` (Parte Rendimiento) — Carga Lazy por Tab, `AbortController` y Memoización Frontend (`6 hs` de las `14 hs` de `REM-P1-02` · `Conc +14`)
- **Hallazgos cubiertos:** `SOLID-FE-H2`, `SOLID-FE-M4`.
- **Archivos a modificar:**
  - `frontend/mapeo-frontend/src/api/mastersApi.ts:614-638`
  - `frontend/mapeo-frontend/src/App.tsx:293-365, 420-450`
  - `frontend/mapeo-frontend/src/components/tabs/TecnicosTab.tsx:464-491`
  - `frontend/mapeo-frontend/src/components/tabs/MapeoTab.tsx:195-308, 785-832`
  - `frontend/mapeo-frontend/src/application/context/AppConfigContext.tsx:106-113`
- **Pasos de implementación:**
  1. Agregar parámetro opcional `signal?: AbortSignal` en `fetchJson` (`mastersApi.ts:614`) combinándolo con el timeout (`AbortSignal.any([timeoutCtrl.signal, signal])`).
  2. Adoptar `@tanstack/react-query` (o hooks por tab con `AbortController` en `useEffect` cleanup) para disparar solo los endpoints del tab activo (elimina el fan-out de 9 requests simultáneos por filtro).
  3. Eliminar el segundo fetch duplicado en `TecnicosTab.tsx:464-491` (y quitar `liveTecnicos` de su propio array de dependencias).
  4. En `MapeoTab.tsx`, envolver `uniqueAreas`, `uniqueAdrs`, `activityByYear` (indexando por año en $O(N)$ en vez de `.filter()` anidado) y filas de `DataTable` en `useMemo`.
  5. En `AppConfigContext.tsx:106-113`, envolver el `value` del Provider en `useMemo`, y en `App.tsx:447-450` almacenar el `timerRef` de `notify` para limpiarlo en unmount y evitar leaks.
- **Verificación / DoD:**
  - En Network DevTools, cambiar un filtro en la pestaña Mapeo dispara únicamente los endpoints de Mapeo y cancela (`AbortError`) requests anteriores al cambiar rápido.

---

## ÁREA 4 — Confiabilidad e Integridad de Datos (Peso 15% · `66 → 100`)

**Objetivo:** Garantizar atomicidad ACID real en el rollover trimestral, eliminar degradación de errores 422 a 500, cerrar race conditions de caché y erradicar errores silenciados.

### Tarea 4.1 · `REM-P0-03` (Parte Integridad) — Unit of Work en Rollover, `ValidationFailedError` y Caché Post-Commit (`5 hs` de las `10 hs` de `REM-P0-03` · `Conf +20`)
- **Hallazgos cubiertos:** `SOLID-C3`, `SOLID-C4`, `SOLID-L3`.
- **Archivos a crear / modificar:**
  - **Crear:** `backend/src/domain/exceptions.py` (`DomainError`, `ValidationFailedError`, `ReleaseConflictError`).
  - **Crear:** `backend/src/domain/ports/unit_of_work.py` (`IUnitOfWork`) y `backend/src/infrastructure/persistence/sqlalchemy_uow.py`.
  - **Modificar:** `backend/src/application/use_cases/quarter_rollover.py:60-64` y `config_router.py:42-65`.
  - **Modificar:** `backend/src/application/use_cases/load_inventory.py:66-75, 93, 208-214`.
  - **Modificar:** `backend/src/application/use_cases/async_ingestion.py:172-180, 201-217, 342`.
- **Pasos de implementación:**
  1. Implementar `SqlAlchemyUnitOfWork` que abre una sola `Session`, expone `uow.releases` y `uow.config` compartiendo esa sesión, y hace `commit()` único o `rollback()` automático en caso de excepción.
  2. Refactorizar `RolloverActualQuarterUseCase.execute()` para ejecutar `uow.releases.rollover_drafts_to_actual(...)` y `uow.config.save(...)` dentro de `with self._uow:` y, **después** del commit exitoso, invocar `on_committed()` → `container.invalidate_db_cache()` y `App_config.refresh()`.
  3. Reemplazar `raise HTTPException(422, ...)` dentro de `_process_uploaded_excel_high_perf()` por `raise ValidationFailedError(report)`. En el router `load_inventory.py`, capturar `except ValidationFailedError as exc: raise HTTPException(status_code=422, detail=exc.to_dict())` antes del handler genérico (y nunca degradar `HTTPException` a 500). En `async_ingestion.py`, capturar `ValidationFailedError` para marcar el job como `FAILED` con detalle estructurado.
  4. En `async_ingestion.py:216`, mover `container.invalidate_db_cache()` al final (tras confirmar la persistencia en BD en L342) y emitir eventos de progreso (`25%`, `50%`, `75%`, `100%`) alrededor de etapas reales de trabajo.
  5. En `load_inventory.py:93`, nombrar cachés parquet con `upload_{job_or_uuid}.parquet` para evitar sobrescrituras concurrentes.
- **Verificación / DoD:**
  - Test de integración simulando fallo en `config.save()` durante `rollover-quarter` verifica `rollback()` total: los releases `ACTUAL` y `DRAFT` quedan intactos.
  - Subir Excel con columnas faltantes a `/api/v1/load-inventory` devuelve `HTTP 422` (no `500`).

### Tarea 4.2 · `REM-P1-02` (Parte Resiliencia FE) — Eliminar `.catch(() => {})` Silenciosos y Boundaries por Pestaña (`Conf +6`)
- **Hallazgos cubiertos:** `SOLID-FE-H2`, `SOLID-FE-M3`, `SOLID-FE-L3`.
- **Archivos a crear / modificar:**
  - **Crear:** `frontend/mapeo-frontend/src/components/ui/SectionErrorBoundary.tsx` y `src/utils/download.ts`.
  - **Modificar:** `frontend/mapeo-frontend/src/App.tsx:287, 354-360, 373, 385, 414`, `MapeoTab.tsx:171`, `TecnicosTab.tsx:513-518`.
- **Pasos de implementación:**
  1. Reemplazar todos los `.catch(() => {})` por estado de error no bloqueante (banner/toast de advertencia con botón "Reintentar").
  2. Envolver `handleExport` en `TecnicosTab.tsx:513-518` en `try/catch` mostrando feedback de error y centralizar las 5 implementaciones duplicadas de `URL.createObjectURL` en `src/utils/download.ts`.
  3. Envolver cada pestaña principal (`MapeoTab`, `PozosTipoTab`, `TecnicosTab`, `ResRecTab`) en `<SectionErrorBoundary>` para que un fallo en un gráfico no desmonte el `Sidebar` ni interrumpa jobs de carga asíncrona activos.

---

## ÁREA 5 — Mantenibilidad y SOLID (Peso 15% · `56 → 100`)

**Objetivo:** Restaurar la arquitectura hexagonal limpia en backend, eliminar ~1.800 líneas duplicadas entre MariaDB/SQL Server, crear `frontend/packages/shared` y descomponer los God Components/Modules.

### Tarea 5.1 · `REM-P2-01` — Límites Hexagonales y Descomposición de Monolitos Backend (`24 hs` · `Mant +16`, `Conf +2`)
- **Hallazgos cubiertos:** `SOLID-H1`, `SOLID-H2`, `SOLID-M1`, `SOLID-M3`, `SOLID-M4`, `SOLID-M5`.
- **Reestructuración de carpetas:**
  - **Crear `backend/src/interfaces/http/`:** mover los 9 routers FastAPI y DTOs Pydantic desde `src/application/use_cases/` (`inventory_router.py`, `pozos_tipo_router.py`, `tecnicos_router.py`, `resrec_router.py`, `kmz_pa_router.py`, `analytics_router.py`, `export_router.py`, `config_router.py`, `async_jobs_router.py`, `validation_router.py`, `promote_router.py`).
  - **Crear `backend/src/bootstrap/container.py`:** Composition Root único inicializado en FastAPI `lifespan` (`app.state.container` + `Depends(get_container)`), eliminando `_CONTAINER = MastersDependencyContainer()` en import-time.
  - **Dividir `masters_pipeline.py` (1.301 LOC):** en servicios de aplicación cohesivos por contexto (`inventory_query_service.py`, `pozos_tipo_service.py`, `tecnicos_service.py`, `resrec_service.py`, `export_service.py`).
  - **Dividir `calculation_engines.py` (1.119 LOC):** en `src/domain/services/analytics/` (`classification_summary.py`, `gun_barrel.py`, `legends_balance.py`, `activity_by_year.py`) y retirar implementaciones Python duplicadas ya superadas por `polars_vector_engines.py`.
  - **Dividir `masters_filesystem_adapters.py` (1.442 LOC):** en `src/infrastructure/loaders/` (1 archivo por maestro + `file_signature_cache.py` + `geodesy.py`).
  - **ISP en puertos (`master_repositories.py`):** segregar `IReleaseRepositoryPort` (12 métodos) en `IReleaseQueryPort`, `IReleaseLifecyclePort` e `IPromotionAuditPort`; eliminar `RepositoryPort[T]` muerto (`repository_port.py`).
  - **OCP en `async_ingestion.py`:** reemplazar el `if/elif` de 6 maestros por `Dict[str, IMasterIngestionHandler]` inyectado por constructor y agregar `delete(path)` a `FileStoragePort`.
- **Verificación / DoD:**
  - `grep -rn "from fastapi\|from src.infrastructure" backend/src/application/ backend/src/domain/` devuelve **0 coincidencias**.
  - Ningún módulo en `backend/src/` supera las 450 líneas.

### Tarea 5.2 · `REM-P2-02` — Unificar Repositorios MariaDB/SQL Server, Alinear LSP y Cablear Deduplicación SHA-256 (`18 hs` · `Mant +10`)
- **Hallazgos cubiertos:** `SOLID-H3`, `SOLID-H4`, `SOLID-C2`, `SOLID-L1`.
- **Archivos a crear / modificar / eliminar:**
  - **Crear:** `backend/src/infrastructure/persistence/sqlalchemy_repositories/` (1 archivo por agregado: `release_repository.py`, `inventory_repository.py`, `type_well_repository.py`, `technical_volume_repository.py`, `resrec_repository.py`, `kmz_repository.py`, `pa_repository.py`, `pivot_repository.py`, `config_repository.py`, `dialect_strategy.py`).
  - **Eliminar:** `mariadb_repositories.py` (1.904 LOC) y duplicados de `sqlserver_repositories/` una vez migrados y en verde.
  - **Eliminar o cablear:** `load_inventory_deduplicated.py` (y hacer que `Sha256DeduplicationService` herede explícitamente de `IDeduplicationService`).
  - **Limpiar:** `persistence/__init__.py` (importaciones directas sin `_import_model()`).
- **Pasos de implementación:**
  1. Definir `IDialectWriteStrategy` con 2 implementaciones: `MariaDbWriteStrategy` y `SqlServerWriteStrategy` (encapsulando únicamente `MERGE` en `app_config` y `delete_release_cascade_safe`).
  2. Usar chunking seguro (`sqlserver_safe_chunk_size`) y `strip_fixed_char` en la base común (ambos son seguros en MariaDB y SQL Server).
  3. Corregir LSP: reemplazar `inventory_loader._parse_single_workbook(tmp_path)` por `load_from_path(tmp_path)`, declarar `load_nivel_equivalences`/`load_reference_pd_wells` en `PuertoCargaArchivosPivot`, y reemplazar `save_technical_volumes(self, release_id, *args, **kwargs)` por una firma tipada explícita.
- **Verificación / DoD:**
  - `pytest backend/tests/test_repository_contracts.py` y `test_portable_ddl_parity.py` pasan al 100% en ambos dialectos.

### Tarea 5.3 · `REM-P2-03` — Workspace `frontend/packages/shared`, Romper Ciclos y Descomponer God Components (`20 hs` · `Mant +12`)
- **Hallazgos cubiertos:** `SOLID-FE-C1`, `SOLID-FE-C3`, `SOLID-FE-H1`, `SOLID-FE-H3`, `SOLID-FE-M1`, `SOLID-FE-L1`.
- **Pasos de implementación:**
  1. Configurar `frontend/package.json` con `"workspaces": ["packages/*", "mapeo-frontend", "loader"]` y crear `frontend/packages/shared` exportando los 11 módulos duplicados (`IngestionJobPort`, `AsyncJobsProgressTray`, `asyncJob`, `useAsyncFileIngestion`, `XhrSseIngestionAdapter`, `mapeoTheme`, `fileValidation`, `StreamlitWidgets`, `DataUploadModal`, `DataSectionPanel`, `AppErrorBoundary`, `useContainerWidth`).
  2. Corregir los nombres duplicados en `frontend/mapeo-frontend/package.json` y `frontend/loader/package.json`.
  3. Mover `WellRecord`, `MarcoType`, `CategoryMode`, `ColorMode`, `LabelMode`, `FilterState`, `MapConfigState` a `domain/models/` para romper los ciclos `mastersApi.ts ↔ Sidebar.tsx` y `domain/* ↔ mockData.ts`.
  4. Partir `mastersApi.ts` (847 LOC) en `application/ports/*` + `infrastructure/api/*Adapter.ts` y crear `AppConfigPort` para `AppConfigContext.tsx`.
  5. Descomponer God Components:
     - `PozosTipoTab.tsx` (2.128 LOC) → `PtCurvesSubTab`, `PtGorMapSubTab`, `PtEurMapSubTab`.
     - `MapeoTab.tsx` (920 LOC, 40 props) → `InventoryMapSubTab`, `GunBarrelSubTab`, `EurMapSubTab`, `InventoryDataSubTab`.
     - `Sidebar.tsx` (836 LOC, 52 props) → `VersionSelectorPanel`, `MapConfigPanel`, `ChartConfigPanel`, `QaqcPanel` + `FilterContext` / `MapConfigContext`.
     - `ResRecCharts.tsx` → `ResRecStackedBarChart`, `ResRecWaterfallChart` + `useContainerWidth`.
     - Extraer `<KmzLayer />` compartido entre `ContinuousGeoMap` e `InteractiveWellMap`.
  6. Eliminar todos los `any` restantes (`AppConfig.ts`, callbacks de progreso, `catch (err: unknown)`).
  7. Eliminar `frontend/mapeo-frontend/src_legacy_backup/` (36 archivos) y scripts sueltos (`viteerror.txt`, `noproxy.txt`, `backend/diag*.py`, `backend/fix_main.py`, `backend/main.py.bak`, `backend/check_models.py`, `backend/clear_cache.py`, `backend/ddl_prueba.sql`).
- **Verificación / DoD:**
  - `npm run build` exitoso en `mapeo-frontend` y `loader` sin errores `tsc` ni ciclos (`madge --circular` = 0).

---

## ÁREA 6 — Operabilidad, Despliegue y Continuidad (Peso 10% · `83 → 100`)

**Objetivo:** Mantener despliegue nativo Windows reproducible sin dependencias CI/CD externas (`ADR-021`), higiene de lockfiles/paquetes offline, empaquetado limpio y configuración segura por defecto en producción. *(Nota: la empresa no cuenta con infraestructura GitHub Actions ni CI/CD; toda validación se ejecuta localmente).*

### Tarea 6.1 · `REM-P1-04` — Higiene de Dependencias Locales (Lockfiles, Audit Manual), Empaquetado y `.env.example` (`8 hs` · `Ops +8`, `Test +8`)
- **Hallazgos cubiertos:** `OPS-01`, `SEC-12`, `SOLID-M6`.
- **Pasos:**
  1. Mantener `node_modules/` y agregar `*.tsbuildinfo` a `.gitignore`; quitar `/package-lock.json` de `.gitignore:127` para versionar lockfiles reproducibles de ambos frontends.
  2. Documentar comando de verificación local periódica (`pip-audit -r requirements.txt` y `npm audit --audit-level=high` al actualizar dependencias).
  3. Eliminar el hack de `sys.modules` en `backend/main.py:12-20` y definir `pyproject.toml` con empaquetado editable (`pip install -e ./backend`) + logging estructurado (`structlog`) en lugar de `print()`.
  4. Mantener `APP_ENV=development` en dev local (`ADR-021`/`SPEC-013` L44) pero deshabilitar `/docs`, `/redoc`, `/api/v1/test` y SQL `echo` cuando `APP_ENV=production`; externalizar rutas `C:/proyectos/...` a `Settings`, crear `.env.example` y retirar/alinear el shim raíz `main.py`.
  5. **Conservar el espejo offline de wheels (`wheels/` / `preparar_paquetes_offline.ps1`)** (requerimiento explícito de despliegue corporativo offline sin PyPI en `ADR-021` L19 y `docs/specs/companions/stack.md` L25).

---

## ÁREA 7 — Testabilidad y Documentación SDD (Peso 5% · `66 → 98`)

**Objetivo:** Activar los tests existentes de backend (`SPEC.md` §4 L51), cubrir los módulos críticos y brechas NFR de seguridad, y habilitar tests unitarios Vitest y linters ejecutables localmente en ambos frontends (sin dependencia de CI/CD).

### Tarea 7.1 · `REM-P0-04` — Reparar `pytest.ini` y Suite NFR de Seguridad (`2 hs` · `Test +14`)
- **Archivos:** `pytest.ini`, `tests/application/` (retirar o migrar), **Crear** `backend/tests/test_security_nfr.py`.
- **Pasos:**
  1. Actualizar `pytest.ini`:
     ```ini
     [pytest]
     testpaths = backend/tests
     pythonpath = backend
     asyncio_mode = auto
     ```
  2. Crear `backend/tests/test_security_nfr.py` con `FastAPI TestClient` cubriendo:
     - `401` sin JWT en todos los routers; `403` por rol insuficiente en `rollover-quarter`, `PATCH /config`, `promote`, `load-inventory`.
     - `422` en `PATCH /config` con claves no permitidas (`extra="forbid"`).
     - `403` IDOR en `GET /api/v1/jobs/{job_id}` de otro usuario.
     - `413` en uploads > `MAX_UPLOAD_BYTES` y rechazo por magic bytes inválidos.
     - Neutralización de Formula Injection (`=SUM(1,2)`) en exportaciones Excel/CSV/TSV.
     - Ausencia de secretos o tracebacks en respuestas de error `500`.

### Tarea 7.2 · `REM-P2-04` — Linters, Type-Checkers y Cobertura Core Backend + Vitest (`10 hs` · `Mant +6`, `Test +10`)
- **Archivos a crear / modificar:**
  - `pyproject.toml` (configuración `ruff` + `mypy` + `pytest --cov=backend/src --cov-fail-under=80`).
  - `backend/tests/`: agregar `test_calculation_engines.py`, `test_qaqc_domain_service.py`, `test_masters_pipeline_endpoints.py`, `test_sqlalchemy_repositories.py`.
  - `frontend/mapeo-frontend/vitest.config.ts`: instalar `vitest`, `@testing-library/react`, `jsdom` y `@vitejs/plugin-react`; apuntar a `src/` activo (no `./src/react/tests`). *(Playwright E2E en CI queda opcional/diferido según `ADR-022` L24).*
  - Crear tests unitarios Vitest para `domain/selectorAndFilters.ts`, `domain/viewProjection.ts`, `domain/geo/mapGeometry.ts`, `utils/csvSanitizer.ts` y `hooks/useAsyncFileIngestion.ts`.
  - Configurar ESLint + Prettier (o Biome) en `frontend/` para ejecución local.
  - Incorporar el PDF oficial de marca en `marca/` cuando esté disponible *(nota: `ADR-003` ya está unificado en `docs/adr/ADR-003-cache-multinivel-parquet.md`)*.

---

## 8. Matriz de Control de Avance y Re-Evaluación del Scorecard

Al cerrar cada Ola, ejecutar la batería de validación y actualizar [Scorecard-Calidad-Proyecto.md](../../_bmad-output/Scorecard-Calidad-Proyecto.md) y [reporte_interactivo_scorecard_calidad_mapeo_inventario.html](../interactivos/reporte_interactivo_scorecard_calidad_mapeo_inventario.html):

| Hito | Tareas Cerradas | Comando de Verificación Gate | Puntaje Esperado | Grado | Compuerta Prod |
| :--- | :--- | :--- | :---: | :---: | :---: |
| **Baseline** | — | — | `62,1` | `C` | ❌ No |
| **Cierre Ola P0** (`36 hs`) | `REM-P0-01`..`05` | `pytest backend/tests` (incl. `test_security_nfr.py`) | **`79,7`** | **`B+`** | ❌ No (`Conc: 72`) |
| **Cierre Ola P1** (`+46 hs`) | `REM-P1-01`..`04` | `pytest` + `pip-audit` + `npm audit` + `npm run build` (-1,94 MB) + carga 10 VUs | **`92,1`** | **`A`** | **✅ Sí (Listo)** |
| **Cierre Ola P2** (`+72 hs`) | `REM-P2-01`..`04` | `ruff` + `mypy` + `pytest --cov>=80%` + `vitest` + `madge --circular` | **`99,5`** | **`A`** | **✅ Sí (Listo)** |
