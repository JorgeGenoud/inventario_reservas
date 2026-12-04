# ADR-027 — Persistencia Dual-DBMS Nativa (MariaDB + Microsoft SQL Server) con Tipos Portables y Migraciones Alembic `v10..v15`

- **Estado:** `ACCEPTED / IMPLEMENTED` — Actualizado: `2026-11-30`
- **Previene:** acoplamiento a un único motor SQL; contaminación cruzada de dialectos (p. ej., `DATETIME` clásico o `VARCHAR` no Unicode en SQL Server); error `Msg 1785` (múltiples rutas `ON DELETE CASCADE`) en SQL Server; desbordamiento del límite TDS de 2.100 parámetros por lote; divergencia de semántica `UNIQUE` con valores `NULL` entre MariaDB y SQL Server.

## Contexto

El sistema nació sobre MariaDB 10.6+ ([ADR-004](ADR-004-modelo-relacional-der-v1-mariadb.md)), mientras que la infraestructura corporativa objetivo contempla Microsoft SQL Server (2019 / 2022 / Azure SQL). Mantener dos bases de código o depender de scripts manuales de traducción generaba alto riesgo de divergencia semántica y deuda técnica.

## Decisión

Se adopta soporte nativo Dual-DBMS regido por cuatro principios de arquitectura (contrato técnico, tabla de tipos portables, mitigaciones TDS/`Msg 1785` y cadena `v10..v15` detallados en [SPEC-010](../specs/SPEC-010-soporte-dual-dbms-sqlserver-mariadb.md)):

1. **Single Source of Truth de Tipos Portables (`types.py`):** Los 19 modelos ORM en `models.py` consumen exclusivamente tipos portables (`PK_INT`, `NVARCHAR`, `NCHAR`, `DATETIME_TYPE`, `BOOL_TYPE`, `DECIMAL_*`, `JSON_PORTABLE`) sobre la `Base` unificada con `NAMING_CONVENTION`.
2. **Selección Dinámica por Estrategia y Factory (`DIP`/`LSP`):** `Settings.active_dbms` resuelve `"sqlserver"` o `"mariadb"` desde `.env`; `database_dialects.py` encapsula las estrategias de conexión (`URL.create`, `ADR-026`) y `container.py` entrega los **9 pares de repositorios** intercambiables. En SQL Server la operación activa actual corre por vía síncrona (`mssql+pyodbc`); el driver asíncrono `aioodbc` es opcional y no se encuentra instalado en `requirements.txt`.
3. **Mitigaciones Encapsuladas en Adaptadores SQL Server:** El chunking bajo el límite TDS de 2.100 parámetros, el recorte de espacios de `NCHAR` (`strip_fixed_char`), la prevención de `Msg 1785` (`ON DELETE NO ACTION` en rutas secundarias), `WITH (UPDLOCK, ROWLOCK)` y `MERGE ... WITH (HOLDLOCK)` quedan aislados en `sqlserver_repositories/` sin filtrar hacia el dominio.
4. **Migraciones Alembic Portables e Idempotentes (`v10` → `v15`):** Todas las migraciones a partir de `v10` cubren ambos motores y se verifican mediante pruebas de paridad DDL y contratos de repositorios.

## Consecuencias

- **Pro:** Cambio de motor sin tocar dominio, casos de uso ni frontend; paridad verificada automáticamente por `test_portable_ddl_parity.py`, `test_repository_contracts.py` y `test_alembic_phase3_migrations.py`; resuelve el soporte de SQL Server que figuraba como `Deferred` ([ADR-022](ADR-022-decisiones-infraestructura-deferred.md)).
- **Con:** Requiere mantener sincronizados ambos juegos de repositorios ante nuevos métodos en los puertos de dominio y validar scripts SQL con `dba-mariadb` / `dba-sqlserver` según [AGENTS.md](../AGENTS.md).

## Trazabilidad en Código

- `backend/src/infrastructure/persistence/types.py`, `models.py`, `container.py`, `sqlserver_container.py`
- `backend/src/infrastructure/persistence/sqlserver_repositories/*.py`
- `backend/src/infrastructure/config/database_dialects.py`, `backend/src/config/database.py`, `settings.py`
- `alembic/versions/v10..v15`
