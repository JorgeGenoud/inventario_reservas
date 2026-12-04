# ADR-007 — Separación Estricta de Dominio: Entidades Inmutables y Value Objects

- **Binds:** `masters.py` (13 entidades y VOs), todos los servicios de dominio y casos de uso
- **Prevents:** mutación accidental de entidades de dominio desde infraestructura o aplicación; lógica de negocio en adaptadores; dependencias circulares
- **Rule:** Todas las entidades de dominio y Value Objects se definen en `src/domain/entities/masters.py` como **`@dataclass(frozen=True)`** o clases inmutables con propiedades calculadas (`@property`). No se permite mutación de estado interno. Las entidades encapsulan invariantes de negocio (ej. `WellTrajectory.is_valid()` valida coordenadas finitas y no-nulas). Los Value Objects (`WellTrajectory`, `WorkbookInicioMetadata`, `TypeWellMonthlyPoint`, `ArpsDeclineParameters`, `SourceVersionDescriptor`) son inmutables y transitables. Los servicios de dominio (`join_engines.py`, `calculation_engines.py`, `polars_vector_engines.py`) operan exclusivamente sobre estas entidades y no tienen efectos colaterales (puras funciones).
- **Status:** [ADOPTED] — verificado en `backend/src/domain/entities/masters.py`

## Entidades y Value Objects Principales

| Tipo | Nombre | Inmutabilidad | Invariant Principal |
|------|--------|--------------|---------------------|
| VO | `WellTrajectory` | `frozen=True` | 6 coordenadas finitas, no (0,0) |
| VO | `WorkbookInicioMetadata` | `frozen=True` | Metadatos hoja `Inicio` validados |
| Entity | `InventoryWellEntity` | inmutable | `active_category(marco, mode)`, `is_ups_in_framework()` |
| Entity | `TypeWellCurveEntity` | inmutable | `compute_eur_totals(escenario)` |
| VO | `ArpsDeclineParameters` | `frozen=True` | 6 parámetros Arps + longitudes referencia |
| VO | `SourceVersionDescriptor` | `frozen=True` | Versionado histórico `ACTUAL/HISTORICO` |
| Entity | `TechnicalVolumeRecord` | inmutable | 6 corrientes de fluido desagregadas |
| Entity | `ResRecVolumeRecord` | inmutable | Volúmenes métrico/imperial/BOE |
| Entity | `KmzPlacemarkEntity` | inmutable | Geometría `EPSG:22182` con huecos |
| Entity | `AnnualPlanWellEntity` | inmutable | `days_to_pem()`, `estado_pem()` |

## Consecuencias

- **Pro:** Entidades seguras para compartir entre hilos/casos de uso. No hay efectos colaterales ocultos. Fácil testing con fixtures inmutables.
- **Con:** No se pueden mutar campos directamente — requiere crear nueva instancia con cambios.
- **Adopción:** 100% del dominio usa inmutabilidad. No hay lógica de negocio en `infrastructure/` o `application/`.
