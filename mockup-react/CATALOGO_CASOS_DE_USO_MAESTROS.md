# Catálogo de Casos de Uso Implementados (`UC-01` a `UC-19` + `UC-UPLOAD`)

> **Módulos de Implementación:** [masters_pipeline.py](file:///C:/proyectos/new_mapeo/backend/src/application/use_cases/masters_pipeline.py) y [load_inventory.py](file:///C:/proyectos/new_mapeo/backend/src/application/use_cases/load_inventory.py) montados en [backend/main.py](file:///C:/proyectos/new_mapeo/backend/main.py) bajo el prefijo `/api/v1`.

---

## Resumen de Casos de Uso y Endpoints

| ID | Caso de Uso | Método y Ruta HTTP | Carpeta(s) / Maestro(s) que Procesa |
| --- | --- | --- | --- |
| **UC-01** | Auditoría y Estado de Carpetas Maestras | `GET /api/v1/masters/status` | Las 6 carpetas locales (`00` a `05`) |
| **UC-02** | Obtención de Opciones Dinámicas de los 17 Filtros | `GET /api/v1/filter/options` | `01-Inventarios` + `00-Archivos_Pivot` |
| **UC-03** | Consulta de Inventario Enriquecido y 4 KPIs Exactos | `POST /api/v1/masters/inventory/enriched` | `01-Inventarios` + `00-Archivos_Pivot` (`Hub/AdR` y `GOR/PoTi`) |
| **UC-04** | Consolidación y Escalamiento de Curvas de Pozos Tipo | `POST /api/v1/masters/pozos-tipo` | `02-Agrupa Pozos` (Maestro Pozos Tipo `P50`/`P90` + Arps) |
| **UC-05** | Consulta de Volúmenes Técnicos por UMR ID Activos (Polars) | `POST /api/v1/masters/tecnicos` | `01-Inventarios` (`UMR ID`) ↔ `02-Agrupa Pozos/{SEC,PRMS}` |
| **UC-06** | Consulta de Balances Volumétricos RES-REC por UMR ID (Polars + `.xlsb`) | `POST /api/v1/masters/resrec` | `01-Inventarios` (`UMR ID`) ↔ `03-RES-REC/{SEC,PRMS}` |
| **UC-07** | Extracción Geoespacial KMZ y Cruce de AdR Vecina | `GET /api/v1/masters/kmz` | `04-Poligonos KMZ` ↔ `01-Inventarios` (`Coord_LP`) |
| **UC-08** | Comparativa Reservas vs Plan Anual (PA) | `POST /api/v1/masters/pa-compare` | `01-Inventarios` ↔ `05-PA/DATOS PA.xlsx` (`UMR||DBU`) |
| **UC-09** | Auditoría QA/QC (7 Reglas de Calidad de Datos) | `POST /api/v1/masters/qaqc` | `01-Inventarios` + `t_Nivel` |
| **UC-10** | Resumen Acumulativo `1P/2P/3P` y `1C/2C/3C` (`SEC`/`PRMS`) | `POST /api/v1/masters/classification-summary` | `01-Inventarios` |
| **UC-11** | Leyenda Simple, Doble Entrada (`Año × Color`) y Balance `Previa × Nueva` | `POST /api/v1/masters/legends-and-balance` | `01-Inventarios` |
| **UC-12** | Hash-Join $O(1)$ en Polars: `EUR` por Pozo, Subproductos (`Fasb/NGL/Gasol`) y `GOR` | `POST /api/v1/masters/well-eur-gor-analytics` | `01-Inventarios` ↔ `PozosTipo` ↔ `00_GOR_PoTi.xlsx` |
| **UC-13** | Árbol de Versiones `ACTUAL` e `HISTORICO` (`Año / Trimestre`) | `GET /api/v1/masters/versions` | `01-Inventarios`, `02-Agrupa Pozos`, `03-RES-REC` |
| **UC-14** | Actividad por Año (`Oil/Gas × Categoría`) y Frames de Animación | `POST /api/v1/masters/activity-by-year` | `01-Inventarios` |
| **UC-15** | Centroides Espaciales (Mediana `X_LP, Y_LP` en Polars) por `AdR` o `Área` | `POST /api/v1/masters/group-centroids` | `01-Inventarios` + `00-Archivos_Pivot` |
| **UC-16** | Exportación Excel Streaming Multi-Reporte (`Polars + XlsxWriter + BytesIO`, ADR-005) | `POST /api/v1/masters/export/excel` | `01-Inventarios`, `QA/QC`, `Clasificación`, `Balance`, `PA` |
| **UC-17** | Gun Barrel 2D con Línea Guía `X/Y`, Tolerancia `[m]`, Eje Automático y `t_Nivel` | `POST /api/v1/masters/gunbarrel` | `01-Inventarios` + `t_Nivel` |
| **UC-18** | Exportación de Animación Anual a `.gif`, PowerPoint `.pptx` o `.zip` | `POST /api/v1/masters/animation/export` | `01-Inventarios` + `04-Poligonos KMZ` |
| **UC-19** | Exportación Streaming TXT Tabulado (TSV) Multi-Reporte con Polars | `POST /api/v1/masters/export/txt` | `01-Inventarios`, `QA/QC`, `Clasificación`, `Balance`, `PA` |
| **UC-UPLOAD** | Subida de Inventario en Alta Performance (`Polars + Parquet + Threadpool`, ADR-008) | `POST /api/v1/load-inventory` | Upload `.xlsm/.xlsx` → `Polars/Parquet` + MariaDB |

---

## Detalle de Cada Caso de Uso

### UC-01: Auditoría y Estado de Carpetas Maestras
- **Endpoint**: `GET /api/v1/masters/status`
- **Puerto / Adaptador**: `DataFoldersConfig`
- **Flujo**: Verifica la existencia y cantidad de archivos válidos (excluyendo temporales `~$`) en `00-Archivos_Pivot` (2 archivos), `01-Inventarios` (140 archivos), `02-Agrupa Pozos` (146 archivos), `03-RES-REC` (10 archivos), `04-Poligonos KMZ` (11 archivos) y `05-PA` (2 archivos).

### UC-02: Obtención de Opciones Dinámicas de los 17 Filtros del Sidebar
- **Endpoint**: `GET /api/v1/filter/options?marco=SEC&category_mode=NUEVA`
- **Puertos Invocados**: `IInventoryWorkbookLoaderPort`, `IPivotLookupLoaderPort`
- **Servicios de Dominio**: `PivotEnrichmentService.enrich_wells`
- **Flujo**: Carga el maestro de inventario enriquecido con `01_Hub y AdR.xlsx` y devuelve las listas únicas ordenadas para poblar los 17 `MultiSelect` de `Sidebar.tsx` (`hub`, `tipo_area`, `adr`, `area`, `fluido`, `archivo_fuente`, `tipo_inventario`, `umr_id`, `trimestre`, `nivel`, `poti`, `categoria`, `pad`, `pozo`, `anio`, `zona`, `cambio`).

### UC-03: Consulta de Inventario Enriquecido y 4 KPIs Exactos
- **Endpoint**: `POST /api/v1/masters/inventory/enriched`
- **Body**: `MultiFilterInventoryRequest` (soporta listas multi-valor para los 17 filtros, `marco` `SEC`/`PRMS`, `category_mode` `NUEVA`/`PREVIA`, `solo_con_cambio`).
- **Puertos Invocados**: `IInventoryWorkbookLoaderPort`, `IPivotLookupLoaderPort`
- **Servicios de Dominio**: `PivotEnrichmentService`, `PolarsVectorizedCalculationService.compute_kpis_vectorized`
- **Reglas de Negocio**:
  1. Ejecuta las 7 etapas del inventario (`Inicio` `B1:D4` y `V/X/Y`, `Inventario-Crono` fila 2, `dropna` de las 6 coordenadas, `Grosor`, `CambioFlag`, estandarización `t_Nivel`).
  2. Cruza en cascada (Chain of Responsibility) con `01_Hub y AdR.xlsx` (86 registros) y `00_GOR_PoTi.xlsx` (1.434 registros).
  3. Excluye filas `UPS` y calcula en Polars los 4 KPIs (`total_pozos`, `total_pads`, `total_landings` y `longitud_promedio_ponderada` consolidando repetidos por **mediana de `Pozo DBU`**).

### UC-04: Consolidación y Escalamiento de Curvas de Pozos Tipo (`P50` / `P90` + Arps)
- **Endpoint**: `POST /api/v1/masters/pozos-tipo`
- **Puerto Invocado**: `ITypeWellLoaderPort`
- **Entidad de Dominio**: `TypeWellCurveEntity.compute_eur_totals(escenario_pt)` y `ArpsDeclineParameters`
- **Reglas de Negocio**: Aplica `Factor_Escenario = 1 + Incr_P50/P90` en `P50` (o `1.0` en `P90`), integra los períodos mensuales con `DIAS_PROMEDIO_MES = 30.4167`, convierte a unidades imperiales con `FACTOR_M3_A_BBL = 6.28935` y devuelve los 6 parámetros hiperbólicos de Arps y longitudes de referencia (`3000 m / 4500 m`).

### UC-05: Consulta de Volúmenes Técnicos por `UMR ID` Activos (Vectorizado en Polars)
- **Endpoint**: `POST /api/v1/masters/tecnicos`
- **Puerto Invocado**: `ITechnicalVolumeLoaderPort`
- **Servicio de Dominio**: `PolarsVectorizedCalculationService.aggregate_tecnicos_vectorized`
- **Reglas de Negocio**: Extrae los `UMR ID` sobrevivientes en el inventario filtrado y pivotea en Polars los perfiles anuales de `02-Agrupa Pozos/{SEC,PRMS}` (`Salida_Inventario`) para la pestaña **Volumenes TÉCNICOS**.

### UC-06: Consulta de Balances Volumétricos `03-RES-REC` por `UMR ID` Activos (Polars + `.xlsb`)
- **Endpoint**: `POST /api/v1/masters/resrec`
- **Puerto Invocado**: `IResRecLoaderPort`
- **Servicio de Dominio**: `PolarsVectorizedCalculationService.aggregate_resrec_vectorized`
- **Reglas de Negocio**: Lee nativamente los archivos `.xlsb` y `.xlsx` de `03-RES-REC/{SEC,PRMS}` y agrupa en Polars los volúmenes por categoría y `UMR ID` para la pestaña **Volumenes RES-REC**.

### UC-07: Extracción Geoespacial KMZ y Cruce Espacial de `AdR` Vecina
- **Endpoint**: `GET /api/v1/masters/kmz?kmz_file=AREAS.kmz&attach_neighbor_adr=true`
- **Puerto Invocado**: `IKmzGeometryLoaderPort`
- **Servicio de Dominio**: `SpatialKmzDomainService.attach_predominant_adr`
- **Reglas de Negocio**: Descomprime el archivo `.kmz` (60 placemarks en `AREAS.kmz`), transforma coordenadas a Gauss-Krüger (`EPSG:22182`) y ejecuta el algoritmo *Point-in-Polygon* con los Landing Points `(lp_x, lp_y)` del inventario para determinar el `predominant_adr` de cada bloque vecino.

### UC-08: Comparativa Reservas vs Plan Anual (`05-PA`)
- **Endpoint**: `POST /api/v1/masters/pa-compare`
- **Puerto Invocado**: `IAnnualPlanLoaderPort`
- **Servicio de Dominio**: `AnnualPlanMatchingDomainService.compare_pa_vs_inventory`
- **Reglas de Negocio**: Carga los 740 registros de `05-PA/DATOS PA.xlsx` (hoja `PA`), calcula `Días a PEM` y `Estado PEM`, y empareja contra el inventario usando primero la llave compuesta `UMR ID || Pozo DBU` y como respaldo `Pozo DBU` único, clasificando cada pozo en `En Reservas y PA`, `Solo en Reservas` o `Solo en PA`.

### UC-09 a UC-16 y UC-UPLOAD: Motores Analíticos, Espaciales y Pipeline Polars/Parquet
- **UC-09 (`POST /api/v1/masters/qaqc`)**: Evalúa las 7 especificaciones `IQaqcRuleSpecification` sobre el inventario filtrado.
- **UC-10 (`POST /api/v1/masters/classification-summary`)**: Construye las tablas `1P/2P/3P` y `1C/2C/3C` por fluido (`Oil`, `Gas`, `Total`).
- **UC-11 (`POST /api/v1/masters/legends-and-balance`)**: Genera leyenda simple, por fluido, doble entrada `Año × Color` y matriz de migración `Previa × Nueva`.
- **UC-12 (`POST /api/v1/masters/well-eur-gor-analytics`)**: Ejecuta Hash-Join $O(1)$ en Polars (`compute_well_eur_join_vectorized`) entre pozos y curvas tipo, calculando subproductos (`Fasb`, `NGL`, `Gasolina`) y estadísticas descriptivas.
- **UC-13 (`GET /api/v1/masters/versions`)**: Lista el árbol de versiones `ACTUAL` e `HISTORICO/<Año>/<Trimestre>` en las carpetas `01`, `02` y `03`.
- **UC-14 (`POST /api/v1/masters/activity-by-year`)**: Calcula series anuales `Oil/Gas × Categoría` y frames acumulados para el reproductor de animación temporal.
- **UC-15 (`POST /api/v1/masters/group-centroids`)**: Calcula en Polars la mediana espacial `(X_LP, Y_LP)` por `AdR` o `Área` para las etiquetas grupales del mapa.
- **UC-16 (`POST /api/v1/masters/export/excel`)**: Exporta cualquier reporte (`inventory`, `qaqc`, `classification`, `balance`, `pa_compare`) a `.xlsx` en memoria (`Polars + XlsxWriter + BytesIO + StreamingResponse`) en **117.88 ms**.
- **UC-17 (`POST /api/v1/masters/gunbarrel`)**: Calcula el corte estratigráfico 2D (`GunBarrelDomainService`) con selección por `Línea vertical X` / `Línea horizontal Y`, tolerancia `[m]`, eje automático y espaciamiento horizontal entre vecinos.
- **UC-18 (`POST /api/v1/masters/animation/export`)**: Renderiza en servidor (`PillowAnimationExporterAdapter`) y descarga la animación anual como `.gif`, `.pptx` o `.zip` de PNGs en memoria.
- **UC-19 (`POST /api/v1/masters/export/txt`)**: Exporta en streaming TXT tabulado (`\t`) multi-reporte con Polars en **6.91 ms**.
- **UC-UPLOAD (`POST /api/v1/load-inventory`)**: Procesa un archivo Excel subido por el usuario en `run_in_threadpool`, aplica las 7 etapas de dominio, enriquece con `Hub/AdR` y `GOR/PoTi`, persiste un snapshot `.parquet` (`zstd`) y calcula los KPIs con Polars en **789.05 ms**.
