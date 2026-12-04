# ADR-012 — Motores Analíticos: 8 Servicios de Dominio con Specification + Composite (QA/QC)

- **Binds:** `calculation_engines.py`, `masters_pipeline.py` (UC-09 a UC-15)
- **Prevents:** lógica analítica dispersa en casos de uso; reglas QA/QC hardcodeadas; dificultad para añadir nuevas métricas
- **Rule:** Los 8 motores analíticos y espaciales se encapsulan como **servicios de dominio puros** en `src/domain/services/calculation_engines.py`, sin efectos colaterales, operando sobre entidades de dominio y `pl.DataFrame`:

1. **`QaqcAuditDomainService` (Specification + Composite)** — 7 especificaciones `IQaqcRuleSpecification`: `BocaVsLandingDistanceRule` (<1m o >4500m), `CoordinateRangeRule("Y")` (5.5M-6.2M), `CoordinateRangeRule("X")` (2.2M-2.9M), `BranchLengthAndEurOutlierRule` (Long <300 o >5500), `DuplicateWellConsistencyRule`, `CriticalCompletenessRule` (Pad, Nivel, UMR, Cat Nueva, Año), `UnmappedNivelEquivalenceRule`.
2. **`ClassificationSummaryDomainService` (Strategy SEC vs PRMS)** — Tablas `1P/2P/3P` y `1C/2C/3C` por fluido. `1P=PD+PND`, `2P=1P+PRO`, `3P=2P+POS`. PRMS añade contingentes (`C1-P..C3-P`), prospectivos (`U1..U3`), fuera proyecto (`SD`).
3. **`LegendAndCategoryBalanceDomainService` (Matrix Pivot Builder)** — Leyenda Simple, por Fluido (Oil/Gas), Doble Entrada (`Año × Color por` + `Total`), Matriz Migración `Previa × Nueva`.
4. **`WellEurAndGorAnalyticsDomainService`** — Hash-Join $O(1)$ inventario ↔ curva tipo → `EUR Oil`, `EUR Gas`, subproductos (`Fasb`, `NGL`, `Gasol`), estadísticas descriptivas por fluido y Pozo Tipo.
5. **`VolumetricAggregationDomainService`** — Pivot RES-REC (`by_categoria`, `by_umr_id` en MMbbl/Bcf/MMBOE) y Técnicos (`annual_profile_by_category`, `by_umr_id` en m³/d, Km³/d).
6. **`ActivityByYearDomainService`** — Series anuales `Oil/Gas × Categoría` + frames animación acumulada (con `include_existing_no_year` para último año = total mapa).
7. **`SpatialGroupCentroidsDomainService`** — Mediana espacial `(median_lp_x, median_lp_y)` por `AdR` o `Area` para etiquetas grupales.
8. **`GunBarrelDomainService`** — Corte estratigráfico 2D con `t_Nivel`, línea guía `X`/`Y`, tolerancia `[m]`, eje automático, espaciamiento horizontal entre vecinos.

El motor QA/QC usa **Specification + Composite** para extensibilidad: nuevas reglas = nueva clase `IQaqcRuleSpecification` sin modificar el servicio.
- **Status:** [ADOPTED] — verificado en `backend/src/domain/services/calculation_engines.py`

## Consecuencias

- **Pro:** Motores reutilizables, testeables aisladamente, extensibles. QA/QC añade reglas sin tocar código existente.
- **Con:** 8 servicios requieren mantenimiento. Cada uno necesita `pl.DataFrame` con columnas específicas.
- **Adopción:** 100% implementado. Expuestos como UC-09 a UC-15, UC-17.
