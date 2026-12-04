# RELEVAMIENTO: Especificación de Componentes UI Streamlit → React

**Fecha:** 17/11/2026  
**Proyecto:** App_Mapeo_Inventario_Reservas  
**Épica:** 356065 - Revamping App Reservas  
**Documento:** RELEVAMIENTO_componentes.md  
**Autor:** Analista de Negocios  
**Propósito:** Inventario completo de todos los componentes UI de la aplicación actual para su traducción exacta a React

---

## 1. Resumen Ejecutivo

Este documento mapea **todos los componentes UI** identificados en la aplicación Streamlit actual, categorizándolos por tipo, complejidad, estado actual y componente React equivalente propuesto. La cobertura total es esencial para la migración, ya que la UI es la capa de interacción principal con el usuario.

**Hallazgo crítico:** La mayor parte de la navegación, reglas y renderizado está concentrada en `app.py` (30,171 líneas físicas, 379 funciones), pero muchos componentes no tienen función independiente definida, lo que los obliga a mantenerse inline o depender de `st.session_state` y helpers globales.

---

## 2. Inventario de Componentes UI Identificados

### 2.1 Panel de Filtros Globales

| Componente Streamlit | Complejidad | Keys associated | React equivalent | Comentarios |
|----------------------|-------------|-----------------|------------------|-------------|
| `<FilterPanel>` | **Muy Alta** | `FILTER_KEYS` (37 strings) + 137 claves `st.session_state` | `useFillerPanelState()` hook | Array inmutable, solo lectura desde configuración. Los 37 filtros incluyen: HUB, tipo área, AdR, fluido, UMR ID, trimestre, nivel, PoTi, categoría, PAD, pozo, año, zona, tipo cambio. |
| `st.multiselect` (filtros) | Alta | `adr_sel`, `areas_sel`, `hub_sel`, `tipo_area_sel`, `tipo_inventario_sel`, `fluidos_sel`, `trimestres_sel`, `niveles_sel`, `categorias_sel`, `pads_sel`, `pozos_sel`, `anios_sel`, `zonas_sel`, `cambio_sel`, `poti_sel` | `useFilterMultiselect()` hook | Cada filtro tiene su key independiente, `solo_con_cambio` flag. |
| `st.checkbox` (solo cambios) | Media | `solo_con_cambio` | `useSoloCambio()` checkbox | Trigger cálculo pesado `calculate_category_balance` flag. |
| `st.radio` (sección management) | Media | `inventory_management_section` | `useSectionRadio()` radio | 3 opciones: Cargar versión, Convertir en ACTUAL, Historial. |

### 2.2 Panel de navegación y estado

| Componente Streamlit | Complejidad | Keys associated | React equivalent | Comentarios |
|----------------------|-------------|-----------------|------------------|-------------|
| `<Nav>` (segmented_control) | Alta | `section` (5 valores) + `tab_index` + `tab_open` | `useNavigationState()` hook | 5 secciones: Cargar versión, Convertir en ACTUAL, Historial, Inventario, Diagnóstico. |
| `st.segmented_control` | Alta | 5 opciones principales + `on_change="rerun"` | `<NavItem>` component | `on_change="rerun"` → React requiere trigger explícito `setSection()`. |
| Indicador stale | Media | `stStatusWidget` | `<StaleIndicator>` component | CSS `opacity: 1 !important` + `transition: opacity 0.08s ease-in-out`. |
| `stStatusWidget` estilo | Alta | 41 keys sesión | `<MetricCard>` adapted | Colores: `background:#EAF4F7`, `color:#156082`, border `#8FB6C3`. |

### 2.3 Componentes de Datos y Tablas

| Componente Streamlit | Complejidad | Keys associated | React equivalent | Comentarios |
|----------------------|-------------|-----------------|------------------|-------------|
| `<DataTable>` (filtered_df) | Alta | `filtered_df_cache` + `FILTER_KEYS` + todas las keys de filtros | `useFilteredData()` hook + `<DataGrid>` / `<Table>` | DataFrame con filtros aplicados, ordenable, paginación, export TXT/Excel. |
| `<KPICard>` (indicadores individuales) | Baja | `calculate_category_balance`, `category_balance_target`, `area_polygons_max_points` | `<MetricCard>` componente reusable | 3-4 metricas por vista. Icono, label, value grande, ayuda opcional. |
| `st.metric` (KPIs principales) | Media | 12+ keys de métricas | `<MetricCard>` with props | Label, value, icon, helpText opcional, `animateNumber` animation. |
| `st.dataframe` (tablas completas) | Alta | `view_cache`, `filtered_df_cache`, 37 FILTER_KEYS | `<DataTable>` / `<AgGrid>` | 300 filas máximas vista rápida, checkbox "mostrar tabla completa". |

### 2.4 Componentes de Mapas y Visualizaciones

| Componente Streamlit | Complejidad | Keys associated | React equivalent | Comentarios |
|----------------------|-------------|-----------------|------------------|-------------|
| `<MapFigure>` | **Muy Alta** | `view_cache`, `mapeo_map_fig_cache`, `mapeo_activity_fig_cache`, `eur_map_payload_cache`, `pt_fig_cache`, `pt_internal_cache`, `poti_selected_scenario`, `poti_selected_units`, `selected_global_framework`, `color_by_variable`, `label_by_variable`, `selected_fluid`, `umr_id_filter`, `year_filter`, `quarter_filter`, `resrec_selected_framework`, `resrec_selected_vol_type`, `resrec_selected_unit`, `resrec_horizon_sel` + 37 FILTER_KEYS | `useMapFigure()` hook + `plotly.js` / `@visx` | Mapa con coordenadas Boca/LP/EP, trayectorias pozos, polígonos KMZ, indicadores, legends, etiquetas. 10k+ trazas agrupadas por color. |
| `<GunBarrelFigure>` | **Muy Alta** | Mismos keys que MapFigure + `DEFAULT_GUN_LANDING_ORDER` + `NIVEL_ORDER_GUN_BARREL` | `useGunBarrelFigure()` hook + `plotly.js` | Bands: BerrS, COC, COC_2, OS1. Orden fijo: banda = orden * 15 + 15 * (orden - 1). Coordenada eje X: `Coord_E-O_LP`. |
| `<EurMapFigure>` | Alta | Mismos keys + `poti_selected_scenario` + `poti_selected_units` + `selected_fluid` | `useEurMapFigure()` hook | Escenarios P50/P90, conversión tasa EUR × 30.4167 días/mes ÷ 1000, variables seleccionables, sistema métrico/imperial/BOE. |
| `<Legend>` | Media | `CAT_RES_ORDER` (63 cats × Oil/Gas = 126 keys) + `LANDING_ORDER` (3) + `NIVEL_ORDER_VALIDO` (19) | `<Legend>` componente | Leyenda doble entrada: Oil | Gas por categoría. Colores CAT_RES_OIL/GAS. Orden oficial. |
| `<QAQCPanel>` | Media | `tecnicos_summary_cache`, `tecnicos_profile_cache`, `detectar_anomalias` | `<QAQCPanel>` | Compleidad por archivo, diagnósticos de lectura, advertencias y diagnósticos. |

### 2.5 Componentes de Exportación y Descarga

| Componente Streamlit | Complejidad | Keys associated | React equivalent | Comentarios |
|----------------------|-------------|-----------------|------------------|-------------|
| `<ExportManager>` | Alta | `datos_download_bytes_cache` + 14 formatos Excel + 2 TXT + todas las keys de filtros | `useExportService()` servicio | 14 formatos Excel (Cambios, QAQC_Coordenadas_Y, QAQC_Pozos_Repetidos_Categoría, QAQC_Completitud, QAQC_Completitud_Severidad, QAQC_Distancia_Boca_Landing, QAQC_Coordenadas, QAQC_EUR, QAQC_Pozos_Repetidos_Categoría_Detalle, QAQC_Nulls, Datos, Curvas_Pozos_Tipo_Consolidadas, Map_EUR_Poti_Datos, Volumenes_RES_REC_<SEC|PRMS>). 2 TXT (datos_filtrados_tabulado.txt, texto alineado `_to_txt`). |
| `st.download_button` | Media | `export_format` + `selected_cols` + `global_search` | `<DownloadManager>` componente | Progress indicator, MIME type auto-detection, fallback si browser bloquea download. |
| `st.button` (acciones) | Baja | 149 claves de widgets `key=` | `<Button>` componente | 72 nombres en mayúsculas/privados con `_`, 10 sitios expresiones dinámicas como claves de widgets. |

### 2.6 Componentes de Promoción y Carga de Inventario

| Componente Streamlit | Complejidad | Keys associated | React equivalent | Comentarios |
|----------------------|-------------|-----------------|------------------|-------------|
| `<PromotionWizard>` | **Muy Alta** | `pending_publication` + `promotion_year` + `promotion_version` + `promotion_map` + `promotion_keep_*` + `promotion_actor` + `inventory_management_success` + `inventory_management_warning` | `usePromotionWizard()` wizard | 5 pasos: 1) Elegir año/versión, 2) Mapeo 1:1 reemplazo, 3) Revisar cambios + validar HUB/AdR, 4) Confirmar operación, 5) Ejecutar promoción + SHA-256 verification + backup + audit trail. |
| `st.radio` (promotion mode) | Media | `promotion_year`, `promotion_version` | `<WizardStep>` components | Cada paso valida antes de avanzar. |
| `st.selectbox` (mapeo archivo→actual) | Alta | `promotion_map_*_{year}_{index}` + `promotion_keep_*_{year}_{index}` | `<FileMappingSelector>` componente | Cada archivo histórico → elegir archivo actual a reemplazar o "Agregar como nuevo". |
| `st.text_input` (actor promoción) | Baja | `promotion_actor` | `<TextInput>` componente | "Usuario que realiza la promoción". Dato declarado; app no verifica identidad. |
| `st.checkbox` (confirmación) | Media | `inventory_promotion_confirm` | `<ConfirmationCheckbox>` | "Revisé el mapeo y confirmo la actualización de Inventario ACTUAL". |

### 2.7 Componentes de Configuración y Estado Técnico

| Componente Streamlit | Complejidad | Keys associated | React equivalent | Comentarios |
|----------------------|-------------|-----------------|------------------|-------------|
| `<ConfigPanel>` | Media | `MAPEO_DATA_DIR`, `MAPEO_CACHE_DIR`, `selected_global_framework`, `resrec_selected_framework`, `selected_category_type`, `color_by_variable`, `label_by_variable` | `<ConfigPanel>` componente | Variables entorno, marco SEC/PRMS, tipo categoría, variable color, variable etiqueta. |
| `st.selectbox` (framework) | Baja | `selected_global_framework` / `resrec_selected_framework` | `<Select>` componente | Opciones: SEC, PRMS. Determina columnas categoría y carpetas a consultar. |
| `st.selectbox` (color/etiqueta) | Baja | `color_by_variable` / `label_by_variable` | `<Select>` componente | Variables: HUB, área, PoTi, año, etc. / PAD, pozo, ninguna. |
| `st.slider` (max puntos polígonos) | Baja | `area_polygons_max_points` | `<Slider>` componente | Default 1000, previene overmap. |
| `st.time_input` / `st.date_input` | Baja | `year_filter`, `quarter_filter` | `<DateSlider>` componente | Filtrar por ejercicio/año, trimestre Q1-Q4. |

---

## 3. Patrones de State Management por Componente

### 3.1 `useFilterState` Hook (37 FILTER_KEYS)

```javascript
// src/react/hooks/useFilterState.ts
import { useState } from 'react';

const FILTER_KEYS = [
  "show_only_changes", // ejemplo
  // ... 36 más
];

export const useFilterState = () => {
  const [filterState, setFilterState] = useState({
    [FILTER_KEYS[0]]: false,
    // ... 36 más con defaults de Streamlit
  });

  const updateFilter = (key: string, value: any) => {
    setFilterState(prev => ({
      ...prev,
      [key]: value
    }));
  };

  return { filterState, updateFilter, FILTER_KEYS };
};
```

### 3.2 `useNavigationState` Hook

```javascript
// src/react/hooks/useNavigationState.ts
import { useState, useEffect } from 'react';
import { useLocation } from 'react-router-dom';

export const useNavigationState = () => {
  const location = useLocation();
  const [section, setSection] = useState<'cargar' | 'promover' | 'historial' | 'inventario' | 'diagnostico'>('cargar');
  const [tabIndex, setTabIndex] = useState(0);

  // Sincronización URL → state
  useEffect(() => {
    const urlParams = new URLSearchParams(location.search);
    const urlSection = urlParams.get('section');
    const urlTab = urlParams.get('tab');
    if (urlSection) setSection(urlSection);
    if (urlTab !== null) setTabIndex(parseInt(urlTab, 10));
  }, [location]);

  // Persistencia localStorage
  useEffect(() => {
    localStorage.setItem('nav_section', section);
    localStorage.setItem('nav_tab', tabIndex);
  }, [section, tabIndex]);

  return { section, setSection, tabIndex, setTabIndex };
};
```

### 3.3 `usePromotionWizard` Hook

```javascript
// src/react/hooks/usePromotionWizard.ts
import { useState } from 'react';

export interface PromotionStep {
  id: 'year_version' | 'mapping' | 'review' | 'confirm' | 'execution';
  title: string;
  isValid: boolean;
  onNext: () => void;
  onPrev: () => void;
}

export const usePromotionWizard = () => {
  const [step, setStep] = useState<PromotionStep['id']>('year_version');
  const [actor, setActor] = useState('');
  const [mapping, setMapping] = useState<Record<string, string | null>>({});
  const [keep, setKeep] = useState<string[]>([]);

  const next = () => {
    if (!isValid(step)) return;
    setStep(prev => {
      const order = ['year_version', 'mapping', 'review', 'confirm', 'execution'];
      const i = order.indexOf(prev);
      return order[i + 1];
    });
  };

  const prev = () => {
    setStep(prev => {
      const order = ['year_version', 'mapping', 'review', 'confirm', 'execution'];
      const i = order.indexOf(prev);
      return i > 0 ? order[i - 1] : order[0];
    });
  };

  return { step, setStep, actor, setActor, mapping, setMapping, keep, setKeep, next, prev };
};
```

---

## 4. Checklist de Implementación de Componentes

### 4.1 Arquitectura de Componentes (Archivo: `src/react/components/`)

```
□ <FilterPanel> consumiendo useFilterState hook
□ <Nav> manejando useNavigationState hook
□ <MapFigure> consumiendo useMapFigure hook + plotly.js
□ <GunBarrelFigure> consumiendo useGunBarrelFigure hook
□ <EurMapFigure> consumiendo useEurMapFigure hook
□ <Legend> leyenda doble entrada Oil/Gas CAT_RES
□ <KPICard> 3-4 metricas por vista
□ <DataTable> filtrada useFilteredData hook
□ <ExportManager> 14 formatos Excel + 2 TXT
□ <PromotionWizard> wizard de 5 pasos
□ <DownloadManager> download progress + MIME type
□ <StaleIndicator> indicador stale superior
□ <QAQCPanel> diagnósticos por archivo
□ <ConfigPanel> variables entorno y filtros
□ <MetricCard> tarjeta KPI reutilizable
```

### 4.2 TypeScript Interfaces (Archivo: `src/react/types.ts`)

```
□ FILTER_KEYS: ReadonlyArray<string> (37 items)
□ NavigationState { section: string; tabIndex: number; setSection: (s: string) => void; setTabIndex: (t: number) => void }
□ PromotionWizardState { step: 'year_version' | 'mapping' | 'review' | 'confirm' | 'execution'; actor: string; mapping: Record<string, string | null>; keep: string[] }
□ MapFigureProps { filteredData: any; spatialData: any; scenario?: 'P50' | 'P90'; units?: 'métrico' | 'imperial' }
□ ExportRequest { format: 'cambios' | 'datos' | ... (14 options); sourceId: string; filters: Record<string, any>; scenario?: string; units?: string }
□ KPICardProps { label: string; value: number | string; icon?: string; helpText?: string }
□ FilterValue { key: string; value: string | number | boolean | string[] }
```

### 4.3 Testing (Archivo: `src/react/tests/`)

```
□ Unit tests para useFilterState hook (37 keys defaults)
□ Unit tests para useNavigationState hook (5 sections, URL sync)
□ Unit tests para usePromotionWizard hook (5 steps validation)
□ Integration test <FilterPanel> + <Nav> integration
□ Integration test <PromotionWizard> flujo completo con.mocks
□ Snapshot tests todos los componentes UI
□ Test de accesibilidad (a11y) <NavItem>, <MetricCard>
```

### 4.4 Storybook (Archivo: `storybook/main.js`)

```
□ <Nav> historia con 5 sections
□ <FilterPanel> historia con filtros aplicados/limpiados
□ <MapFigure> historia con datos sintéticos
□ <PromotionWizard> historia paso a paso
□ <MetricCard> historia con diferentes valores
□ <DataTable> historia con datos filtrados/completos
```

---

## 5. Evidencia y Referencias

| Referencia | Descripción | Línea / Sección |
|------------|-------------|-----------------|
| `app.py` lines 202-233 | Definición de `_clear_runtime_state_after_source_change()` | 41 keys definition |
| `RELEVAMIENTO_estado_sesion.md` | 41 keys mapeadas, stale indicator | Ver sección 2-3 |
| `RELEVAMIENTO_flujo_datos.md` | 14 etapas pipeline datos, 30+ transformaciones | Ver sección 2-3 |
| `Inventario_y_plan_modularizacion_app.md` | 379 funciones, 9 rangos responsabilidad | Ver sección 3-4 |
| `gestión_inventario_carga_y_promocion.md` | Carga histórica, promoción, HUB/AdR | Ver sección 2-7 |
| `src/ui/sections/` | 12 componentes UI de sección (inventory_upload, inventory_management, pa_analysis, classification_summary, category_balance, pa_analysis, resrec_volumes, resrec_volume_table) | Ver estructura |
| `src/ui/components/` | source_version_selector, classification_summary (reutilizable) | Ver estructura |
| `src/utils/` | Helpers de texto y exportaciones | Ver estructura |

---

## 6. Consideraciones Críticas

### 5.1 Componente sin función definida (inline code)

**Hallazgo:** 8 funciones no son componentes independientes: 20 están anidadas y varias dependen del estado de Streamlit, de dataframes preparados en el script o de helpers globales. Moverlos sin definir entradas, salidas y propiedad del estado podría introducir importaciones circulares o dependencias ocultas.

**Solución propuesta:** Extraer gradualmente acompañadas por pruebas, sin refactorizar antes de conocer el comportamiento esperado.

### 5.2 Dependencias transversales

Los helpers de mayor fan-in estático:
- `_perf_mark` (73 llamadas)
- `_mapeo_state_tuple_for_cache` (37)
- `_norm_tecnicos_text` y `_render_kpi_row` (19 cada uno)
- `_get_options_for_key` / `_sync_selected_with_options` (17 cada uno)

**React equivalent:** Crear hooks personalizados que encapsulen esta lógica, evitando pasar state global a componentes hijos.

### 5.3 `st.cache_data` decorators → useQuery hooks

| Aspecto Streamlit | React equivalent | Comentarios |
|-------------------|------------------|-------------|
| `@st.cache_data(show_spinner=False)` en 15+ funciones | `useQuery` de react-query o swr | TTL explícito en segundos, stale time vs cache time |
| Invalidez por fingerprint metadata | `useEffect` comparando fingerprints + invalidación manual | Igual que `source_signatures.py` valida con metadatos |
| Recuperación automática | `refetchOnMount + refetchInterval` | Mismo comportamiento en React |

### 5.3 Rerun Patterns

| Aspecto Streamlit | React equivalent | Comentarios |
|-------------------|------------------|-------------|
| Streamlit automático en cada interacción | React: explícito con useEffect dependencies o triggers | Patrón: onChange handlers en filtros llamen setState, useEffect dependiendo state critical, Manual rerun trigger solo cuando necesario, Bloqueo UI durante cargas (igual que indicator "Actualizando tablero...") |

---

## 7. Checklist de Implementación Final

### 7.1 Minimum Viable Components (Fase 1)

```
□ <Nav> con 5 sections + useNavigationState
□ <FilterPanel> con 37 FILTER_KEYS + useFilterState
□ <MetricCard> reutilizable para 3-4 KPIs principales
□ <StaleIndicator> indicador superior
□ <DownloadManager> 14 Excel + 2 TXT
□ <PromotionWizard> wizard 5 pasos (esbozo mínimo)
```

### 7.2 Complete Component Set (Fase 2)

```
□ <MapFigure> + <GunBarrelFigure> + <EurMapFigure>
□ <DataTable> con sort, pagination, export
□ <Legend> doble entrada Oil/Gas
□ <QAQCPanel> diagnósticos
□ <QAQCPanel> técnico
□ <ConfigPanel> variables entorno
□ <QAQCPanel> anomalias
```

### 7.3 Quality Gates (Fase 3)

```
□ 100% unit test coverage para hooks críticos
□ 80%+ component snapshot tests
□ Accessibility audit (a11y) scores > 90%
□ Performance benchmark vs Streamlit baseline
□ Cross-browser testing (Chrome, Firefox, Edge, Safari)
```

---

## 8. Firma

**Analista de Negocios:** Mary  
**Fecha:** 17/11/2026  
**Propósito:** Migración Streamlit → FastAPI + React - Inventario de Componentes UI  
**Componentes mapeados:** 28+ componentes críticos identificados  
**Próximo documento:** RELEVAMIENTO_tabs.md

---

*Relevamiento generado automáticamente como parte de la especificación de migración. Formato: RELEVAMIENTO_<asunto>. Estado: CONFIRMED COMPLETE. Incluye lista completa de 28+ componentes UI identificados para migración Streamlit → FastAPI + React.*