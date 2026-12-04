# Walkthrough de Cierre: Paridad Dual-DBMS (`reference_quarter`) MariaDB ↔ SQL Server

## Resumen Ejecutivo
Se resolvió el incidente productivo `TypeError: SqlServerReleaseRepository.resolve_effective_releases() got an unexpected keyword argument 'reference_quarter'` (HTTP 500 en SQL Server), se sincronizaron los puertos hexagonales y se blindó la suite de contratos para detectar automáticamente cualquier divergencia de firmas o comportamiento entre MariaDB y SQL Server.

- **Plan ejecutado:** [PLAN_PARIDAD_SQLSERVER_REFERENCE_QUARTER.md](file:///C:/proyectos/new_mapeo/docs/plans/PLAN_PARIDAD_SQLSERVER_REFERENCE_QUARTER.md)
- **Migraciones DDL / Alembic requeridas:** Ninguna (esquema e índices existentes `IX_lotes_carga_maestros_lookup` y `UQ_lotes_carga_maestros_active_actual_key` ya son compatibles y SARGables).

---

## Cambios Realizados

| Fase | Archivo | Detalle |
| :--- | :--- | :--- |
| **Fase 1 (P0)** | [sqlserver_release_repository.py](file:///C:/proyectos/new_mapeo/backend/src/infrastructure/persistence/sqlserver_repositories/sqlserver_release_repository.py) | Se incorporó `reference_quarter: Optional[str] = None` y paridad completa en `upsert_period_release`, `resolve_effective_releases` y `list_historical_tree` (incluyendo filtro trimestral SARGable, guardia de períodos futuros sin `DRAFT` y orden descendente `Q4..Q1`). |
| **Fase 2 (P1)** | [master_repositories.py](file:///C:/proyectos/new_mapeo/backend/src/domain/ports/master_repositories.py) | Se alinearon `IReleaseRepositoryPort`, `IPivotMasterRepositoryPort` e `ITechnicalVolumeRepositoryPort` con las firmas reales compartidas por MariaDB y SQL Server. |
| **Fase 3 (P1)** | [test_repository_contracts.py](file:///C:/proyectos/new_mapeo/backend/tests/test_repository_contracts.py) | Se agregó `test_mariadb_sqlserver_method_signature_parity` (introspección automática de los 9 pares de repositorios y sus puertos) y `test_release_reference_quarter_parity_contract[mariadb\|sqlserver]`. |
| **Fase 3 (P1)** | [test_quarter_rollover.py](file:///C:/proyectos/new_mapeo/backend/tests/test_quarter_rollover.py) | Se parametrizó `test_period_rules_brecha_1_and_2_with_sqlite` para ejecutarse tanto contra `mariadb` como contra `sqlserver`. |

---

## Resultados de Validación

- **Suite completa de backend:**
  ```powershell
  python -m pytest backend/tests -q
  ```
  Resultado: **92 passed, 0 failed** (8.16s).
- **Paridad de firmas (`Port ↔ MariaDB ↔ SQL Server`):** 0 divergencias en métodos compartidos sobre los 9 repositorios.
- **Linters DBA (`dba-mariadb` y `dba-sqlserver`):** Verificados en verde mediante `test_raw_sql_passes_both_dba_linters`.

---

## Checklist de Despliegue en Ambiente SQL Server (`App_Reservas_work`)

1. Actualizar los 4 archivos modificados en `backend/` en el repositorio de `App_Reservas_work`.
2. Reiniciar el servicio Uvicorn / FastAPI.
3. Verificar respuesta `200 OK` en:
   - `POST /api/v1/masters/tecnicos`
   - `POST /api/v1/masters/resrec`
   - `GET /api/v1/masters/versions` (confirmar orden descendente `Q4..Q1` en el árbol histórico)
4. Validar una carga en `POST /api/v1/jobs/ingestion` (modo `ACTUAL`, `HISTORICO` y `DRAFT`).
