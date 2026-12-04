# ADR-025 — Rollover Trimestral Irreversible (`(anio_actual, q_actual)`, `ACTUAL → HISTORICO`, `DRAFT → ACTUAL`)

- **Estado:** `ACCEPTED / IMPLEMENTED` — Actualizado: `2026-11-30`
- **Previene:** cambios de `q_actual` desincronizados respecto a los lotes en BD; omisión del incremento de `anio_actual` al pasar de `Q4 → Q1`; promoción parcial no atómica de lotes; colisiones del índice único filtrado `UQ_lotes_carga_maestros_active_actual_key`; cargas `DRAFT` sobre maestros globales.

## Contexto

Al confirmar el cambio de trimestre operativo desde `ActualQuarterModal` (confirmación doble con alerta roja irreversible), el sistema debe coordinar la transición del período vigente y el ciclo de vida de los lotes periódicos tanto en MariaDB como en SQL Server.

## Decisión

1. **Orquestación Desacoplada (`RolloverActualQuarterUseCase`):** Depende exclusivamente de los puertos `IReleaseRepositoryPort` e `IAppConfigStore` (DIP/ISP), validando `target_quarter ∈ {Q1..Q4}` y rechazando rollover redundante (`target_quarter == q_actual`).
2. **Transición de Lotes en BD Dual-DBMS:** `rollover_drafts_to_actual()` opera en una transacción con bloqueo pesimista (`FOR UPDATE` en MariaDB / `WITH (UPDLOCK, ROWLOCK)` en SQL Server), pasa todos los lotes `ACTUAL` periódicos (`INVENTARIO`, `POZOS_TIPO`, `TECNICOS`, `RESREC`) a `HISTORICO` estableciendo `active_actual_key = NULL` + `flush()`, promueve los lotes `DRAFT` vigentes a `ACTUAL` y registra auditoría en `auditoria_promocion_lotes`.
3. **Regla para Dominios sin `DRAFT` y Cruce de Año:** Todos los `ACTUAL` periódicos pasan a `HISTORICO` incluso si algún dominio no tenía `DRAFT` cargado. En el cruce `Q4 → Q1`, el caso de uso incrementa automáticamente **`anio_actual += 1`** en `App_config`. Antes de confirmar el rollover, el operador puede validar los borradores mediante el **Modo `DRAFT`** ([ADR-029](ADR-029-modo-draft-operativo-y-aislamiento-estricto.md)).
4. **Contrato Detallado:** Los pasos exactos, payloads y reglas de borde se especifican en [SPEC-011](../specs/SPEC-011-ingesta-asincrona-sse-y-modo-draft-operativo.md) §4.

## Consecuencias

- **Pro:** Transición atómica de lotes verificada en ambos motores (`test_quarter_rollover.py`); manejo automático de cambio de ejercicio anual `Q4 → Q1`; trazabilidad en `auditoria_promocion_lotes`.
- **Con / Hardening Pendiente:**
  - Operación irreversible desde la UI; un dominio sin `DRAFT` previo queda sin `ACTUAL` hasta la carga del nuevo período.
  - En la implementación actual (`quarter_rollover.py`), `rollover_drafts_to_actual()` y `config_store.actualizar()` confirman en **dos commits separados** y `config_router.py` no invoca aún `invalidate_db_cache()`; queda como hardening prioritario unificar ambas escrituras en una única transacción, invalidar `_db_mem_cache` inmediatamente y restringir saltos no secuenciales (p. ej. `Q3 → Q1`).

## Trazabilidad en Código

- `backend/src/application/use_cases/quarter_rollover.py`, `config_router.py`
- `backend/src/domain/ports/master_repositories.py`
- `backend/src/infrastructure/persistence/mariadb_repositories.py`, `sqlserver_repositories/sqlserver_release_repository.py`
- `frontend/mapeo-frontend/src/components/sidebar/ActualQuarterModal.tsx`, `DataSectionPanel.tsx`, `AppConfigContext.tsx`
