# Plan de Implementación Detallado: Arquitectura Hexagonal, SOLID y Patrones de Diseño para Maestros de Datos

> **Estado General del Plan:** 🟢 100% COMPLETADO Y VERIFICADO
> **Ubicación Backend Destino:** `C:\proyectos\new_mapeo\backend\src`
> **Referencia de Especificación:** `ESPECIFICACION_PROCESAMIENTO_INVENTARIOS_Y_MAESTROS_V2.md` y `performance_excel_report.md`

---

## 1. Principios SOLID y Patrones de Diseño Aplicados

| Principio / Patrón | Aplicación Concreta en `C:\proyectos\new_mapeo\backend\src` |
| --- | --- |
| **S — Single Responsibility (SRP)** | Cada cargador de carpeta local (`01-Inventarios`, `00-Pivot`, `02-Agrupa`, `03-RES-REC`, `04-KMZ`, `05-PA`), cada motor de cruce (Join), cada motor vectorial Polars y cada caso de uso vive en su propia clase con una única razón de cambio. |
| **O — Open/Closed (OCP)** | Nuevos marcos regulatorios (`SEC`, `PRMS`), nuevos lectores Excel (`fastexcel` vs `polars`) o nuevos niveles de cruce se agregan extendiendo estrategias/eslabones sin modificar los casos de uso existentes. |
| **L — Liskov Substitution (LSP)** | Todos los adaptadores de archivos Excel/XLSB/KMZ y sus decoradores de caché (RAM y Apache Parquet) implementan estrictamente los contratos (`Protocol`) definidos en `src/domain/ports/`. |
| **I — Interface Segregation (ISP)** | En lugar de un puerto monolítico, se definen 7 puertos granulares en `src/domain/ports/master_loaders.py` (`IInventoryWorkbookLoaderPort`, `IPivotLookupLoaderPort`, `ITypeWellLoaderPort`, `ITechnicalVolumeLoaderPort`, `IResRecLoaderPort`, `IKmzGeometryLoaderPort`, `IAnnualPlanLoaderPort`). |
| **D — Dependency Inversion (DIP)** | Los casos de uso en `src/application/use_cases/` dependen exclusivamente de abstracciones (`src/domain/ports/` y `src/domain/services/`), inyectadas vía contenedor en FastAPI. |
| **Patrón Ports & Adapters (Hexagonal)** | Separación estricta en 3 anillos: `domain` (entidades, value objects, puertos, servicios puros y motores Polars), `application` (casos de uso con `run_in_threadpool` y DTOs), `infrastructure` (adaptadores `openpyxl`/`pyxlsb`, `PolarsParquetCacheDecorator`, `PolarsXlsxWriterStreamingExporter` y `zipfile`/KML). |
| **Patrón Chain of Responsibility** | Resolutor jerárquico en cascada para los cruces `Inventario ↔ 01_Hub y AdR.xlsx` (3 niveles de prioridad) e `Inventario ↔ 05-PA` (llave compuesta `UMR||DBU` con fallback a `DBU` único). |
| **Patrón Strategy** | Estrategias intercambiables para Marco Regulatorio (`SEC` vs `PRMS`), Escalamiento de Curvas Pozo Tipo (`P50` vs `P90`) y Lector Excel (`FastExcelPolarsReaderStrategy`). |
| **Patrón Decorator** | `FileSignatureCacheDecorator` (L1 RAM) y `PolarsParquetCacheDecorator` (L1 RAM + L2 `.parquet` columnar con `zstd`) cachean según firma `(path, st_size, st_mtime_ns)` sin contaminar el parser con lógica de caché. |

---

## 2. Tablero de Progreso Paso a Paso (Checklist Evolutivo)

- [x] **Fase 0 — Relevamiento y Especificación V1/V2** *(Completado)*
  - Análisis de las 6 carpetas locales, métodos de `app.py` / `src/` y brechas en `new_mapeo/backend`.
- [x] **Fase 1 — Capa de Dominio: Entidades, Value Objects y Puertos (`src/domain/`)** *(Completado)*
  - [x] [masters.py](file:///C:/proyectos/new_mapeo/backend/src/domain/entities/masters.py): 13 Value Objects y Entidades inmutables para los 6 maestros (incluyendo `ArpsDeclineParameters` y `SourceVersionDescriptor`).
  - [x] [master_loaders.py](file:///C:/proyectos/new_mapeo/backend/src/domain/ports/master_loaders.py): 7 contratos `Protocol` segregados (ISP/DIP).
- [x] **Fase 2 — Servicios Puros de Dominio: Motores de Cruce, Estrategias y Cálculos (`src/domain/services/`)** *(Completado)*
  - [x] [join_engines.py](file:///C:/proyectos/new_mapeo/backend/src/domain/services/join_engines.py): Chain of Responsibility (`Hub/AdR` y `PA`), Strategy (`SEC/PRMS` y `P50/P90`), exclusión `UPS`, mediana de `Long` por `Pozo DBU` y test espacial *Point-in-Polygon*.
- [x] **Fase 3 — Adaptadores de Infraestructura para las 6 Carpetas Locales (`src/infrastructure/loaders/`)** *(Completado)*
  - [x] [masters_filesystem_adapters.py](file:///C:/proyectos/new_mapeo/backend/src/infrastructure/loaders/masters_filesystem_adapters.py): Adaptadores reales para `00-Archivos_Pivot`, `01-Inventarios` (7 etapas completas), `02-Agrupa Pozos`, `03-RES-REC` (con soporte nativo `.xlsb`), `04-Poligonos KMZ` y `05-PA`, más `FileSignatureCacheDecorator`.
- [x] **Fase 4 — Casos de Uso y Endpoints FastAPI (`src/application/use_cases/` y `backend/main.py`)** *(Completado)*
  - [x] [masters_pipeline.py](file:///C:/proyectos/new_mapeo/backend/src/application/use_cases/masters_pipeline.py): Implementación de los casos de uso `UC-01` a `UC-16` y montaje en [backend/main.py](file:///C:/proyectos/new_mapeo/backend/main.py).
- [x] **Fase 5 — Verificación Real contra Archivos Locales y Documentación** *(Completado)*
  - [x] Verificación en vivo contra las 6 carpetas reales (`00-Archivos_Pivot`: 86 + 1.434 registros; `01-Inventarios`: 140 archivos; `02-Agrupa Pozos`: 146 archivos; `03-RES-REC`: 10 archivos con 6.009 registros `.xlsb`; `04-Poligonos KMZ`: 11 archivos; `05-PA`: 740 registros).
- [x] **Fase 6 — Los 5 Motores de Cálculo Analítico (`src/domain/services/calculation_engines.py` + `UC-09`..`UC-12`)** *(Completado)*
  - [x] `QaqcAuditDomainService` (`UC-09`), `ClassificationSummaryDomainService` (`UC-10`), `LegendAndCategoryBalanceDomainService` (`UC-11`), `WellEurAndGorAnalyticsDomainService` (`UC-12`) y `VolumetricAggregationDomainService` (`UC-05`/`UC-06`).
- [x] **Fase 7 — Las 5 Piezas Complementarias (`UC-13`..`UC-15`, Parámetros Arps y `.xlsb` Nativo)** *(Completado)*
  - [x] Árbol de versiones históricas (`UC-13`), Actividad por Año y frames de animación (`UC-14`), Centroides espaciales `AdR/Área` (`UC-15`), extracción de los 6 parámetros Arps + longitudes de referencia (`3000 m / 4500 m`) y lectura binaria nativa `.xlsb` (`pyxlsb` sobre `03-RES-REC/SEC`, 6.009 registros).
- [x] **Fase 8 — Motor Vectorial de Alta Performance (`Polars 2.0` + `PyArrow 26.0` + `XlsxWriter 3.2.9` + `run_in_threadpool`)** *(Completado)*
  - [x] [polars_vector_engines.py](file:///C:/proyectos/new_mapeo/backend/src/domain/services/polars_vector_engines.py): cómputo vectorial Rust SIMD en **54.69 ms** (KPIs + Hash-Join EUR + Centroides + Agregación RES-REC).
  - [x] [polars_excel_adapters.py](file:///C:/proyectos/new_mapeo/backend/src/infrastructure/loaders/polars_excel_adapters.py): caché binario columnar Apache Parquet (`.parquet` con `zstd`, ADR-008) y exportación Excel en memoria con `XlsxWriter + BytesIO + StreamingResponse` (`UC-16`, **117.88 ms**, ADR-005).
  - [x] [load_inventory.py](file:///C:/proyectos/new_mapeo/backend/src/application/use_cases/load_inventory.py): pipeline de upload Excel de alta performance en **789.05 ms** para 616 pozos reales.
  - [x] [DER_v1.md](file:///C:/proyectos/new_mapeo/mockup-react/DER_v1.md): modelo relacional ANSI SQL completo (14 tablas, 100% de columnas auditadas, ciclo `DRAFT` → `ACTUAL` → `HISTORICO` por quarter `Q1..Q4`).
- [x] **Fase 9 — Paridad 100% Backend (`UC-17`..`UC-19`, KMZ Avanzado) y Conexión en Vivo `mockup-react`** *(Completado)*
  - [x] **KMZ Avanzado (`UC-07`)**: extracción de huecos `innerBoundaryIs` (`holes_xy`), estilos KML (`ABGR → RGB/RGBA`) y proyección Gauss-Krüger (`pyproj` / Transverse Mercator `EPSG:22182`) verificada sobre `AREAS.kmz` (`66` placemarks).
  - [x] **Gun Barrel 2D (`UC-17`)**: `GunBarrelDomainService` con `t_Nivel`, línea guía `X`/`Y`, tolerancia `[m]`, eje automático y espaciamiento entre vecinos (`/api/v1/masters/gunbarrel`, **1.0 ms**).
  - [x] **Exportación Binaria Animación (`UC-18`) y TSV (`UC-19`)**: `PillowAnimationExporterAdapter` (`.gif`, `.pptx`, `.zip`) y `export_dataframe_to_tsv_bytes` (**6.91 ms**).
  - [x] **Frontend React conectado en vivo**: [mastersApi.ts](file:///C:/proyectos/new_mapeo/mockup-react/src/api/mastersApi.ts), proxy `/api` en `vite.config.ts`, `App.tsx`, `Sidebar.tsx`, `MapeoTab.tsx`, `PozosTipoTab.tsx`, `ResRecTab.tsx` y `TecnicosTab.tsx` compilados sin errores (`tsc -b && vite build`).
