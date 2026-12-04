# ADR-032 — Resiliencia HTTP Hexagonal, Códigos Estándar y Conectividad Desacoplada en Frontend

- **Estado:** `ACCEPTED / IMPLEMENTED` — Actualizado: `2026-12-02`
- **Previene:** falsos positivos `Sin conexión con el backend (Timeout de conexión (45s))` durante consultas
  analíticas legítimamente extensas; acoplamiento entre salud del servidor y errores de negocio/datos;
  duplicación de lógica HTTP entre `mapeo-frontend` y `loader`.

## Contexto

El cliente HTTP previo (`frontend/mapeo-frontend/src/api/httpClient.ts`) imponía un corte fijo de 45 segundos
(`timeoutMs = 45000`) mediante `setTimeout` + `AbortController`. Al consultar volúmenes grandes en
`POST /api/v1/masters/inventory/enriched`, el cliente abortaba la petición a los 45s y `App.tsx` marcaba
`backendConnected = false`, mostrando `🔴 Sin conexión con el backend (Timeout de conexión (45s))` incluso
cuando FastAPI y la base de datos seguían operativos.

Además, el cliente solo evaluaba `res.ok` sin distinguir códigos HTTP estándar (`408`, `429`, `500`, `502`,
`503`, `504`, `4xx`), violaba principios SOLID (SRP, OCP, DIP) y `frontend/loader` duplicaba el sondeo a
`/api/v1/health` en un `useEffect` sin reintentos ni evaluación de `database_connected`.

## Decisión

1. **Eliminar el timeout fijo de 45s en el cliente HTTP:**
   - Ninguna consulta de datos se corta por un temporizador rígido en el frontend.
   - El ciclo de vida de una solicitud se gobierna por `AbortSignal` (cambio de filtros/pestaña o cancelación
     del usuario), por eventos de red del navegador (`online`/`offline`) y por códigos HTTP estándar devueltos
     por el servidor o proxy (`408`, `504`, `502`, `503`, `429`, `500`, `4xx`).
2. **Desacoplar conectividad del servidor de errores de consulta:**
   - El estado del backend (`checking` | `online` | `degraded` | `offline`) se determina exclusivamente por
     `GET /api/v1/health` y eventos de red/visibilidad (`online`, `offline`, `visibilitychange`).
   - Los errores de una consulta (`4xx`, `500`, `504`, etc.) se informan como alerta de consulta con su código
     HTTP estándar y acción de reintento, sin apagar el indicador verde si `/health` confirma servicio activo.
3. **Arquitectura Hexagonal y 100% SOLID en `@mapeo/shared`:**
   - **Dominio (`domain/http/`):** `ApiError`, `classifyHttpStatus`, `parseRetryAfterMs`, `ConnectivitySnapshot`,
     `evaluateHealthProbe`, `RetryPolicy`. Cero dependencias de React o `fetch`.
   - **Puertos (`application/ports/`):** `HttpTransportPort`, `HealthCheckPort`, `NetworkMonitorPort`,
     `ClockPort` (ISP + DIP).
   - **Servicios (`application/services/`):** `ResilientHttpClient` (reintentos solo en operaciones idempotentes
     con backoff exponencial + *jitter* + soporte `Retry-After`) y `BackendConnectivityMonitor` (sondeo
     adaptativo pausado en pestañas ocultas).
   - **Adaptadores (`infrastructure/http/`):** `FetchHttpTransportAdapter`, `FastApiHealthAdapter`,
     `BrowserNetworkMonitorAdapter`, `SystemClockAdapter`, `StandardHttpRetryPolicy`.
   - **UI / Hooks (`hooks/`, `components/ui/`):** `useBackendConnectivity` y `BackendStatusIndicator`
     compartidos por `mapeo-frontend` y `loader`.

## Consecuencias

- **Pro:** Desaparecen los falsos "Sin conexión" por consultas pesadas; diagnóstico preciso por código HTTP
  estándar; reconexión automática adaptativa sin sobrecargar el servidor; 100% testeable de forma determinista
  inyectando `ClockPort` y `HttpTransportPort`; paridad total entre `mapeo-frontend` y `loader`.
- **Con:** Consultas extremadamente lentas del servidor dependen ahora de la cancelación explícita del usuario
  o del timeout propio del servidor/proxy (`408`/`504`). Se mitiga mostrando estado de carga activo y botón de
  reintento/cancelación según contexto.

## Trazabilidad en Código

- `frontend/packages/shared/src/domain/http/` (`HttpError.ts`, `ConnectivityState.ts`, `ResiliencePolicy.ts`)
- `frontend/packages/shared/src/application/ports/` (`HttpTransportPort.ts`, `HealthCheckPort.ts`,
  `NetworkMonitorPort.ts`, `ClockPort.ts`)
- `frontend/packages/shared/src/application/services/` (`ResilientHttpClient.ts`,
  `BackendConnectivityMonitor.ts`)
- `frontend/packages/shared/src/infrastructure/http/` (`FetchHttpTransportAdapter.ts`,
  `FastApiHealthAdapter.ts`, `BrowserNetworkMonitorAdapter.ts`, `SystemClockAdapter.ts`,
  `StandardHttpRetryPolicy.ts`)
- `frontend/packages/shared/src/hooks/useBackendConnectivity.ts`
- `frontend/packages/shared/src/components/ui/BackendStatusIndicator.tsx`
- `frontend/mapeo-frontend/src/api/httpClient.ts`, `mastersApi.ts`, `App.tsx`
- `frontend/loader/src/App.tsx`
