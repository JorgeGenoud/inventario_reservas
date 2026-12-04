---
id: SPEC-011
title: Ingesta Asíncrona No Bloqueante (SSE), Modo DRAFT Operativo y Rollover Trimestral
status: IMPLEMENTED
updated_at: "2026-11-30"
related_adrs:
  - ADR-006
  - ADR-024
  - ADR-025
  - ADR-028
  - ADR-029
---

# SPEC-011 — Ingesta Asíncrona (SSE), Modo `DRAFT` Operativo y Rollover Trimestral

## Diagrama de Flujo y Ciclo de Vida

```mermaid
flowchart LR
    U[Usuario / Loader] -->|POST /jobs/ingestion draft=TRUE| J[202 Accepted + job_id]
    J -->|GET /jobs/id/events SSE| P[Progreso en tiempo real]
    J --> D[(Lote DRAFT: q_actual + 1)]
    D -->|Switch Modo DRAFT| V[Previsualización estricta sin fallback]
    D -->|POST /config/rollover-quarter| R{Rollover Irreversible}
    R --> A[(ACTUAL vigente)]
    A -->|Siguiente rollover| H[(HISTORICO Q4..Q1)]
```

## 1. Pipeline de Ingesta Asíncrona (`async_jobs_router.py` / `async_ingestion.py`)

### 1.1 Endpoints
- **`POST /api/v1/jobs/ingestion` (`202 Accepted`):**
  - Parámetros `multipart/form-data`: `file`, `master_folder` (uno de los 6 maestros válidos), `marco` (`SEC` | `PRMS` | `AMBOS`), `ejercicio_anio` (opcional en globales), `quarter_code` (`Q1..Q4`), `draft` (**obligatorio**, exactamente `"TRUE"` o `"FALSE"`).
  - Rechaza con `HTTP 400` si `master_folder` es inválido, si `draft` no es `"TRUE"`/`"FALSE"`, o si `draft="TRUE"` se solicita para un maestro global (`00-Archivos_Pivot`, `04-Poligonos KMZ`, `05-PA`).
  - Retorna de inmediato `202 Accepted` con `{status, job_id, master_folder, filename, progress_pct, stage, message}`.
- **`GET /api/v1/jobs/{job_id}` (`200 OK` / `404`):** Snapshot JSON del estado actual del job.
- **`GET /api/v1/jobs/{job_id}/events` (`text/event-stream`):** Stream SSE con `Cache-Control: no-cache`, `Connection: keep-alive`, `X-Accel-Buffering: no`. Si el job ya alcanzó estado terminal (`COMPLETED` o `FAILED`), emite el último evento y cierra el stream; si no existe, responde `404`.

### 1.2 Clientes Frontend y Hardening Operativo
- **`frontend/mapeo-frontend` (`:5174`):** Integrado en `DataSectionPanel.tsx` + `DataUploadModal.tsx` + `useAsyncFileIngestion.ts` + `AsyncJobsProgressTray.tsx`.
- **`frontend/loader` (`:5173`):** Aplicación dedicada de carga individual y por lote (`submitFile`, `submitBatch`) sobre los mismos endpoints y reglas `DRAFT`.
- **Hardening operativo pendiente:** definir límite máximo de tamaño de archivo, concurrencia máxima de workers, TTL/evicción en `ThreadSafeInMemoryJobRepository` y limpieza garantizada de archivos temporales en disco tras fallos o reinicios.

## 2. Regla de Autocálculo del Siguiente `Q` en Modo `DRAFT`

Al activar **`DRAFT`** (`draft="TRUE"`) en `DataUploadModal` (ambos frontends), el período destino se calcula automáticamente desde `GET /api/v1/config` (`q_actual`, `anio_actual`):

| `q_actual` vigente | `draft="FALSE"` | `draft="TRUE"` (Automático) |
| :---: | :---: | :---: |
| `Q1` | `(anio_actual, Q1)` | `(anio_actual, Q2)` |
| `Q2` | `(anio_actual, Q2)` | `(anio_actual, Q3)` |
| `Q3` | `(anio_actual, Q3)` | `(anio_actual, Q4)` |
| `Q4` | `(anio_actual, Q4)` | **`(anio_actual + 1, Q1)`** |

*(Nota de hardening: actualmente el cálculo `q_actual + 1` se ejecuta en la UI; se recomienda reforzar la validación equivalente del lado del servidor en `POST /api/v1/jobs/ingestion` para rechazar con `HTTP 400` períodos `<= (anio_actual, q_actual)` cuando `draft="TRUE"`).*

## 3. Modo `DRAFT` en **`Selección avanzada de fuentes`** (`mapeo-frontend`)

- **UI (`Sidebar.tsx` + `App.tsx`):**
  - El toggle **`Modo DRAFT (datos en borrador)`** activa `draftMode = true` y deshabilita (`disabled`) los radios `ACTUAL`/`HISTORICO` y selectores Año/Q sin borrar la selección previa del usuario.
  - Muestra un banner de advertencia en el área principal y lista los dominios con borradores disponibles (`available_drafts` en `GET /api/v1/masters/versions`).
  - Desactivar **`Selección avanzada de fuentes`** restablece `draftMode = false`.
- **Backend (`masters_pipeline.py` + repositorios):**
  - `_parse_version_tuple` reconoce `mode="DRAFT"` → `("DRAFT", None, None)`.
  - `resolve_effective_releases(..., mode="DRAFT")` retorna los lotes del último `(ejercicio_anio, quarter_code)` en `status_code="DRAFT"` (`promoted_at DESC, release_id DESC`).
  - **Regla estricta (sin fallback a `ACTUAL`):** si un dominio no tiene `DRAFT`, devuelve `[]`.
  - `_db_mem_cache` incluye `mode="DRAFT"` en su clave para aislamiento total.
  - Los maestros globales (`Pivot`, `KMZ`, `PA`) continúan leyéndose desde sus tablas vigentes.

## 4. Rollover Trimestral Irreversible (`POST /api/v1/config/rollover-quarter`)

- **Caso de uso:** `RolloverActualQuarterUseCase` (`backend/src/application/use_cases/quarter_rollover.py`).
- **Precondiciones actuales:** `target_quarter ∈ {Q1, Q2, Q3, Q4}` y `target_quarter != q_actual`.
- **Efectos:**
  1. Todos los lotes `ACTUAL` de los 4 dominios periódicos (`INVENTARIO`, `POZOS_TIPO`, `TECNICOS`, `RESREC`) pasan a `HISTORICO` (`is_current_actual=False`, `active_actual_key=None`) + `flush()`.
  2. Todos los lotes `DRAFT` vigentes de los dominios periódicos pasan a `ACTUAL` (`is_current_actual=True`, `active_actual_key=f"{domain_code}:{marco_code}"`) + auditoría en `auditoria_promocion_lotes`.
  3. `App_config` actualiza `q_actual = target_quarter`; si la transición es `Q4 → Q1`, incrementa automáticamente **`anio_actual += 1`**.
- **Brechas de hardening identificadas:** unificar (1–2) y (3) en una única transacción de BD (hoy ejecutan dos commits separados), invocar `invalidate_db_cache()` en `config_router.py` al finalizar el rollover, y restringir en backend las transiciones a la secuencia estricta `Q1→Q2→Q3→Q4→Q1` filtrando los `DRAFT` por el período destino.

## 5. Criterios de Verificación

- `backend/tests/test_async_ingestion.py` (validación estricta de `draft`, rechazo en globales, `_parse_version_tuple`, resolución `DRAFT` estricta).
- `backend/tests/test_quarter_rollover.py` (rollover de lotes, incremento de `anio_actual` en `Q4 → Q1`, rechazo de rollover redundante).
