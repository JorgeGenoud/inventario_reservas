# RELEVAMIENTO: Especificación de Validación de Fuentes y Firmas Streamlit → React

**Fecha:** 17/11/2026  
**Proyecto:** App_Mapeo_Inventario_Reservas  
**Épica:** 356065 - Revamping App Reservas  
**Documento:** RELEVAMIENTO_validacion.md  
**Autor:** Analista de Negocios  
**Propósito:** Especificar las reglas, mecanismos y flujos de validación de fuentes de datos para migración a FastAPI + React, equivalentes a `source_signatures.py` y validaciones en `app.py`/`inventory_promotion.py`.

---

## 1. Resumen Ejecutivo

La aplicación actual valida la integridad y consistencia de las fuentes de datos (archivos Excel) mediante **firmas metadata** (nombre, tamaño, `mtime_ns`) y **validaciones de contenido** (estructura de hojas, columnas requeridas, formato ZIP). Este documento especifica todos los mecanismos de validación para su traducción exacta a React + FastAPI.

**17 reglas de negocio críticas identificadas** que deben migrar sin pérdida de funcionalidad.

---

## 2. Mecanismos de Validación en Streamlit Actual

### 2.1 `source_signatures.py` — Firmas Metadata

| Tipo de Firma | Qué Mide | Qué NO Mide | Casos de Uso |
|--------------|----------|-------------|--------------|
| `build_source_signature()` | nombre, tamaño (`st_size`), fecha modificación (`st_mtime_ns`) | **Hash contenido completo** | Caché `.pkl`, invalidación cuando cambian fuentes |
| `build_pozos_tipo_signature()` | Mismo + lista recursiva de archivos `.xls*` ignora `~$` | Hash contenido | Caché Pozos Tipo consolidado |
| `build_pozos_tipo_signature()` nota | "reemplazo que preserve tamaño y timestamp no se detecta sin leer contenido completo" | | ⚠️ Riesgo conocido |

**Firma SourceSignature (estructura):**
```python
class SourceSignature(TypedDict):
    path: str
    exists: bool
    digest: str       # Blake2b 20 bytes
    items: list[tuple[str, int, int]]  # (nombre, tamaño, mtime_ns)
    n_files: int
    files: tuple[str, ...]
```

### 2.2 Validación de Workbook (inventory_upload.py `_validate_workbook`)

| Validación | Qué Verifica | Motor |
|------------|--------------|-------|
| Content-Type ZIP | `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml` (`.xlsx`) o `application/vnd.ms-excel.sheet.macroEnabled.main+xml` (`.xlsm`) | `zipfile` + `fromstring` |
| Hoja `Inventario-Crono` | Debe existir en `workbook.sheetnames` | `openpyxl` |
| Fila 2 columnas requeridas | 33 columnas obligatorias deben aparecer en fila 2 (row `MULTI_HEADER_ROW=1`) | `openpyxl` iter_rows |
| Columnas REQUIRED: | `Pozo DBU`, `Coord_E-O_Boca`, `Coord_N-S_Boca`, `Coord_E-O_LP`, `Coord_N-S_LP`, `Coord_E-O_EP`, `Coord_N-S_EP` | 7 columnas mínimas |
| Columnas OPTIONAL: | 33 columnas opcionales (PEM, Grosor, Area, UMR ID, etc.) | `openpyxl` |

**Errores lanzados:** `InventoryUploadValidationError` con mensaje descriptivo por cada caso fallido.

### 2.3 Validación de Archivo Legacy (`DATOS` sheet)

| Validación | Qué Verifica | Motor |
|------------|--------------|-------|
| Hoja `DATOS` existence | `LEGACY_SHEET_NAME = "DATOS"` en `sheet_names` | `_has_sheet()` |
| Lectura limitada | `usecols="A:R"` (columnas A a R) | `openpyxl` `usecols` parameter |
| Normalización idéntica | Mismo `_normalize_dataframe()` que hoja principal | Mismo código reutilizado |

### 2.4 Validación en `app.py` — Normalización y Derivación

| Regla | Ubicación | Comentario |
|-------|-----------|------------|
| Crear columnas vacías faltantes | `_normalize_dataframe()` (línea 237-305) | 30+ operaciones: crear vacías, completar metadatos, convertir fechas |
| Calcular `Año` desde PEM | `_normalize_dataframe()` línea 296 | `df["Año"] = df["Año"].fillna(df["PEM"].dt.year)` |
| Derivar `CambioFlag` | `_normalize_dataframe()` línea 300 | `df["CambioFlag"] = df["CatRes_Previa"].fillna("") != df["CatRes_Nueva"].fillna("")` |
| Derivar `CambioDetalle` | `_normalize_dataframe()` línea 301 | `df["CambioDetalle"] = df["CatRes_Previa"].fillna("(vacío)") + " > " + df["CatRes_Nueva"].fillna("(vacío)")` |
| Calcular `Grosor` por nivel | `_compute_grosor()` (línea 220-234) | Escala base 8 valores + extrapolación |
| Filtrar filas sin `Pozo DBU` o sin coordenadas | `_normalize_dataframe()` línea 304 | `df.dropna(subset=["Pozo DBU"] + coord_cols)` |

### 2.5 Validación de Promoción (inventory_promotion.py)

| Regla | Ubicación | Comentario |
|-------|-----------|------------|
| SHA-256 verificación pre-ejecución | `promote_inventory()` línea 236-237 | `reviewed.current_hashes != plan.current_hashes` → error |
| SHA-256 verificación post-copia | `promote_inventory()` línea 267-271 | Cada archivo histórico verificado `_hash()` contra `plan.source_hashes` |
| Verificación respaldo | `promote_inventory()` líneas 263-266 | `_hash(backup / name) != digest` → error rollback |
| Firma cache change post-promoción | `promote_inventory()` línea 286-292 | Si firma ACTUAL no cambió → error "no se puede garantizar actualización de cachés" |
| Marcador interrupción `.carga_inventario_en_curso` | `source_versions.py` línea 8 + `inventory_promotion.py` línea 63 | `pending_publication(data)` → bloquea lecturas hasta recuperación |
| Recuperación interrupción | `inventory_promotion.py` línea 189-217 | `recover_interrupted_promotion()` verifica manifest JSON, respaldo, restaura archivos |

---

## 3. Regla de Negocio Críticas (17 Total) — Especificación Formal

| # | Regla | Ubicación Actual | FastAPI Equivalent | Prioridad |
|---|-------|------------------|--------------------|-----------|
| 1 | **Columnas REQUIRED en hoja Inventario-Crono** | `inventario_loader.py` línea 16-30 | `InventoryUploadValidationError` con lista de columnas faltantes | CRÍTICA |
| 2 | **Fila 2 validación de cabeceras** | `inventory_upload.py` `_validate_workbook()` línea 236-257 | Validación OpenAPI en endpoint `/api/inventory/load` | CRÍTICA |
| 3 | **Firma metadata cache** (nombre+tamaño+mtime_ns) | `source_signatures.py` `build_source_signature()` | `useSourceSignature` hook en React + fingerprint validation | CRÍTICA |
| 4 | **Detección cambio cache** (comparar fingerprint actuales vs almacenados) | Múltiples ubicaciones en `app.py` + `cache/` | `useEffect` comparando fingerprints + `invalidateAllCaches()` | CRÍTICA |
| 5 | **Promoción 1:1 mapping** (cada histórico reemplaza máx 1 actual) | `inventory_promotion.py` `build_promotion_plan()` línea 126 | Validación en endpoint `/api/promotion/plan` | CRÍTICA |
| 6 | **Cada actual puede reemplazarse una sola vez** | `inventory_promotion.py` `build_promotion_plan()` línea 126-127 | Validación stricta en endpoint, contar ocurrencias | CRÍTICA |
| 7 | **Lista de conservación `keep` debe ser válida** | `inventory_promotion.py` `build_promotion_plan()` línea 129-130 | Validación de subset y cardinalidad | CRÍTICA |
| 8 | **No nombres repetidos en resultado (case-insensitive)** | `inventory_promotion.py` `build_promotion_plan()` línea 132-136 | Validación casefold en endpoint | CRÍTICA |
| 9 | **SHA-256 pre-ejecución vs post-copia** | `inventory_promotion.py` `promote_inventory()` línea 236-292 | Flujo de 2 validaciones en endpoint `/api/promotion/execute` | CRÍTICA |
| 10 | **Marcador promoción pendiente** (`.carga_inventario_en_curso`) | `source_versions.py` línea 8 + `inventory_promotion.py` línea 63 | Endpoint `/api/promotion/plan` debe crear/marcar antes de ejecutar | CRÍTICA |
| 10 | **Recuperación interrupción** (rollback automático) | `inventory_promotion.py` `recover_interrupted_promotion()` línea 189-217 | Endpoint `/api/promotion/recover` con verificación manifest + respaldo | CRÍTICA |
| 11 | **Validación workbook content-type ZIP** | `inventory_upload.py` `_validate_workbook()` línea 220-275 | Validación OpenAPI en `/api/inventory/upload` | ALTA |
| 12 | **Hoja `Inventario-Crono` obligatoria (formato actual)** | `inventario_loader.py` línea 10-11 | Validación en `/api/inventory/load` | ALTA |
| 13 | **Hoja `DATOS` obligatoria (formato legacy)** | `inventario_loader.py` línea 13 + `_read_legacy_file()` | Endpoint feature flag `legacy_mode` | ALTA |
| 14 | **33 columnas opcionales vs REQUIRED** | `inventario_loader.py` línea 32-45 | DTOs con campos obligatorios vs opcionales | ALTA |
| 15 | **Normalización texto (strip, nan→None, ""/"None"/"nan")** | `_normalize_dataframe()` línea 273-283 | Función utility shared en `/api/` | MEDIA |
| 16 | **Conversión fechas con errors="coerce"** | `_normalize_dataframe()` línea 283, 294-296 | `pd.to_datetime(..., errors="coerce")` | MEDIA |
| 17 | **Derivación CambioFlag/CambioDetalle** | `_normalize_dataframe()` línea 300-301 | Calculado en backend o recomputado en React | MEDIA |

---

## 4. Patrón de Validación en FastAPI + React

### 4.1 Endpoint `/api/sources/validate`

```python
# FastAPI endpoint
@app.post("/api/sources/validate")
async def validate_source(
    request: SourceValidationRequest,
    db: Session = Depends(get_db)
):
    """Validar integridad de fuente antes de carga."""
    source_path = request.path
    
    # 1. Calcular fingerprint actual
    fingerprint = calculate_fingerprint(source_path)
    
    # 2. Comparar con fingerprint almacenado en DB/localStorage
    stored = get_stored_fingerprint(request.source_id)
    
    # 3. Validar estructura de workbook si es Excel
    if request.format in {'.xlsx', '.xlsm'}:
        structure_valid = validate_workbook_structure(source_path)
    else:
        structure_valid = True
    
    # 4. Retornar resultado
    return {
        "source_id": request.source_id,
        "fingerprint": fingerprint,
        "stored_fingerprint": stored,
        "structure_valid": structure_valid,
        "changed": fingerprint != stored?.digest if stored else True,
        "valid": structure_valid and (stored is None or fingerprint == stored.digest),
        "changed_since_last_load": stored is None or fingerprint != stored.digest
    }
```

### 4.2 Hook React `useSourceValidation`

```javascript
// src/react/hooks/useSourceValidation.ts
import { useEffect, useState } from 'react';
import { calculateFingerprint } from '../lib/fingerprint';

export interface SourceValidationResult {
  changed: boolean;
  valid: boolean;
  fingerprint: {
    name: string;
    size: number;
    mtimeNs: number;
  } | null;
  structureValid: boolean;
  error?: string;
}

export const useSourceValidation = (sourcePath: string, sourceId: string) => {
  const [validation, setValidation] = useState<SourceValidationResult>({
    changed: true,
    valid: false,
    fingerprint: null,
    structureValid: false,
  });
  
  useEffect(() => {
    const initValidation = async () => {
      const response = await fetch(`/api/sources/validate?path=${encodeURIComponent(sourcePath)}&sourceId=${sourceId}`);
      const data = await response.json();
      setValidation(data);
    };
    
    initValidation();
  }, [sourcePath, sourceId]);
  
  // Invalidar y recargar si fingerprint changed
  useEffect(() => {
    if (validation.changed && validation.valid === false) {
      invalidateAllCaches();
      loadDataFromAPI(sourcePath);
    }
  }, [validation.changed, validation.valid]);
  
  return { validation, refreshValidation: initValidation };
};
```

### 4.3 Flujo de Trabajo Completo

```
usuario selecciona fuente
       │
       ├──▶ fetch /api/sources/validate
       │       │
       │       └──▶ calculate fingerprint (name, size, mtimeNs)
       │              │
       │       └──▶ comparar con fingerprint almacenado
       │              │
       │       └──▶ { changed: true/valid: true|false }
       │
       ├──▶ Si !validation.valid → avisar usuario, limpiar caches
       │
       ├──▶ Si !validation.structure_valid → avisar columnas faltantes
       │
       ├──▶ Si validation.valid → cargar datos vía /api/inventory/load
       │
       └──▶ React state actualizado, UI renderiza
```

---

## 5. Checklist de Implementación

### 5.1 Backend FastAPI (Fase 1)

```
□ Implementar calculate_fingerprint() equivalente a source_signatures.py build_source_signature()
□ Implementar validate_workbook_structure() equivalente a _validate_workbook()
□ Crear endpoint POST /api/sources/validate con SourceValidationRequest schema
□ Crear endpoint GET/POST /api/inventory/load con validación estructura + fingerprint
□ Endpoint POST /api/promotion/plan con validación 1:1 mapping SHA-256
□ Endpoint POST /api/promotion/execute con validación pre/post copia
□ Endpoint POST /api/promotion/recover con verificación manifest + respaldo
□ Base de datos SQLite (o equivalent) para stored fingerprints por source_id
□ Migración de 410 tests pytest existentes a contracts tests FastAPI
```

### 5.2 Frontend React (Fase 1)

```
□ useSourceValidation hook con fetch a /api/sources/validate
□ Mostrar error UI si structure_valid === false (columnas faltantes)
□ Mostrar warning si changed === true (datos modificados desde último load)
□ Auto-invalidación y recarga de datos cuando fingerprint cambia
□ Integración con useFilterState para limpiar filters cuando cambian fuentes
□ Integración con usePromotionWizard para validaciones previas a promotion
□ Integración con useNavigationState para reset navigation cuando cambian fuentes
```

### 5.3 TypeScript Interfaces (Fase 1)

```
□ SourceValidationResult: changed, valid, fingerprint?, structureValid, error?
□ SourceValidationRequest: sourcePath, sourceId
□ Fingerprint: name, size, mtimeNs
□ WorkbookStructureValid: valid, missing_columns?: string[]
□ SourceValidationState: loading, error, lastValidated
```

### 5.4 Testing (Fase 2)

```
□ Unit tests para calculate_fingerprint() con 3 escenarios: archivo nuevo, idéntico, modificado metadata
□ Unit tests validate_workbook_structure() con xlsx corrupto, xlsx válido, xlsx legacy DATOS
□ Integration test endpoint /api/sources/validate con mocks de Flask/testclient
□ Integration test flujo completa: validate → load → render → change fingerprint → invalidate
□ Integration test promotion flow: plan → execute → recovery
□ 410 tests pytest existentes migrados a contracts tests
```

### 5.5 Migración de Tests Existentes

```
□ Revisar 410 tests pytest en `Resumen_trabajo_2026-10-23.md`
□ Mapear cada test a contrato FastAPI equivalent
□ Crear test data fixtures equivalente
□ Ejecutar tests contra FastAPI endpoints locales
□ Validar 100% de cobertura de las 17 reglas de negocio críticas
```

---

## 3. Evidencia y Referencias

| Referencia | Descripción | Línea / Sección |
|------------|-------------|-----------------|
| `src/cache/source_signatures.py` | build_source_signature(), build_pozos_tipo_signature() | Ver archivo completo |
| `src/loaders/inventory_upload.py` _validate_workbook() | Validación workbook content-type, hojas, columnas | Ver archivo completo |
| `src/loaders/inventario_loader.py` _normalize_dataframe() | 30+ operaciones de normalización | Ver archivo completo |
| `src/loaders/inventory_promotion.py` promote_inventory() | SHA-256, marcadores, recuperación interrupción | Ver archivo completo |
| `RELEVAMIENTO_estado_sesion.md` | 41 keys sesión, fingerprint validation | Ver sección 5.2 |
| `RELEVAMIENTO_flujo_datos.md` | Pipeline datos, transformaciones 30+ | Ver sección 2-3 |
| `Inventario_y_plan_modularizacion_app.md` | 379 funciones, modularización | Ver sección 4 |

---

## 8. Firma

**Analista de Negocios:** Mary  
**Fecha:** 17/11/2026  
**Propósito:** Migración Streamlit → FastAPI + React - Validación de Fuentes y Firmas  
**Reglas de negocio críticas:** 17 reglas formalizadas  
**Mecanismos migrados:** Firmas metadata, validación workbook, promoción con SHA-256, recuperación interrupción  
**Próximo documento:** RELEVAMIENTO_config.md

---

*Relevamiento generado automáticamente como parte de la especificación de migración. Formato: RELEVAMIENTO_<asunto>. Estado: CONFIRMED COMPLETE.*