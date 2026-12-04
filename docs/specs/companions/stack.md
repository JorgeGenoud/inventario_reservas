# Stack Tecnológico Verificado (Estado Actual — 30/11/2026)

> **Fuente verificada:** `requirements.txt`, `frontend/mapeo-frontend/package.json`, `frontend/loader/package.json`, `packages/` y `backend/src/config/`.

## 1. Backend (Python 3.12+ / 3.14, `requirements.txt`)

| Capa | Paquete | Versión Verificada | Propósito | ADR |
|---|---|---|---|---|
| **API Framework** | `fastapi` | `0.163.2` | REST API `/api/v1/*`, OpenAPI, lifespan, DI | 001 |
| **ASGI Server** | `uvicorn` | `0.54.0` | Servidor ASGI (`127.0.0.1:8000`) | 001, 021 |
| **Validación / Settings** | `pydantic` / `pydantic-settings` | `2.14.3` / `2.16.3` | DTOs, configuración `.env` | 001 |
| **ORM** | `SQLAlchemy` | `2.1.9` | ORM 2.0 portable Dual-DBMS, `URL.create` | 004, 026, 027 |
| **Migraciones** | `alembic` | `1.20.1` | Migraciones portables `initial` → `v15` | 004, 027 |
| **Drivers MariaDB** | `PyMySQL` / `asyncmy` | `1.2.4` / `0.2.18` | Conexión sync/async MariaDB | 004, 027 |
| **Driver SQL Server** | `pyodbc` | `5.5.0` | Conexión síncrona ODBC Driver 18/17 SQL Server (`aioodbc` opcional, no instalado) | 026, 027 |
| **Motor Vectorial** | `polars` | `2.1.0` | Cómputo columnar SIMD Rust | 002 |
| **Zero-Copy Arrow** | `pyarrow` | `26.0.1` | Intercambio columnar y Parquet | 002, 003 |
| **Lectura Excel / XLSB** | `fastexcel` / `openpyxl` / `pyxlsb` | `0.21.0` / `3.1.5` / `1.0.10` | `.xlsx`, `.xlsm` y `.xlsb` nativo | 002, 014 |
| **Escritura Excel** | `xlsxwriter` | `3.3.1` | Exportación streaming en `BytesIO` | 005 |
| **Geodesia / CRS** | `pyproj` | `3.8.0` | Reproyección WGS84 ↔ EPSG:22182 | 015 |
| **Animación / PPTX** | `pillow` / `python-pptx` | `13.0.0` / `1.0.2` | Exportación GIF/PNG/PPTX/ZIP | 013 |
| **Logging** | `structlog` | `26.1.0` | Logging estructurado | 022 |
| **Testing** | `pytest` / `pytest-asyncio` / `pytest-mock` / `httpx` | `9.2.0` / `1.5.0` / `3.17.0` / `0.28.1` | Pruebas unitarias, contrato y API | — |

> **Nota sobre `packages/`:** El repositorio incluye wheels locales en `packages/` para instalación reproducible en entornos corporativos con acceso restringido a internet.

## 2. Dual-Frontend (`frontend/mapeo-frontend` y `frontend/loader`)

| Capa | Paquete | Versión Verificada | Propósito | ADR |
|---|---|---|---|---|
| **UI Framework** | `react` / `react-dom` | `^19.0.0` | SPA analítica (`:5174`) y cargador (`:5173`) | 008, 009, 028 |
| **Component Library** | `@mui/material` / `@mui/icons-material` | `^9.5.0` | Componentes UI, modales, chips, alertas, tablas | 028 |
| **Styling Engine** | `@emotion/react` / `@emotion/styled` | `^11.14.0` / `^11.14.1` | Motor de estilos MUI + `streamlit.css` | 028 |
| **Build Tool** | `vite` / `@vitejs/plugin-react` | `^6.0.5` / `^4.3.4` | Dev server, proxy `/api`, bundle prod | 021, 028 |
| **Lenguaje** | `typescript` | `~5.7.2` | Tipado estático estricto (`tsc -b`) | 008 |
| **HTTP / SSE** | `fetch` + `EventSource` (nativo) | Web API | API client y progreso en tiempo real SSE | 028 |
| **Mapa Vectorial** | SVG nativo (`InteractiveWellMap.tsx`) | — | Proyección isotrópica 1:1 EPSG:22182 | 008, 015 |

## 3. Bases de Datos Soportadas (Dual-DBMS)

| Motor | Versiones Soportadas | Puerto por Defecto | Particularidades Implementadas |
|---|---|---|---|
| **MariaDB** | `10.6+` / `11.x` | `3306` | `InnoDB`, `utf8mb4_unicode_ci`, `DATETIME(6)`, `LONGTEXT` + `JSON_VALID`, `FOR UPDATE` |
| **Microsoft SQL Server** | `2019` / `2022` / `Azure SQL` | `1433` | `NVARCHAR`/`NCHAR`, `DATETIME2(6)`, `NVARCHAR(MAX)` + `ISJSON=1`, índice filtrado `WHERE active_actual_key IS NOT NULL`, `WITH (UPDLOCK, ROWLOCK)`, `MERGE WITH (HOLDLOCK)`, chunking TDS < 2.100 parámetros |
