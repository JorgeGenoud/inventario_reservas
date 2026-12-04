# ADR-011 — Cruces de Maestros: 6 Joins con Llaves Compositas y Fallbacks Explícitos

- **Binds:** `join_engines.py`, `masters_pipeline.py` (UC-03, UC-04, UC-05, UC-06, UC-07, UC-08, UC-12)
- **Prevents:** duplicación de filas en joins; pérdida de enriquecimiento por fallback silencioso; ambigüedad en llaves de cruce entre esquemas
- **Rule:** Los 6 cruces (joins) entre el Maestro de Inventario y los otros 5 maestros se definen con **llaves compuestas, prioridades explícitas y fallbacks documentados**. No se permite join sin especificar fallback. Cada join es 1-a-1 por fila de inventario (no multiplica registros):

| # | Relación | Llave Principal | Fallback(s) | Columnas Inyectadas |
|---|----------|-----------------|-------------|---------------------|
| 1 | Inventario ↔ Hub/AdR | `Archivo_Origen + UMR ID` | 1) `UMR ID + Tipo Inventario` 2) `UMR ID` solo | `HUB`, `Tipo de Área`, `Tipo Inventario`, `AdR`, `Area` |
| 2 | Inventario ↔ GOR/PoTi | `P Tipo + Archivo/Área` | `P Tipo` global único | `GOR` (m³/m³) |
| 3 | Inventario ↔ Pozos Tipo | `Archivo Key + P Tipo Key` | `P Tipo Key` único | Curva mensual, `EUR Oil/Gas`, factores, Arps |
| 4A | Inventario ↔ RES-REC | `UMR ID activos + Marco (SEC/PRMS)` | — | Balances volumétricos filtrados |
| 4B | Inventario ↔ Técnicos | `UMR ID activos + Marco (SEC/PRMS)` | — | Perfiles técnicos filtrados |
| 5 | Inventario ↔ KMZ | *Point-in-Polygon* `(Coord_E-O_LP, Coord_N-S_LP)` ∈ `Polygon(EPSG:22182)` | — | `predominant_adr` vecino |
| 6 | Inventario ↔ PA | `UMR ID || Pozo DBU` (compuesta) | `Pozo DBU` único en inventario | Clasificación: `En Reservas y PA` / `Solo en Reservas` / `Solo en PA` |

El join 1 usa **Patrón Chain of Responsibility** (`ExactFileAndUmrHubHandler` → `UmrAndTipoHubHandler` → `UmrOnlyHubHandler`). El join 6 usa emparejamiento compuesto + respaldo con detección de conflictos multi-UMR.
- **Status:** [ADOPTED] — verificado en `backend/src/domain/services/join_engines.py`

## Consecuencias

- **Pro:** Joins determinísticos, sin duplicados, con fallback explícito. Trazabilidad completa de enriquecimiento.
- **Con:** Complejidad en lógica de cascada. Requiere normalización previa de llaves (mayúsculas, trim, `.0` removal).
- **Adopción:** 100% implementado. `PivotEnrichmentService`, `AnnualPlanMatchingDomainService`, `SpatialKmzDomainService` encapsulan cada join.
