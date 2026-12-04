---
runScope: 'system'
runKey: 'system'
workflowStatus: 'completed'
agent: 'Murat — Master Test Architect and Quality Advisor (bmad-tea / bmad-tea-nfr)'
project: 'new_mapeo'
date: '2026-12-01'
riskThreshold: 'p1'
gateDecision: 'FAIL'
inputDocuments:
  - '.agents/skills/bmod-tea/knowledge/nfr-criteria.md'
  - '.agents/skills/bmod-tea/knowledge/risk-governance.md'
  - '.agents/skills/bmod-tea/knowledge/probability-impact.md'
  - '_bmad/tea/config.yaml'
---

# 🧪 Auditoría de Seguridad NFR — `new_mapeo` (BMAD TEA)

**Agente BMAD:** Murat — *Master Test Architect and Quality Advisor* (`bmad-tea` / `bmad-tea-nfr`)  
**Alcance (`runScope`):** `system` (Backend FastAPI/SQLAlchemy/Polars, Migraciones Alembic, Frontends React/TypeScript `mapeo-frontend` y `loader`, Configuración y CI/CD)  
**Fecha:** 2026-12-01  
**Estándares aplicados:** BMAD TEA `nfr-criteria.md`, `risk-governance.md`, `probability-impact.md`, OWASP Top 10 (2021)

---

## 1. Dictamen del Security Quality Gate

> ### ❌ GATE DECISION: **FAIL (BLOCKED)**
>
> **Justificación basada en datos (regla BMAD TEA):** Existen **3 hallazgos críticos con Score = 9 (`BLOCK`)** en estado `OPEN` (ausencia total de autenticación/autorización, contraseña real de BD hardcodeada en código fuente y datos corporativos/backup versionados en Git), **6 hallazgos de riesgo alto con Score = 6 (`MITIGATE`)** y **0% de cobertura automatizada de tests NFR de seguridad** (`nfr-criteria.md`: *Security NFR FAIL*).  
> La aplicación **no es apta para despliegue en red corporativa o producción** hasta mitigar los bloqueantes P0 (`Score = 9`).

### Distribución de Riesgos (Matriz BMAD 3×3: Probabilidad × Impacto)

| Nivel de Acción BMAD | Rango Score | Cantidad | Impacto en Gate |
| :--- | :---: | :---: | :--- |
| 🔴 **BLOCK** (Crítico) | `9` (P3 × I3) | **3** | **FAIL automático** hasta resolver o aprobar waiver formal |
| 🟠 **MITIGATE** (Alto) | `6–8` | **6** | **CONCERNS** — requiere plan de mitigación, owner y fecha |
| 🟡 **MONITOR** (Medio) | `4–5` | **3** | Monitorear y planificar remediación en sprint siguiente |
| 🟢 **DOCUMENT** (Bajo) | `1–3` | **1** | Solo documentación / higiene |

---

## 2. Controles Positivos Verificados (Fortalezas)

Antes de los hallazgos, la evidencia en código confirma prácticas defensivas sólidas que conviene preservar:
- **Queries de negocio parametrizadas:** Todos los repositorios ORM/Core (`mariadb_repositories.py`, `sqlserver_repositories/*.py`, incluyendo `MERGE` en `sqlserver_config_repository.py:45-48`) usan parámetros enlazados (`:nombre`, `:datos`) sin concatenación directa de entrada de usuario.
- **Ausencia de ejecución de comandos/deserialización insegura:** No hay llamadas a `subprocess`, `os.system`, `eval`, `exec`, `pickle` ni `yaml.load` en `backend/src/`.
- **Value Object de credenciales:** `DatabasePassword` en [database_port.py](../../../backend/src/domain/ports/database_port.py#L11-L90) evita exponer contraseñas en `repr`/logs y aplica escape ODBC.
- **Sin sinks XSS directos en frontends activos:** Ni `mapeo-frontend/src/` ni `loader/src/` usan `dangerouslySetInnerHTML`, `innerHTML`, `document.write`, `eval` ni `new Function`; `localStorage` solo almacena la preferencia no sensible `marco` (`SEC`/`PRMS`).

---

## 3. Registro de Riesgos de Seguridad (Ordenado por Score)

### 🔴 BLOQUEANTES — `Score = 9` (`BLOCK` → `FAIL` Automático)

#### `SEC-01` — Ausencia Total de Autenticación y Autorización en Toda la API
- **OWASP:** A01 Broken Access Control / A07 Identification and Authentication Failures
- **Puntaje BMAD:** Probabilidad `3` × Impacto `3` = **9 (`BLOCK`)** | **Prioridad:** `P0`
- **Evidencia:**
  - [main.py](../../../backend/main.py#L135-L143): Los 9 routers FastAPI están montados sin ningún middleware ni `Depends(...)` de autenticación/RBAC.
  - Endpoints destructivos/administrativos expuestos sin credenciales:
    - `POST /api/v1/config/rollover-quarter` ([config_router.py](../../../backend/src/application/use_cases/config_router.py#L42-L65)): Rota irreversiblemente releases `ACTUAL` → `HISTORICO`, promueve `DRAFT` → `ACTUAL` y actualiza `q_actual`.
    - `PATCH /api/v1/config` ([config_router.py](../../../backend/src/application/use_cases/config_router.py#L19-L40)): Modifica la configuración global persistida.
    - `POST /api/v1/releases/{release_id}/promote`, `reject` y `POST /api/v1/promote/{release_id}/step4` ([promote_inventory.py](../../../backend/src/application/use_cases/promote_inventory.py#L62-L204)); además `step4` (L185-L204) saltea los controles QA/QC de `promote_release_to_actual`.
    - `POST /api/v1/load-inventory` ([load_inventory.py](../../../backend/src/application/use_cases/load_inventory.py#L168-L244)) y `POST /api/v1/jobs/ingestion` ([async_jobs_router.py](../../../backend/src/application/use_cases/async_jobs_router.py#L39-L87)).
- **Impacto:** Cualquier actor con acceso a la red puede leer datos confidenciales de reservas, inyectar archivos falsos, promover versiones sin QA/QC o ejecutar un rollover trimestral irreversible.
- **Remediación:** Implementar autenticación corporativa (OIDC/JWT Bearer en FastAPI `Depends`) + RBAC (`viewer`, `loader`, `approver`, `admin`) y retirar o proteger `/promote/{release_id}/step4`.

#### `SEC-02` — Contraseña Real de Base de Datos Hardcodeada en Código Fuente
- **OWASP:** A02 Cryptographic Failures / A07 Hardcoded Credentials (CWE-798)
- **Puntaje BMAD:** Probabilidad `3` × Impacto `3` = **9 (`BLOCK`)** | **Prioridad:** `P0`
- **Evidencia:**
  - [settings.py](../../../backend/src/config/settings.py#L56): `database_password` declara un valor `default` con una contraseña real commiteada en Git (también presente en [test_database_url_builder.py](../../../backend/tests/test_database_url_builder.py#L28)).
- **Impacto:** Compromiso directo de credenciales de base de datos para cualquiera con acceso al repositorio y fallback silencioso a credenciales por defecto si falta la variable de entorno.
- **Remediación:** Eliminar el valor `default` (hacer el campo obligatorio en producción o fallar al arrancar si está vacío), rotar inmediatamente la credencial en todos los entornos y reemplazar el literal en tests por un dummy sintético.

#### `SEC-03` — Datos Corporativos de Producción y Backup de BD Versionados en Git
- **OWASP:** A02 Sensitive Data Exposure / A05 Security Misconfiguration
- **Puntaje BMAD:** Probabilidad `3` × Impacto `3` = **9 (`BLOCK`)** | **Prioridad:** `P0`
- **Evidencia:**
  - `backend/.cache_polars_parquet/`: 133 archivos `.parquet` (2,11 MB) con inventarios reales trackeados en Git.
  - `backend/backups/backup_pre_der_v1.json`: Backup de base de datos de 3,28 MB trackeado en Git.
  - Ninguna de ambas rutas figura en [.gitignore](../../../.gitignore).
- **Impacto:** Exposición persistente de datos de negocio confidenciales en el historial de Git para cualquier colaborador o sistema CI que clone el repositorio.
- **Remediación:** Agregar ambas carpetas a `.gitignore`, ejecutar `git rm -r --cached` y purgar el historial (e.g., `git filter-repo`) si el repositorio se comparte externamente.

---

### 🟠 ALTO RIESGO — `Score = 6` (`MITIGATE` → `CONCERNS` en Gate)

#### `SEC-04` — Mass Assignment y Persistencia de Claves Arbitrarias en `PATCH /api/v1/config`
- **OWASP:** A01 Broken Access Control / A04 Insecure Design (CWE-915)
- **Puntaje BMAD:** Probabilidad `2` × Impacto `3` = **6 (`MITIGATE`)** | **Prioridad:** `P1`
- **Evidencia:** [config_router.py](../../../backend/src/application/use_cases/config_router.py#L20-L30) recibe `payload: Dict[str, Any]` sin esquema y [app_config.py](../../../backend/src/config/app_config.py#L101-L126) fusiona incondicionalmente todas las claves (`self._data.update(cambios)`) y las persiste en la tabla `app_config`.
- **Remediación:** Reemplazar por un modelo Pydantic con `model_config = ConfigDict(extra="forbid")` permitiendo solo `q_actual: Literal["Q1","Q2","Q3","Q4"]` y `anio_actual: conint(ge=2000, le=2100)`.

#### `SEC-05` — IDOR en Jobs Asíncronos/SSE y Suplantación de Identidad en Auditoría
- **OWASP:** A01 Broken Access Control / A09 Security Logging Failures
- **Puntaje BMAD:** Probabilidad `3` × Impacto `2` = **6 (`MITIGATE`)** | **Prioridad:** `P1`
- **Evidencia:**
  - [async_jobs_router.py](../../../backend/src/application/use_cases/async_jobs_router.py#L90-L122): `GET /api/v1/jobs/{job_id}` y `/events` no validan propiedad del job.
  - [config_router.py](../../../backend/src/application/use_cases/config_router.py#L54), [promote_inventory.py](../../../backend/src/application/use_cases/promote_inventory.py#L25) y [load_inventory.py](../../../backend/src/application/use_cases/load_inventory.py#L175) aceptan `actor_user` / `created_by` del cliente para registrar en `auditoria_promocion_lotes` y `lotes_carga_maestros`.
- **Remediación:** Asociar `owner_id` autenticado a cada `IngestionJob` y derivar `actor_user` / `created_by` exclusivamente del token verificado en servidor.

#### `SEC-06` — Cargas de Archivos Sin Límite de Tamaño, Sin Validación de Magic Bytes, KMZ Zip Bomb y KML ReDoS
- **OWASP:** A04 Insecure Design / A05 Security Misconfiguration (CWE-400, CWE-409)
- **Puntaje BMAD:** Probabilidad `2` × Impacto `3` = **6 (`MITIGATE`)** | **Prioridad:** `P1`
- **Evidencia:**
  - [validation_router.py](../../../backend/src/application/use_cases/validation_router.py#L54-L57): `await file.read()` carga el archivo completo en RAM sin límite de bytes ni validación previa de extensión.
  - [load_inventory.py](../../../backend/src/application/use_cases/load_inventory.py#L193-L195) y [local_storage_adapter.py](../../../backend/src/infrastructure/async_jobs/local_storage_adapter.py#L23-L24): copian streams ilimitados a disco validando solo extensión (no magic bytes).
  - [masters_filesystem_adapters.py](../../../backend/src/infrastructure/loaders/masters_filesystem_adapters.py#L1265-L1334): descomprime `.kmz` en RAM sin límite de tamaño descomprimido ni ratio de compresión (Zip Bomb) y parsea KML con regexes anidadas con `.*?` y `re.DOTALL` (riesgo de ReDoS).
- **Remediación:** Imponer `MAX_UPLOAD_BYTES` en lectura por chunks (HTTP 413), validar magic bytes (`PK\x03\x04` para `.xlsx`/`.kmz`), limitar tamaño descomprimido y ratio en `ZipFile`, y parsear KML con `defusedxml.ElementTree`.

#### `SEC-07` — Almacenes en Memoria Sin Límite y Ausencia de Rate Limiting (DoS)
- **OWASP:** A04 Insecure Design / A05 Security Misconfiguration (CWE-770)
- **Puntaje BMAD:** Probabilidad `3` × Impacto `2` = **6 (`MITIGATE`)** | **Prioridad:** `P1`
- **Evidencia:** `_db_mem_cache` sin límite/TTL ([masters_pipeline.py](../../../backend/src/application/use_cases/masters_pipeline.py#L210-L221)), `ThreadSafeInMemoryJobRepository._jobs` sin expiración y `InMemoryProgressBus` con `asyncio.Queue()` ilimitadas sin timeout ([job_repository_adapter.py](../../../backend/src/infrastructure/async_jobs/job_repository_adapter.py#L17-L72)), `ThreadPoolExecutor` con cola ilimitada ([task_queue_adapters.py](../../../backend/src/infrastructure/async_jobs/task_queue_adapters.py#L24-L32)), y sin middleware de rate limiting en `main.py`.
- **Remediación:** Usar `cachetools.TTLCache`, aplicar TTL/evicción en jobs, limitar conexiones SSE concurrentes y duración máxima, acotar cola de tareas (HTTP 429/503) y añadir rate limiting.

#### `SEC-08` — Verificación TLS de SQL Server Deshabilitada por Defecto y CORS Permisivo
- **OWASP:** A02 Cryptographic Failures / A05 Security Misconfiguration (CWE-295, CWE-942)
- **Puntaje BMAD:** Probabilidad `2` × Impacto `3` = **6 (`MITIGATE`)** | **Prioridad:** `P1`
- **Evidencia:**
  - [settings.py](../../../backend/src/config/settings.py#L73): `database_trust_server_certificate: bool = True` (`TrustServerCertificate=yes` en [database_dialects.py](../../../backend/src/infrastructure/config/database_dialects.py#L111)), exponiendo conexiones SQL Server a MITM.
  - [main.py](../../../backend/main.py#L69-L75): `CORSMiddleware` combina `allow_credentials=True` con `allow_methods=["*"]` y `allow_headers=["*"]`.
- **Remediación:** Fijar `database_trust_server_certificate=False` en producción con CA corporativa y restringir explícitamente métodos y headers CORS permitidos.

#### `SEC-09` — Inyección de Fórmulas CSV / Excel (CWE-1236) en Exportaciones Backend y Frontend
- **OWASP:** A03 Injection (CWE-1236)
- **Puntaje BMAD:** Probabilidad `2` × Impacto `3` = **6 (`MITIGATE`)** | **Prioridad:** `P1`
- **Evidencia:**
  - Backend: [polars_excel_adapters.py](../../../backend/src/infrastructure/loaders/polars_excel_adapters.py#L138-L159) y [masters_pipeline.py](../../../backend/src/application/use_cases/masters_pipeline.py#L833-L857).
  - Frontend: [MapeoTab.tsx](../../../frontend/mapeo-frontend/src/components/tabs/MapeoTab.tsx#L530-L555), [PozosTipoTab.tsx](../../../frontend/mapeo-frontend/src/components/tabs/PozosTipoTab.tsx#L229-L257) y [ResRecTab.tsx](../../../frontend/mapeo-frontend/src/components/tabs/ResRecTab.tsx#L286-L298).
- **Remediación:** Neutralizar celdas de texto que inicien con `=`, `+`, `-`, `@`, `\t` o `\r` (prefijo `'` en CSV/TSV y `strings_to_formulas: False` en `xlsxwriter`) y escapar correctamente comillas/comas en CSV.

---

### 🟡 RIESGO MEDIO — `Score = 4` (`MONITOR`)

#### `SEC-10` — Inyección de `sys.path` Externo, `Content-Disposition` y DDL Sin Validación de Identificadores
- **Puntaje BMAD:** Probabilidad `2` × Impacto `2` = **4 (`MONITOR`)** | **Prioridad:** `P2`
- **Evidencia:**
  - [polars_excel_adapters.py](../../../backend/src/infrastructure/loaders/polars_excel_adapters.py#L103-L105) inyecta `C:/proyectos/cash_call/backend/.venv/Lib/site-packages` en `sys.path`.
  - [masters_pipeline.py](../../../backend/src/application/use_cases/masters_pipeline.py#L1235-L1296) interpola `report_type` y `req.marco` sin allowlist en el header `Content-Disposition`.
  - [sqlalchemy_schema_provisioner.py](../../../backend/src/infrastructure/persistence/sqlalchemy_schema_provisioner.py#L72-L76) y [types.py](../../../backend/src/infrastructure/persistence/types.py#L188-L230) interpolan identificadores en T-SQL sin validar regex (`^[A-Za-z_][A-Za-z0-9_]*$`).
  - [local_storage_adapter.py](../../../backend/src/infrastructure/async_jobs/local_storage_adapter.py#L19-L22) usa el nombre de archivo del cliente (usar UUID en disco) y `resolve_source_folder` ([masters_pipeline.py](../../../backend/src/application/use_cases/masters_pipeline.py#L160-L175)) no valida `is_relative_to`.
- **Remediación:** Eliminar el hack de `sys.path`, aplicar `Literal[...]` + sanitización en `Content-Disposition`, validar identificadores DDL por regex y guardar uploads con nombres UUID.

#### `SEC-11` — Divulgación de Información Interna y Configuración Insegura por Defecto
- **Puntaje BMAD:** Probabilidad `2` × Impacto `2` = **4 (`MONITOR`)** | **Prioridad:** `P2`
- **Evidencia:**
  - [App.tsx](../../../frontend/mapeo-frontend/src/App.tsx#L63-L67) expone `error.stack` al usuario final en `AppErrorBoundary`.
  - [load_inventory.py](../../../backend/src/application/use_cases/load_inventory.py#L211-L214), [config_router.py](../../../backend/src/application/use_cases/config_router.py#L39), [async_ingestion.py](../../../backend/src/application/use_cases/async_ingestion.py#L365-L366) devuelven `str(exc)` crudo y rutas internas (`parquet_cache`).
  - [main.py](../../../backend/main.py#L59-L109) deja `/docs`, `/redoc` y `/api/v1/health` (con `dbms` y `database`) abiertos siempre; [settings.py](../../../backend/src/config/settings.py#L43) deja `app_env="development"` por defecto (activa SQLAlchemy `echo=True` en [database.py](../../../backend/src/config/database.py#L27)).
- **Remediación:** Manejador global de excepciones con ID de correlación y mensajes genéricos, ocultar `error.stack` fuera de `import.meta.env.DEV`, deshabilitar `/docs` en producción y exigir opt-in explícito para SQL `echo`.

#### `SEC-12` — Ausencia de Cabeceras de Seguridad HTTP, Higiene de Supply Chain y Brecha de Tests NFR
- **Puntaje BMAD:** Probabilidad `2` × Impacto `2` = **4 (`MONITOR`)** | **Prioridad:** `P2`
- **Evidencia:**
  - Sin headers `Content-Security-Policy`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Strict-Transport-Security`, `Referrer-Policy` en [main.py](../../../backend/main.py) ni proxy.
  - `node_modules/` está trackeado en Git mientras `package-lock.json` está en `.gitignore:125` (impide builds reproducibles y `npm audit` confiable); `requirements.txt` mantiene dependencias legacy (`streamlit`, `pydeck`) y carece de `defusedxml`.
  - **0 tests automatizados de seguridad** (auth/authz, secrets, uploads, formula injection) y sin `pip-audit` / `npm audit` en CI.
- **Remediación:** Agregar middleware de headers HTTP, des-trackear `node_modules/`, commitear lockfiles, añadir `pip-audit`/`npm audit` en GitHub Actions y crear la suite automatizada de tests NFR de seguridad (`pytest` + Playwright).

---

### 🟢 BAJO RIESGO — `Score = 2` (`DOCUMENT`)

#### `SEC-13` — Uso de `unescape()` Obsoleto y Archivos Legacy con `.innerHTML`
- **Puntaje BMAD:** Probabilidad `1` × Impacto `2` = **2 (`DOCUMENT`)** | **Prioridad:** `P3`
- **Evidencia:** [ContinuousGeoMap.tsx](../../../frontend/mapeo-frontend/src/components/map/ContinuousGeoMap.tsx#L229) usa `btoa(unescape(encodeURIComponent(svgData)))`; `frontend/mapeo-frontend/src_legacy_backup/` conserva archivos obsoletos con `.innerHTML`.
- **Remediación:** Migrar exportación SVG a `Blob` + `URL.createObjectURL` y eliminar `src_legacy_backup/`.

---

## 4. Checklist de Desbloqueo del Security Gate (Criterios para pasar a `PASS`)

De acuerdo con `nfr-criteria.md`, el Gate pasa de `❌ FAIL` a `✅ PASS` únicamente con **evidencia automatizada** que verifique:

- [ ] **P0 (`SEC-01`):** Todos los endpoints protegidos con AuthN/RBAC y tests de contrato (`pytest` / Playwright) verificando `401` sin token y `403` sin rol suficiente en `rollover-quarter`, `PATCH /config`, `promote` y `load-inventory`.
- [ ] **P0 (`SEC-02`):** Contraseña por defecto eliminada de `settings.py`, credencial rotada y test verificando que no hay secretos en logs ni respuestas de error.
- [ ] **P0 (`SEC-03`):** `.cache_polars_parquet/` y `backups/` removidos de Git e ignorados en `.gitignore`.
- [ ] **P1 (`SEC-04`–`SEC-09`):** Pydantic `extra="forbid"` en `/config`, propiedad de `job_id`, límites de tamaño/magic bytes/Zip Bomb en uploads, cachés acotadas + rate limit, TLS SQL Server estricto (`TrustServerCertificate=no` en prod), y neutralización de fórmulas CSV/Excel verificada por tests unitarios.
- [ ] **CI Gate (`SEC-12`):** `pip-audit`, `npm audit` (0 críticas/altas) y suite `pytest` de seguridad corriendo en GitHub Actions.
