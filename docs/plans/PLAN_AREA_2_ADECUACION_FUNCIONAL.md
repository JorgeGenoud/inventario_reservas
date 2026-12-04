# Plan de Trabajo Hiperdetallado — ÁREA 2: Adecuación Funcional y Negocio (`70 → 98`)

**Fecha:** 2026-12-01  
**Documento base:** [PLAN_IMPLEMENTACION_SCORECARD_CALIDAD.md](PLAN_IMPLEMENTACION_SCORECARD_CALIDAD.md) (L163–L202)  
**Hallazgos cubiertos:** `SOLID-C1`, `SOLID-C5`, `SOLID-FE-C2`, `SOLID-FE-H2`, `SOLID-FE-M2`  
**Impacto en Scorecard:** Área 2 `70 → 98` (`+28 pts`, peso `20%` → `+5,6 pts` globales)  
**Verificación:** Cada archivo, número de línea, clase, método, columna de BD y campo DTO listado en este documento fue verificado directamente sobre el código fuente actual del repositorio.

---

## 0. Hallazgos Verificados en Código (Pre-Implementación)

1. **`IQaqcSpecification` ya existe** en `backend/src/domain/ports/validation_ports.py:28-37` (`rule_code: str` + `evaluate_polars(self, df: pl.DataFrame) -> List[QaqcAnomalyItem]`). Las 6 clases muertas `IQaqcRuleSpecification` en `backend/src/domain/services/calculation_engines.py:45-204` tienen **0 referencias** en todo `backend/src/`.
2. **`InventarioPozo` (`backend/src/domain/entities/masters.py:53-83`) no tiene atributos `eur_oil` ni `eur_gas`.** El EUR por pozo se resuelve cruzando contra `AgrupaPozosCurvaTipo` (`container.load_type_wells()`), por lo que `PolarsDomainConverter.wells_to_polars()` debe aceptar `type_wells` opcionales para proyectar `eur_oil` y `eur_gas` (`pl.Float64`).
3. **`AgrupaPozosCurvaTipo` (`backend/src/domain/entities/masters.py:178-218`) ya tiene `points: List[AgrupaPozosMesCurva]`**, pero `uc04_get_type_wells` (`masters_pipeline.py:668-680`) omite serializar `points`, `qi_oil` y `qi_gas`.
4. **La tabla `resrec_balances` (`backend/src/infrastructure/persistence/models.py:483-531`) ya almacena todas las columnas requeridas** (`area_reservas`, `nombre_fluido`, `categoria_reservas`, `operador_nombre`, `participacion_wi`, `concesion_nombre`, `res_rec_tipo` y los 6 volúmenes `vol_{metrico|imperial|boe}_{gross|neto}`). **No requiere migración Alembic**, solo mapearlos en `ResRecBalance`, los 2 repositorios (`mariadb_repositories.py:1617`, `sqlserver_resrec_repository.py:69`) y `aggregate_resrec_vectorized`.

---

# TAREA 2.1 · `REM-P0-03` (Parte Funcional) — Reparar Endpoint QA/QC y Motor de Outliers EUR/`p1` (`5 hs` · `Func +14`)

## Subtarea 2.1.1 — Corregir `GET /api/v1/validation/qaqc/audit` en `validation_router.py`
- **Archivo:** `backend/src/application/use_cases/validation_router.py` (L79–L110)
- **Estado actual verificado:**
  - L80: `def get_qaqc_audit(marco: str = "SEC", category_mode: str = "NUEVA"):` (síncrono).
  - L86: `wells = container.inventory_loader.get_cached_or_read_all()` → **falla con `AttributeError`** porque `ExcelInventoryLoaderAdapter` no posee ese método; el método real en `MastersDependencyContainer` (`masters_pipeline.py:227-263`) es `container.load_enriched_inventory(...)`.
  - L96: `PolarsDomainConverter.wells_to_polars(wells, marco=marco, category_mode=category_mode)` no recibe curvas PoTi (`container.load_type_wells(...)`), por lo que el DataFrame no contiene `eur_oil` ni `eur_gas`.
- **Modificaciones exactas:**
  1. Importar `run_in_threadpool` desde `fastapi.concurrency`.
  2. Cambiar la firma en L80 a:
     ```python
     @router.get("/qaqc/audit", summary="Ejecuta auditoría QA/QC Nivel 2 sobre el dataset actual")
     async def get_qaqc_audit(
         marco: str = "SEC",
         category_mode: str = "NUEVA",
         mode: str = "ACTUAL",
         ejercicio_anio: Optional[int] = None,
         quarter_code: Optional[str] = None,
     ):
     ```
  3. Reemplazar L85–L98 por:
     ```python
     container = get_container()
     wells = await run_in_threadpool(
         container.load_enriched_inventory,
         mode=mode,
         ejercicio_anio=ejercicio_anio,
         quarter_code=quarter_code,
     )
     if not wells:
         return {
             "total_wells_evaluated": 0,
             "anomalous_wells_count": 0,
             "anomalous_well_ids": [],
             "duplicate_groups_count": 0,
             "anomalies": {},
         }

     type_wells = await run_in_threadpool(
         container.load_type_wells,
         mode=mode,
         ejercicio_anio=ejercicio_anio,
         quarter_code=quarter_code,
     )

     from src.domain.services.polars_vector_engines import PolarsDomainConverter
     df_polars = await run_in_threadpool(
         PolarsDomainConverter.wells_to_polars,
         wells,
         marco,
         category_mode,
         type_wells,
     )
     audit_summary = await run_in_threadpool(_qaqc_engine.audit_inventory, df_polars)
     ```
  4. Agregar `"duplicate_groups_count": audit_summary.duplicate_groups_count` en la respuesta (L99–L110).

---

## Subtarea 2.1.2 — Proyectar `eur_oil` y `eur_gas` en `PolarsDomainConverter.wells_to_polars()`
- **Archivo:** `backend/src/domain/services/polars_vector_engines.py` (L28–L122)
- **Estado actual verificado:**
  - El schema en L32–L65 y `schema_overrides` en L109–L119 terminan en `ep_y: pl.Float64` y omiten `eur_oil` y `eur_gas`.
- **Modificaciones exactas:**
  1. Ampliar la firma en L29 manteniendo defaults retrocompatibles:
     ```python
     @staticmethod
     def wells_to_polars(
         wells: List[InventoryWellEntity],
         marco: str = "SEC",
         category_mode: str = "NUEVA",
         type_wells: Optional[List[TypeWellCurveEntity]] = None,
         escenario: str = "P50",
     ) -> pl.DataFrame:
     ```
  2. Agregar `"eur_oil": pl.Float64` y `"eur_gas": pl.Float64` en el schema vacío (L32–L65) y en `schema_overrides` (L109–L119).
  3. Antes del loop `for w in wells:` (L68), construir desde `type_wells` (si viene informado):
     - `eur_by_poti_and_file: Dict[Tuple[str, str], Tuple[float, float]]` indexado por `(normalize_key(c.p_tipo), normalize_file_key(c.archivo))` → `(totals["eur_oil_km3"], totals["eur_gas_mm3"])`.
     - `eur_by_poti: Dict[str, Tuple[float, float]]` indexado por `normalize_key(c.p_tipo)` → `(totals["eur_oil_km3"], totals["eur_gas_mm3"])`.
  4. Dentro del loop por pozo `w`:
     - Resolver `(eur_oil, eur_gas)` primero en `eur_by_poti_and_file.get((p_tipo_key, archivo_key))` y luego fallback en `eur_by_poti.get(p_tipo_key)`.
     - Si el pozo trae atributos `getattr(w, "eur_oil", None)` / `getattr(w, "eur_gas", None)` explícitos, priorizarlos si no son `None`.
     - Asignar `"eur_oil": float(eur_oil) if eur_oil is not None else None` y `"eur_gas": float(eur_gas) if eur_gas is not None else None`.

---

## Subtarea 2.1.3 — Corregir outliers `< P1` y `> P99` e inyección `Sequence[IQaqcSpecification]` en `PolarsQaqcAuditEngine`
- **Archivos:**
  - `backend/src/domain/services/qaqc_domain_service.py` (L1–L199)
  - Puerto existente: `backend/src/domain/ports/validation_ports.py` (L28–L37, `IQaqcSpecification`)
- **Estado actual verificado:**
  - L163 calcula `p1 = float(series.quantile(0.01) or 0.0)`, pero L164 solo filtra `pl.col(eur_col) > p99` → `p1` es código muerto.
  - `PolarsQaqcAuditEngine` carece de `__init__` con inyección de reglas.
- **Modificaciones exactas:**
  1. Crear 5 especificaciones concretas en `qaqc_domain_service.py` implementando `IQaqcSpecification`:
     - `GeomDxQaqcSpec(threshold_m: float = 300.0)` (`rule_code = "QAQC_GEOM_DX"`)
     - `GeomDyQaqcSpec(threshold_m: float = 4000.0)` (`rule_code = "QAQC_GEOM_DY"`)
     - `BocaLpDistanceQaqcSpec(threshold_m: float = 1000.0)` (`rule_code = "QAQC_DIST_BOCA_LP"`)
     - `CriticalCoordsNullZeroQaqcSpec()` (`rule_code = "QAQC_NULL_CRITICAL"`)
     - `EurPercentileOutlierQaqcSpec(min_samples: int = 10)` (`rule_code = "QAQC_EUR_OUTLIER"`):
       - Para `("eur_oil", "EUR OIL [Km3]")` y `("eur_gas", "EUR GAS [Mm3]")`:
       - `series = df[eur_col].drop_nulls()`
       - Si `series.len() > self.min_samples`:
         - `p99 = float(series.quantile(0.99) or 0.0)`
         - `p1 = float(series.quantile(0.01) or 0.0)`
         - Si `p1 < p99`:
           - Filtrar `df.filter(pl.col(eur_col).is_not_null() & ((pl.col(eur_col) > p99) | (pl.col(eur_col) < p1)))`
           - Si `val > p99`: `rule_code=f"QAQC_{eur_col.upper()}_HIGH_P99"`, `umbral_limite=p99`, `descripcion=f"{label} ({round(val, 2)}) supera el percentil 99 ({round(p99, 2)})."`
           - Si `val < p1`: `rule_code=f"QAQC_{eur_col.upper()}_LOW_P1"`, `umbral_limite=p1`, `descripcion=f"{label} ({round(val, 2)}) está por debajo del percentil 1 ({round(p1, 2)})."`
  2. En `PolarsQaqcAuditEngine`:
     - Añadir `__init__(self, rules: Optional[Sequence[IQaqcSpecification]] = None) -> None` con las 5 specs por defecto.
     - En `audit_inventory(self, df: pl.DataFrame) -> QaqcAuditSummary`: ejecutar las specs inyectadas, clasificar resultados en `coords_x_anomalies`, `coords_y_anomalies`, `boca_lp_dist_anomalies`, `null_and_zero_anomalies` y `eur_outlier_anomalies`, poblar `anomalous_ids` y mantener `_detect_spatial_duplicates(df_eval, anomalous_ids)`.

---

## Subtarea 2.1.4 — Inyectar `IQaqcEnginePort` en `QaqcAuditDomainService` y eliminar las 6 clases muertas
- **Archivos:**
  - `backend/src/domain/services/calculation_engines.py` (L45–L265)
  - `backend/src/application/use_cases/masters_pipeline.py` (L595, L932–L946, L1187)
- **Modificaciones exactas:**
  1. Eliminar L45–L204 de `calculation_engines.py` (`IQaqcRuleSpecification`, `BocaVsLandingDistanceRule`, `CoordinateRangeRule`, `DuplicateWellConsistencyRule`, `BranchLengthAndEurOutlierRule`, `CriticalCompletenessRule`, `UnmappedNivelEquivalenceRule`).
  2. Actualizar `QaqcAuditDomainService` (L212–L230):
     ```python
     def __init__(self, engine: Optional[IQaqcEnginePort] = None) -> None:
         if engine is None:
             from src.domain.services.qaqc_domain_service import PolarsQaqcAuditEngine
             engine = PolarsQaqcAuditEngine()
         self._polars_engine: IQaqcEnginePort = engine

     def run_full_audit(
         self,
         wells: List[InventoryWellEntity],
         marco: str = "SEC",
         type_wells: Optional[List[TypeWellCurveEntity]] = None,
     ) -> Dict[str, Any]:
     ```
     y pasar `type_wells=type_wells` a `PolarsDomainConverter.wells_to_polars(...)`.
  3. En `masters_pipeline.py` (L595, L942–L945 y L1187): cargar `type_wells = container.load_type_wells(...)` y pasarlo a `run_full_audit(filtered, req.marco, type_wells=type_wells)`.

---

## Subtarea 2.1.5 — Tests unitarios y de integración de Parte 2.1
- **Archivo a crear:** `backend/tests/test_qaqc_domain_service.py`
- **Casos obligatorios:**
  1. `test_polars_qaqc_detects_both_p99_and_p1_eur_outliers`: 120 pozos con valores normales más extremos `> P99` y `< P1` en `eur_oil` y `eur_gas` → verifica los 4 códigos `QAQC_EUR_OIL_HIGH_P99`, `QAQC_EUR_OIL_LOW_P1`, `QAQC_EUR_GAS_HIGH_P99`, `QAQC_EUR_GAS_LOW_P1`.
  2. `test_wells_to_polars_projects_eur_from_type_wells`: `InventarioPozo` + `AgrupaPozosCurvaTipo` → columnas `eur_oil` y `eur_gas` (`pl.Float64`) pobladas.
  3. `test_qaqc_domain_service_accepts_injected_engine_port`: inyección de mock `IQaqcEnginePort` en `QaqcAuditDomainService(engine=mock_engine)`.
  4. `test_get_qaqc_audit_endpoint_returns_200`: `TestClient(app).get("/api/v1/validation/qaqc/audit")` con `get_container` mockeado → HTTP `200` y claves `total_wells_evaluated`, `anomalous_wells_count`, `anomalies.eur_outliers`.

---

# TAREA 2.2 · `REM-P1-02` (Parte Funcional) — Conectar `PozosTipoTab` y `ResRecTab` a API Real + Fixes `colorMode` y `ContinuousGeoMap` (`8 hs` · `Func +14`)

## Subtarea 2.2.1 — Exponer puntos mensuales y `qi_oil`/`qi_gas` en `/api/v1/masters/pozos-tipo`
- **Archivos:**
  - `backend/src/application/use_cases/masters_pipeline.py` (L653–L681, `uc04_get_type_wells`)
  - `frontend/mapeo-frontend/src/api/mastersApi.ts` (L182–L204, `TypeWellCurveDto`)
- **Modificaciones exactas:**
  1. En `uc04_get_type_wells` (L668–L680), añadir a cada curva:
     ```python
     "qi_oil": round(max((pt.oil_m3_d for pt in c.points), default=0.0), 3),
     "qi_gas": round(max((pt.gas_km3_d for pt in c.points), default=0.0), 3),
     "points": [
         {"Periodo": pt.periodo, "Oil": round(pt.oil_m3_d, 4), "Gas": round(pt.gas_km3_d, 4)}
         for pt in c.points
     ],
     ```
  2. En `mastersApi.ts` (`TypeWellCurveDto`, L182–L204), añadir:
     ```ts
     qi_oil?: number;
     qi_gas?: number;
     points?: Array<{ Periodo: number; Oil: number; Gas: number }>;
     ```

---

## Subtarea 2.2.2 — Migrar `PozosTipoTab.tsx` a `liveCurves`, `liveEurAnalytics` y `wells`
- **Archivo:** `frontend/mapeo-frontend/src/components/tabs/PozosTipoTab.tsx`
- **Todos los puntos estáticos/hardcodeados verificados:**
  - L9–L10: imports de `pozosTipoConsolidado.json` y `resumenGorPoTi.json`
  - L54: `const ptData = ptConsolidadoRaw as unknown as PtConsolidadoData;`
  - L63: `liveCurves` no se desestructura de props
  - L127: `ptData.resumen.map(...)`
  - L146: `return sum > 0 ? sum : 1353;`
  - L191, L230: `ptData.detalle_sample || []`
  - L266–L274: `gorKpis` hardcodeado (`14899`, `3530`, `16`, `43`, `4774`)
  - L278–L290: generación sintética `${r['P Tipo']}_P${i + 1}` / `PAD_${r.Area}_${(i % 5) + 1}` desde `resumenGorPoTiRaw`
  - L315: `resumenGorPoTiRaw` para tabla de resumen GOR PoTi
  - L441–L442: `ptData.curves` para `TypeWellCurveChart`
  - L1839–L1844: `for (const r of ptData.resumen)` para lookup EUR en Mapa EUR PoTi.
- **Modificaciones exactas:**
  1. Eliminar imports L9–L10 y constante L54; desestructurar `liveCurves` en L63.
  2. Derivar en `useMemo` desde `liveCurves ?? []`: `liveResumen` (`PtResumenItem[]`), `liveCurvesList` (`PtCurveItem[]` con `c.points ?? []`) y `liveDetalleRows` (`PtDetalleItem[]`).
  3. L146: cambiar `return sum > 0 ? sum : 1353;` → `return sum;`.
  4. L266–L274 (`gorKpis`): calcular en `useMemo([wells, gorWells])` con `Set` de `pozoDbu`, `pad`, `nivel`, `poti` y promedio real de `gor` en `gorWells`.
  5. L277–L310 (`datosUsadosGorRows`): mapear directamente desde `gorWells` (sin generación sintética `_P1`).
  6. L315 (`resumenGorRows`): agrupar `gorWells` por `(adr, area, trimestre, poti, zona)` o cruzar con `liveEurAnalytics?.gor_by_poti_analytics`.
  7. L441–L442: reemplazar `ptData.curves` por `liveCurvesList`.
  8. L1844: reemplazar `for (const r of ptData.resumen)` por `for (const r of liveResumen)`.
  9. Mostrar estados explícitos de carga (`liveCurves === null`) y estado vacío (`liveCurves.length === 0`).

---

## Subtarea 2.2.3 — Exponer columnas reales de `resrec_balances` en `/api/v1/masters/resrec` (sin migración de BD)
- **Archivos:**
  1. `backend/src/domain/entities/masters.py` (L246–L256, `ResRecBalance`): añadir campos opcionales con defaults seguros (`adr`, `concesion`, `operador`, `participacion`, `resrec`, `vol_metrico_gross`, `vol_imperial_gross`, `vol_boe_gross`, `vol_metrico_net`, `vol_imperial_net`, `vol_boe_net`).
  2. `backend/src/infrastructure/persistence/mariadb_repositories.py` (L1617) y `backend/src/infrastructure/persistence/sqlserver_repositories/sqlserver_resrec_repository.py` (L69): mapear las columnas existentes de `ResRecBalanceModel` (`models.py:503-530`) al instanciar `ResRecBalance`.
  3. `backend/src/domain/services/polars_vector_engines.py` (L250–L282, `aggregate_resrec_vectorized`): conservar `by_categoria` y `by_umr_id`, y añadir `source_file`, `operadores`, `participaciones`, `scopes_data` (`Ambos`/`Res`/`Rec` × 6 tipos de volumen × fluidos), `pivot_records` y `base_rows_count`/`base_rows`.
  4. `frontend/mapeo-frontend/src/api/mastersApi.ts` (L206–L225): ampliar `ResRecResponseDto` con estos campos opcionales.

---

## Subtarea 2.2.4 — Migrar `ResRecTab.tsx` a `liveResRec` con gráficos dinámicos y estados carga/vacío
- **Archivo:** `frontend/mapeo-frontend/src/components/tabs/ResRecTab.tsx`
- **Modificaciones exactas:**
  1. Eliminar imports L5–L6 (`resrecData.json`, `resrecChartsData.json`) y L89–L93.
  2. Desestructurar `liveResRec` en L87: `({ wells, marco, liveResRec })`.
  3. L181–L182: reemplazar `'Múltiples'` fijo por valor calculado desde `liveResRec.operadores` y `liveResRec.participaciones`.
  4. Calcular en `useMemo` los datasets de `ResRecStackedBarChart` y `ResRecWaterfallChart` desde `liveResRec.pivot_records` para `Gross` y `Net`.
  5. Agregar estados explícitos de carga (`liveResRec === null`) y vacío (`!liveResRec.total_records_aggregated`).

---

## Subtarea 2.2.5 — Retirar los 4 JSON estáticos del bundle (`~1,94 MB`)
- **Archivos en `frontend/mapeo-frontend/src/data/`:**
  - `pozosTipoConsolidado.json`
  - `resumenGorPoTi.json`
  - `resrecData.json`
  - `resrecChartsData.json`
- **Acción:** Verificar 0 imports restantes en `frontend/mapeo-frontend/src/` y moverlos a `frontend/mapeo-frontend/tests/fixtures/` o eliminarlos.

---

## Subtarea 2.2.6 — Separar `getLegendsAndBalance` con `colorMode` en `App.tsx`
- **Archivo:** `frontend/mapeo-frontend/src/App.tsx` (L293–L366)
- **Modificaciones exactas:**
  1. Quitar `mastersApi.getLegendsAndBalance(activeFilterDto, colorMode)` de L357 y cambiar `totalEndpoints = 8` (L300) a `totalEndpoints = 7`.
  2. Agregar un `useEffect` dedicado con dependencias `[activeFilterDto, colorMode, refreshTick]` y flag `mounted` de limpieza.

---

## Subtarea 2.2.7 — Corregir IDs SVG, rango dinámico, `colorbarTicks` y exportación PNG en `ContinuousGeoMap.tsx`
- **Archivo:** `frontend/mapeo-frontend/src/components/map/ContinuousGeoMap.tsx`
- **Modificaciones exactas:**
  1. **IDs únicos (`React.useId()`):** `const uid = React.useId().replace(/:/g, '');`
     - L461 / L546: `mapAreaClip` → `${uid}-clip`
     - L466 / L665: `colorbarGradientVertical` → `${uid}-grad-v`
     - L473 / L707: `colorbarGradientHorizontal` → `${uid}-grad-h`
  2. **Rango dinámico sin spread (L180–L183):** calcular `minVal`, `maxVal` y `spanVal` en `useMemo` con bucle `for` sobre `validWells` (sin `Math.min(...vals)` / `Math.max(...vals)`).
  3. **`colorbarTicks` dinámicos (L263–L275):** reemplazar el array estático `0..20k` por `useMemo` de 11 ticks interpolados entre `minVal` y `maxVal`.
  4. **Exportación PNG segura (L210–L230):** reemplazar L229 (`btoa(unescape(encodeURIComponent(svgData)))`) por `new Blob([svgData], { type: 'image/svg+xml;charset=utf-8' })` + `URL.createObjectURL(blob)` con `URL.revokeObjectURL(url)` en `finally`/`onerror`.

---

# VERIFICACIÓN FINAL DE ÁREA 2 (DoD)

| # | Verificación | Comando / Prueba | Criterio de Éxito |
| :-: | :--- | :--- | :--- |
| 1 | Endpoint QA/QC y outliers `P99`/`P1` | `.\venv\Scripts\pytest.exe backend/tests/test_qaqc_domain_service.py` | HTTP `200` en `GET /api/v1/validation/qaqc/audit`; detección `< P1` y `> P99` en `eur_oil` y `eur_gas`. |
| 2 | Cero código muerto QA/QC | Búsqueda en `backend/src/` de `IQaqcRuleSpecification` | `0` coincidencias; `QaqcAuditDomainService` recibe `IQaqcEnginePort`. |
| 3 | Regresión backend completa | `.\venv\Scripts\pytest.exe backend/tests` | 100% tests en verde. |
| 4 | Build Frontend y reducción de bundle | `cd frontend/mapeo-frontend && npm run build` | Build limpio sin errores `tsc` y reducción de **~1,94 MB**. |
| 5 | Paridad funcional en navegador | Filtros Sidebar + `Marco` + `colorMode` + `"Comparar ambas"` | `PozosTipoTab`, `ResRecTab`, `liveBalance` y `ContinuousGeoMap` operan 100% con datos reales y sin colisión SVG. |
