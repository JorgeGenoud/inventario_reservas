# ADR-019 — Versionado Histórico Independiente por Dominio Periódico (`ACTUAL` vs `< Año Actual`) — DBMS Agnóstico

- **Binds:** `lotes_carga_maestros`, `UC-13` (`/masters/versions`), `MultiFilterInventoryRequest.versions`, `masters_pipeline.py`, `Sidebar.tsx`
- **Prevents:** depender de carpetas locales en disco; aplicar `Año`/`Q` o estado `HISTORICO` a maestros globales (`Pivot`, `KMZ`, `PA`); ignorar en backend la selección `ACTUAL`/`HISTORICO` elegida en la UI
- **Rule:** El consumo en tiempo de ejecución proviene **exclusivamente de la base de datos relacional** (prohibido leer carpetas locales). La aplicación utiliza SQLAlchemy 2.0 portable (MariaDB y SQL Server):
  1. **Dominios periódicos independientes (`Inventario`, `Agrupa Pozos`, `RES-REC`):** Cada dominio selecciona independientemente su modo `ACTUAL`, `HISTORICO` (o `DRAFT` mediante el switch global de [ADR-029](ADR-029-modo-draft-operativo-y-aislamiento-estricto.md)). El selector de la UI (`Sidebar.tsx` → `versions`) viaja en `MultiFilterInventoryRequest.versions` y query params de `/filter/options` y `/masters/versions`, resolviendo en backend vía `resolve_effective_releases(..., mode, ejercicio_anio, quarter_code)`.
  2. **Maestros globales siempre vigentes (`00-Archivos_Pivot`, `04-Poligonos KMZ`, `05-PA`):** Carecen de `Año` y `Q`, por lo que permanecen siempre vigentes y accesibles en toda consulta sin importar si Inventario, Agrupa Pozos o RES-REC están en modo `ACTUAL`, `HISTORICO` o `DRAFT`.
- **Status:** [ADOPTED / UPDATED] — verificado en `backend/src/application/use_cases/masters_pipeline.py` (UC-01..UC-19), `inventory_data.py`, `frontend/mapeo-frontend/src/api/mastersApi.ts` y `Sidebar.tsx`.

## Consecuencias

- **Pro:** Flexibilidad total. Inventario Q3-2026 puede usar RES-REC Q2-2026 si es el disponible. Cada dominio evoluciona a su ritmo. Sin acoplamiento a un único motor de base de datos.
- **Con:** Complejidad en UI (selector por dominio). Posibles inconsistencias semánticas si el usuario combina trimestres distintos.
- **Adopción:** 100% implementado. `Sidebar.tsx` incluye selector de versiones históricas con banner dinámico.
