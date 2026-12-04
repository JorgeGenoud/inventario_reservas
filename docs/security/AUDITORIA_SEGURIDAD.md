# Auditoría de Seguridad — Mapeo de Inventario Reservas (`new_mapeo`)

- **Fecha:** 2026-11-30
- **Perfil Auditor:** `security-auditor` (DevSecOps / OWASP Top 10 / ASVS)
- **Alcance:** Backend FastAPI (`backend/main.py`, `backend/src/**`), configuración (`.env` / `settings.py`), ingesta de archivos (Excel/KMZ), y persistencia dual MariaDB / SQL Server.
- **Metodología:** Análisis estático de flujo de datos (`Cliente → Middleware → Router → Use Case → Storage/DB`) y análisis adversarial sobre mutación de estado global.

> [!NOTE]
> Por política de seguridad del auditor, cualquier secreto real detectado en el código ha sido redactado como `***REDACTED***` en este informe.

---

## Resumen Ejecutivo de Hallazgos

| ID | Severidad | Categoría OWASP / CWE | Hallazgo | Ubicación Principal |
| :--- | :--- | :--- | :--- | :--- |
| **SEC-01** | **CRÍTICO** | CWE-798 / A07 | Contraseña de BD hardcodeada como valor por defecto en código fuente | [settings.py](file:///C:/proyectos/new_mapeo/backend/src/config/settings.py#L56) |
| **SEC-02** | **CRÍTICO** | A01 / CWE-306 | Ausencia total de autenticación y RBAC en todos los endpoints (incluidos rollover irreversible, promoción y mutación de config) | [main.py](file:///C:/proyectos/new_mapeo/backend/main.py#L122-L130), [config_router.py](file:///C:/proyectos/new_mapeo/backend/src/application/use_cases/config_router.py), [promote_inventory.py](file:///C:/proyectos/new_mapeo/backend/src/application/use_cases/promote_inventory.py) |
| **SEC-03** | **ALTO** | A03 / CWE-89 | Interpolación parcial sin escape de comilla simple (`'`) en DDL `CREATE DATABASE` sobre `master` (SQL Server) | [sqlalchemy_schema_provisioner.py](file:///C:/proyectos/new_mapeo/backend/src/infrastructure/persistence/sqlalchemy_schema_provisioner.py#L72-L76) |
| **SEC-04** | **ALTO** | A04 / CWE-400 / CWE-409 | Uploads sin límite de tamaño en disco y descompresión KMZ en memoria sin protección contra Zip Bomb | [local_storage_adapter.py](file:///C:/proyectos/new_mapeo/backend/src/infrastructure/async_jobs/local_storage_adapter.py#L18-L25), [masters_filesystem_adapters.py](file:///C:/proyectos/new_mapeo/backend/src/infrastructure/loaders/masters_filesystem_adapters.py#L1268) |
| **SEC-05** | **MEDIO** | A02 / CWE-295 | `database_trust_server_certificate = True` por defecto en SQL Server (deshabilita validación de certificado TLS) | [settings.py](file:///C:/proyectos/new_mapeo/backend/src/config/settings.py#L73) |
| **SEC-06** | **MEDIO** | A05 / CWE-209 | Endurecimiento HTTP/API pendiente: `/docs` siempre abierto, `/health` expone metadatos internos, fuga de excepciones en `config_router.py`, sin security headers y `reload=True` por defecto | [main.py](file:///C:/proyectos/new_mapeo/backend/main.py#L46-L96), [config_router.py](file:///C:/proyectos/new_mapeo/backend/src/application/use_cases/config_router.py#L39), [settings.py](file:///C:/proyectos/new_mapeo/backend/src/config/settings.py#L144) |
| **SEC-07** | **MEDIO** | A01 / CWE-639 / CWE-400 | Jobs asíncronos (`/jobs/{job_id}` y SSE `/events`) sin control de acceso ni TTL/límite de retención en memoria | [async_jobs_router.py](file:///C:/proyectos/new_mapeo/backend/src/application/use_cases/async_jobs_router.py#L90-L122) |
| **SEC-08** | **BAJO** | A08 / Supply Chain | `node_modules/` versionado en Git (superficie innecesaria y dificultad para auditar dependencias) | Repositorio Git (`frontend/loader/node_modules`, `node_modules`) |

---

## Detalle Técnico y Remediación Recomendada

### SEC-01 (CRÍTICO) — Credencial Hardcodeada en `settings.py`
- **Evidencia:** En [settings.py](file:///C:/proyectos/new_mapeo/backend/src/config/settings.py#L56), `database_password` tiene un `default="***REDACTED***"`, y además en [L93-L97](file:///C:/proyectos/new_mapeo/backend/src/config/settings.py#L93-L97) actúa como fallback si `SQL_DATABASE_PASSWORD` es `None`.
- **Riesgo:** Exposición de credenciales reales en el historial de Git y fallback silencioso a credenciales por defecto en entornos mal configurados.
- **Remediación:**
  1. Eliminar el valor por defecto (`database_password: str = Field(default="", alias="DATABASE_PASSWORD")`) y fallar rápido al iniciar en `app_env != "development"` si no se provee vía entorno/secret manager.
  2. **Rotar inmediatamente** la contraseña en todos los entornos donde haya sido utilizada y purgarla del historial si el repositorio es compartido o remoto.

---

### SEC-02 (CRÍTICO) — Falta de Autenticación, Autorización (RBAC) y Trazabilidad de Identidad
- **Evidencia:**
  - `POST /api/v1/config/rollover-quarter` ([config_router.py](file:///C:/proyectos/new_mapeo/backend/src/application/use_cases/config_router.py#L42-L65)): ejecuta transición **irreversible** `ACTUAL → HISTORICO` y `DRAFT → ACTUAL` para todos los dominios, tomando `actor_user` directamente del JSON del cliente (spoofeable).
  - `PATCH /api/v1/config` ([config_router.py](file:///C:/proyectos/new_mapeo/backend/src/application/use_cases/config_router.py#L19-L39)): permite modificar el estado global `App_config` sin autenticación ni esquema Pydantic estricto de claves permitidas.
  - `POST /api/v1/releases/{release_id}/promote` y `/reject` ([promote_inventory.py](file:///C:/proyectos/new_mapeo/backend/src/application/use_cases/promote_inventory.py#L62-L126)): cualquier usuario en red puede promover o rechazar lotes falsificando `actor_user`.
  - `POST /api/v1/jobs/ingestion` ([async_jobs_router.py](file:///C:/proyectos/new_mapeo/backend/src/application/use_cases/async_jobs_router.py#L39-L87)) y `POST /api/v1/load-inventory`: carga sin autenticación.
- **Riesgo:** Compromiso total de integridad de datos de reservas, manipulación de auditoría (`auditoria_promocion_lotes.actor_user`) y rollover no autorizado.
- **Remediación:**
  1. Incorporar dependencia de autenticación centralizada en FastAPI (`Depends(require_authenticated_user)`) integrada con el proveedor corporativo (Azure AD / Entra ID OIDC JWT, o API Gateway/Reverse Proxy con validación de firma JWT).
  2. Aplicar RBAC mínimo con dos roles: `viewer` (consultas/exportación) y `admin_reservas` (ingesta, `PATCH /config`, `promote/reject`, `rollover-quarter`).
  3. Derivar `actor_user` **exclusivamente del token autenticado** (nunca del body del request).
  4. Validar `PATCH /api/v1/config` con un `BaseModel` Pydantic (`extra="forbid"`) restringido a claves permitidas.

---

### SEC-03 (ALTO) — SQL Injection en Provisioner de SQL Server (`master`)
- **Evidencia:** En [sqlalchemy_schema_provisioner.py](file:///C:/proyectos/new_mapeo/backend/src/infrastructure/persistence/sqlalchemy_schema_provisioner.py#L72-L76):
  ```python
  db_name = self._credentials.database.replace("]", "]]")
  with master_engine.connect() as conn:
      conn.execute(
          text(f"IF DB_ID(N'{db_name}') IS NULL CREATE DATABASE [{db_name}]")
      )
  ```
- **Riesgo:** Se escapó `]`, pero **no** la comilla simple `'` dentro de `DB_ID(N'{db_name}')`, ni se validó el nombre contra una allowlist estricta. Si `SQL_DATABASE_NAME` contiene `'` o payload T-SQL, se ejecuta en `master` con `AUTOCOMMIT`.
- **Remediación:** Validar `self._credentials.database` con regex estricto `^[A-Za-z_][A-Za-z0-9_]{0,127}$` antes de construir el DDL, y pasar el parámetro a `DB_ID(:db_name)` como bind parameter.

---

### SEC-04 (ALTO) — DoS por Uploads sin Límite y Descompresión KMZ en Memoria
- **Evidencia:**
  - [local_storage_adapter.py](file:///C:/proyectos/new_mapeo/backend/src/infrastructure/async_jobs/local_storage_adapter.py#L18-L25) escribe el stream completo sin cota de bytes (`shutil.copyfileobj`).
  - [masters_filesystem_adapters.py](file:///C:/proyectos/new_mapeo/backend/src/infrastructure/loaders/masters_filesystem_adapters.py#L1268) carga todo el KMZ en RAM (`kmz_path.read_bytes()`) y descomprime sin verificar `file_size` total ni ratio de compresión.
  - [load_inventory.py](file:///C:/proyectos/new_mapeo/backend/src/application/use_cases/load_inventory.py#L93) genera el nombre del Parquet usando `Path(original_filename).stem` sin sanitización alfanumérica.
- **Remediación:**
  1. En `LocalTempFileStorageAdapter.save_stream`, leer en chunks con un límite explícito (`MAX_UPLOAD_BYTES`, ej. 150 MB configurables por `.env`) y abortar con HTTP `413 Payload Too Large` eliminando el temporal si se supera.
  2. Validar extensión permitida (`.xlsx`, `.xlsm`, `.kmz`, `.kml`) y magic bytes (`PK\x03\x04` para OOXML/KMZ) antes de procesar.
  3. En la lectura de KMZ, inspeccionar `zf.infolist()` para limitar el tamaño total descomprimido (ej. 50 MB) y el número de entradas antes de leer contenido.
  4. Usar `uuid4().hex` o sanitización `[A-Za-z0-9_-]` para nombres de archivos temporales/Parquet.

---

### SEC-05 (MEDIO) — Validación de Certificado TLS Deshabilitada en SQL Server
- **Evidencia:** [settings.py](file:///C:/proyectos/new_mapeo/backend/src/config/settings.py#L73): `database_trust_server_certificate: bool = True`.
- **Riesgo:** Aunque `database_encrypt = True`, confiar ciegamente en cualquier certificado permite ataques Man-in-the-Middle (MITM) contra la conexión ODBC.
- **Remediación:** Establecer `database_trust_server_certificate: bool = False` por defecto y habilitarlo únicamente vía `.env` en desarrollo local con certificados autofirmados.

---

### SEC-06 (MEDIO) — Hardening de API, CORS, Errores y Despliegue
- **Evidencia:**
  - [main.py](file:///C:/proyectos/new_mapeo/backend/main.py#L50-L51): `docs_url="/docs"` y `redoc_url="/redoc"` siempre habilitados (deberían deshabilitarse cuando `app_env == "production"`).
  - [main.py](file:///C:/proyectos/new_mapeo/backend/main.py#L89-L96): `/api/v1/health` expone `dbms`, `database` y `environment` públicamente.
  - [main.py](file:///C:/proyectos/new_mapeo/backend/main.py#L56-L62): `CORSMiddleware` con `allow_methods=["*"]` y `allow_headers=["*"]`; faltan cabeceras de seguridad (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`).
  - [config_router.py](file:///C:/proyectos/new_mapeo/backend/src/application/use_cases/config_router.py#L39) y [L65](file:///C:/proyectos/new_mapeo/backend/src/application/use_cases/config_router.py#L65): exponen `{exc}` crudo en respuestas `500`.
  - [settings.py](file:///C:/proyectos/new_mapeo/backend/src/config/settings.py#L144): `reload: bool = True` por defecto.
- **Remediación:** Restringir métodos/headers CORS, desactivar `/docs` y `reload` en producción, loggear excepciones en servidor devolviendo mensajes genéricos al cliente y agregar middleware de security headers.

---

### SEC-07 (MEDIO) — Control de Acceso y Retención en Jobs Asíncronos / SSE
- **Evidencia:** [async_jobs_router.py](file:///C:/proyectos/new_mapeo/backend/src/application/use_cases/async_jobs_router.py#L90-L122) permite consultar cualquier `job_id` y abrir streams SSE ilimitados sin autenticación ni expiración de jobs completados en `_JOB_REPO`.
- **Remediación:** Proteger `/jobs/*` con autenticación/propiedad y aplicar política de retención (TTL / tamaño máximo FIFO) en `ThreadSafeInMemoryJobRepository`.

---

## Aspectos Positivos Observados
- **ORM parametrizado en los 9 repositorios:** Todas las consultas de datos en `mariadb_repositories.py` y `sqlserver_repositories/` usan SQLAlchemy Core/ORM con parámetros vinculados (sin concatenación de strings en `WHERE` ni `VALUES`).
- **Manejo de `DatabasePassword`:** El Value Object `DatabasePassword` en `database_port.py` oculta el secreto en `__repr__`/`__str__`.
- **`.env` fuera de Git:** El archivo `.env` no está trackeado en el repositorio.

---

## Plan de Remediación Sugerido (Priorizado)
1. **Inmediato (Hotfix):** SEC-01 (quitar password hardcodeada y rotarla) + SEC-03 (regex allowlist en `sqlalchemy_schema_provisioner.py`) + SEC-06 (no filtrar `{exc}` en `config_router.py` y `reload=False` por defecto).
2. **Corto Plazo (Sprint actual):** SEC-04 (límites de upload y protección Zip Bomb en KMZ) + SEC-05 (`TrustServerCertificate=False` por defecto) + SEC-06 (security headers y hardening `/docs`/`/health`).
3. **Mediano Plazo (Arquitectura):** SEC-02 + SEC-07 (Autenticación corporativa OIDC/JWT + RBAC `viewer`/`admin_reservas` + `actor_user` desde token + TTL en jobs).
