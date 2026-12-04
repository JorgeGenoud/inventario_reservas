# Plan de Trabajo Detallado — Resiliencia HTTP Hexagonal y Conectividad Frontend

- **Fecha:** 2026-12-02
- **ADR asociado:** [ADR-032](../adr/ADR-032-resiliencia-http-hexagonal-y-conectividad-frontend.md)
- **Alcance:** `frontend/packages/shared`, `frontend/mapeo-frontend`, `frontend/loader`
- **Criterio de éxito:** Cero timeouts fijos de 45s en cliente, clasificación por códigos HTTP estándar,
  arquitectura 100% SOLID + Hexagonal, cero deuda técnica y build limpio en ambos frontends.

---

## Fase 1 — Documentación y Gobierno Arquitectónico

1. Crear este plan de trabajo dentro del proyecto (`docs/planes/PLAN-resiliencia-http-hexagonal-frontend.md`).
2. Generar [ADR-032](../adr/ADR-032-resiliencia-http-hexagonal-y-conectividad-frontend.md) documentando el
   contexto, la matriz estándar HTTP, las capas hexagonales, los compromisos SOLID y la trazabilidad.
3. Actualizar [docs/adr/README.md](../adr/README.md) incorporando `ADR-032` en el índice maestro.

## Fase 2 — Dominio Puro en `@mapeo/shared` (`domain/http/`)

1. **`HttpError.ts`:**
   - Definir `HttpErrorKind` (`NETWORK`, `ABORTED`, `CLIENT_ERROR`, `AUTH_ERROR`, `RATE_LIMITED`,
     `UPSTREAM_TIMEOUT`, `UNAVAILABLE`, `SERVER_ERROR`).
   - Definir `ApiError` (clase que extiende `Error`, inmutable, tipada) y type guard `isApiError()`.
   - Implementar funciones puras `classifyHttpStatus(status)` y `parseRetryAfterMs(headerValue, nowMs)`.
2. **`ConnectivityState.ts`:**
   - Definir `ConnectivityStatus` (`checking`, `online`, `degraded`, `offline`) y `ConnectivitySnapshot`.
   - Implementar función pura `evaluateHealthProbe(probe, checkedAt)` contemplando `200 + database_connected`,
     `200 + db_warning`, `429/503` y errores de transporte/502.
3. **`ResiliencePolicy.ts`:**
   - Definir contrato `RetryPolicy` (`shouldRetry(err, attempt, idempotent): number | null`) y
     `BackoffConfig` sin acoplarse a timers concretos.

## Fase 3 — Puertos y Servicios de Aplicación (`application/`)

1. **Puertos (`application/ports/`):**
   - `HttpTransportPort.ts`: `HttpRequest`, `HttpResponse<T>`, `HttpTransportPort`.
   - `HealthCheckPort.ts`: `HealthProbeResult`, `HealthCheckPort`.
   - `NetworkMonitorPort.ts`: `NetworkEvent`, `NetworkMonitorPort`.
   - `ClockPort.ts`: `ClockPort` (`now()`, `delay(ms, signal?)`, `schedule(fn, ms)`).
2. **Servicios (`application/services/`):**
   - `ResilientHttpClient.ts`: ejecuta requests sin timeout fijo, aplica `RetryPolicy` para errores
     transitorios idempotentes (`408`, `429`, `502`, `503`, `504`, `NETWORK`) respetando `Retry-After` y
     cancelación por `AbortSignal`, y notifica señales de degradación/offline al monitor de salud.
   - `BackendConnectivityMonitor.ts`: mantiene el estado `ConnectivitySnapshot` (patrón Observable/Listener),
     sondea `/api/v1/health` al iniciar y ante eventos `online`/`visible`, y aplica backoff adaptativo con
     *jitter* cuando está `offline` o `degraded`, pausando en pestañas ocultas.

## Fase 4 — Adaptadores de Infraestructura (`infrastructure/http/`)

1. **`FetchHttpTransportAdapter.ts`:** implementa `HttpTransportPort` sobre `fetch` nativo sin `setTimeout`
   fijo, extrayendo `detail` de FastAPI y `Retry-After` de headers estándar.
2. **`FastApiHealthAdapter.ts`:** implementa `HealthCheckPort` consultando `GET /api/v1/health`.
3. **`BrowserNetworkMonitorAdapter.ts`:** implementa `NetworkMonitorPort` con `navigator.onLine`,
   `window` (`online`/`offline`) y `document` (`visibilitychange`).
4. **`SystemClockAdapter.ts`:** implementa `ClockPort` con `Date.now` y `setTimeout`/`clearTimeout`
   cancelable por `AbortSignal`.
5. **`StandardHttpRetryPolicy.ts`:** implementa `RetryPolicy` con backoff exponencial + *jitter* y soporte
   de `Retry-After`.

## Fase 5 — Adaptadores de Entrada React (`hooks/` y `components/ui/`)

1. **`useBackendConnectivity.ts`:** hook + `createConnectivityMonitor()` listo para consumir en ambos
   frontends, exponiendo `{ snapshot, checkNow }`.
2. **`BackendStatusIndicator.tsx`:** componente unificado para el header de ambos frontends que refleja
   `checking`, `online`, `degraded` y `offline` con código HTTP real y acción de reintento manual.
3. Exportar toda la nueva API pública desde `frontend/packages/shared/src/index.ts`.

## Fase 6 — Migración de Consumidores (`mapeo-frontend` y `loader`)

1. **`frontend/mapeo-frontend/src/api/httpClient.ts`:**
   - Eliminar `timeoutMs = 45000` y el `AbortController` por tiempo fijo.
   - Ensamblar el *composition root* con `ResilientHttpClient` y `BackendConnectivityMonitor`.
   - Exportar `fetchJson`, `triggerBlobDownload` y `connectivityMonitor`.
2. **`frontend/mapeo-frontend/src/api/mastersApi.ts`:**
   - Declarar explícitamente `idempotent: true` en lecturas y `idempotent: false` en mutaciones.
3. **`frontend/mapeo-frontend/src/App.tsx`:**
   - Reemplazar `backendConnected` manual por `useBackendConnectivity(connectivityMonitor)`.
   - Separar el error de consulta (`queryError: ApiError | null`) del estado de conexión del backend.
   - Mostrar alerta de consulta con código HTTP estándar y botón "Reintentar", sin apagar el indicador verde
     si `/health` sigue `online`.
4. **`frontend/loader/src/App.tsx`:**
   - Reemplazar el `fetch('/api/v1/health')` manual por `useBackendConnectivity` y `BackendStatusIndicator`.

## Fase 7 — Verificación Determinista y Build Completo

1. Ejecutar pruebas unitarias deterministas cubriendo:
   - Matriz completa HTTP (`200`, `202`, `400`, `401`, `403`, `404`, `408`, `422`, `429` + `Retry-After`,
     `500`, `502`, `503`, `504`, `NETWORK`, `ABORTED`).
   - Política de reintentos (idempotente vs no idempotente, tope de intentos, cancelación por `AbortSignal`).
   - Transiciones de `BackendConnectivityMonitor` (`checking` -> `online` -> `degraded` -> `offline` -> `online`).
2. Ejecutar `npm run build` en `frontend/` (`tsc -b && vite build` para `@mapeo/analytics-web` y
   `@mapeo/loader-web`) verificando cero errores de tipado y cero advertencias bloqueantes.
3. Verificar que todos los archivos nuevos y editados respeten el ancho máximo de 120 columnas.
