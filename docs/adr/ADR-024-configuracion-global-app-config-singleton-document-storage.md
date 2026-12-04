# ADR-024 — Objeto de Configuración Global (`App_config`) mediante Singleton en Memoria y Almacenamiento Documental JSON Cero-DDL (Dual-DBMS)

- **Estado:** `ACCEPTED / IMPLEMENTED` — Actualizado: `2026-11-30`
- **Previene:** valores de `q_actual` o `anio_actual` fijos en código o dispersos en `sessionStorage`; migraciones DDL recurrentes al agregar parámetros operativos; caídas en el arranque si la tabla aún no está poblada; acoplamiento de `app_config` a un solo motor SQL.

## Contexto

Múltiples flujos del backend (clasificación `ACTUAL`/`HISTORICO`, autocálculo de `DRAFT`, rollover trimestral) y de ambos frontends (`mapeo-frontend` y `loader`) dependen del período operativo vigente **`(anio_actual, q_actual)`**. Se requiere una única fuente de verdad resiliente, de lectura instantánea en RAM, sincronizada entre workers y portable entre MariaDB y SQL Server.

## Decisión

1. **Almacenamiento Documental JSON Cero-DDL Portable:** La tabla `app_config` (`nombre NCHAR(50) PK`, `datos JSON_PORTABLE NOT NULL`) almacena el documento JSON de configuración sin requerir `ALTER TABLE` ante nuevos parámetros (detalles de validación `v13` y seed idempotente `v15` en [SPEC-010](../specs/SPEC-010-soporte-dual-dbms-sqlserver-mariadb.md)).
2. **Estructura Canónica Code-First:** `AppConfigSingleton` (`app_config.py`) define y valida en código las claves vigentes:
   - `q_actual`: `"Q1" | "Q2" | "Q3" | "Q4"` (por defecto `"Q3"`).
   - `anio_actual`: entero en rango `2000..2100` (por defecto año calendario vigente).
   La persistencia se delega al puerto `IAppConfigRepositoryPort` resuelto dinámicamente por `get_config_repository()` (`MariaDbConfigRepository` o `SqlServerConfigRepository`).
3. **Resiliencia en el Arranque y Sincronización:**
   - En el `lifespan` de `backend/main.py` se invoca `App_config.cargar()`. Si la BD no responde en el arranque, el servidor continúa con los valores por defecto en código sin abortar.
   - Un microchequeo con *throttle* de 3 segundos (`_sync_si_es_necesario()`) propaga cambios entre workers.
   - En frontend, `AppConfigProvider` consulta `GET /api/v1/config` al montar y revalida al recuperar foco de ventana; `frontend/loader` consulta el mismo endpoint para calcular el siguiente período `DRAFT`.
4. **Endpoints y Guardia de Consistencia:** Los contratos HTTP (`GET /api/v1/config`, `PATCH /api/v1/config`, `POST /api/v1/config/rollover-quarter`) se documentan en [api-contracts.md](../specs/companions/api-contracts.md). Los cambios operativos de trimestre deben ejecutarse exclusivamente vía `POST /api/v1/config/rollover-quarter` ([ADR-025](ADR-025-rollover-trimestral-q-actual-draft-actual-historico.md)); `PATCH /api/v1/config` queda reservado a ajustes administrativos (hardening pendiente: restringir mutaciones directas de `q_actual`/`anio_actual` vía `PATCH` fuera de modo mantenimiento).

## Consecuencias

- **Pro:** Única fuente de verdad `(anio_actual, q_actual)` entre backend y ambos frontends; latencia 0 ms en lecturas RAM; portabilidad total MariaDB ↔ SQL Server vía `IAppConfigRepositoryPort`.
- **Con:** Consistencia eventual de hasta 3 segundos entre múltiples workers (para mutaciones críticas en despliegues multi-worker se recomienda leer directamente desde BD).

## Trazabilidad en Código

- `backend/src/config/app_config.py`, `backend/src/application/use_cases/config_router.py`
- `backend/src/domain/ports/repository_port.py` (`IAppConfigRepositoryPort`)
- `backend/src/infrastructure/persistence/mariadb_repositories.py` (`MariaDbConfigRepository`)
- `backend/src/infrastructure/persistence/sqlserver_repositories/sqlserver_config_repository.py` (`SqlServerConfigRepository`)
- `alembic/versions/v13_json_native_app_config.py`, `alembic/versions/v15_seed_app_config.py`
- `frontend/mapeo-frontend/src/domain/models/AppConfig.ts`, `frontend/mapeo-frontend/src/application/context/AppConfigContext.tsx`
