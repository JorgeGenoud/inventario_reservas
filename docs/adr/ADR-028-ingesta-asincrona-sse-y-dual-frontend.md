# ADR-028 — Ingesta Asíncrona No Bloqueante (`202 Accepted` + SSE) y Arquitectura Dual-Frontend (`mapeo-frontend` + `loader`)

- **Estado:** `ACCEPTED / IMPLEMENTED` — Actualizado: `2026-11-30`
- **Previene:** timeouts HTTP en cargas de libros Excel/XLSB grandes (`01-Inventarios`, `02-Agrupa Pozos`, `03-RES-REC`); bloqueo de la UI del analista durante el ETL; acoplamiento del flujo operativo de carga masiva con la vista analítica pesada.

## Contexto

La ingesta de libros de Reservas (especialmente `02-Agrupa Pozos` con millones de filas de volúmenes técnicos y `01-Inventarios` multiarchivo) puede demorar varios segundos por archivo. Ejecutar todo el pipeline ETL de forma síncrona dentro de una única solicitud HTTP bloqueaba la interfaz y dificultaba mostrar progreso por etapas. Asimismo, el equipo operativo requiere ejecutar ingestas dedicadas sin abrir el tablero analítico completo.

## Decisión

1. **Ingesta Asíncrona basada en Jobs + Server-Sent Events (SSE):**
   - `POST /api/v1/jobs/ingestion` recibe el archivo (`multipart/form-data`) y valida `master_folder` (uno de los 6 maestros válidos) junto con el parámetro obligatorio `draft` (`"TRUE"` | `"FALSE"`). Luego persiste temporalmente el archivo vía `LocalTempFileStorageAdapter`, encola el trabajo mediante `build_event_publisher(...)` y retorna de inmediato **`HTTP 202 Accepted`** con `job_id`, `status`, `progress_pct` y `stage`.
   - El progreso se consulta por snapshot (`GET /api/v1/jobs/{job_id}`) o en tiempo real vía SSE (`GET /api/v1/jobs/{job_id}/events`). Todos los adaptadores están abstraídos detrás de puertos en `application/ports/async_jobs.py` para permitir su reemplazo futuro por Redis/broker externo sin tocar los casos de uso (contratos detallados en [SPEC-011](../specs/SPEC-011-ingesta-asincrona-sse-y-modo-draft-operativo.md) y [api-contracts.md](../specs/companions/api-contracts.md)).
2. **Arquitectura Dual-Frontend (React 19 + MUI 9 + Vite 6 + TypeScript 5.7):**
   - **`frontend/mapeo-frontend` (`:5174`):** Aplicación analítica principal completa con módulo integrado de Datos/Ingesta/Rollover.
   - **`frontend/loader` (`:5173`):** Aplicación operativa liviana dedicada exclusivamente a la ingesta asíncrona (individual y por lote), validación preflight, progreso SSE y autocálculo de `DRAFT` (`q_actual + 1`).

## Consecuencias

- **Pro:** Experiencia no bloqueante en cargas individuales y por lote; visibilidad granular de etapa y porcentaje vía SSE; separación limpia entre operación de carga (`loader`) y análisis de reservas (`mapeo-frontend`).
- **Con / Hardening Pendiente:**
  - El estado de jobs y el bus SSE residen en memoria de proceso (`ThreadSafeInMemoryJobRepository` / `InMemoryProgressBus`), por lo que requieren un único worker o migración a Redis en despliegues con múltiples réplicas ([ADR-022](ADR-022-decisiones-infraestructura-deferred.md)), además de políticas explícitas de TTL/evicción en RAM y borrado garantizado de archivos temporales.
  - Ambos frontends duplican actualmente componentes de ingesta (`DataUploadModal`, `DataSectionPanel`, `useAsyncFileIngestion`) y comparten el mismo campo `name` en `package.json`; se recomienda diferenciar `name` en `frontend/loader/package.json` y establecer un paquete compartido o checklist de paridad en CI.

## Trazabilidad en Código

- `backend/src/application/use_cases/async_jobs_router.py`, `async_ingestion.py`
- `backend/src/domain/entities/ingestion_job.py`, `backend/src/infrastructure/async_jobs/*.py`
- `frontend/mapeo-frontend/`, `frontend/loader/`
