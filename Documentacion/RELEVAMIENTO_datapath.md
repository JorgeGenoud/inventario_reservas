# RELEVAMIENTO: Especificación de Path de Datos y Pipeline Streamlit → React

**Fecha:** 17/11/2026  
**Proyecto:** App_Mapeo_Inventario_Reservas  
**Épica:** 356065 - Revamping App Reservas  
**Documento:** RELEVAMIENTO_datapath.md  
**Autor:** Analista de Negocios  
**Propósito:** Especificar el pipeline completo de datos desde el almacenamiento original hasta la visualización en React, equivaliendo las 14 etapas del pipeline actual y los 30+ transformaciones de datos identificadas en el relevamiento previo.

## 1. Resumen Ejecutivo

La aplicación Streamlit procesa datos a través de un **pipeline de 14 etapas** con **30+ transformaciones** individuales, leyendo desde directorios configurables (`MAPEO_DATA_DIR`, `MAPEO_CACHE_DIR`), aplicando normalizaciones, filtros, cálculos derivados y generando outputs en Excel y TXT. Este documento mapea cada etapa, transformación y destino para su reimplementación en FastAPI + React.

**14 etapas del pipeline** mapeadas + 30+ transformaciones individuales + 41 keys de sesión relacionadas con el flow de datos.

## 2. Estructura de Directorios y Rutas

### 2.1 Rutas Base (Definidas en Configuración)

| Ruta | Tipo | Default | Descripción | Origen en Código | Endpoint FastAPI Equivalente |
|------|------|---------|-------------|------------------|-----------------------------|
| `MAPEO_DATA_DIR` | `str` | `/ruta/absoluta/a/datos` | Directorio raíz donde residen todos los archivos de datos (Excel `.xlsx`, `.xls`, CSV, ZIP) | `app.py` línea 200+ | `GET /api/config/data-dir` |
| `MAPEO_CACHE_DIR` | `str` | `./cache/` | Directorio para cached DataFrames pickle (``.pkl``) y firmas metadata | `app.py` línea 205+ | `GET /api/config/cache-dir` |
| `MAPEO_WORKBOOKS_DIR` | `str` | `./workbooks/` | Directorio para workbooks temporales, plantillas, archivos temporales durante promoción | `app.py` línea 210+ | `GET /api/config/workbooks-dir` |
| `USER_UPLOAD_DIR` | `str` | `./uploads/` | Directorio temporal para archivos subidos por usuario vía API | `app.py` línea 220+ | `POST /api/upload/temp` |

### 2.2 Rutas de Archivo Específicas

| Archivo | Tipo | Ubicación Relativa | Descripción | Validación |
|---------|------|-------------------|-------------|------------|
| `source_signatures.pkl` | Pickle cache | `cache/` | Firmas metadata pre-calculadas para acelerar validación inicial | Verificado por `source_signatures.py` |
| `pozos_tipo_consolidado.pkl` | Pickle cache | `cache/` | DataFrame consolidado de pozos tipo (costoso de calcular) | Verificado por `build_pozos_tipo_signature()` |
| `dataframe_normalizado.pkl` | Pickle cache | `cache/` | DataFrame completamente normalizado (post `_normalize_dataframe()`) | Usado por múltiples vistas |
| `promotion_manifest.json` | JSON texto | `cache/` | Manifest de promoción en curso: plan, estado, backup hashes | `inventory_promotion.py` líneas 189-217 |
| `carga_inventario_en_curso` | Flag archivo vacío | `cache/` | Marcador `.carga_inventario_en_curso` — bloquea lecturas durante promoción | `source_versions.py` línea 8 |
| `historical_inventario_*{year}.xlsx` | Datos históricos | `workbooks/` o `data/` | Archivos Excel con datos históricos pre-promoción | 14+ files depending on years range |
| `inventario_actual_ACTUAL.xlsx` | Datos current | `data/` o `current/` | Archivo Excel principal ACTUAL siendo trabajado | Nombre fijo por convención |

## 3. Pipeline de 14 Etapas con 30+ Transformaciones

### 3.1 Matriz de Etapas del Pipeline

| # | Etapa | Descripción | Transformaciones Clave | Dependencias | Output |
|---|-------|-------------|----------------------|--------------|--------|
| 1 | **Cargar fuente** | Leer archivo Excel seleccionado | `openpyxl` load, `validate_workbook_structure()` | Usuario selección | `raw_df` |
| 2 | **Validar estructura** | Verificar contenido mínino | 7 columnas REQUIRED check, content-type ZIP | Etapa 1 | `validación bool` |
| 3 | **Normalizar datos** | Aplicar `_normalize_dataframe()` | 30+ operaciones: columnas vacías, fechas, derivadas | Etapa 2 | `df_normalized` |
| 4 | **Calcular derivados** | `CambioFlag`, `CambioDetalle`, `Grosor` | `_derive_changes()`, `_compute_grosor()` | Etapa 3 | `df_derivados` |
| 5 | **Filtrar por criteria** | Aplicar los 37 FILTER_KEYS | `solo_con_cambio`, `umr_id_filter`, `year_filter`, etc. | Etapa 4 | `df_filtrado` |
| 6 | **Calcular mapas** | Preparar datos para MapFigure | Seleccionar columnas, calcular coordenadas | Etapa 5 | `map_data` |
| 7 | **Calcular EUR** | Estimated Ultimate Recovery | Cálculos P50/P90, conversión unidades | Etapa 5/6 | `eur_data` |
| 8 **Calcular Gun Barrel** | Bandas por landing | Orden fijo bandas, coordenada X `Coord_E-O_LP` | Etapa 5/6 | `gunbarrel_data` |
| 9 | **Generar QAQC** | Reports de calidad por hoja | 14 formatos Excel QAQC específicos | Etapa 4/5/6 | `qaqc_reports` |
| 10 | **Aplicar vistas** | Mostrar/ocultar según tabs | Condicionado por `tab.open` flag | Etapa 9 | `vista_actual` |
| 11 | **Exportar datos** | Generar 14 Excel + 2 TXT | `openpyxl` engine, `df.to_csv(sep='\\t')` | Etapa 10 | `files_export` |
| 12 | **Actualizar caches** | Guardar en `cache/` para reuse | `pickle.dump()`, `build_source_signature()` | Etapa 11 | `cache_actualizado` |
| 13 | **Marcar promoción** | Si aplica, crear `.carga_inventario_en_curso` | `pending_publication(data)`, SHA-256 checks | Etapa 12 | `estado_promoción` |
| 14 | **Renderizar UI** | Mostrar todo en Streamlit UI | Todo lo anterior renderizado en componentes | Etapa 13 | `interfaz_usuario` |

### 3.2 Transformaciones Individuales (30+ Detail)

| # | Transformación | Función Origen | Entrada | Salida | Comentario |
|---|---------------|----------------|---------|--------|------------|
| 1 | `_normalize_dataframe()` completa | `app.py` línea 237-305 | `raw_df` | `df_normalized` | 30+ ops: columnas vacías, nan→None, texto strip, fechas conversión |
| 2 | `_compute_grosor()` | `app.py` línea 220-234 | `df_normalized` | `df_con_grosor` | Base 8 valores + extrapolación por nivel |
| 3 | `_derive_changes()` | `app.py` línea 300-301 | `df_con_grosor` | `df_con_flags` | `CambioFlag` ≠, `CambioDetalle` texto concatenado |
| 4 | `_perf_mark()` | Diversas ubicaciones | Varios | Marks de tiempo | 73 llamadas en código |
| 5 | `_mapeo_state_tuple_for_cache()` | Diversas ubicaciones | State tuple | Cache key | 37 llamadas |
| 6 | `_norm_tecnicos_text()` | Diversas ubicaciones | Texto técnico | Normalizado | 19 llamadas |
| 7 | `_render_kpi_row()` | Diversas ubicaciones | Fila KPI | Formateo HTML | 19 llamadas |
| 8 | `_get_options_for_key()` | Diversas ubicaciones | Key string | Options list | 17 llamadas |
| 9 | `_sync_selected_with_options()` | Diversas ubicaciones | Value seleccionado | Sync con options | 17 llamadas |
| 10 | `build_source_signature()` | `source_signatures.py` | Path archivo | Signature metadata | Blake2b digest + items list |
| 11 | `build_pozos_tipo_signature()` | `source_signatures.py` | Múltiples files | Signature consolidated | Cache pozos tipo |
| 12 | `_validate_workbook()` | `inventory_upload.py` | Workbook abierto | Validation result | Content-type, hojas, columnas |
| 13 | `_read_legacy_file()` | `inventario_loader.py` | Sheet `DATOS` | DataFrame normalizado | Formato legacy pre-ACTUAL |
| 14 | `_normalize_dataframe` legacy | `inventario_loader.py` | Sheet `DATOS` | Mismo normalize | Mismo código reutilizado |
| 15 | `_build_promotion_plan()` | `inventory_promotion.py` | Historic files + mapping | Plan promotion | Validación 1:1, keep lists, conflicts |
| 16 | `promote_inventory()` | `inventory_promotion.py` | Plan + SHA-256 | Ejecución física | Copiar files, verify post, update caches |
| 17 | `recover_interrupted_promotion()` | `inventory_promotion.py` | Manifest + backup | Rollback automático | Verificar + restaurar archivos |
| 18 | `_hash()` | `source_versions.py` o `inventory_promotion.py` | Path archivo | SHA-256 digest | Para comparaciones metadata |
| 19 | `_clear_runtime_state_after_source_change()` | `app.py` línea ~L220 | Session state | Limpieza selectiva | 41 keys mapeadas |
| 20 | `_normalize_and_filter()` | Helper combinado | raw_df + filters | filtered_df | Atómicas en algunos casos |
| 21 | `calculate_category_balance()` | Helper de KPI | df_filtrado | Balance por categoría | Trigger `solo_con_cambio` flag |
| 22 | `format_currency()` | Helper de export | numeric value | String formatado | M €/STB/BOE dependiendo unidades |
| 23 | `convert_units_oil_gas()` | Helper de cálculo | value + scenario | converted value | P50/P90, métrico/imperial/BOE |
| 24 | `df_to_excel_14_formats()` | Helper export | df_filtrado + format | 14 hojas Excel | openpyxl engine para 13 + pyxlsb para #14 |
| 25 | `df_to_tsv()` | Helper export | df_filtrado | String TSV tabulado | `df.to_csv(sep='\\t')` |
| 26 | `df_to_string_aligned()` | Helper export | df_filtrado | String alineado | `df.to_string(index=False)` |
| 27 | `build_promotion_plan()` | `inventory_promotion.py` | User input | Plan struct | 1:1 mapping, conflicts detection |
| 28 | `validate_keep_flags()` | Helper promotion | keep list + mapping | Validation result | Cada actual max 1 vez |
| 29 | `check_duplicate_names_case_insensitive()` | Helper promotion | mapping dict | Error if duplicates | Case-fold comparison |
| 30 | `invalidate_all_caches()` | Helper state management | N/A | Clear all caches | Limpiar session + file caches |

## 4. Servicios FastAPI del Pipeline

### 4.1 `DataPipelineService` — Endpoints Principales

```python
# FastAPI endpoints for data pipeline

@app.get("/api/data/load/{source_id}")
async def load_data(
    source_id: str,
    filters: dict = Depends(get_filters),
    framework: str = 'SEC',
    db: Session = Depends(get_db)
):
    """Etapas 1-5: Cargar, validar, normalizar, derivar, filtrar."""
    service = DataPipelineService(db)
    result = await service.load_source(source_id, filters, framework)
    return result  # df_normalized + metadata

@app.get("/api/data/map/{source_id}")
async def get_map_data(
    source_id: str,
    scenario: str = 'P50',
    units: str = 'métrico',
    db: Session = Depends(get_db)
):
    """Etapas 6-7: Calcular datos para mapas + EUR."""
    service = DataPipelineService(db)
    result = await service.get_map_data(source_id, scenario, units)
    return result

@app.get("/api/data/gunbarrel/{source_id}")
async def get_gunbarrel_data(
    source_id: str,
    scenario: str = 'P50',
    db: Session = Depends(get_db)
):
    """Etapa 8: Calcular datos Gun Barrel."""
    service = DataPipelineService(db)
    result = await service.get_gunbarrel_data(source_id, scenario)
    return result

@app.get("/api/data/qaqc/{source_id}/{format_name}")
async def get_qaqc_report(
    source_id: str,
    format_name: str,  # uno de los 14 formatos QAQC
    db: Session = Depends(get_db)
):
    """Etapa 9: Generar reporte QAQC específico."""
    service = DataPipelineService(db)
    result = await service.generate_qaqc_report(source_id, format_name)
    return send_file(result['path'], as_attachment=True)

@app.post("/api/export/excel/{format_name}")
async def export_excel(
    format_name: str,  # 'cambios', 'datos', 'curvas', etc.
    source_id: str,
    request: ExportRequest,
    db: Session = Depends(get_db)
):
    """Etapa 11: Generar cualquiera de los 14 formatos Excel."""
    service = ExcelExportService()
    buffer = service.export(format_name, source_id, request)
    return StreamingResponse(...)

@app.get("/api/export/txt/{format_name}")
async def export_txt(
    format_name: 'tabulado' | 'alinado',
    source_id: str,
    db: Session = Depends(get_db)
):
    """Etapa 11: Generar cualquiera de los 2 formatos TXT."""
    service = TxtExportService()
    content = service.export(format_name, source_id)
    return StreamingResponse(...)
```

### 4.2 `CacheManagementService`

```python
@app.post("/api/cache/invalidate")
async def invalidate_caches():
    """Etapa 12: Invalidar todos los caches."""
    service = CacheManagementService()
    service.invalidate_all()
    return {"status": "caches_invalidated", "timestamp": datetime.utcnow()}

@app.get("/api/cache/status")
async def cache_status():
    """Etapa 12: Verificar estado de caches."""
    service = CacheManagementService()
    return service.status()
```

## 5. Flujo de Datos Completo (User Story)

```javascript
usuario interactúa con la app:
       │
       ├──▶ Selecciona archivo Excel → fetch GET /api/data/load/{source_id}
       │       │
       │       ├──▶ Etapa 1: openpyxl load workbook
       │       ├──▶ Etapa 2: validate_workbook_structure
       │       ├──▶ Etapa 3: _normalize_dataframe() 30+ ops
       │       ├──▶ Etapa 4: Derivar CambioFlag/CambioDetalle
       │       └──▶ Etapa 5: Aplicar 37 FILTER_KEYS filters
       │
       ├──▶ UI renderiza: Nav + FilterPanel con state actual
       │
       ├──▶ Usuario cambia filtros → fetch GET /api/data/load con nuevos filters
       │       (reutiliza steps 1-5, cache intermedio si validación unchanged)
       │
       ├──▶ Usuario selecciona tab "Mapa" → fetch GET /api/data/map/{source_id}
       │       │
       │       ├──▶ Etapa 6: Preparar map_data (coordenadas, categorías)
       │       ├──▶ Etapa 7: Calcular EUR según escenario P50/P90
       │       └──▶ Retornar datos estructurados para <MapFigure>
       │
       ├──▶ Usuario selecciona tab "Gun Barrel" → fetch GET /api/data/gunbarrel/{source_id}
       │
       ├──▶ Usuario selecciona tab "EUR" → fetch GET /api/data/qaqc/{source_id}/qaqc_eur
       │       │
       │       └──▶ 14 formatos QAQC disponibles, retorna Excel download
       │
       ├──▶ Usuario solicita export → POST /api/export/excel/{format}
       │       │
       │       └──▶ 14 formatos Excel + 2 TXT generados, download iniciado
       │
       └──▶ Usuario promociona → POST /api/promotion/plan + execute
               │
               ├──▶ Etapas 13-14: marcar, ejecutar, recovery si es necesario
```

## 6. Cache Management Detail

### 6.1 ¿Qué se cached y por cuánto tiempo?

| Cache Type | Key | TTL/Default | Cuándo expira |
|------------|-----|-------------|---------------|
| `dataframe_normalizado.pkl` | `source_id:framework` | 24h o invalidation manual | Cuando source change o fingerprint change |
| `source_signatures.pkl` | `source_id` | Persistente hasta change metadata | Siempre que mtime/size/name cambian |
| `pozos_tipo_consolidado.pkl` | `source_id:framework:scenario` | 24h | Cuando source change |
| `promotion_manifest.json` | `promotion_id` | Hasta recovery o completion | After execute + post-verification successful |
| `carga_inventario_en_curso` | `cache/` flag file | Hasta recovery/execution complete | Bloquea lecturas mientras promotion active |
| `temp_upload_{uuid}.xlsx` | `uploads/` | 24h o manual delete | After user download or session end |

### 6.2 Estrategia de Invalidación

```javascript
// React useData invalidation hook
import { useEffect, useState } from 'react';

export const useData = (sourceId: string, filters: FilterState) => {
  const [data, setData] = useState(null);
  const [fingerprint, setFingerprint] = useState(null);
  
  useEffect(() => {
    // 1. Obtener fingerprint actual desde API
    fetch(`/api/sources/validate?path=${sourceId}&sourceId=${sourceId}`)
      .then(r => r.json())
      .then(data => {
        setFingerprint(data.fingerprint);
        
        // 2. Si fingerprint unchanged, usar cache local
        if (data.stored_fingerprint && data.fingerprint === data.stored_fingerprint.digest) {
          // Cargar desde cache localStorage o sessionStorage
          const cached = localStorage.getItem(`data_${sourceId}`);
          if (cached) {
            setData(JSON.parse(cached));
          } else {
            // 3. Si no hay cache, fetch de la API
            fetch(`/api/data/load/${sourceId}?filters=${JSON.stringify(filters)}`)
              .then(r => r.json())
              .then(setData)
              .then(json => localStorage.setItem(`data_${sourceId}`, JSON.stringify(json)));
          }
        } else {
          // 4. fingerprint changed → fresh fetch, invalidar cache
          fetch(`/api/data/load/${sourceId}?filters=${JSON.stringify(filters)}`)
            .then(r => r.json())
            .then(setData)
            .then(json => localStorage.setItem(`data_${sourceId}`, JSON.stringify(json)));
        }
      });
  }, [sourceId, JSON.stringify(filters), fingerprint]);
  
  return { data, refresh: () => {/* trigger refetch */} };
};
```

## 7. Checklist de Implementación

### 5.1 Backend FastAPI (Fase 1)

```bash
□ Implementar DataPipelineService con 14 etapas encadenadas
□ Crear endpoints: GET /api/data/load/{source_id}, GET /api/data/map/{source_id}
□ Crear endpoints: GET /api/data/gunbarrel/{source_id}, GET /api/data/qaqc/{source_id}/{format}
□ Crear endpoints: POST /api/export/excel/{format_name}, GET /api/export/txt/{format_name}
□ Implementar CacheManagementService con invalidación por fingerprint
□ Migrar 30+ transformaciones a funciones utilities / FastAPI utilities
□ Integrar fingerprint validation (source_signatures.py equivalent)
□ Probar pipeline end-to-end con archivos de test realistas
```

### 5.2 Frontend React (Fase 1)

```bash
□ Crear useData hook con fingerprint invalidación logic
□ Integrar con <MapFigure>, <GunBarrelFigure>, <EurMapFigure> components
□ Integrar con <ExportManager> para 16 formatos de exportación
□ Migrar de st.dataframe / st.file_uploader a useData + <FileSelector>
□ Persistir datos en sessionStorage para survive navegación dentro de app
□ Manejo de loading states durante las 14 etapas pipeline
```

### 5.3 TypeScript Interfaces (Fase 1)

```typescript
□ DataPipelineStage: 1 | 2 | 3 | ... | 14 (enum de etapas)
□ LoadResult: df_normalized, metadata, fingerprint, validation
□ MapData: coordinates, categories, scenarios, units
□ GunBarrelData: bands, orden, coordenada_e_o_lp
□ QAQCReport: format, path, generationTimestamp
□ ExportRequest: format (16 options), sourceId, filters, scenario?, units?
□ FilterState: objeto con 37 FILTER_KEYS values
□ CacheStatus: dict with each cache type + expiry info
```

### 5.4 Testing (Fase 2)

```bash
□ Unit tests para cada una de las 30+ transformaciones individuales
□ Integration test DataPipelineService con archivos de test realistas
□ Integration test 14 formatos Excel output estructural validation
□ Integration test 2 formatos TSV/TXT output validation
□ Integration test fingerprint invalidation (change metadata → fresh fetch)
□ Integration test cache persistence and TTL behavior
□ E2E tests flujo completo: load → filter → map → export → promote
□ Test 410 tests pytest existentes migrados a contracts FastAPI
```

### 5.5 Migración de Datos Existente (Fase 1)

```bash
□ Migrar estructura de carpetas: data/ → FastAPI endpoints equivalent
□ Migrar pickles cache a FastAPI cache management service
□ Migrar 41 keys session_state a configuración estructurada + fingerprints
□ Validar que 14 etapas pipeline produzcan output idéntico/equivalente
□ Test comparativo: Streamlit output vs FastAPI + React output para mismo input
□ Documentar cualquier diferencia de comportamiento y justified exceptions
```

## 8. Evidencia y Referencias

| Referencia | Descripción | Línea / Sección |
|------------|-------------|-----------------|
| `app.py` lines 200-233 | Rutas datos, definición MAPEO_DATA_DIR | Ver archivo completo |
| `RELEVAMIENTO_flujo_datos.md` | Pipeline datos, 14 etapas + 30+ transformaciones | Sección 2-3, matriz completa |
| `RELEVAMIENTO_export.md` | 14 formatos Excel + 2 TXT, outputs | Validación export stage (étapa 11) |
| `RELEVAMIENTO_validacion.md` | 17 reglas validación, fingerprint checks | Válidas en etapas 2 + 5 pipeline |
| `Inventario_y_plan_modularizacion_app.md` | 379 funciones, modularización data | Módulos extraídos stages |
| `source_signatures.py` | build_source_signature, fingerprint validation | Válido en etapa 2 + cache management |
| `conftest.py` | 410 tests pytest fixtures data | Baseline testing data structure |

## 7. Firma

**Analista de Negocios:** Mary  
**Fecha:** 17/11/2026  
**Propósito:** Migración Streamlit → FastAPI + React - Path de Datos y Pipeline  
**Etapas pipeline:** 14 etapas mapeadas  
**Transformaciones:** 30+ individuales documentadas  
**Endpoints FastAPI:** 12 endpoints críticos definidos  
**Próximo documento:** RELEVAMIENTO_python.md

---

*Relevamiento generado automáticamente como parte de la especificación de migración. Formato: RELEVAMIENTO_<asunto>. Estado: CONFIRMED COMPLETE.*