# Contratos API Vigentes — Endpoints `/api/v1/*` (30/11/2026)

> **Fuente verificada:** `backend/main.py` y los 9 routers montados bajo `/api/v1` en `backend/src/application/use_cases/`. Los esquemas Pydantic completos y ejemplos interactivos se consultan en tiempo real en **`http://127.0.0.1:8000/openapi.json`**, `/docs` y `/redoc`.

- **Base URL desarrollo:** `http://127.0.0.1:8000/api/v1`
- **Proxies Frontend:** `mapeo-frontend` (`http://localhost:5174/api/v1`), `loader` (`http://localhost:5173/api/v1`)
- **Códigos de error estándar:** `400` (validación de negocio/parámetros), `404` (recurso o `job_id` inexistente), `409` (conflicto de estado), `422` (esquema Pydantic inválido), `500` (error interno).

## 1. Salud y Raíz (`backend/main.py`)
| Método | Ruta | Descripción |
|---|---|---|
| `GET` | `/` | Metadatos básicos de la API |
| `GET` | `/health`, `/api/v1/health` | Verifica conectividad al DBMS activo (`dbms`, `database_connected`, `database`, `environment`) |
| `GET` | `/api/v1/` | Índice de la API v1 |
| `GET` | `/api/v1/test` | Endpoint de verificación rápida (*smoke check*) |

## 2. Configuración Global y Rollover (`config_router.py`)
| Método | Ruta | Descripción |
|---|---|---|
| `GET` | `/api/v1/config` | Devuelve la configuración vigente (`q_actual` y `anio_actual`) |
| `PATCH` | `/api/v1/config` | Actualización administrativa de propiedades validadas en `App_config` (RAM + BD) |
| `POST` | `/api/v1/config/rollover-quarter` | Rollover trimestral irreversible (`ACTUAL → HISTORICO`, `DRAFT → ACTUAL`, `q_actual`, y `anio_actual + 1` en `Q4 → Q1`) |

## 3. Ingesta Asíncrona y Progreso SSE (`async_jobs_router.py`)
| Método | Ruta | Descripción |
|---|---|---|
| `POST` | `/api/v1/jobs/ingestion` | Subida asíncrona (`202 Accepted`) para los 6 maestros; `draft` (`"TRUE"`/`"FALSE"`) obligatorio |
| `GET` | `/api/v1/jobs/{job_id}` | Consulta snapshot del estado actual del job (`404` si no existe) |
| `GET` | `/api/v1/jobs/{job_id}/events` | Stream SSE (`text/event-stream`). Cada evento emite `data: {"job_id", "status", "progress_pct", "stage", "message", ...}\n\n` hasta `COMPLETED` o `FAILED` |

## 4. Validación Estructural y QA/QC (`validation_router.py`)
| Método | Ruta | Descripción |
|---|---|---|
| `POST` | `/api/v1/validation/preflight-upload` | Validación estructural previa (*Dry-Run*) de archivos antes de ingesta |
| `GET` | `/api/v1/validation/qaqc/audit` | Ejecuta auditoría QA/QC Nivel 2 sobre el dataset actual |

## 5. Pipeline de Maestros y Motores Analíticos (`masters_pipeline.py`)

> **Nota de versiones:** Los endpoints `POST` de esta sección aceptan el contexto `versions` por dominio con `mode ∈ {"ACTUAL", "HISTORICO", "DRAFT"}`. **Nota de numeración:** `UC-18` no está montado en `masters_pipeline.py` (salto intencional de `UC-17` a `UC-19`).

| Método | Ruta | ID | Descripción |
|---|---|---|---|
| `GET` | `/api/v1/masters/status` | `UC-01` | Estado de los 6 maestros en BD (`DER_v1`) |
| `GET` | `/api/v1/filter/options` | `UC-02` | Opciones dinámicas de los 17 filtros del Sidebar |
| `POST` | `/api/v1/masters/inventory/enriched` | `UC-03` | Inventario enriquecido + 4 KPIs (`ACTUAL`, `HISTORICO` y `DRAFT`) |
| `POST` | `/api/v1/masters/pozos-tipo` | `UC-04` | Pozos Tipo (`02-Agrupa Pozos`), escalamiento P50/P90 y Arps |
| `POST` | `/api/v1/masters/tecnicos` | `UC-05` | Volúmenes Técnicos (Métrico/Imperial/BOE, FVU/FC + `POST FC`, resúmenes y perfiles) |
| `POST` | `/api/v1/masters/tecnicos/export` | `UC-05b` | Exportación dedicada TXT / Excel de Volúmenes Técnicos |
| `POST` | `/api/v1/masters/resrec` | `UC-06` | Balances Volumétricos `03-RES-REC` pivoteados con Polars LazyFrame |
| `GET` | `/api/v1/masters/kmz` | `UC-07` | Polígonos `04-Poligonos KMZ` con huecos (`innerBoundaryIs`), estilos y AdR vecina |
| `POST` | `/api/v1/masters/pa-compare` | `UC-08` | Cruce Reservas vs. Plan Anual (`05-PA`) por llave compuesta `UMR\|\|DBU` |
| `POST` | `/api/v1/masters/qaqc` | `UC-09` | Auditoría QA/QC (7 reglas de calidad) |
| `POST` | `/api/v1/masters/classification-summary` | `UC-10` | Resumen acumulativo `1P/2P/3P` y `1C/2C/3C` (`SEC`/`PRMS`) |
| `POST` | `/api/v1/masters/legends-and-balance` | `UC-11` | Leyenda Simple, Doble Entrada (`Año × Color`) y Balance `Previa × Nueva` |
| `POST` | `/api/v1/masters/well-eur-gor-analytics` | `UC-12` | Hash-Join O(1) Polars para EUR, subproductos y GOR |
| `GET` | `/api/v1/masters/versions` | `UC-13` | Árbol de versiones `ACTUAL`, `HISTORICO` (`Q4 → Q1`) y `available_drafts` |
| `POST` | `/api/v1/masters/activity-by-year` | `UC-14` | Actividad por año (Oil/Gas × Categoría) y frames de animación |
| `POST` | `/api/v1/masters/group-centroids` | `UC-15` | Centroides espaciales (mediana `X_LP`, `Y_LP`) por AdR o Área |
| `POST` | `/api/v1/masters/export/excel` | `UC-16` | Exportación Excel streaming multi-reporte (`XlsxWriter` + `BytesIO`) |
| `POST` | `/api/v1/masters/gunbarrel` | `UC-17` | Gun Barrel 2D con línea guía X/Y, tolerancia [m] y `t_Nivel` |
| `POST` | `/api/v1/masters/export/txt` | `UC-19` | Exportación streaming TSV multi-reporte |

## 6. Lotes, Promoción ACID e Ingesta Directa (`promote_inventory.py`, `load_inventory.py`)
| Método | Ruta | Descripción |
|---|---|---|
| `POST` | `/api/v1/load-inventory` | Carga directa de inventario en `DER_v1` |
| `GET` | `/api/v1/releases` | Lista lotes trimestrales (`DRAFT`, `ACTUAL`, `HISTORICO`, `REJECTED`) |
| `GET` | `/api/v1/releases/{release_id}` | Detalle de un lote |
| `GET` | `/api/v1/releases/{release_id}/audit` | Historial de auditoría de promoción |
| `POST` | `/api/v1/releases/{release_id}/promote` | Promoción atómica ACID `DRAFT → ACTUAL` |
| `POST` | `/api/v1/releases/{release_id}/reject` | Rechazo de lote `DRAFT` |
| `POST` | `/api/v1/promote/{release_id}/step1..step5` | Flujo paso a paso de validación, SHA-256, QA/QC, promoción y auditoría |

## 7. Consultas Auxiliares, Filtros y Exportación (`inventory_data.py`, `filter_data.py`, `export_data.py`) — *ACTIVE (compatibilidad)*
| Método | Ruta | Descripción |
|---|---|---|
| `GET` | `/api/v1/kpis` | 4 KPIs principales desde `DER_v1` + Polars |
| `POST` | `/api/v1/inventory/data` | Registros tabulares de inventario |
| `POST` | `/api/v1/map/wells` | Coordenadas vectoriales para Mapa 2D |
| `POST` | `/api/v1/gunbarrel` | Datos para Gun Barrel 2D |
| `POST` | `/api/v1/eur/data` | Datos para Mapa de Burbujas EUR |
| `POST` | `/api/v1/filter` / `GET /api/v1/filter/keys` | Filtros 37 KEYS |
| `GET` | `/api/v1/export/excel/{format_type}` | Exportación Excel por formato |
| `GET` | `/api/v1/export/txt/{format_type}` | Exportación TXT por formato |
