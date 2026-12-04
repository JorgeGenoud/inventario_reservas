---
id: SPEC-010
title: Soporte Nativo Dual-DBMS (MariaDB 10.6+ y Microsoft SQL Server 2019/2022/Azure SQL)
status: IMPLEMENTED
updated_at: "2026-11-30"
related_adrs:
  - ADR-004
  - ADR-026
  - ADR-027
---

# SPEC-010 — Soporte Nativo Dual-DBMS (MariaDB ↔ Microsoft SQL Server)

## 1. Objetivo

Garantizar que `new_mapeo` opere de forma intercambiable y con paridad funcional 100 % sobre **MariaDB (10.6+/11.x)** y **Microsoft SQL Server (2019/2022/Azure SQL)** seleccionando el motor únicamente vía `.env`, sin modificar código de dominio, casos de uso ni frontend.

## 2. Selección de Motor y Construcción Segura de Conexiones

- **Variables de entorno (`backend/src/config/settings.py`):**
  - Selector: `SQL_SERVER="TRUE"` o `DBMS="sqlserver"` activa SQL Server; caso contrario opera MariaDB (`DBMS="mariadb"`).
  - Credenciales MariaDB: `DATABASE_HOST`, `DATABASE_PORT` (3306), `DATABASE_NAME`, `DATABASE_USER`, `DATABASE_PASSWORD`.
  - Credenciales SQL Server: `SQL_DATABASE_HOST`, `SQL_DATABASE_PORT` (1433), `SQL_DATABASE_NAME`, `SQL_DATABASE_USER`, `SQL_DATABASE_PASSWORD`, `DATABASE_DRIVER` (por defecto `ODBC Driver 18 for SQL Server`), `DATABASE_TRUSTED_CONNECTION`, `DATABASE_ENCRYPT`, `DATABASE_TRUST_SERVER_CERTIFICATE`, `DATABASE_APPLICATION_NAME`.
  - **Overrides explícitos (`DATABASE_URL` / `DATABASE_URL_ASYNC`):** Toman precedencia si están definidos, pero **evaden `SqlAlchemyUrlBuilder` (`URL.create`)**; si se utilizan, cualquier carácter especial en la contraseña debe ir percent-encoded manualmente.
- **Estrategias de Dialecto (`backend/src/infrastructure/config/database_dialects.py`):**
  - `MariaDbDialectStrategy`: `mysql+pymysql` (sync) / `mysql+asyncmy` (async), `charset=utf8mb4`, `pool_pre_ping=True`, `pool_recycle=3600`.
  - `SqlServerDialectStrategy`: **`mssql+pyodbc` (vía síncrona activa en producción local)**; la estrategia declara `mssql+aioodbc` para uso asíncrono futuro, pero **`aioodbc` es opcional y no está incluido en `requirements.txt`**. Auto-resuelve el mejor driver ODBC instalado (`18` → `17` → `SQL Server`) y aplica atributos TLS modernos solo en `ODBC Driver 1*`.

## 3. Contrato de Tipos Portables (`backend/src/infrastructure/persistence/types.py`)

| Token Portable | MariaDB / MySQL | Microsoft SQL Server | Uso |
|---|---|---|---|
| `PK_INT` | `INT AUTO_INCREMENT` | `INT IDENTITY(1,1)` | Claves primarias subrogadas |
| `NVARCHAR(n)` | `VARCHAR(n)` (`utf8mb4`) | `NVARCHAR(n)` | Textos Unicode de longitud acotada |
| `NVARCHAR_MAX()` | `LONGTEXT` | `NVARCHAR(MAX)` | Nombres de archivo largos, comentarios |
| `NCHAR(n)` | `CHAR(n)` | `NCHAR(n)` | Códigos fijos (`marco_code`, `quarter_code`, hex) |
| `ASCII_CHAR(n)` | `VARCHAR(n)` | `VARCHAR(n)` | Hashes SHA-256 hex (64 caracteres) |
| `DECIMAL_*` (`Numeric(p,s)`) | `NUMERIC(p,s)` | `NUMERIC(p,s)` | Coordenadas GK, volúmenes, parámetros Arps |
| `DATE_TYPE` | `DATE` | `DATE` | Fechas sin hora (`fecha_periodo`, `fecha_pem_pa`) |
| `DATETIME_TYPE` | `DATETIME(6)` | `DATETIME2(6)` | Timestamps UTC con microsegundos |
| `BOOL_TYPE` | `TINYINT(1)` | `BIT` | Banderas booleanas |
| `JSON_PORTABLE` *(alias de `PortableJSON`)* | `LONGTEXT` + `JSON_VALID` | `NVARCHAR(MAX)` + `ISJSON=1` | Documento JSON `app_config.datos` |

## 4. Convención de Nombres y Mitigaciones SQL Server

- `NAMING_CONVENTION` en `backend/src/config/database.py`: `PK_*`, `FK_*`, `UQ_*`, `CK_*`, `IX_*`.
- **Prevención `Msg 1785` (múltiples rutas CASCADE):**
  - `auditoria_promocion_lotes.previous_actual_release_id` → `ondelete="NO ACTION"`.
  - `inventarios_pozos.release_id` → `ondelete="NO ACTION"` (la cascada corre por `workbook_id → inventarios_libros → lotes_carga_maestros`).
- **Límite TDS de 2.100 parámetros (`sqlserver_repositories/_base.py`):**
  - `SQLSERVER_MAX_PARAMS = 2000` (`sqlserver_chunked_insert` calcula `batch_size = 2000 // cols_per_row`).
  - `SQLSERVER_MAX_IN_CLAUSE = 1000` (`sqlserver_chunked_ids` fragmenta cláusulas `IN`).
- **Normalización `NCHAR`:** `strip_fixed_char()` recorta espacios a la derecha al mapear entidades y construir claves compuestas como `active_actual_key`.

## 5. Factory de Repositorios (`container.py` / `sqlserver_container.py`)

`get_repositories(dbms=None, session_factory=None)` devuelve el mapa de **9 repositorios** para el motor activo:
`release`, `pivot`, `inventory`, `type_well`, `technical_volume`, `resrec`, `pa`, `kmz`, `config`.

## 6. Cadena de Migraciones Alembic (`alembic/versions/`)

| Revisión | Descripción |
|---|---|
| `initial` → `v9_ansi_standard_actual_key` | Evolución inicial `DER_v1` en castellano, desacople PA/KMZ (`v8`), `active_actual_key` ANSI + tabla `app_config` (`v9`) |
| `v10_agrupa_pozos_summary` | Catálogo `agrupa_pozos_archivos` y tabla resumen `agrupa_pozos_volumenes_resumen` |
| `v11_baseline_sqlserver` | Baseline idempotente portable de las 19 tablas `DER_v1` |
| `v12_filtered_unique_active_actual` | Índice único filtrado `UQ_lotes_carga_maestros_active_actual_key` (`WHERE active_actual_key IS NOT NULL`) |
| `v13_json_native_app_config` | `CHECK (ISJSON(datos)=1)` en SQL Server / `CHECK (JSON_VALID(datos))` en MariaDB |
| `v14_datetime2_precision` | Garantiza `DATETIME2(6)` / `DATETIME(6)` en columnas timestamp |
| `v15_seed_app_config` | Seed idempotente de la tabla `app_config` (`MERGE WITH (HOLDLOCK)` / `ON DUPLICATE KEY UPDATE`) |

## 7. Criterios de Verificación

- `backend/tests/test_portable_ddl_parity.py` — paridad de compilación DDL entre dialectos.
- `backend/tests/test_repository_contracts.py` — contrato idéntico de los 9 repositorios en MariaDB y SQL Server.
- `backend/tests/test_alembic_phase3_migrations.py` — validación de migraciones `v11..v15`.
- `backend/tests/test_database_dialects.py` y `test_database_url_builder.py` — estrategias y `URL.create`.
