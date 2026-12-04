---
id: SPEC-new-mapeo-estado-actual
version: "2.2"
updated_at: "2026-11-30"
commit_ref: "0a1ea9cd (release final)"
companions:
  - companions/stack.md
  - companions/api-contracts.md
  - SPEC-010-soporte-dual-dbms-sqlserver-mariadb.md
  - SPEC-011-ingesta-asincrona-sse-y-modo-draft-operativo.md
  - SPEC-012-volumenes-tecnicos-y-deduplicacion-sha256.md
  - SPEC-013-noproxy-dns-y-https-backend.md
---

# `new_mapeo` — Especificación Canónica del Estado Actual del Sistema

> **Fuente de verdad vigente (30/11/2026).** Esta especificación refleja el estado **implementado y verificado en código** de `new_mapeo` (Épica 356065 — *Revamping App Reservas*).

## 1. Resumen Ejecutivo

`new_mapeo` reemplaza el monolito heredado en Streamlit por una arquitectura **Hexagonal (Ports & Adapters) + SOLID** compuesta por un backend REST en **FastAPI + Polars + SQLAlchemy 2.0 (Dual-DBMS MariaDB / SQL Server, 19 tablas, migraciones `initial → v15`)** y dos SPAs en **React 19 + MUI 9 + Vite 6** (`frontend/mapeo-frontend` en `:5174` y `frontend/loader` en `:5173`). El detalle del entorno y versiones exactas se consulta en [CONTEXTO_Y_ESTADO.md](../CONTEXTO_Y_ESTADO.md) y [companions/stack.md](companions/stack.md).

## 2. Capacidades Implementadas (Verificadas en Código)

| ID | Capacidad | Estado y Alcance Verificado | Referencia |
|---|---|---|---|
| **CAP-01** | Persistencia Dual-DBMS Nativa | Selección MariaDB / SQL Server por `.env`, 9 pares de repositorios intercambiables, `URL.create`, mitigaciones TDS/`Msg 1785`/`NCHAR`. | [ADR-027](../adr/ADR-027-persistencia-dual-dbms-mariadb-sqlserver.md), [SPEC-010](SPEC-010-soporte-dual-dbms-sqlserver-mariadb.md) |
| **CAP-02** | Modelo Relacional de 19 Tablas (`v15`) | Partición exacta: **2** versionado/auditoría + **9** maestros periódicos (`Año/Q`) + **7** maestros globales siempre vigentes + **1** configuración JSON Cero-DDL (`app_config`). | [ADR-004](../adr/ADR-004-modelo-relacional-der-v1-mariadb.md) |
| **CAP-03** | Configuración Global `App_config` | Singleton en RAM (`q_actual`, `anio_actual`) con carga resiliente en arranque, microchequeo cada 3 s y persistencia Dual-DBMS. | [ADR-024](../adr/ADR-024-configuracion-global-app-config-singleton-document-storage.md), [api-contracts.md](companions/api-contracts.md) |
| **CAP-04** | Ingesta Asíncrona (`202` + SSE) | Carga no bloqueante para los 6 maestros con stream SSE, validación preflight y doble cliente (`mapeo-frontend` y `loader`). | [ADR-028](../adr/ADR-028-ingesta-asincrona-sse-y-dual-frontend.md), [SPEC-011](SPEC-011-ingesta-asincrona-sse-y-modo-draft-operativo.md) |
| **CAP-05** | Modo `DRAFT` Operativo y Rollover | Autocálculo `q_actual + 1` (`Q4 → Q1` +1 año), switch global **`Modo DRAFT`** en **`Selección avanzada de fuentes`** (regla estricta, sin fallback a `ACTUAL`) y rollover trimestral irreversible. | [ADR-006](../adr/ADR-006-promocion-acid-draft-actual-historico.md), [ADR-025](../adr/ADR-025-rollover-trimestral-q-actual-draft-actual-historico.md), [ADR-029](../adr/ADR-029-modo-draft-operativo-y-aislamiento-estricto.md), [SPEC-011](SPEC-011-ingesta-asincrona-sse-y-modo-draft-operativo.md) |
| **CAP-06** | Deduplicación SHA-256 *(pendiente de cableado)* | `Sha256DeduplicationService` y `load_inventory_deduplicated.py` implementados y probados al 100 %; pendientes de conexión en `backend/main.py` y `POST /api/v1/jobs/ingestion`. | [ADR-030](../adr/ADR-030-deduplicacion-sha256-y-volumenes-tecnicos-preagregados.md), [SPEC-012](SPEC-012-volumenes-tecnicos-y-deduplicacion-sha256.md) |
| **CAP-07** | Inventario Enriquecido, Selector 2×2 y 17 Filtros | Opciones dinámicas de 17 filtros multi-valor, inventario enriquecido y los 4 KPIs exactos del tablero. | `ADR-010`, `ADR-011`, `ADR-016`, `ADR-018`, `ADR-020` |
| **CAP-08** | Mapa Isotrópico SVG, Gun Barrel 2D y Animación | Proyección 1:1 en Gauss-Krüger (EPSG:22182), pan/zoom O(1), 6 capas rápidas, KMZ con huecos (`evenodd`), Gun Barrel, actividad anual y centroides. | `ADR-008`, `ADR-013`, `ADR-015` |
| **CAP-09** | Pozos Tipo (P50/P90, Arps) y EUR/GOR | Escalamiento P50/P90, parámetros Arps y Hash-Join O(1) Polars para EUR, subproductos y GOR. | `ADR-012` |
| **CAP-10** | Volúmenes Técnicos Avanzados (`v10`) | 3 sistemas de unidades (Métrico, Imperial, BOE), horizontes `FIN DE VIDA UTIL` vs. `FIN DE CONCESION` (`POST FC`), perfiles diarios/mensuales, exportación dedicada y tablas preagregadas `v10`. | [ADR-030](../adr/ADR-030-deduplicacion-sha256-y-volumenes-tecnicos-preagregados.md), [SPEC-012](SPEC-012-volumenes-tecnicos-y-deduplicacion-sha256.md) |
| **CAP-11** | Balances RES-REC (`.xlsb`) y Plan Anual (PA) | Lectura nativa `.xlsb` (`pyxlsb`) pivoteada en Polars y cruce Reservas vs. PA por llave compuesta `UMR\|\|DBU`. | `ADR-014` |
| **CAP-12** | QA/QC (7 Reglas), Leyendas y Exportación Streaming | Auditoría QA/QC, resúmenes `1P/2P/3P` y `1C/2C/3C`, leyendas y exportación Excel (`XlsxWriter` + `BytesIO`) y TSV en memoria. | `ADR-005`, `ADR-023` |
| **CAP-13** | Bypass `NO_PROXY` y TLS/HTTPS vía `.env` (Wheels) | Inyección temprana de `NO_PROXY`/`no_proxy` en proceso Python (`network_env.py`), extensión de DNS corporativo y soporte TLS (`SSL_CERTFILE`/`SSL_KEYFILE`/`SSL_CERT_FILE`) vía `.env` sin recompilar wheels. | [ADR-031](../adr/ADR-031-bypass-proxy-noproxy-y-tls-en-backend-wheels.md), [SPEC-013](SPEC-013-noproxy-dns-y-https-backend.md) |

## 3. Restricciones Vigentes (Constraints)

1. **Hexagonal + SOLID:** Dominio (`backend/src/domain/`) libre de dependencias de FastAPI, SQLAlchemy o sistema de archivos.
2. **Gobernanza DBA ([AGENTS.md](../AGENTS.md)):** Todo DDL/SQL en MariaDB o SQL Server debe validarse con `dba-mariadb` / `dba-sqlserver` y `lint_sql.py`.
3. **Gestión Segura de URLs y Secretos (`ADR-026`, [ADR-022](../adr/ADR-022-decisiones-infraestructura-deferred.md)):** Toda URL SQLAlchemy se construye vía `SqlAlchemyUrlBuilder` (`URL.create`). **Regla de seguridad:** prohibir contraseñas por defecto fijas en `settings.py` antes de producción (el valor de desarrollo local actual debe retirarse y rotarse al pasar a `.env`/Key Vault obligatorio).
4. **Cero lectura de disco para consumo analítico:** Todas las vistas consultan exclusivamente el DBMS activo.
5. **Paridad de Repositorios:** Todo método nuevo en `I*RepositoryPort` debe implementarse en MariaDB y SQL Server y verificarse con `test_repository_contracts.py`.

## 4. Verificación y Pendientes

- **Suite Backend (`backend/tests/`):** **88/88 tests aprobados (100 %)** en ejecución offline (`pytest`).
- **Pendientes de hardening y producción:** Ver tablero actualizado en [ADR-022](../adr/ADR-022-decisiones-infraestructura-deferred.md) y sección de pendientes en [CONTEXTO_Y_ESTADO.md](../CONTEXTO_Y_ESTADO.md).
