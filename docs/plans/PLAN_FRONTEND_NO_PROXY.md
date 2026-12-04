# Plan de Trabajo: FastAPI como Servicio Windows + Frontend Resiliente a Proxy Corporativo (Sin Bypass de DNS)

- **Autor:** Winston (System Architect — BMAD)
- **Fecha:** 2026-11-30
- **Restricciones reales del entorno:**
  1. En el servidor **solo corre Python / FastAPI como servicio Windows** (sin IIS, sin Nginx, sin Node/Vite).
  2. La app tendrá un **DNS corporativo asociado**.
  3. **NO es posible pedir bypass del DNS en el proxy/PAC corporativo** → el tráfico de los usuarios **pasará a través del proxy corporativo**, por lo que la aplicación debe ser **100% resiliente a proxy por diseño**.

---

## 1. Arquitectura Objetivo (Single-Origin + Proxy-Resilient)

```mermaid
flowchart LR
    USR["Navegador Usuario"] -->|"HTTPS 443 / HTTP 80<br/>https://<tu-dns>"| CORP["Proxy Corporativo<br/>(sin bypass de DNS)"]
    CORP -->|"Mismo origen<br/>(cero CORS / cero OPTIONS)"| API["Windows Service<br/>Uvicorn + FastAPI (1 worker)"]
    API -->|"/api/v1/* (no-store + SSE heartbeat)"| ROUTERS["Routers FastAPI"]
    API -->|"/ y /assets/* (SPA Static)"| DIST["frontend/mapeo-frontend/dist/"]
    ROUTERS -->|ODBC 1433 / TCP 3306| DB["SQL Server / MariaDB"]
```

### Por qué esta arquitectura funciona *a través* del proxy corporativo sin pedir cambios a IT
1. **Un único servicio FastAPI sirve `dist/` + `/api/v1/*` (Mismo Origen):**
   - Cero Vite / Node en el servidor.
   - Al compartir origen bajo el DNS, **no existen preflights CORS (`OPTIONS`)** ni bloqueos de `Content-Disposition` en descargas Excel/TXT.
   - El mismo `dist/` compilado funciona en cualquier DNS sin recompilar.
2. **Resiliencia real en Progreso de Ingesta (SSE + Fallback a Polling automático):**
   - Los proxies corporativos frecuentemente bufferean o cortan streams `text/event-stream` (SSE) por *idle timeout*.
   - **Backend (`async_jobs_router.py`):** emite *heartbeats* SSE (`: keep-alive\n\n` cada 15s) + header `Cache-Control: no-cache, no-transform` para evitar timeouts y compresión intermedia.
   - **Frontend (`XhrSseIngestionAdapter.ts`):** si `EventSource` se corta o falla antes de `COMPLETED`/`FAILED`, cambia automáticamente a **polling periódico (`GET /api/v1/jobs/{job_id}` cada 2s)** hasta el estado terminal. Aunque el proxy bloquee SSE al 100%, la UI sigue mostrando el progreso sin romperse.
3. **Anti-caché estricto para `/api/*`:**
   - Middleware en `backend/main.py` agrega `Cache-Control: no-store, no-cache, must-revalidate` y `Pragma: no-cache` a todas las respuestas `/api/*` para impedir que el proxy corporativo sirva datos viejos de `/config`, `/masters/versions` o `/jobs/{id}`.
4. **Puerto estándar (`443` HTTPS o `80`) + `--workers 1`:**
   - Usar puerto estándar evita bloqueos de puertos altos (`:5174`/`:8000`) en proxies corporativos; HTTPS crea un túnel `CONNECT` limpio.
   - Uvicorn corre con `--workers 1` (obligatorio mientras `_JOB_REPO`, `_PROGRESS_BUS` y `_db_mem_cache` estén en memoria del proceso).
5. **`NO_PROXY` solo local en el servidor (bajo tu control):**
   - En el servidor Windows (nivel `Machine` o configuración del servicio), `NO_PROXY=127.0.0.1,localhost,::1` y `no_proxy=127.0.0.1,localhost,::1` para que healthchecks/scripts locales del servidor no salgan por el proxy.

---

## 2. Plan de Trabajo en Fases

### Fase 1 — Frontend: `apiConfig.ts` Agnóstico a DNS + Fallback Polling ante Proxy
1. **[NEW] `frontend/mapeo-frontend/src/vite-env.d.ts`:** Tipado de `ImportMetaEnv.VITE_API_BASE_URL`.
2. **[NEW] `frontend/mapeo-frontend/src/config/apiConfig.ts`:**
   - Lee `import.meta.env.VITE_API_BASE_URL` (si está definido en `.env.development`) o `""` (mismo origen `/api/v1` en producción bajo el DNS).
   - Expone `API_BASE_URL` y `buildApiUrl(path: string)`.
3. **[MODIFY] `frontend/mapeo-frontend/.env` + [NEW] `.env.development` / `.env.production`:**
   - `.env.development`: `VITE_API_BASE_URL=http://127.0.0.1:8000` (dev local directo sin proxy Vite).
   - `.env.production`: `VITE_API_BASE_URL=` (vacío → mismo origen bajo el DNS en FastAPI).
   - Eliminar la variable redundante `VITE_BACKEND_URL`.
4. **[MODIFY] `frontend/mapeo-frontend/vite.config.ts`:** Eliminar `server.proxy`.
5. **[MODIFY] `frontend/mapeo-frontend/src/api/mastersApi.ts` y `AppConfigContext.tsx`:** Reemplazar los `/api/v1` hardcodeados por `buildApiUrl(...)` / `API_BASE_URL`.
6. **[MODIFY] `frontend/mapeo-frontend/src/infrastructure/api/XhrSseIngestionAdapter.ts`:**
   - Usar `buildApiUrl(...)`.
   - Reemplazar el fallback one-shot en `es.onerror` por **polling automático cada 2s** contra `GET /api/v1/jobs/{job_id}` (con límite de errores consecutivos y limpieza al cerrar) hasta `COMPLETED` o `FAILED`.

---

### Fase 2 — Backend FastAPI: SPA Static Hosting + Anti-Caché Proxy + SSE Heartbeat
1. **[MODIFY] `backend/src/config/settings.py`:**
   - Agregar `serve_frontend_dist: bool = True`, `frontend_dist_dir: Optional[str] = None`, `ssl_certfile: Optional[str] = None`, `ssl_keyfile: Optional[str] = None`.
2. **[MODIFY] `backend/main.py`:**
   - Agregar `expose_headers=["Content-Disposition"]` en `CORSMiddleware` (para dev sin proxy).
   - Agregar middleware anti-caché para `/api/*`: `Cache-Control: no-store, no-cache, must-revalidate` y `Pragma: no-cache`.
   - Montar `dist/assets` y fallback SPA a `dist/index.html` **después de los routers `/api/v1`** (excluyendo `/api`, `/docs`, `/redoc`, `/openapi.json`, `/health`).
   - En `__main__`, pasar `proxy_headers=True`, `ssl_certfile`/`ssl_keyfile` (si están configurados) y desactivar `reload` cuando `app_env == "production"`.
3. **[MODIFY] `backend/src/application/use_cases/async_jobs_router.py`:**
   - En `GET /api/v1/jobs/{job_id}/events`: emitir heartbeat SSE (`: keep-alive\n\n`) cada 15s usando `asyncio.wait_for` y devolver `Cache-Control: no-cache, no-transform` + `X-Accel-Buffering: no`.

---

### Fase 3 — Guía Operativa del Servicio Windows (`docs/deploy/`)
1. **[NEW] `docs/deploy/SERVICIO_WINDOWS_FASTAPI_NOPROXY.md`:**
   - Configuración del servicio Windows (NSSM / WinSW) con `uvicorn main:app --host 0.0.0.0 --port <puerto> --workers 1 --proxy-headers`.
   - Seteo de `NO_PROXY=127.0.0.1,localhost,::1` y `no_proxy=127.0.0.1,localhost,::1` a nivel `Machine` / servicio (solo para tráfico local del servidor).
   - Parámetros de `.env` de producción (`APP_ENV=production`, `RELOAD=false`, `SERVE_FRONTEND_DIST=true`, `SSL_CERTFILE`/`SSL_KEYFILE`).

---

### Fase 4 — Verificación Integral
1. `cd frontend/mapeo-frontend && npm run build` (verifica TypeScript + `dist/`).
2. Probar FastAPI sirviendo `dist/` directamente (sin Vite corriendo): carga SPA, `/api/v1/config`, `/masters/tecnicos`, `/masters/resrec`, descarga Excel/TXT, y subida con SSE + simulación de corte SSE → polling automático.
3. Probar dev local (`vite dev` sin `server.proxy` contra `http://127.0.0.1:8000`).
4. `python -m pytest backend/tests -q` (suite completa en verde).
