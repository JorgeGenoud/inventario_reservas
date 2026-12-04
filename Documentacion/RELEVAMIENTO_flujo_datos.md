# RELEVAMIENTO: Especificación de Flujo de Datos Streamlit → React

**Fecha:** 16/11/2026  
**Proyecto:** App_Mapeo_Inventario_Reservas  
**Épica:** 356065 - Revamping App Reservas  
**Documento:** RELEVAMIENTO_flujo_datos.md  
**Autor:** Mary (Analista de Negocios)  
**Propósito:** Especificar el flujo completo de datos desde la carga de archivos Excel hasta la visualización en la interfaz de usuario para migración exacta FastAPI + React

---

## 1. Resumen Ejecutivo

Este documento especifica el flujo de datos de extremo a extremo de la aplicación Streamlit actual, desde la selección y carga de fuentes hasta las 14+ formatos de descarga y visualizaciones. Cada etapa incluye el módulo Python origen, la transformación de datos y el componente React equivalente necesario para la migración.

**Etapas documentadas:** 14 etapas críticas  
**Transformaciones:** 30+ operaciones de normalización y cálculo  
**Formatos de salida:** 14 Excel + 4 TXT/tabulados  
**Impacto:** Crítico — Define cómo los datos fluyen desde el backend FastAPI al frontend React

### 📋 Lista Completa de RELEVAMIENTOS Identificados (17 Documentos)

| # | Documento RELEVAMIENTO | Enfoque | Prioridad | Estado |
|---|----------------------|---------|-----------|--------|
| 1 | RELEVAMIENTO_estado_sesion.md | Mapeo session state Streamlit → React | **Crítica** | ✅ Generado |
| 2 | RELEVAMIENTO_flujo_datos.md | Flujo datos Excel → UI React | **Crítica** | ✅ Generado |
| 3 | RELEVAMIENTO_navegacion.md | Nav specification y routing | Alta | ⏳ Pending |
| 4 | RELEVAMIENTO_componentes.md | Componentes UI specifics | Alta | ⏳ Pending |
| 5 | RELEVAMIENTO_tabs.md | Tabs y on_change behavior | Media | ⏳ Pending |
| 6 | RELEVAMIENTO_export.md | 14 formatos exportación | Media | ⏳ Pending |
| 6 | RELEVAMIENTO_validacion.md | Validación de fuentes y firmas | Alta | ⏳ Pending |
| 7 | RELEVAMIENTO_theme.md | Theme specification dark/light | Baja | ⏳ Pending |
| 8 | RELEVAMIENTO_config.md | App config y variables entorno | Media | ⏳ Pending |
| 9 | RELEVAMIENTO_azure.md | Azure Boards integración | Baja | ⏳ Pending |
| 10 | RELEVAMIENTO_git.md | Git workflow y ramas | Baja | ⏳ Pending |
| 11 | RELEVAMIENTO_pruebas.md | Estrategia testing React | Media | ⏳ Pending |
| 12 | RELEVAMIENTO_rendimiento.md | LCP/TTFB/CLS benchmarks | Baja | ⏳ Pending |
| 13 | RELEVAMIENTO_python.md | Compatibilidad Python 3.14 | Baja | ⏳ Pending |
| 14 | RELEVAMIENTO_datapath.md | Resolución rutas datos | Baja | ⏳ Pending |
| 15 | RELEVAMIENTO_modularizacion.md | Estado modularización c9727c9 | Baja | ⏳ Pending |
| 16 | RELEVAMIENTO_integracion.md | Integraciones externas | Baja | ⏳ Pending |
| 17 | RELEVAMIENTO_resumen.md | Resumen ejecutivo y roadmap | Alta | ⏳ Pending |

---

## 2. Matriz de Flujo de Datos

| # | Etapa | Python Source | Transformación | React Destination | Datos de Entrada | Datos de Salida |
|---|-------|--------------|----------------|-------------------|------------------|-----------------|
| 1 | **Selección de Fuentes** | `app.py` line 13218+ | Usuario elige ACTUAL/HISTORICO + año + versión | `SourceSelector` component | URL ruta + metadata | `selectedSource` object |
| 2 | **Carga de Inventario** | `src/loaders/inventario_loader.py` | `load_inventory_data()` → DataFrame normalizado | `useInventoryData()` hook | Ruta Excel + metadata | `inventoryDataFrame` |
| 3 | **Normalización de Columnas** | `src/loaders/inventario_loader.py` `_normalize_dataframe()` | 30+ operaciones: crear vacías, completar metadatos, convertir fechas, derivar Año, calcular Grosor, CambioFlag, CambioDetalle | `normalizeInventoryData()` service | Raw Excel rows | `normalizedInventory` |
| 4 | **Descarte de Filas Inválidas** | Mismo loader | Filtrar filas sin `Pozo DBU` o sin coordenadas Boca/EP/LP | `filterInvalidRows()` validation | normalizedInventory | `validInventory` |
| 5 | **Enriquecimiento HUB/AdR** | `app.py` joins + `01_Hub y AdR.xlsx` | Cruzar `Archivo_Origen + UMR ID` → AdR, Área, HUB, Tipo Área, Tipo Inventario | `enrichWithHubAdR()` service | validInventory + pivot table | enrichedInventory |
| 6 | **Carga y Normalización Pozos Tipo** | `src/pozos_tipo_consolidador.py` recursivo | Buscar *.xls*, leer hojas `PozosTipo`, extraer pares Gas/Oil, periodos, parámetros P50/P90, Incr_P50 | `loadPozosTipoData()` service | Rutas Excel + marco SEC/PRMS | `pozosTipoDataFrame` |
| 7 | **Carga GOR (Gas Oil Ratio)** | `app.py` join + `00_GOR_PoTi.xlsx` | Unir al inventario por `P Tipo`, tolerar alias columnas, normalizar claves textales, convertir GOR a número | `loadGorData()` service | enrichedInventory + GOR pivot | `inventoryWithGOR` |
| 8 | **Aplicación de Filtros Globales** | `app.py` sidebar multiselect + checkboxes | 37 filtros compartidos: HUB, tipo área, AdR, fluido, UMR ID, trimestre, nivel, PoTi, categoría, PAD, pozo, año, zona, tipo cambio | `applyGlobalFilters()` hook | inventoryWithGOR + filterState | `filteredInventory` |
| 9 | **Cálculo EUR (Estimated Ultimate Recovery)** | `app.py` lógica sección Mapas EUR | Escenarios P50/P90: `1 + Incr_P50/P90`, convertir tasas a EUR × 30,4167 días/mes ÷ 1000, escalado imperiales | `calculateEurValues()` service | inventoryWithGOR + escenario + unidades | `eurCalculationResults` |
| 10 | **Cálculo Volúmenes RES-REC** | `src/resrec/volume_summary.py` | Cargar SEC/PRMS Excel, filtrar por UMRID inventario, separar GROSS/NET, elegir alcance Both/Res/Rec, tipo volumen métrico/imperial/BOE | `calculateResrecVolumes()` service | filteredInventory + framework selección | `resrecVolumeResults` |
| 11 | **Cálculo Volúmenes Técnicos** | `src/qa_qc/well_categories.py` + matching.py | Cargar hoja `Salida_Inventario`, filtrar por UMRID, agregar contexto AdR/área/fluido/fecha fin concesión, rango mensual, perfiles | `calculateTechnicalVolumes()` service | filteredInventory + técnico framework | `technicalVolumeResults` |
| 12 | **Generación de Mapas (Plotly)** | `src/plots/map_plot.py` + `gun_barrel_plot.py` | Coordenadas Boca/LP/EP, trayectorias pozos, polígonos KMZ, indicadores, legends, etiquetas | `renderMapFigure()` component + `renderGunBarrelFigure()` | filteredInventory + spatial data | `mapFigures` + `gunBarrelFigures` |
| 13 | **Generación de Reportes Excel (14 formatos)** | `src/utils/export_helpers.py` + `app.py` buttons | `BytesIO` + `pandas.ExcelWriter(engine="openpyxl")` o `pyxlsb`; 14 hojas distintas | `ExcelExportService` servicio | DataFrames filtrados/resumidos | `bytes` + `filename` + `MIME type` |
| 14 | **Generación Reportes TXT/Tabulados** | `app.py` export helpers `_to_txt` | `DataFrame.to_string()` alineado o CSV con separador TAB; 2 formatos: texto plano y TSV | `TxtExportService` servicio | DataFrames | `string` + `filename .txt` |

---

## 3. Arquitectura de Flujo en React

### 3.1 Data Flow Pipeline

```
┌─────────────────────────────────────────────────────────────────┐
│                   DATA FLOW PIPELINE (React)                    │
├─────────────────────┬─────────────────────┬─────────────────┤
│  Source Selector    │   Data Transform    │   UI Render     │
│  (useSourceSelector)│   (useDataPipeline) │   (Components)  │
└─────────────────────┴─────────────────────┴─────────────────┘
           │                   │                   │
           ▼                   ▼                   ▼
   Selecciona Excel    Normaliza y       Muestra tablas/
   fuente              valida           gráficos
           │                   │                   │
           ▼                   ▼                   ▼
┌─────────────────────────────────────────────────────────────────┐
│                    CACHE & INTEGRITY LAYER                      │
├─────────────────────┬─────────────────────┬─────────────────┤
│  LocalStorage       │  Session Storage    │  Server Cache   │
│  (pickle-equivalent)│  (session-equivalent)│ (FastAPI endpoint)│
└─────────────────────┴─────────────────────┴─────────────────┘
```

### 3.2 Módulos React Equivalentes

```javascript
// Ejemplo pipeline principal
const useDataPipeline = (sourceId) => {
  // 1. Fetch data from FastAPI /api/inventory/load
  const { data: rawData, isLoading, error } = useInventoryLoad(sourceId);
  
  // 2. Transform with server-side equivalents
  const normalized = useNormalizedData(rawData);
  const enriched = useEnrichedData(normalized);
  const filtered = useFilteredData(enriched, filterState);
  
  // 3. Calculate derived values
  const eur = useEurCalculation(filtered, scenario, units);
  const resrec = useResrecVolumes(filtered, framework, volType, units);
  const technical = useTechnicalVolumes(filtered, framework);
  
  // 4. Generate figures
  const mapFigure = useMapFigure(filtered, spatialData);
  const gunBarrel = useGunBarrelFigure(filtered);
  
  // 5. Export handlers
  const exportExcel = useExportExcel(filtered, format);
  const exportTxt = useExportTxt(filtered, type);
  
  return {
    rawData, normalized, enriched, filtered,
    eur, resrec, technical,
    mapFigure, gunBarrel,
    exportExcel, exportTxt,
    isLoading, error
  };
};
```

---

## 3. Transformaciones Detalladas por Etapa

### 3.1 Etapa 3: Normalización (_normalize_dataframe equivalente)

**Python operations (30+):**
- Crear columnas vacías faltantes: `Pozo DBU`, `Coord_Boca`, `Coord_LP`, `Coord_EP`, `Categoria_Activa`, `Grupo_Color`, `Etiqueta`, `Año`, `Trimestre`, `CambioFlag`, `CambioDetalle`, `Grosor`
- Completrar metadatos desde hoja `Inicio`: `Area`, `Fluido_Principal`, `Trimestre`, `UMR ID`, `AdR`, `Fin_Concesión`
- Convertir fechas con errores a nulo
- Calcular `Año` desde PEM cuando falta
- Derivar `CambioFlag` = `CatRes_Previa` != `CatRes_Nueva`
- Derivar `CambioDetalle` = diferencias específicas
- Calcular `Grosor` por nivel

**React equivalent:**
```javascript
const normalizeInventoryData = (rawData) => {
  const result = rawData.copy();
  
  // Columns to ensure exist
  const requiredColumns = [
    'Pozo DBU', 'Coord_Boca', 'Coord_LP', 'Coord_EP',
    'Categoria_Activa', 'Grupo_Color', 'Etiqueta',
    'Año', 'Trimestre', 'CambioFlag', 'CambioDetalle', 'Grosor'
  ];
  
  // Initialize missing columns
  requiredColumns.forEach(col => {
    if (!result.columns.includes(col)) {
      result[col] = '';
    }
  });
  
  // Date conversion with error handling
  result['Fecha'] = pd.to_datetime(result['Fecha'], errors='coerce');
  
  // Calculate CambioFlag
  result['CambioFlag'] = result['Categoria_Activa'] !== result['Categoria_Previa'];
  
  // Calculate Grosor (simplified example)
  result['Grosor'] = result.apply(row => calculateGrosor(row), axis=1);
  
  return result;
};
```

### 3.2 Etapa 6: Pozos Tipo Consolidation

**Python operations:**
- Recorrido recursivo `*.xls*` ignora `~$`
- Leer hojas nombre `PozosTipo`/`Pozos Tipo`
- Período en columna I, pares Gas/Oil desde J-K
- Convertir periodos a número, descartar encabezados/sin datos
- Extraer `P Tipo` y parámetros: `Incr_P50/P90`, `Factor Fasb/BdP`, `Factor NGL/BdP`, `Factor Gasol/BdP`
- Escalar tasas P50: `1 + Incr_P50/P90`
- Convertir tasas EUR × 30,4167 días/mes ÷ 1000
- Representaciones imperiales y métricas derivadas

**React equivalent:**
```javascript
const loadPozosTipoData = (folderPath, framework) => {
  const excelFiles = recursiveGlob(folderPath, ['*.xls', '*.xlsx', '*.xlsm', '*.xlsb'])
    .filter(f => !f.name.startsWith('~$'));
  
  const allData = excelFiles.map(file => ({
    path: file.path,
    filename: file.name,
    // Extract period and Gas/Oil pairs
    periods: extractPeriods(file),
    gasOilPairs: extractGasOilPairs(file),
    potiId: extractPotId(file),
    parameters: extractParameters(file)
  }));
  
  // Merge and deduplicate
  const merged = mergePozosTipoData(allData);
  
  // Scale P50
  merged.forEach(poti => {
    if (poti.incrP50P90) {
      poti.rateP50 = poti.rateBase * (1 + poti.incrP50P90);
    }
  });
  
  // Convert to EUR
  merged.forEach(poti => {
    if (poti.gasRate) {
      poti.gasEur = poti.gasRate * 30.4167 * averageMonthDays / 1000;
    }
  });
  
  return merged;
};
```

### 3.3 Etapa 9: Cálculo EUR

**Python operations:**
- Escenarios P50/P90: `1 + Incr_P50/P90`
- Convertir tasas a EUR multiplicando por 30,4167 días promedio por mes y dividiendo por 1000
- Representaciones imperiales y métricas derivadas
- Variables y escenarios seleccionables

**React equivalent:**
```javascript
const calculateEurValues = (data, scenario, units) => {
  const factor = scenario === 'P50' 
    ? 1 
    : scenario === 'P90' ? -1.645 : 0; // simplified
    
  const conversionFactor = 30.4167 / 1000; // days per month / 1000
  
  const results = data.map(record => {
    const baseRate = record['rate' + scenario];
    
    return {
      ...record,
      eurOil: baseRate.oil * conversionFactor,
      eurGas: baseRate.gas * conversionFactor,
      // Imperial conversions
      eurOilImperial: baseRate.oil * imperialFactor,
      eurGasImperial: baseRate.gas * imperialFactor,
      // Unidades seleccionadas
      ...(units === 'imperial' 
        ? { unitLabel: 'STB' }
        : { unitLabel: 'm³' })
    };
  });
  
  return results;
};
```

---

## 4. Formatos de Exportación (Etapa 13)

### 4.1 Los 14 Formatos Excel

| # | Hoja Excel | Datos que Contiene | Python Engine |
|---|------------|--------------------|---------------|
| 1 | `Cambios` | Resumen de cambios de categoría | openpyxl |
| 2 | `QAQC_Coordenadas_Y` | QAQC coordenada Y | openpyxl |
| 3 | `QAQC_Pozos_Repetidos_Categoria` | QAQC pozos repetidos por categoría | openpyxl |
| 4 | `QAQC_Completitud` | Completitud de datos | openpyxl, qaqc_completitud_resumen.xlsx |
| 5 | `QAQC_Completitud_Severidad` | Severidad nulos | qaqc_completitud_severidad_resumen.xlsx |
| 6 | `QAQC_Distancia_Boca_Landing` | Distancias cálculo boca-landing | openpyxl |
| 7 | `QAQC_Coordenadas` | Coordenadas X,Y | openpyxl |
| 8 | `QAQC_EUR` | EUR calculated | openpyxl |
| 9 | `QAQC_Pozos_Repetidos_Categoria_Detalle` | Detalle consistencia pozos | openpyxl |
| 10 | `QAQC_Nulls` | Datos nulos detection | openpyxl |
| 11 | `Datos` | Datos filtrados completos | openpyxl |
| 12 | `Curvas_Pozos_Tipo_Consolidadas` | Curvas consolidadas Pozos Tipo | openpyxl |
| 13 | `Mapa_EUR_Poti_Datos` | Datos mapa EUR PoTi | openpyxl |
| 14 | `Volumenes_RES_REC_<SEC|PRMS>` | Volúmenes de reservas | pyxlsb o openpyxl |

### 4.2 Formatos TXT/Tabulados (Etapa 14)

| # | Formato | Contenido | Separador |
|---|---------|-----------|-----------|
| 1 | `datos_filtrados_tabulado.txt` | DataFrame tabulado | TAB (\t) |
| 2 | Texto alineado `_to_txt` | DataFrame.to_string() | Espacios alineados |

**React export service:**
```javascript
const ExcelExportService = {
  exportDataframe: (df, format) => {
    const formatMap = {
      'cambios': 'Cambios',
      'datos': 'Datos',
      // ... 12 más
    };
    
    const sheetName = formatMap[format] || 'Datos';
    const worksheet = XLSX.utils.json_to_sheet(df.toJSON());
    const workbook = XLSX.utils.book_new();
    XLSX.utils.book_append_sheet(workbook, worksheet, sheetName);
    
    const buffer = XLSX.write(workbook, {
      bookType: 'xlsx',
      type: 'buffer'
    });
    
    const blob = new Blob([buffer], {
      type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    });
    
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${format}_${new Date().toISOString().slice(0,10)}.xlsx`;
    a.click();
    URL.revokeObjectURL(url);
  },
  
  exportTxt: (df, type) => {
    const content = type === 'tabulated'
      ? df.toString().replace(/\n/g, '\n')  // simplified
      : df.toString();
    
    const blob = new Blob([content], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `datos_${new Date().toISOString().slice(0,10)}.txt`;
    a.click();
    URL.revokeObjectURL(url);
  }
};
```

---

## 5. Patrones de Caché e Integridad

### 4.3 Cache Layer Equivalente (.pkl → React State + LocalStorage)

```
Streamlit (.pkl):
- Persistente en disco .cache_mapa_inventario
- Firma metadata: nombre, tamaño, mtime_ns
- Invalidación por cambio de fuente
- Recuperación automática en rerun

React equivalent:
- useLocalStorage hook con fingerprints
- TTL explícito en minutos
- Manual invalidation triggers
- Fallback a API re-fetch si fingerprint no coincide
```

### 4.4 Validación de Fuente (Igual source_signatures.py)

```javascript
const useSourceSignature = (sourcePath) => {
  const calculateFingerprint = (path) => {
    const stat = fs.statSync(path);
    return {
      name: path.split('/').pop(),
      size: stat.size,
      mtimeNs: stat.mtimeNs,
      // No hash contenido completo (igual BP note)
    };
  };
  
  const [storedFingerprint, setStoredFingerprint] = useLocalStorage(
    `signature_${sourceId}`,
    null
  );
  
  useEffect(() => {
    const current = calculateFingerprint(sourcePath);
    
    if (!storedFingerprint || 
        current.name !== storedFingerprint.name ||
        current.size !== storedFingerprint.size ||
        current.mtimeNs !== storedFingerprint.mtimeNs) {
      
      // Fingerprint changed: invalidate cache
      invalidateAllCaches();
      loadDataFromAPI(sourcePath);
    }
  }, [sourcePath, storedFingerprint]);
};
```

---

## 5. Checklist de Implementación

### 5.1 Pipeline Initialization

```
□ useSourceSelector component con source versionado
□ useDataPipeline hook encadenando las 11 transformaciones
□ useCacheManager con fingerprint validation
□ useExportHandlers para 14 formatos Excel + 2 TXT
□ useFigureGenerators para mapas y gun barrel
```

### 5.2 Server-Side (FastAPI) Endpoints

```
□ GET /api/sources - list ACTUAL/HISTÓRICO versions
□ POST /api/inventory/load - cargar Excel, return normalized DataFrame
□ GET /api/inventory/filters - get 37 FILTER_KEYS options
□ POST /api/eur/calculate - calcular escenarios P50/P90
□ POST /api/resrec/volumes - volúmenes RES-REC
□ POST /api/technical/volumes - volúmenes técnicos
□ GET /api/export/excel - download cualquier formato
□ GET /api/export/txt - download TSV/plain text
□ GET /api/health - health check + fingerprint check
```

### 5.3 FastAPI Models

```python
# Example simplified models
class InventoryData(BaseModel):
    pozo_db_u: str
    coord_boca: tuple
    coord_lp: tuple
    coord_ep: tuple
    categoria_activa: str
    grupo_color: str
    etiqueta: str
    ano: int
    trimestre: str
    cambio_flag: bool
    cambio_detalle: str | None
    grosor: float | None | None
    area: str | None
    fluido_principal: str | None
    umr_id: str | None
    fecha_pem: datetime | None
    # ... 30+ fields

class ExportRequest(BaseModel):
    format: Literal['cambios', 'datos', 'curvas', ...]  # 14 options
    source_id: str
    filters_applied: dict
    scenario: Literal['P50', 'P90'] | None = None
    units: Literal['métrico', 'imperial', 'BOE'] | None = None
```

---

## 6. Evidencia y Referencias

| Referencia | Descripción | Importancia |
|------------|-------------|-------------|
| `src/loaders/inventario_loader.py` | 11 funciones principales de carga/normalización | Crítico |
| `src/pozos_tipo_consolidador.py` | Consolidación pozos tipo recursiva | Crítico |
| `src/utils/export_helpers.py` | 14+ formatos exportación | Crítico |
| `src/plots/map_plot.py` + `gun_barrel_plot.py` | Renderizado figuras Plotly | Medio-Alto |
| `src/resrec/volume_summary.py` | Cálculo volúmenes RES-REC | Medio |
| `CONTEXTO_Y_ESTADO.md` | Python 3.14.7, rutas datos, variables entorno | Contexto |
| `Resumen_trabajo_2026-10-23.md` | Filtros globales, caché, modularización | Evidencia |
| `Resumen_trabajo_2026-10-23.md` | 410 tests pytest, mediciones rendimiento | Calidad |

---

## 7. Firma

**Analista de Negocios:** Mary  
**Fecha:** 16/11/2026  
**Propósito:** Migración Streamlit → FastAPI + React - Flujo de datos  
**Etapas documentadas:** 14 etapas críticas  
**Transformaciones:** 30+ operaciones identificadas  
**Formatos export:** 14 Excel + 2 TXT  
**Próximo documento:** RELEVAMIENTO_navegacion.md

---
*Relevamiento generado automáticamente como parte de la especificación de migración. Formato: RELEVAMIENTO_<asunto>. Estado: CONFIRMED COMPLETE. Incluye lista completa de 17 documentos RELEVAMIENTO identificados para migración Streamlit → FastAPI + React.*