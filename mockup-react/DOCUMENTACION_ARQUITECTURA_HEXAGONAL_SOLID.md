# Documentación de Arquitectura Hexagonal, Principios SOLID y Patrones de Diseño (`C:\proyectos\new_mapeo\backend`)

## 1. Visión General de la Arquitectura Hexagonal (Ports & Adapters)

El backend en `C:\proyectos\new_mapeo\backend\src` implementa una **Arquitectura Hexagonal (Ports & Adapters)** de alta performance (Polars 2.0 + PyArrow 26.0 + XlsxWriter 3.2.9 + `run_in_threadpool`) para procesar las 6 carpetas locales (`00-Archivos_Pivot`, `01-Inventarios`, `02-Agrupa Pozos`, `03-RES-REC`, `04-Poligonos KMZ`, `05-PA`), la subida de libros Excel (`POST /api/v1/load-inventory`) y exponer sus maestros de datos, motores analíticos y cruces hacia `mockup-react`.

```mermaid
flowchart TB
    subgraph INFRA["Anillo Exterior: Infrastructure & Presentation"]
        FASTAPI["FastAPI Routers<br/>masters_pipeline.py & load_inventory.py"]
        AD_INV["ExcelInventoryLoaderAdapter<br/>(01-Inventarios)"]
        AD_PIV["ExcelPivotLoaderAdapter<br/>(00-Archivos_Pivot)"]
        AD_AGR["ExcelAgrupaPozosLoaderAdapter<br/>(02-Agrupa Pozos + Arps)"]
        AD_RES["ExcelResRecLoaderAdapter<br/>(03-RES-REC .xlsb & .xlsx)"]
        AD_KMZ["KmzPolygonLoaderAdapter<br/>(04-Poligonos KMZ)"]
        AD_PA["ExcelAnnualPlanLoaderAdapter<br/>(05-PA)"]
        CACHE_RAM["FileSignatureCacheDecorator<br/>(L1 RAM Cache Decorator)"]
        CACHE_PQ["PolarsParquetCacheDecorator<br/>(L1 RAM + L2 Apache Parquet zstd)"]
        EXPORT_XLSX["PolarsXlsxWriterStreamingExporter<br/>(BytesIO + StreamingResponse)"]
    end

    subgraph APP["Anillo Intermedio: Application Layer"]
        CONTAINER["MastersDependencyContainer<br/>(Factory / DI Container)"]
        UCS["Casos de Uso UC-01 .. UC-19 & UC-UPLOAD<br/>(await run_in_threadpool)"]
    end

    subgraph DOMAIN["Anillo Central: Pure Domain & Vector Engines"]
        PORTS["8 Puertos Segregados (Protocol)<br/>src/domain/ports/master_loaders.py"]
        ENT["13 Entidades y Value Objects Inmutables<br/>src/domain/entities/masters.py"]
        JOIN_SVC["Motores de Cruce (Joins)<br/>src/domain/services/join_engines.py"]
        CALC_SVC["8 Motores Analíticos y Espaciales<br/>src/domain/services/calculation_engines.py"]
        POLARS_SVC["Motor Vectorial Polars (Rust SIMD)<br/>src/domain/services/polars_vector_engines.py"]
    end

    FASTAPI --> UCS
    UCS --> CONTAINER
    UCS --> EXPORT_XLSX
    CONTAINER --> PORTS
    AD_INV & AD_PIV & AD_AGR & AD_RES & AD_KMZ & AD_PA -. "implementan" .-> PORTS
    CACHE_RAM & CACHE_PQ --> AD_INV & AD_PIV & AD_AGR & AD_RES & AD_KMZ & AD_PA
    UCS --> JOIN_SVC & CALC_SVC & POLARS_SVC
    JOIN_SVC & CALC_SVC & POLARS_SVC --> ENT
```

---

## 2. Aplicación de los 5 Principios SOLID

1. **S — Single Responsibility Principle (SRP)**:
   - [masters.py](file:///C:/proyectos/new_mapeo/backend/src/domain/entities/masters.py): modela exclusivamente las 13 entidades, Value Objects (`WellTrajectory`, `WorkbookInicioMetadata`, `ArpsDeclineParameters`, `SourceVersionDescriptor`) y fórmulas matemáticas de dominio (`compute_eur_totals`, `estado_pem`, `is_ups_in_framework`).
   - [join_engines.py](file:///C:/proyectos/new_mapeo/backend/src/domain/services/join_engines.py): encapsula las reglas de cruce entre maestros (`PivotEnrichmentService`, `InventoryKpiDomainService`, `AnnualPlanMatchingDomainService`, `SpatialKmzDomainService`).
   - [calculation_engines.py](file:///C:/proyectos/new_mapeo/backend/src/domain/services/calculation_engines.py): encapsula los 7 motores analíticos y espaciales (`QaqcAuditDomainService`, `ClassificationSummaryDomainService`, `LegendAndCategoryBalanceDomainService`, `WellEurAndGorAnalyticsDomainService`, `VolumetricAggregationDomainService`, `ActivityByYearDomainService`, `SpatialGroupCentroidsDomainService`).
   - [polars_vector_engines.py](file:///C:/proyectos/new_mapeo/backend/src/domain/services/polars_vector_engines.py): encapsula el cómputo vectorial en Polars (`compute_kpis_vectorized`, `compute_well_eur_join_vectorized`, `compute_group_centroids_vectorized`, `aggregate_resrec_vectorized`, `aggregate_tecnicos_vectorized`).
   - [masters_filesystem_adapters.py](file:///C:/proyectos/new_mapeo/backend/src/infrastructure/loaders/masters_filesystem_adapters.py) y [polars_excel_adapters.py](file:///C:/proyectos/new_mapeo/backend/src/infrastructure/loaders/polars_excel_adapters.py): encapsulan el I/O de archivos (`openpyxl`, `pyxlsb`, `fastexcel`, `pyarrow/parquet`, `xlsxwriter`, `zipfile`).
2. **O — Open/Closed Principle (OCP)**:
   - El cruce jerárquico con `01_Hub y AdR.xlsx` está abierto a nuevos criterios de emparejamiento agregando un nuevo subtipo de `HubAdrMatchHandler` a la cadena sin modificar los eslabones existentes.
   - La auditoría QA/QC está abierta a nuevas reglas implementando `IQaqcRuleSpecification`.
3. **L — Liskov Substitution Principle (LSP)**:
   - Cualquier adaptador de archivos o decorador de caché (`FileSignatureCacheDecorator`, `PolarsParquetCacheDecorator`) puede sustituirse por un adaptador SQL (según [DER_v1.md](file:///C:/proyectos/new_mapeo/mockup-react/DER_v1.md)) o un doble de prueba en memoria siempre que cumpla el contrato `Protocol` de [master_loaders.py](file:///C:/proyectos/new_mapeo/backend/src/domain/ports/master_loaders.py).
4. **I — Interface Segregation Principle (ISP)**:
   - Se definieron **7 puertos independientes** en [master_loaders.py](file:///C:/proyectos/new_mapeo/backend/src/domain/ports/master_loaders.py) (`IInventoryWorkbookLoaderPort`, `IPivotLookupLoaderPort`, `ITypeWellLoaderPort`, `ITechnicalVolumeLoaderPort`, `IResRecLoaderPort`, `IKmzGeometryLoaderPort`, `IAnnualPlanLoaderPort`) para que cada caso de uso dependa únicamente de los puertos que utiliza.
5. **D — Dependency Inversion Principle (DIP)**:
   - Los casos de uso en [masters_pipeline.py](file:///C:/proyectos/new_mapeo/backend/src/application/use_cases/masters_pipeline.py) y [load_inventory.py](file:///C:/proyectos/new_mapeo/backend/src/application/use_cases/load_inventory.py) dependen de los puertos y servicios de dominio inyectados vía `Depends(get_container)`.

---

## 3. Patrones de Diseño Implementados

| Patrón de Diseño | Clase / Módulo | Problema que Resuelve |
| --- | --- | --- |
| **Chain of Responsibility** | `HubAdrMatchHandler` (`ExactFileAndUmrHubHandler` → `UmrAndTipoHubHandler` → `UmrOnlyHubHandler`) en [join_engines.py](file:///C:/proyectos/new_mapeo/backend/src/domain/services/join_engines.py) | Implementa la cascada de 3 prioridades del cruce `Inventario ↔ 01_Hub y AdR.xlsx` sin bloques `if/elif` anidados ni duplicación de filas. |
| **Specification + Composite** | `IQaqcRuleSpecification` y sus 7 reglas en [calculation_engines.py](file:///C:/proyectos/new_mapeo/backend/src/domain/services/calculation_engines.py) | Evalúa de forma modular y extensible las 7 reglas de calidad de datos QA/QC sobre el inventario. |
| **Decorator (L1 RAM + L2 Parquet)** | `FileSignatureCacheDecorator` y `PolarsParquetCacheDecorator` en [polars_excel_adapters.py](file:///C:/proyectos/new_mapeo/backend/src/infrastructure/loaders/polars_excel_adapters.py) | Calcula la firma SHA-256 de `(path, st_size, st_mtime_ns)` y cachea en RAM y en archivos binarios `.parquet` (`zstd`, ADR-008) sin acoplar la caché al parser. |
| **Value Object** | `WellTrajectory`, `WorkbookInicioMetadata`, `TypeWellMonthlyPoint`, `ArpsDeclineParameters`, `SourceVersionDescriptor` en [masters.py](file:///C:/proyectos/new_mapeo/backend/src/domain/entities/masters.py) | Objetos inmutables (`@dataclass(frozen=True)`) que garantizan invariantes geométricos y físicos. |
| **Strategy** | `FastExcelPolarsReaderStrategy`, `InventoryWellEntity.active_category(marco, category_mode)` y `TypeWellCurveEntity.compute_eur_totals(escenario)` | Conmuta dinámicamente entre motores de lectura Excel (`fastexcel` vs `polars`), marcos `SEC`/`PRMS` y escenarios `P50`/`P90`. |
| **Factory / DI Container** | `MastersDependencyContainer` en [masters_pipeline.py](file:///C:/proyectos/new_mapeo/backend/src/application/use_cases/masters_pipeline.py) | Centraliza el ensamblaje de adaptadores, motores Polars e inyección de dependencias en FastAPI. |
