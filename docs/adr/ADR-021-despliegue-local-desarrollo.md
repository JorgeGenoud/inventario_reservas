# ADR-021 — Despliegue Local de Desarrollo: FastAPI + Dual-DBMS + Dual-Frontend Vite

- **Estado:** `ACCEPTED / IMPLEMENTED` — Actualizado: `2026-11-30`
- **Previene:** complejidad innecesaria de orquestación de contenedores en desarrollo local; discrepancias de puertos o CORS entre las dos aplicaciones frontend; rotura de instalaciones en entornos corporativos sin acceso a PyPI.

## Contexto

El equipo desarrolla y prueba localmente sobre estaciones Windows corporativas con restricciones de red y necesidad de depuración rápida entre backend Python, dos SPAs React y dos motores de base de datos.

## Decisión

El entorno de desarrollo local opera en modo **nativo sin contenedores** con los siguientes componentes y puertos canónicos:

- **Backend FastAPI (`:8000`):** `.\venv\Scripts\python.exe backend/main.py` (o `uvicorn main:app --host 127.0.0.1 --port 8000 --reload`) sirviendo `/api/v1/*`, `/docs` y `/redoc`.
- **Frontend Analítico (`frontend/mapeo-frontend`, `:5174`):** `npm run dev` (Vite 6 + React 19 + MUI 9) con proxy `/api` → `http://127.0.0.1:8000`.
- **Frontend Cargador (`frontend/loader`, `:5173`):** `npm run dev` (Vite 6 + React 19 + MUI 9) con proxy `/api` → `http://127.0.0.1:8000`.
- **Base de Datos Dual-DBMS:** MariaDB (`127.0.0.1:3306`, por defecto) o Microsoft SQL Server (`1433`), seleccionable mediante `.env` (variables y drivers ODBC detallados en [SPEC-010](../specs/SPEC-010-soporte-dual-dbms-sqlserver-mariadb.md)).
- **CORS:** `http://localhost:5173`, `http://127.0.0.1:5173`, `http://localhost:5174`, `http://127.0.0.1:5174` y `http://localhost:3000` habilitados por defecto en `settings.py`.
- **Dependencias Offline-Ready:** `requirements.txt` fijado y espejo de wheels en `packages/` para instalación reproducible en redes restringidas.

## Consecuencias

- **Pro:** Arranque nativo en <10 s; depuración directa con breakpoints; cambio inmediato entre MariaDB y SQL Server vía `.env`; reproducibilidad offline mediante `packages/`.
- **Con:** Requiere instalación local de MariaDB o SQL Server (+ ODBC Driver 18/17) y Node.js 20+. Contenerización y despliegue productivo continúan diferidos ([ADR-022](ADR-022-decisiones-infraestructura-deferred.md)).

## Trazabilidad en Código

- `MANUAL_ARRANQUE_APAGADO.md`, `requirements.txt`, `packages/`
- `backend/main.py`, `backend/src/config/settings.py`
- `frontend/mapeo-frontend/vite.config.ts`, `frontend/loader/vite.config.ts`
