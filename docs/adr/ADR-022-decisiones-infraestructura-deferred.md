# ADR-022 — Decisiones de Infraestructura Pendientes (`Deferred`) y Estado de Resolución

- **Estado:** `ACCEPTED / IMPLEMENTED` — Actualizado: `2026-11-30`
- **Previene:** tomar decisiones corporativas sin validación de TI/Seguridad/Operaciones; perder trazabilidad de qué capacidades ya fueron resueltas en código y cuáles permanecen diferidas para staging/producción.

## Contexto

Durante el revamping de la aplicación se separaron las decisiones que debían resolverse en desarrollo de las que dependen de definiciones corporativas de infraestructura, seguridad y operación productiva.

## Decisión

Se mantiene el siguiente tablero vinculante de decisiones resueltas vs. diferidas:

| Decisión | Estado Anterior (19/11) | Estado Actual (30/11/2026) | Detalle / Referencia |
|---|---|---|---|
| **Base de Datos Corporativa (SQL Server)** | Deferred | **RESUELTO / IMPLEMENTADO** | Soporte dual nativo MariaDB + SQL Server 2019/2022/Azure SQL (`types.py`, 9 repositorios, Alembic `v11..v15`, `URL.create`). Ver [ADR-027](ADR-027-persistencia-dual-dbms-mariadb-sqlserver.md) y `ADR-026`. |
| **Rendering Mapa / Gráficos sin Plotly** | Deferred | **RESUELTO / IMPLEMENTADO** | Mapa SVG isotrópico nativo (`InteractiveWellMap.tsx`) + gráficos React/MUI sin Plotly/WebGL. Ver `ADR-008`. |
| **Versionado `ACTUAL` Anterior a `HISTORICO`** | Deferred | **RESUELTO / IMPLEMENTADO** | Rollover trimestral (`ACTUAL → HISTORICO`, `DRAFT → ACTUAL`) con auditoría en `auditoria_promocion_lotes`. Ver [ADR-025](ADR-025-rollover-trimestral-q-actual-draft-actual-historico.md) y [ADR-029](ADR-029-modo-draft-operativo-y-aislamiento-estricto.md). |
| **Autenticación / Autorización (Azure AD / SSO)** | Deferred | **Deferred (Prod)** | Actualmente opera con usuario declarado (`created_by` / `actor_user`). Requiere integración MSAL / Azure AD corporativo. |
| **Despliegue Productivo (Docker / K8s / VM / App Service)** | Deferred | **Deferred (Prod)** | Actualmente despliegue nativo local ([ADR-021](ADR-021-despliegue-local-desarrollo.md)). Pendiente definición de plataforma corporativa YPF. |
| **Broker / Caché Distribuida (Redis)** | Deferred | **Deferred (Multi-worker)** | Jobs asíncronos SSE (`InMemoryProgressBus`, `ThreadSafeInMemoryJobRepository`) y `_db_mem_cache` corren en memoria de proceso; migrar a Redis al escalar a múltiples réplicas. |
| **Almacenamiento Blob (Azure Blob / S3 / NAS)** | Deferred | **Deferred (Prod)** | Archivos temporales de ingesta usan `LocalTempFileStorageAdapter` en disco local. |
| **Gestión de Secretos Corporativos (Key Vault)** | Deferred | **Deferred (Prod)** | Credenciales leídas desde `.env` (protegidas en memoria por `DatabasePassword`, `ADR-026`). **Pendiente de seguridad:** eliminar la contraseña por defecto fija en `backend/src/config/settings.py`, rotar dicha credencial y migrar a Azure Key Vault en producción. |
| **Testing E2E Automatizado en CI (Playwright)** | Deferred | **Deferred (CI)** | `playwright.config.ts` existe en `frontend/mapeo-frontend`; pendiente integración en pipeline CI/CD. |
| **Deep Linking Completo en URL** | Deferred | **Deferred** | Estado de filtros y selección gestionado en memoria/contexto React. |

## Consecuencias

- **Pro:** Claridad ejecutiva sobre qué capacidades corporativas ya están resueltas y qué brechas de seguridad/plataforma deben cerrarse antes de pasar a producción.
- **Con:** Los ítems `Deferred (Prod)` —especialmente SSO, eliminación de secretos por defecto y Redis multi-worker— son prerequisito de salida a producción.

## Trazabilidad en Código

- `docs/CONTEXTO_Y_ESTADO.md`, `backend/src/config/settings.py`
- [ADR-027](ADR-027-persistencia-dual-dbms-mariadb-sqlserver.md), [ADR-028](ADR-028-ingesta-asincrona-sse-y-dual-frontend.md)
