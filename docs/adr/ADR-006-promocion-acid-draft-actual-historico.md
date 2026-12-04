# ADR-006 — Ciclo de Vida `DRAFT` / `ACTUAL` / `HISTORICO` por `(anio_actual, q_actual)` y Maestros Globales Directos

- **Estado:** `ACCEPTED / IMPLEMENTED` — Actualizado: `2026-11-30`
- **Previene:** mezclar cargas `DRAFT` en consultas `ACTUAL`/`HISTORICO`; acoplar maestros globales (`Pivot`, `KMZ`, `PA`) al versionado trimestral; múltiples lotes `ACTUAL` simultáneos para el mismo `(domain_code, marco_code)`; pérdida de trazabilidad ante promociones o rollovers.

## Contexto

Los dominios periódicos (`INVENTARIO`, `POZOS_TIPO`, `TECNICOS`, `RESREC`) evolucionan por trimestre (`Q1..Q4`), mientras que los maestros globales (`Pivot`, `KMZ`, `PA`) son atemporales. Se requiere una regla única de clasificación y transición portable entre MariaDB y SQL Server.

## Decisión

Se establecen cuatro reglas vinculantes para clasificación, ingesta y consulta:

1. **Estado Canónico `(anio_actual, q_actual)`:** La referencia operativa vigente reside en la tabla `app_config` (singleton `App_config`, [ADR-024](ADR-024-configuracion-global-app-config-singleton-document-storage.md)). Las cargas periódicas normales (`draft="FALSE"`) se clasifican automáticamente sin pasar por `DRAFT`:
   - `(ejercicio_anio, quarter_code) == (anio_actual, q_actual)` → **`ACTUAL`** (pasando a `HISTORICO` cualquier `ACTUAL` de otro período vía `upsert_period_release()`).
   - `(ejercicio_anio, quarter_code) < (anio_actual, q_actual)` (incluyendo trimestres anteriores del mismo año calendario) → **`HISTORICO`**, ordenados descendentemente (`Q4 → Q1`) según `LOGICA_x_Q`.
   - `(ejercicio_anio, quarter_code) > (anio_actual, q_actual)` → rechazado si `draft="FALSE"`; solo admisible con `draft="TRUE"`.
2. **Modo `DRAFT` Operativo:** Exclusivo de dominios periódicos (`HTTP 400` en maestros globales). Las vistas `ACTUAL` e `HISTORICO` excluyen siempre `status_code IN ('DRAFT', 'REJECTED')`; la previsualización en **`Selección avanzada de fuentes`** opera bajo regla estricta sin fallback a `ACTUAL` (ver [ADR-029](ADR-029-modo-draft-operativo-y-aislamiento-estricto.md) y [SPEC-011](../specs/SPEC-011-ingesta-asincrona-sse-y-modo-draft-operativo.md)).
3. **Promoción ACID y Rollover Trimestral Irreversible:** Tanto la promoción puntual (`/api/v1/releases/{id}/promote`) como el rollover masivo (`POST /api/v1/config/rollover-quarter`) operan con bloqueo pesimista (`FOR UPDATE` / `WITH (UPDLOCK, ROWLOCK)`), estableciendo `active_actual_key` en `NULL` y ejecutando `flush()` antes de asignar el nuevo `ACTUAL`, con auditoría en `auditoria_promocion_lotes` (ver [ADR-025](ADR-025-rollover-trimestral-q-actual-draft-actual-historico.md)).
4. **Maestros Globales Siempre Vigentes:** `00-Archivos_Pivot`, `04-Poligonos KMZ` y `05-PA` no tienen `release_id` ni estados `DRAFT`/`HISTORICO`; actualizan directamente sus tablas globales.

## Consecuencias

- **Pro:** Integridad temporal en ambos DBMS; flujo completo de preparación del próximo trimestre (`DRAFT`) + previsualización segura + rollover con auditoría; ordenamiento histórico descendente coherente con `LOGICA_x_Q`.
- **Con:** Exige mantener paridad de `upsert_period_release`, `resolve_effective_releases` y `rollover_drafts_to_actual` entre `MariaDbReleaseRepository` y `SqlServerReleaseRepository` (verificado por `test_repository_contracts.py`).

## Trazabilidad en Código

- `backend/src/infrastructure/persistence/mariadb_repositories.py`
- `backend/src/infrastructure/persistence/sqlserver_repositories/sqlserver_release_repository.py`
- `backend/src/application/use_cases/async_ingestion.py`, `load_inventory.py`, `promote_inventory.py`, `quarter_rollover.py`, `masters_pipeline.py`
