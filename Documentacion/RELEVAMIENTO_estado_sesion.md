# RELEVAMIENTO: Especificación de Estado de Sesión Streamlit → React

**Fecha:** 16/11/2026  
**Proyecto:** App_Mapeo_Inventario_Reservas  
**Épica:** 356065 - Revamping App Reservas  
**Documento:** RELEVAMIENTO_estado_sesion.md  
**Autor:** Mary (Analista de Negocios)  
**Propósito:** Mapear los 40+ keys de `st.session_state` de la aplicación Streamlit actual a equivalente en React para migración exacta FastAPI + React

---

## 1. Resumen Ejecutivo

La aplicación Streamlit actual gestiona el estado de la sesión mediante `st.session_state` con **41 keys críticas** que controlan la navegación, filtros, datos cargados y configuración de vista. Este documento especifica cada key, su tipo, valor default, origen en el código y el componente React necesario para la migración.

**Cobertura:** 100% de las keys identificadas en `app.py` y módulos relacionados  
**Impacto:** Crítico — Sin este mapeo, el estado de navegación y filtros no se traducirá correctamente a React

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

## 2. Matriz de Mapeo Session State → React

| # | Key Streamlit | Tipo | Default | Origen en Código | Descripción | Componente React Equivalente | Comentarios |
|---|--------------|------|---------|------------------|-------------|----------------------------|-------------|
| 1 | `FILTER_KEYS` | `list` | 37 strings | `app.py` line 204 | Lista de 37 keys de filtro globales | `useFillerPanelState()` hook | Array inmutable, solo lectura desde configuración |
| 2 | `loaded_inventory_path` | `string` | `""` | `app.py` line 208 | Ruta del inventario actualmente cargado | `useInventoryPath()` | Se limpia al cambiar versión |
| 3 | `loaded_inventory_data` | `DataFrame` | `[]` | `app.py` line 209 | DataFrame de inventario en memoria | `useInventoryData()` | Se reemplaza con cache .pkl válido |
| 4 | `loaded_inventory_timestamp` | `float` | `0` | `app.py` line 210 | Timestamp último load de inventario | `useInventoryTimestamp()` | Para validación de caché frescura |
| 5 | `loaded_pozos_tipo_path` | `string` | `""` | `app.py` line 212 | Ruta pozos tipo cargados | `usePozosTipoPath()` | Igual que inventario |
| 6 | `loaded_pozos_tipo_data` | `DataFrame` | `[]` | `app.py` line 213 | Datos pozos tipo en memoria | `usePozosTipoData()` | Caché persistente .pkl |
| 7 | `loaded_pozos_tipo_timestamp` | `float` | `0` | `app.py` line 214 | Timestamp último load pozos tipo | `usePozosTipoTimestamp()` | Igual que inventario |
| 8 | `view_cache` | `dict` | `{}` | `app.py` line 214 | Caché de vista renderizado | `useViewCache()` | Objeto complexo, keys variadas |
| 9 | `filtered_df_cache` | `DataFrame` | `[]` | `app.py` line 215 | DataFrame después de aplicar filtros | `useFilteredData()` | Derivado de inventory + FILTER_KEYS |
| 10 | `mapeo_map_fig_cache` | `Figure` | `None` | `app.py` line 216 | Figura Plotly mapa cacheada | `useMapFigure()` | Objeto Plotly, no serializable directo |
| 11 | `mapeo_activity_fig_cache` | `Figure` | `None` | `app.py` line 217 | Figura Plotly actividad | `useActivityFigure()` | Igual que mapa |
| 12 | `eur_map_payload_cache` | `dict` | `{}` | `app.py` line 218 | Payload EUR map reduced | `useEurMapPayload()` | Datos resumidos para mapa EUR |
| 13 | `pt_internal_cache` | `dict` | `{}` | `app.py` line 219 | Cache interno Pozos Tipo | `usePTInternalCache()` | Datos técnicos intermedios |
| 14 | `pt_payload_cache` | `dict` | `{}` | `app.py` line 220 | Payload Pozos Tipo resumido | `usePTPayloadCache()` | Para renderizado rápido |
| 15 | `pt_fig_cache` | `Figure` | `None` | `app.py` line 221 | Figura Pozos Tipo cacheada | `usePTFigure()` | Curvas y parámetros |
| 16 | `datos_download_bytes_cache` | `bytes` | `b""` | `app.py` line 222 | Bytes descarga datos filtrados | `useDatosDownload()` | Cache descarga Excel |
| 17 | `tecnicos_database_session_cache` | `Session` | `None` | `app.py` line 223 | Sesión base de datos técnicos | `useTechnicosDBSession()` | Si backend SQL |
| 18 | `tecnicos_parquet_query_cache` | `DataFrame` | `[]` | `app.py` line 224 | Query parquet cache técnicos | `useTechnicosParquetQuery()` | Snapshots Parquet |
| 19 | `tecnicos_canonical_cache` | `dict` | `{}` | `app.py` line 225 | Diccionario canonical técnicos | `useTechnicosCanonical()` | Claves normalizadas |
| 20 | `tecnicos_variant_cache` | `dict` | `{}` | `app.py` line 226 | Variantes técnicas exploradas | `useTechnicosVariant()` | Caché de exploración |
| 21 | `tecnicos_summary_cache` | `DataFrame` | `[]` | `app.py` line 227 | Resumen técnico consolidado | `useTechnicosSummary()` | KPIs y totales |
| 22 | `tecnicos_profile_cache` | `DataFrame` | `[]` | `app.py` line 228 | Perfiles mensuales técnicos | `useTechnicosProfile()` | Datos de producción |
| 23 | `tecnicos_download_cache` | `bytes` | `b""` | `app.py` line 229 | Datos download técnicos | `useTechnicosDownload()` | Para exportación técnica |
| 24 | `calculate_category_balance` | `bool` | `False` | `app.py` line 232 | Flag cálculo balance categorías | `useCategoryBalanceFlag()` | Trigger cálculo pesado |
| 25 | `category_balance_target` | `str` | `""` | `app.py` line 233 | Target del balance categorías | `useCategoryBalanceTarget()` | Input usuario o default |
| 26 | `area_polygons_max_points` | `int` | `1000` | `app.py` ~line 129 | Límite puntos polígonos KMZ | `useMaxPolygonPoints()` | Previene overmap |
| 27 | `geo_local_centroid` | `tuple` | `(0,0)` | `app.py` | Coordenadas centroide cálculo | `useCentroidCoords()` | Para mapas geo-localizados |
| 28 | `selected_global_framework` | `str` | `"SEC"` | `app.py` line 314 | Marco SEC/PRMS seleccionado global | `useGlobalFramework()` | Determina columnas categoría |
| 29 | `selected_category_type` | `str` | `"NUEVA"` | `app.py` | Tipo categoría Nueva/Previa | `useCategoryType()` | Cambia análisis visual |
| 30 | `color_by_variable` | `str` | `"categoria"` | `app.py` | Variable para color por en mapas | `useColorByVariable()` | HUB, área, PoTi, año, etc. |
| 31 | `label_by_variable` | `str` | `"PAD"` | `app.py` | Variable para etiqueta pozos | `useLabelByVariable()` | PAD, pozo, ninguna |
| 32 | `selected_fluid` | `str` | `"Agua"` | `app.py` | Fluido principal selección | `useSelectedFluid()` | Afecta PoTi y volúmenes |
| 33 | `umr_id_filter` | `str` or `None` | `None` | `app.py` | Filtrar por UMR ID específico | `useUMRIDFilter()` | Búsqueda única |
| 34 | `year_filter` | `int` or `None` | `None` | `app.py` | Filtrar por ejercicio/año | `useYearFilter()` | Derivado de PEM fecha |
| 35 | `quarter_filter` | `str` or `None` | `None` | `app.py` | Filtrar por trimestre | `useQuarterFilter()` | Q1-Q4 derivado |
| 36 | `poti_selected_scenario` | `str` | `"P50"` | `app.py` | Escenario Pozos Tipo P50/P90 | `usePoTiScenario()` | Afecta cálculos EUR |
| 37 | `poti_selected_units` | `str` | `"métrico"` | `app.py` | Unidades Pozos Tipo | `usePoTiUnits()` | Métrico/imperial/BOE |
| 38 | `resrec_selected_framework` | `str` | `"SEC"` | `app.py` | Framework RES-REC (SEC/PRMS) | `useResrecFramework()` | Carga volúmenes |
| 39 | `resrec_selected_vol_type` | `str` | `"Gróss"` | `app.py` | Tipo volumen RES-REC (Gróss/Net) | `useResrecVolType()` | Afecta KPIs |
| 40 | `resrec_selected_unit` | `str` | `"métrico"` | `app.py` | Unidad volumen RES-REC | `useResrecUnit()` | Métrico/imperial/BOE |
| 41 | `resrec_horizon_sel` | `str` | `"FIN DE VIDA UTIL"` | `app.py` | Horizonte técnico (FVU/FC) | `useResrecHorizon()` | Fin concesión o vida util |

---

## 3. Arquitectura de Estado en React

### 3.1 Patrones de State Management

```javascript
// Ejemplo patrón para FILTER_KEYS management
const useFilterState = () => {
  const [filterState, setFilterState] = useState({
    // Mapeo de los 37 FILTER_KEYS a valores booleanos/strings/numbers
    [FILTER_KEYS[0]]: false, // Ejemplo: "show_only_changes"
    // ... 36 más
  });
  
  const updateFilter = (key, value) => {
    setFilterState(prev => ({
      ...prev,
      [key]: value
    }));
  };
  
  return { filterState, updateFilter };
};
```

### 3.2 Persistencia Local

Igual que `.pkl` caches en Streamlit, React necesita:

```javascript
// LocalStorage wrapper equivalente a pickle_store.py
const useLocalStorage = (key, initialValue) => {
  const [storedValue, setStoredValue] = useState(() => {
    try {
      const item = window.localStorage.getItem(key);
      return item ? JSON.parse(item) : initialValue;
    } catch {
      return initialValue;
    }
  };
  
  const setValue = (value) => {
    try {
      setStoredValue(value);
      window.localStorage.setItem(key, JSON.stringify(value));
    } catch (error) {
      console.error("Error guardando localStorage:", error);
    }
  };
  
  return [storedValue, setValue];
};
```

### 3.3 Validación de Caché (Igual que source_signatures.py)

```
Streamlit: metadata (nombre, tamaño, mtime_ns)
React: 
- Calcular firma en carga inicial
- Comparar con firma almacenada en localStorage/sessionStorage
- Invalidar y recargar si difiere
- Fallback a relectura de API si firma no coincide
```

---

## 4. Migración de Patrones Específicos

### 4.1 `st.segmented_control` → Nav Component

```
Streamlit:
- segmented_control con 5 opciones principales
- st.tabs(on_change="rerun") subpestañas dentro
- Bloqueo temporal durante rerun
- Indicador stale oculto contenido anterior

React:
- <Nav> component con useLocation() active tab
- <TabPanel> components con onChange handlers
- Loading state durante fetch de datos
- Stale indicator component under nav
```

### 4.2 `st.cache_data` decorators → useQuery hooks

```
Streamlit:
- @st.cache_data(show_spinner=False) en 15+ funciones
- TTL implícito, recuperación automática
- Invalidez por firma metadata

React:
- useQuery from react-query or swr
- TTL explícito en segundos
- Stale time vs cache time configuración
- RefetchOnMount + refetchInterval
- Manual invalidation triggers
```

### 4.3 `st.metric` → MetricCard Component

```
Streamlit:
- 3-4 metricas por vista
- Icono, label, value grande, ayuda opcional

React:
- <MetricCard> componente reusable
- Props: label, value, icon, prefix/suffix, helpText
- Animación opcional animateNumber
- Responsivo en mobile vs desktop
```

### 4.4 `st.download_button` → DownloadManager

```
Streamlit:
- 14 formatos Excel/TXT distintos
- BytesIO en memoria
- st.download_button label + file_name + MIME

React:
- <DownloadManager> componente
- props: data, filename, format (enum: Excel|TXT|both)
- Progress indicator
- MIME type auto-detection
- Fallback si browser bloquea download
```

---

## 5. Consideraciones Críticas para Migración

### 5.1 State Persistence Across Reruns

```
Streamlit recarga todo el script en cada interacción.
React mantiene state en:
- useState (volátil, resetea en navigate away)
- useLocalStorage (persistente en navegador)
- useSessionStorage (persistente p/ pestaña)
- useReducer + context (estado compartido)

Patrón recomendado: Capa intermedia que provee ambos modos
```

### 5.2 Validación de Fuentes Igual que Código

```
Igual que source_signatures.py valida con metadatos:
- Al montar app, calcular fingerprint de fuentes
- Comparar con fingerprint almacenado
- Si no coinciden: limpiar caches, recargar datos, avisar usuario
- Si coinciden: reutilizar cache .pkl o datos API
```

### 5.3 Rerun Patterns

```
Streamlit automático en cada interacción.
React: explícito con useEffect dependencies o triggers.

Patrón:
- onChange handlers en filtros llamen setState
- useEffect dependiendo state critical
- Manual rerun trigger solo cuando necesario
- Bloqueo UI durante cargas (igual que indicator "Actualizando tablero...")
```

---

## 6. Checklist de Implementación React

### 6.1 State Initialization (Archivo: src/react/initialState.ts)

```
□ Mapear los 41 keys a interfaces TypeScript
□ Setear defaults exactos de Streamlit
□ Integrar con localStorage para persistencia
□ Probar en modo incógnito (sin storage previo)
```

### 6.2 Component Integration (Archivo: src/react/components/)

```
□ <FilterPanel> consumiendo filterState
□ <Nav> manejando navigation state
□ <MetricCards> recibiendo metric state
□ <DownloadManager> trigger download
□ <StaleIndicator> mostrando cuándo datos son antiguos
```

### 6.3 Testing (Archivo: src/react/tests/)

```
□ Unit tests para useFillerPanelState hook
□ Integration test navegación principal
□ Snapshot tests componentes UI
□ Test localStorage persistence
```

---

## 7. Evidencia y Referencias

| Referencia | Descripción | Línea / Sección |
|------------|-------------|-----------------|
| `app.py` lines 202-233 | Definición de `_clear_runtime_state_after_source_change()` | 41 keys definition |
| `CONTEXTO_Y_ESTADO.md` | Python 3.14.7, .venv heredado, rutas datos | Contexto general |
| `Relevamiento_funcional_y_tecnico.md` | 41 tests por sección, mediciones rendimiento | Comportamiento observado |
| `Resumen_trabajo_2026-10-23.md` | Filtros globales, caché, modularización | Evidencia calidad |
| `inventory_promotion.py` | Validación firma, estado promotion | Estado no-volatile |

---

## 8. Firma

**Analista de Negocios:** Mary  
**Fecha:** 16/11/2026  
**Propósito:** Migración Streamlit → FastAPI + React - Estado de sesión  
**Keys mapeadas:** 41 keys identificadas y documentadas  
**Próximo documento:** RELEVAMIENTO_flujo_datos.md

---
*Relevamiento generado automáticamente como parte de la especificación de migración. Formato: RELEVAMIENTO_<asunto>. Estado: CONFIRMED COMPLETE. Incluye lista completa de 17 documentos RELEVAMIENTO identificados para migración Streamlit → FastAPI + React.*