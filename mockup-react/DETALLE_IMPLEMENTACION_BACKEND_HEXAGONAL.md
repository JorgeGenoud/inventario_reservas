# Detalle Técnico de la Implementación Hexagonal en `C:\proyectos\new_mapeo\backend`

> **Fecha de Implementación y Verificación:** 19/11/2026
> **Estado:** 100% Implementado y Verificado contra los archivos reales de las 6 carpetas locales (`00-Archivos_Pivot`, `01-Inventarios`, `02-Agrupa Pozos`, `03-RES-REC`, `04-Poligonos KMZ`, `05-PA`), incluyendo los 8 motores analíticos/espaciales, las 5 piezas lógicas complementarias, la exportación binaria de animaciones (`GIF/PPTX/ZIP`) y TSV, el pipeline de alta performance con **Polars 2.0 + PyArrow 26.0 + XlsxWriter 3.2.9 + `run_in_threadpool`**, y la conexión en vivo desde `mockup-react` ([mastersApi.ts](file:///C:/proyectos/new_mapeo/mockup-react/src/api/mastersApi.ts)).

---

## 1. Mapa de Archivos Creados y Modificados

```text
C:\proyectos\new_mapeo\backend\
├── main.py                                                   # [MODIFICADO] Registra masters_pipeline_router en /api/v1
└── src\
    ├── domain\
    │   ├── entities\
    │   │   └── masters.py                                    # [NUEVO] 15 Entidades y Value Objects (6 maestros + DatasetRelease/Audit)
    │   ├── ports\
    │   │   ├── master_loaders.py                             # [NUEVO] 8 Puertos Protocol de ingesta/exportación (ISP / DIP)
    │   │   └── master_repositories.py                        # [NUEVO] 8 Puertos Protocol de repositorio SQL DER_v1 (ABM/Consultas)
    │   └── services\
    │       ├── join_engines.py                               # [NUEVO] Motores de cruce (Joins), KPIs y t_Nivel
    │       ├── calculation_engines.py                        # [NUEVO] Los 8 motores de cálculo analítico, Gun Barrel y espacial
    │       └── polars_vector_engines.py                      # [NUEVO] Motor vectorial Polars (Rust SIMD / ADR-003)
    ├── infrastructure\
    │   ├── loaders\
    │   │   ├── masters_filesystem_adapters.py                # [NUEVO] 6 Adaptadores Excel/XLSB/KMZ + Decorator de Caché
    │   │   └── polars_excel_adapters.py                      # [NUEVO] Parquet/Arrow Cache (ADR-008) + XlsxWriter/TSV/Pillow
    │   └── persistence\
    │       ├── models.py                                     # [NUEVO] 16 Modelos ORM SQLAlchemy 2.0 (DER_v1 MariaDB InnoDB)
    │       └── mariadb_repositories.py                       # [NUEVO] 8 Repositorios MariaDB + Promoción ACID DRAFT->ACTUAL->HISTORICO
    └── application\
        └── use_cases\
            ├── inventory_data.py                             # [MIGRADO] Consultas /kpis, /map/wells, /gunbarrel, /eur/data sobre DER_v1
            ├── load_inventory.py                             # [MIGRADO] Upload Excel Alta Performance en DRAFT por Quarter (Q1..Q4)
            ├── promote_inventory.py                          # [MIGRADO] ABM /api/v1/releases* + Promoción ACID DRAFT->ACTUAL->HISTORICO
            └── masters_pipeline.py                           # [NUEVO] Contenedor DI (DB DER_v1 + Polars) + 19 Casos de Uso (UC-01 a UC-19)
```

---

## 2. Anillo de Dominio (`src/domain/`)

### 2.1 Entidades y Value Objects (`src/domain/entities/masters.py`)
No posee ninguna dependencia de librerías de infraestructura (`openpyxl`, `pyxlsb`, `fastapi`, `pymysql`). Define:
- **Constantes físicas y de negocio**:
  - `DIAS_PROMEDIO_MES = 30.4167`
  - `FACTOR_M3_A_BBL = 6.28935`
- **`WellTrajectory` (`@dataclass(frozen=True)`)**:
  - Value Object inmutable con `boca_x`, `boca_y`, `lp_x`, `lp_y`, `ep_x`, `ep_y`.
  - `is_valid()`: garantiza que las 6 coordenadas existan, no sean `NaN` y sean distintas de `0.0`.
  - `horizontal_branch_length_m`: calcula $\sqrt{(ep_x - lp_x)^2 + (ep_y - lp_y)^2}$.
- **`WorkbookInicioMetadata` (`@dataclass(frozen=True)`)**:
  - Encapsula los metadatos extraídos de la hoja `Inicio`: `area` (`B1`), `fluido_principal` (`B2`), `trimestre` (`B3`), `umr_id` (`D4`), `adr` (`Columna V`), `fin_concesion` (`Columna Y`) y `ejercicio` (regex `r"(Q.*)$"` del nombre de archivo).
- **`InventoryWellEntity`**:
  - Entidad central del pozo con propiedades calculadas:
    - `cambio_flag_sec`: `cat_sec_previa != cat_sec_nueva`.
    - `cambio_detalle_sec`: `"Previa > Nueva"`.
    - `active_category(marco, category_mode)`: resuelve dinámicamente la categoría activa entre `SEC`/`PRMS` y `NUEVA`/`PREVIA`.
    - `is_ups_in_framework(marco)`: detecta `"UPS"`, `"OIL | UPS"` y `"GAS | UPS"` para excluirlos de KPIs, mapa y leyendas.
- **`HubAdrLookupRecord` y `GorPotiLookupRecord`**:
  - Registros normalizados de `00-Archivos_Pivot/01_Hub y AdR.xlsx` y `00_GOR_PoTi.xlsx`.
- **`TypeWellMonthlyPoint`, `ArpsDeclineParameters` y `TypeWellCurveEntity`**:
  - Representan cada curva mensual (`Periodo`, `oil_m3_d`, `gas_km3_d`), sus **6 parámetros hiperbólicos de Arps y longitudes de referencia** (`qi_qmax`, `t_qmax_mes`, `dei_anual`, `b_exponent`, `t_switch_mes`, `def_anual`, `long_referencia_m`, `long_max_pnd_m`) y sus factores (`incr_p50_p90`, `factor_fasb_bdp`, `factor_ngl_bdp`, `factor_gasol_bdp`).
  - `scenario_factor(escenario)`: devuelve `1.0 + incr_p50_p90` en `P50` y `1.0` en `P90`.
  - `compute_eur_totals(escenario)`: integra la curva mensual y calcula `eur_oil_km3`, `eur_oil_kbbl`, `eur_gas_mm3` y `eur_gas_kboe`.
- **`SourceVersionDescriptor`, `TechnicalVolumeRecord`, `ResRecVolumeRecord`, `KmzPlacemarkEntity`, `AnnualPlanWellEntity`**:
  - Entidades de versionado histórico (`ACTUAL` vs `HISTORICO/<Año>/<Versión>`) y de los maestros `02-Agrupa Pozos (Salida_Inventario)`, `03-RES-REC`, `04-Poligonos KMZ` y `05-PA` (con cálculo de `days_to_pem()` y clasificación `estado_pem()`).

---

### 2.2 Puertos del Dominio (`src/domain/ports/master_loaders.py`)
Aplica **Interface Segregation Principle (ISP)** y **Dependency Inversion Principle (DIP)** mediante 8 contratos `typing.Protocol`:
1. `IInventoryWorkbookLoaderPort.load_from_path(folder_or_file)`
2. `IPivotLookupLoaderPort.load_hub_adr_lookup(path)` / `load_gor_poti_lookup(path)`
3. `ITypeWellLoaderPort.load_type_well_curves(folder_path)`
4. `ITechnicalVolumeLoaderPort.load_technical_volumes(folder_path, marco)`
5. `IResRecLoaderPort.load_resrec_balances(folder_path, marco)`
6. `IKmzGeometryLoaderPort.load_kmz_geometries(kmz_path, target_epsg, max_points)`
7. `IAnnualPlanLoaderPort.load_annual_plan(pa_excel_path)`
8. `IAnimationExporterPort.export_animation_bytes(...)` (exportación binaria `.gif`, `.pptx`, `.zip`)

---

### 2.3 Motores de Cruce entre Maestros (`src/domain/services/join_engines.py`)
1. **Estandarización `t_Nivel` (`CANONICAL_NIVEL_MAP` y `unify_nivel_value`)**:
   - Preserva `nivel_original` y traduce variantes (`"COC"`, `"COC_2"`, `"OINF"`, `"OMED"`, `"OS1"`, `"BERRS"`, etc.) a su `Nivel_Valido` oficial (`"Cocina"`, `"Orgánico Inferior"`, `"Orgánico Medio"`, `"Orgánico Superior"`, `"Berriasiano"`).
2. **Patrón Chain of Responsibility para `Inventario ↔ 01_Hub y AdR.xlsx` (`PivotEnrichmentService`)**:
   - `ExactFileAndUmrHubHandler` (Prioridad 1: `Archivo_Origen + UMR ID`) → `UmrAndTipoHubHandler` (Prioridad 2: `UMR ID + Tipo Inventario`) → `UmrOnlyHubHandler` (Prioridad 3: `UMR ID` único).
   - Cruza además `00_GOR_PoTi.xlsx` por `(Archivo_Origen, P Tipo)` con fallback a `P Tipo`.
3. **Motor de KPIs del Header (`InventoryKpiDomainService`)**:
   - Excluye pozos `UPS` según el marco activo.
   - Calcula `total_pozos`, `total_pads`, `total_landings` y `longitud_promedio_ponderada` agrupando primero por `Pozo DBU` único y tomando la **mediana** de `Long` antes del promedio general.
4. **Motor de Cruce `Inventario ↔ 05-PA` (`AnnualPlanMatchingDomainService`)**:
   - Empareja primero por llave compuesta `UMR ID || Pozo DBU` y como respaldo por `Pozo DBU` único (detectando conflictos multi-UMR), clasificando en `En Reservas y PA`, `Solo en Reservas` y `Solo en PA`.
5. **Motor Espacial *Point-in-Polygon* (`SpatialKmzDomainService`)**:
   - Ejecuta algoritmo *Ray-Casting* sobre el Landing Point `(lp_x, lp_y)` de cada pozo contra los polígonos de `AREAS.kmz` para determinar el `predominant_adr` de las concesiones vecinas.

---

### 2.4 Motores de Cálculo Analítico y Espacial (`src/domain/services/calculation_engines.py`)
1. **Motor 1 — `QaqcAuditDomainService` (Specification + Composite Pattern)**:
   - Ejecuta 7 especificaciones que implementan `IQaqcRuleSpecification`:
     1. `BocaVsLandingDistanceRule` (`< 1 m` o `> 4500 m`).
     2. `CoordinateRangeRule("Y")` (rango Gauss-Krüger `5.500.000..6.200.000`).
     3. `CoordinateRangeRule("X")` (rango Gauss-Krüger `2.200.000..2.900.000`).
     4. `BranchLengthAndEurOutlierRule` (`Long < 300 m` o `> 5500 m`).
     5. `DuplicateWellConsistencyRule` (pozos con `Pozo DBU` repetido y conflicto en `Categoría Nueva`).
     6. `CriticalCompletenessRule` (`Pad`, `Nivel`, `UMR ID`, `Categoría Nueva`, `Año`).
     7. `UnmappedNivelEquivalenceRule` (valores en `Nivel_Original` fuera de `t_Nivel`).
2. **Motor 2 — `ClassificationSummaryDomainService` (Strategy SEC vs PRMS)**:
   - Calcula pozos únicos por categoría y fluido (`Oil`, `Gas`, `Total`):
     - Detalle de reservas (`PD`, `PND`/`CND`, `Probadas Totales`, `PRO`, `POS`).
     - Acumulados de reservas: `1P = PD + PND`, `2P = 1P + PRO`, `3P = 2P + POS` (con toggle `include_proved_developed`).
     - En `PRMS`: recursos contingentes (`C1-P`, `C2-P`, `C3-P`), acumulados `1C / 2C / 3C`, prospectivos (`U1`, `U2`, `U3`), fuera de proyecto (`C1-SD..C3-SD`) y categorías no clasificadas.
3. **Motor 3 — `LegendAndCategoryBalanceDomainService` (Matrix Pivot Builder)**:
   - Genera la **Leyenda Simple**, la **Leyenda separada por Fluido (`Oil` / `Gas`)**, la **Leyenda de Doble Entrada (`Año × Color por` + columna `Total`)** y la **Matriz de Balance de Migración de Categorías (`CatRes_Previa × CatRes_Nueva`)**.
4. **Motor 4 — `WellEurAndGorAnalyticsDomainService`**:
   - Vincula cada pozo del inventario con su curva `TypeWellCurveEntity`, calcula `EUR Oil`, `EUR Gas` y subproductos (`eur_fasb_mm3`, `eur_ngl_m3`, `eur_gasol_m3`), y genera las estadísticas descriptivas (`count`, `mean`, `median`, `min`, `max`, `sum`) por fluido y por Pozo Tipo (`🧠 Análisis EUR por Fluido` y `🧠 Análisis GOR PoTi`).
5. **Motor 5 — `VolumetricAggregationDomainService`**:
   - Pivotea y totaliza los registros de `03-RES-REC` (`by_categoria` y `by_umr_id` en `MMbbl`, `Bcf`, `MMBOE`) y los de `02-Agrupa Pozos / Salida_Inventario` (`annual_profile_by_category` y `by_umr_id` en `m³/d` y `Km³/d`) filtrados por los `UMR ID` activos del inventario.
6. **Motor 6 — `ActivityByYearDomainService` (Actividad Anual y Reproductor Temporal Acumulado)**:
   - Calcula las series anuales de perforación/PEM desglosadas por `Año × Fluido (Oil / Gas) × Categoría` y construye los frames de animación temporal (`cumulative_animation_frames`), sumando opcionalmente desde el primer cuadro los pozos existentes sin año (`include_existing_no_year`) para que el último año coincida con el total de pozos del mapa.
7. **Motor 7 — `SpatialGroupCentroidsDomainService` (Centroides Espaciales por Mediana `X_LP, Y_LP`)**:
   - Agrupa los pozos visibles por `AdR` o `Area` y calcula la mediana espacial `(median_lp_x, median_lp_y)` junto con el conteo de pozos y pads únicos para posicionar las etiquetas grupales destacadas (`🔵 Etiquetas AdR`) sobre el mapa.

---

## 3. Anillo de Infraestructura (`src/infrastructure/loaders/masters_filesystem_adapters.py`)

- **`FileSignatureCacheDecorator` (Patrón Decorator)**:
  - Calcula la firma `(ruta_absoluta, st_size, st_mtime_ns)` de cada archivo o carpeta y cachea en memoria el resultado del parser.
- **`ExcelInventoryLoaderAdapter`**:
  - Lee `Inicio` (`B1:D4` y lookup de `Area` en `Columna X` → `Columna V = AdR`, `Columna Y = Fin de Concesión`), lee `Inventario-Crono` (fila 2) o `DATOS`, aplica `dropna` estricto sobre `Pozo DBU` + 6 coordenadas, calcula `Año` desde `PEM`, asigna `Grosor` (`2.2..6.4`) y unifica `Nivel`.
- **`ExcelPivotLoaderAdapter`**:
  - Detecta dinámicamente la fila de encabezados en `01_Hub y AdR.xlsx` (hoja `AREAS`, fila 3) y carga `00_GOR_PoTi.xlsx` (hoja `GOR_PoTi`).
- **`ExcelAgrupaPozosLoaderAdapter`**:
  - `_parse_pozos_tipo_workbook`: escanea hojas `PozosTipo`, extrae la tabla `P_Tipo_list` en las primeras 120 filas (`Incr_P50/P90`, `Fasb`, `NGL`, `Gasol`), recorre la columna `I` (`mes_col = 8`) y los pares de columnas `J-K, L-M, N-O...` (`first_gas_col = 9`), busca hacia arriba el nombre de cada curva (`_find_curve_name`) y extrae los **6 parámetros de declinación Arps y longitudes de referencia (`3000 m` / `4500 m`)** (`_extract_arps_header_for_pair`).
  - `load_technical_volumes`: busca la hoja `Salida_Inventario`, detecta la fila de encabezado con `"UMR ID"` en las primeras 40 filas y extrae todos los registros con `UMR ID` válido.
- **`ExcelResRecLoaderAdapter` (Soporte Nativo Binario `.xlsb` y `.xlsx`)**:
  - Carga automáticamente `pyxlsb` desde el wheel local `wheels/pyxlsb-1.0.10-py2.py3-none-any.whl` si no está instalado en el entorno, leyendo directamente los archivos binarios `.xlsb` de `03-RES-REC/SEC/` y `03-RES-REC/PRMS/` (**6.009 registros** en `SEC_YPF_2026_Q3_Reservas y Recursos por UMR_20261016_1000.xlsb`), además de `.xlsx`/`.xlsm` con `openpyxl`.
  - Busca la hoja `Reservas y Recursos`, detecta el encabezado en las primeras 25 filas (priorizando la columna exacta `UMR ID` sobre `UMR`) y extrae los volúmenes por categoría y fluido (`Liquido Gas = L / G`).
- **`KmzPolygonLoaderAdapter`** y **`ExcelAnnualPlanLoaderAdapter`**:
  - Descomprimen `.kmz`/`.kml` proyectando coordenadas a `EPSG:22182` y leen `05-PA/DATOS PA.xlsx` (hoja `PA`).

---

## 4. Anillo de Aplicación y Endpoints FastAPI (`src/application/use_cases/masters_pipeline.py`)

Todos los endpoints aceptan el DTO multi-valor `MultiFilterInventoryRequest` (con listas para los **17 filtros del Sidebar**, `marco`, `category_mode`, `escenario_pt` y `solo_con_cambio`):

| Caso de Uso | Método y Endpoint HTTP | Motor / Servicio que Invoca | Resultado Verificado con Datos Reales |
| --- | --- | --- | --- |
| **UC-01** | `GET /api/v1/masters/status` | `DataFoldersConfig` | 6 carpetas activas (`2`, `140`, `146`, `10`, `11` y `2` archivos). |
| **UC-02** | `GET /api/v1/filter/options` | `PivotEnrichmentService` | Listas dinámicas para los 17 `MultiSelect` del Sidebar. |
| **UC-03** | `POST /api/v1/masters/inventory/enriched` | `PivotEnrichmentService` + `InventoryKpiDomainService` | 616 pozos por libro, 100% match Hub/AdR, KPIs sin `UPS` (`Long Promedio = 3144 m`). |
| **UC-04** | `POST /api/v1/masters/pozos-tipo` | `TypeWellCurveEntity.compute_eur_totals` + `arps_params` | 18 curvas por libro con `EUR Oil/Gas` (`P50`/`P90`) y parámetros Arps (`long_referencia_m = 3000.0`, `long_max_pnd_m = 4500.0`). |
| **UC-05** | `POST /api/v1/masters/tecnicos` | `VolumetricAggregationDomainService.aggregate_tecnicos` | 3.639.688 registros de `Salida_Inventario` pivoteados por `Año × Categoría` y `UMR ID`. |
| **UC-06** | `POST /api/v1/masters/resrec` | `VolumetricAggregationDomainService.aggregate_resrec` | **6.009 registros nativos `.xlsb`** (`SEC_YPF_2026_Q3...xlsb`) pivoteados por categoría y `UMR ID`. |
| **UC-07** | `GET /api/v1/masters/kmz` | `SpatialKmzDomainService.attach_predominant_adr` | 60 polígonos en `AREAS.kmz` proyectados a `EPSG:22182` con `AdR` vecina. |
| **UC-08** | `POST /api/v1/masters/pa-compare` | `AnnualPlanMatchingDomainService.compare_pa_vs_inventory` | 740 pozos PA cruzados por `UMR||DBU` (`91` en Reservas y PA, `0` conflictos). |
| **UC-09** | `POST /api/v1/masters/qaqc` | `QaqcAuditDomainService.run_full_audit` | 7 reglas QA/QC evaluadas (`100.0%` completitud crítica). |
| **UC-10** | `POST /api/v1/masters/classification-summary` | `ClassificationSummaryDomainService.compute_summary` | Tablas `1P / 2P / 3P` y `1C / 2C / 3C` por fluido (`Oil` / `Gas`). |
| **UC-11** | `POST /api/v1/masters/legends-and-balance` | `LegendAndCategoryBalanceDomainService.build_legends_and_balance` | Leyenda Simple, Fluido, Doble Entrada `Año × Color` y Matriz de 227 cambios `Previa × Nueva`. |
| **UC-12** | `POST /api/v1/masters/well-eur-gor-analytics` | `WellEurAndGorAnalyticsDomainService.compute_well_eur_and_gor_analytics` | 560 pozos cruzados con curva tipo, subproductos `Fasb/NGL/Gasol` y estadísticas `EUR`/`GOR`. |
| **UC-13** | `GET /api/v1/masters/versions` | `DataFoldersConfig.list_history_tree` / `resolve_source_folder` | Árbol completo de versiones `ACTUAL` e `HISTORICO` (`2026`, `2025` / `Q1..Q4`) para `Inventario`, `Agrupa Pozos` y `RES-REC` + bandera `is_historical_mode`. |
| **UC-14** | `POST /api/v1/masters/activity-by-year` | `ActivityByYearDomainService.compute_activity_and_animation` | Series anuales `Oil/Gas × Categoría` (`2025..2042`) y frames de animación acumulada (`560` pozos al cierre). |
| **UC-15** | `POST /api/v1/masters/group-centroids` | `PolarsVectorizedCalculationService.compute_group_centroids_vectorized` | Mediana geométrica en Polars `(2516789.0, 5766294.0)` y conteo (`560` pozos, `144` pads) para etiqueta grupal `BANDURRIA`. |
| **UC-16** | `POST /api/v1/masters/export/excel` | `PolarsXlsxWriterStreamingExporter.export_dataframe_to_bytes` | Exportación `.xlsx` multi-reporte (`inventory`, `qaqc`, `classification`, `balance`, `pa_compare`) en memoria (`BytesIO` + `StreamingResponse`) en **117.88 ms** (ADR-005). |
| **UC-17** | `POST /api/v1/masters/gunbarrel` | `GunBarrelDomainService.compute_gun_barrel` | Corte estratigráfico 2D con `t_Nivel`, línea guía `X`/`Y`, tolerancia `[m]`, eje automático y espaciamiento entre vecinos (`1.0 ms` para `20` pozos en corte). |
| **UC-18** | `POST /api/v1/masters/animation/export` | `PillowAnimationExporterAdapter.export_animation_bytes` | Exportación binaria en memoria de la animación anual en `.gif` (`503 KB`), `.pptx` o `.zip` de PNGs (`1,028 ms`). |
| **UC-19** | `POST /api/v1/masters/export/txt` | `PolarsXlsxWriterStreamingExporter.export_dataframe_to_tsv_bytes` | Exportación streaming TXT tabulado (`\t`) multi-reporte en **6.91 ms** (`247 KB`). |
| **UC-UPLOAD** | `POST /api/v1/load-inventory` | `_process_uploaded_excel_high_perf` (`load_inventory.py`) | Upload `.xlsm/.xlsx` → 7 etapas + Hub/AdR + GOR + Polars/Parquet (`zstd`) + 4 KPIs en **789.05 ms**. |

---

## 5. Optimización de Alta Performance con Polars + PyArrow + XlsxWriter (`performance_excel_report.md`)

Siguiendo los lineamientos de `C:\proyectos\new_mapeo\Documentacion\PLAN\performance_excel_report.md` (**ADR-003**, **ADR-005** y **ADR-008**):

1. **Motor de Cómputo Vectorial `Polars 2.0.0` ([polars_vector_engines.py](file:///C:/proyectos/new_mapeo/backend/src/domain/services/polars_vector_engines.py))**:
   - Reemplaza completamente a `pandas` por expresiones vectorizadas en Rust (`pl.DataFrame`, `pl.LazyFrame`, `pl.col()`, `.group_by()`, `.median()`, `.join(how="inner")`).
   - **Benchmark real verificado**: el cálculo combinado de KPIs (con mediana de `Long` por `Pozo DBU`), Hash-Join $O(1)$ de 560 pozos contra sus curvas `PozosTipo`, centroides espaciales `AdR` y agregación de 6.009 filas `.xlsb` de `03-RES-REC` se ejecuta en **54.69 ms**.
2. **Transición Binaria Columnar Apache Parquet / PyArrow `26.0.0` ([polars_excel_adapters.py](file:///C:/proyectos/new_mapeo/backend/src/infrastructure/loaders/polars_excel_adapters.py))**:
   - `PolarsParquetCacheDecorator` persiste los `pl.DataFrame` decodificados como archivos binarios `.parquet` (`compression="zstd"`) firmados por SHA-256 de `(path, st_size, st_mtime_ns)` y mantiene una capa L1 en RAM.
   - `FastExcelPolarsReaderStrategy` aplica el patrón Strategy seleccionando `fastexcel` (Rust Calamine → Arrow → Polars zero-copy) cuando está disponible o `pl.read_excel`.
3. **Exportación Streaming en Memoria con `XlsxWriter 3.2.9` + `BytesIO` + `StreamingResponse` (**UC-16**)**:
   - `PolarsXlsxWriterStreamingExporter` genera el libro Excel con `xlsxwriter.Workbook(buffer, {"in_memory": True})` y `df.write_excel(...)` en **117.88 ms** sin escribir archivos temporales en disco.
4. **Desacople Asíncrono con `run_in_threadpool`**:
   - Todos los casos de uso intensivos en [masters_pipeline.py](file:///C:/proyectos/new_mapeo/backend/src/application/use_cases/masters_pipeline.py) y [load_inventory.py](file:///C:/proyectos/new_mapeo/backend/src/application/use_cases/load_inventory.py) se ejecutan mediante `await run_in_threadpool(...)` de Starlette/FastAPI para no bloquear el event loop.
5. **Ingesta de Upload Excel en Alta Performance (`POST /api/v1/load-inventory` — [load_inventory.py](file:///C:/proyectos/new_mapeo/backend/src/application/use_cases/load_inventory.py))**:
   - Al subir un archivo `.xlsm`/`.xlsx`, ejecuta en `run_in_threadpool` las 7 etapas del inventario, enriquece en cascada con `01_Hub y AdR.xlsx` y `00_GOR_PoTi.xlsx`, convierte a `pl.DataFrame`, persiste el snapshot binario `.parquet` (`zstd`) y calcula los 4 KPIs con Polars Rust SIMD en **789.05 ms** (para 616 pozos reales).
