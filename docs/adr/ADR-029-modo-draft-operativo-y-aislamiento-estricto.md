# ADR-029 — Modo `DRAFT` Operativo de Punta a Punta (Autocálculo `q_actual + 1` y Switch Global con Aislamiento Estricto)

- **Estado:** `ACCEPTED / IMPLEMENTED` — Actualizado: `2026-11-30`
- **Previene:** contaminación accidental de datos oficiales (`ACTUAL`) con cargas preliminares del próximo trimestre; errores manuales al elegir año/trimestre de un borrador (especialmente en cruce de año `Q4 → Q1`); mezcla silenciosa de datos `DRAFT` con `ACTUAL` cuando un dominio aún no tiene borrador cargado.

## Contexto

El cierre trimestral de Reservas exige preparar archivos preliminares del **siguiente trimestre** (`q_actual + 1`) sin alterar `ACTUAL` y validar el tablero completo con esos borradores antes de confirmar el rollover irreversible ([ADR-025](ADR-025-rollover-trimestral-q-actual-draft-actual-historico.md)).

## Decisión

1. **Autocálculo del Período `DRAFT` (`q_actual + 1`):** Al activar **`DRAFT`** (`draft="TRUE"`) en `DataUploadModal` (ambos frontends), el período destino se calcula automáticamente desde `GET /api/v1/config` (incluyendo cruce `Q4 → Q1` con `anio_actual + 1`). Los maestros globales (`Pivot`, `KMZ`, `PA`) rechazan `draft="TRUE"` con `HTTP 400`.
2. **Resolución Estricta en Persistencia (sin fallback a `ACTUAL`):** `resolve_effective_releases(..., mode="DRAFT")` selecciona únicamente los lotes del último `(ejercicio_anio, quarter_code)` en estado `DRAFT`. Si un dominio carece de borradores, retorna lista vacía `[]` **sin hacer fallback a `ACTUAL`**, evitando mezclar silenciosamente datos oficiales con borradores. Los maestros globales continúan leyéndose desde sus tablas vigentes.
3. **Aislamiento de Caché y Experiencia de Usuario:** `_db_mem_cache` incluye `mode="DRAFT"` en su clave para aislamiento total. En **`Selección avanzada de fuentes`**, el toggle **`Modo DRAFT (datos en borrador)`** deshabilita los controles `ACTUAL`/`HISTORICO` sin borrar la selección previa y despliega un banner de advertencia con el resumen `available_drafts` (detalle de flujo y contratos en [SPEC-011](../specs/SPEC-011-ingesta-asincrona-sse-y-modo-draft-operativo.md) §2–§3).

## Consecuencias

- **Pro:** Habilita la épica 356105 (*Gestión y comparación de escenarios preliminares*) de forma segura y auditable, permitiendo validar el cierre completo antes del rollover irreversible.
- **Con / Hardening Pendiente:** Exige mantener paridad de `resolve_effective_releases(..., mode="DRAFT")` y `list_draft_summary()` en MariaDB y SQL Server. Adicionalmente, la restricción de período `q_actual + 1` se calcula hoy en la UI; queda como hardening reforzar la validación server-side en `POST /api/v1/jobs/ingestion` e invalidar `_db_mem_cache` tras cada carga `DRAFT`.

## Trazabilidad en Código

- `backend/src/infrastructure/persistence/mariadb_repositories.py`, `sqlserver_repositories/sqlserver_release_repository.py`
- `backend/src/application/use_cases/masters_pipeline.py`, `async_ingestion.py`
- `frontend/mapeo-frontend/src/App.tsx`, `Sidebar.tsx`, `mastersApi.ts`, `DataUploadModal.tsx`, `DataSectionPanel.tsx`
- `frontend/loader/src/components/sections/DataSectionPanel.tsx`
