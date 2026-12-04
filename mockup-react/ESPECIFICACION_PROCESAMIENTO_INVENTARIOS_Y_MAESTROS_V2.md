# Especificación Técnica Reproducible (Versión 2): Procesamiento de Inventarios, Maestros y Mapa Exacto de Métodos y Archivos Python

> **Propósito para LLMs / Motores de Código:** Esta **Versión 2** amplía la especificación funcional y matemática mapeando cada etapa, cálculo, maestro de datos y cruce (Join) con el **archivo Python exacto, el método que invoca (`Caller`), el método invocado (`Callee`), su número de línea, sus argumentos de entrada y su retorno**.

---

## 1. Catálogo Maestro de Archivos Python y Responsabilidades

| Archivo Python | Rol en la Arquitectura | Métodos Principales que Define |
| --- | --- | --- |
| `app.py` | Orquestador principal, caché en memoria/disco (`.pkl`), enriquecimiento con maestros Pivot (`Hub/AdR` y `GOR/PoTi`), motores `RES-REC`, `Volúmenes Técnicos`, `KMZ`, `Plan Anual (PA)` y `QA/QC`. | `_get_loaded_inventory` (`L2346`), `_get_view_dataframe_cached` (`L2618`), `_load_and_prepare_hub_adr_lookup` (`L1796`), `_attach_hub_adr_to_inventory` (`L1960`), `_load_and_prepare_gor_poti_lookup` (`L1384`), `_attach_gor_poti_to_inventory` (`L1598`), `_get_loaded_pozos_tipo` (`L2389`), `_get_pozos_tipo_base_preparada` (`L2443`), `_get_pozos_tipo_variante_preparada` (`L2513`), `_get_tecnicos_session_database` (`L12186`), `_prepare_tecnicos_canonical_base` (`L12456`), `_cached_load_resrec_database` (`L14508`), `_filter_resrec_by_inventory_selection` (`L14782`), `_load_area_polygons_from_kmz_path` (`L9610`), `_load_pa_data` (`L17349`), `_prepare_pa_inventory_match` (`L17420`). |
| `src/loaders/inventario_loader.py` | Lectura multi-archivo y normalización de libros Excel de `01-Inventarios/`. | `load_inventory_data` (`L349`), `_read_inventory_sheet` (`L308`), `_read_legacy_file` (`L328`), `_get_workbook_info` (`L90`), `_normalize_dataframe` (`L237`), `_compute_grosor` (`L220`), `build_view_dataframe` (`L378`). |
| `src/filters/inventory_filters.py` | Motor de filtrado multidimensional del inventario. | `apply_inventory_filters` (`L4`). |
| `src/pozos_tipo_consolidador.py` | Extractor y consolidador de curvas de declinación y parámetros desde `02-Agrupa Pozos/`. | `consolidar_pozos_tipo_from_folder` (`L306`), `_es_hoja_pozos_tipo` (`L46`), `_buscar_nombre_curva` (`L87`), `_leer_parametros_pozos_tipo_desde_df` (`L177`). |
| `src/plots/map_plot.py` | Construcción de la figura Plotly 2D de trayectorias de pozos (`Boca → LP → EP`). | `build_map_figure` (`L332`), `_prepare_plot_dataframe` (`L166`), `_add_grouped_line_trace` (`L238`), `_add_label_trace` (`L289`). |
| `src/plots/gun_barrel_plot.py` | Construcción del corte transversal estratigráfico Gun Barrel. | `build_gun_barrel_figure` (`L25`), `build_band_map` (`L19`). |
| `map_enhancements.py` | Extensiones geoespaciales del mapa 2D: barra rápida de 6 capas, etiquetas `AdR`, marcadores `LP`, animación anual y conversión `Scattergl → Scatter (SVG)`. | `render_quick_layer_bar` (`L232`), `add_landing_points` (`L276`), `render_year_animation` (`L1040`), `force_svg_traces` (`L1066`). |

---

## 2. Procesamiento Paso a Paso de 1 Archivo de Inventario (`01-Inventarios`) con Trazabilidad de Métodos

### Cadena de Invocación Completa (`Call Graph` del Inventario)

```text
app.py (L20007)
 └─► app.py::_get_loaded_inventory(excel_path) [L2346]
      ├─► app.py::_try_load_inventory_disk_cache(excel_path) [L2990]
      ├─► app.py::_cached_load_inventory_data(str(excel_path)) [L1330]
      │    └─► src/loaders/inventario_loader.py::load_inventory_data(folder_or_file) [L349]
      │         ├─► _list_excel_files(p) [L57]
      │         ├─► _read_inventory_sheet(excel_path) [L308] (Esquema Moderno: hoja "Inventario-Crono")
      │         │    ├─► _get_workbook_info(excel_path_str) [L90] (Lee hoja "Inicio" celdas B1:D4 y cols V,X,Y)
      │         │    ├─► _extract_ejercicio_from_filename(excel_path) [L212]
      │         │    └─► _normalize_dataframe(df, ...) [L237]
      │         │         └─► _compute_grosor(df) [L220]
      │         └─► _read_legacy_file(excel_path) [L328] (Esquema Legado: hoja "DATOS" cols A:R y T:U)
      └─► app.py::_save_inventory_disk_cache(excel_path, wells_df, polygon_df) [L3011]
```

### Detalle de las 7 Etapas y sus Métodos Python

#### Etapa 1 — Detección de Archivos y Esquema del Libro Excel
- **Archivo / Método Invocador (`Caller`)**: `src/loaders/inventario_loader.py::load_inventory_data(folder_or_file)` (`L349`)
- **Métodos Invocados (`Callees`)**:
  - `src/loaders/inventario_loader.py::_list_excel_files(folder_or_file)` (`L57`) → filtra archivos `.xlsx` y `.xlsm` mediante `_is_excel_file(path)` (`L48`), descartando temporales `~$`.
  - `src/loaders/inventario_loader.py::_has_sheet(excel_path, sheet_name)` (`L186`) → verifica en `_get_workbook_info` (`L90`) si existe `"Inventario-Crono"` (`MULTI_SHEET_NAME`, header en fila 2 / `MULTI_HEADER_ROW = 1`) o `"DATOS"` (`LEGACY_SHEET_NAME`, pozos en `A:R` y polígono en `T:U`).
  - `src/loaders/inventario_loader.py::_extract_ejercicio_from_filename(excel_path)` (`L212`) → aplica `re.search(r"(Q.*)$", Path(excel_path).stem, flags=re.IGNORECASE)`.

#### Etapa 2 — Extracción de Metadatos Globales desde la Hoja `"Inicio"`
- **Archivo / Método Invocador (`Caller`)**: `src/loaders/inventario_loader.py::_read_inventory_sheet(excel_path)` (`L308`) a través de los wrappers `_read_area_from_inicio` (`L190`), `_read_fluido_principal_from_inicio` (`L194`), `_read_trimestre_from_inicio` (`L198`), `_read_umr_id_from_inicio` (`L201`), `_read_adr_from_inicio` (`L204`), `_read_fin_concesion_from_inicio` (`L208`).
- **Método Ejecutor (`Callee`)**: `src/loaders/inventario_loader.py::_get_workbook_info(excel_path_str)` (`L90`, decorado con `@lru_cache(maxsize=256)`).
- **Lógica exacta**:
  1. Lee `sheet_name="Inicio"`, `header=None`, `usecols="B:D"`, `nrows=4`:
     - `info["Area"]` = `inicio_info_df.iloc[0, 0]` (Celda **`B1`**)
     - `info["Fluido Principal"]` = `inicio_info_df.iloc[1, 0]` (Celda **`B2`**)
     - `info["Trimestre"]` = `inicio_info_df.iloc[2, 0]` (Celda **`B3`**)
     - `info["UMR ID"]` = `inicio_info_df.iloc[3, 2]` (Celda **`D4`**)
  2. Convierte letras de columna con `_excel_col_letter_to_index` (`L81`): `"V" -> 21`, `"X" -> 23`, `"Y" -> 24`.
  3. Busca la primera fila donde `Columna X == info["Area"]` y extrae:
     - `info["AdR"]` = valor en **Columna `V`** (`iloc[first_idx, 21]`)
     - `info["Fin de Concesión"]` = valor en **Columna `Y`** (`iloc[first_idx, 24]`)

#### Etapa 3 — Normalización de Columnas y Sanitización Geométrica
- **Archivo / Método Invocador (`Caller`)**: `_read_inventory_sheet` (`L313`) o `_read_legacy_file` (`L330`).
- **Método Ejecutor (`Callee`)**: `src/loaders/inventario_loader.py::_normalize_dataframe(df, source_file, area_value, ejercicio_value, fluido_principal_value, trimestre_value, umr_id_value, adr_value, fin_concesion_value)` (`L237`).
- **Lógica exacta**:
  1. Asegura las 13 columnas de `REQUIRED_COLUMNS` (`L16-L30`) y las 12 de `OPTIONAL_COLUMNS` (`L32-L45`).
  2. Aplica `.fillna(...)` con los metadatos de `"Inicio"`.
  3. Convierte coordenadas y `"Año"` con `pd.to_numeric(..., errors="coerce")` (`L285-L291`).
  4. Convierte `"PEM"` a `datetime` y ejecuta `df["Año"] = df["Año"].fillna(df["PEM"].dt.year)` (`L293-L296`).
  5. Filtra filas sin `"Pozo DBU"` o sin las 6 coordenadas (`Boca`, `LP`, `EP`):
     `df = df.dropna(subset=["Pozo DBU"] + coord_cols).copy()` (`L303-L304`).

#### Etapa 4 — Cálculo de Grosor Estratigráfico y Banderas de Cambio
- **Archivo / Método Invocador (`Caller`)**: `src/loaders/inventario_loader.py::_normalize_dataframe` (`L298-L301`).
- **Método Invocado (`Callee`)**: `src/loaders/inventario_loader.py::_compute_grosor(df)` (`L220`).
- **Lógica exacta**:
  - Asigna `escala_base = [2.2, 2.8, 3.4, 4.0, 4.6, 5.2, 5.8, 6.4]` a los niveles únicos ordenados (`L228-L233`).
  - Calcula en `_normalize_dataframe` (`L299-L301`):
    - `df["Archivo_Origen"] = source_file`
    - `df["CambioFlag"] = df["CatRes_Previa"].fillna("") != df["CatRes_Nueva"].fillna("")`
    - `df["CambioDetalle"] = df["CatRes_Previa"].fillna("(vacío)") + " > " + df["CatRes_Nueva"].fillna("(vacío)")`

#### Etapa 5 — Consolidación Multi-Archivo y Caché Persistente
- **Archivo / Método Invocador (`Caller`)**: `app.py` (`L20007`) → `app.py::_get_loaded_inventory(excel_path)` (`L2346`).
- **Métodos Invocados (`Callees`)**:
  - `app.py::_try_load_inventory_disk_cache(excel_path)` (`L2990`)
  - `app.py::_cached_load_inventory_data(str(excel_path))` (`L1330`) → invoca `src/loaders/inventario_loader.py::load_inventory_data` (`L349`), que concatena todos los libros con `wells_df = pd.concat(frames, ignore_index=True)` (`L372`).
  - `app.py::_save_inventory_disk_cache(excel_path, wells_df, polygon_df)` (`L3011`).
- **Retorno**: `(wells_df, polygon_df)` almacenados en `st.session_state["loaded_wells_df"]` y `st.session_state["loaded_polygon_df"]`.

#### Etapa 6 — Construcción de `view_df` y Unificación de Niveles (`t_Nivel`)
- **Archivo / Método Invocador (`Caller`)**: `app.py` (`L20025`) → `app.py::_get_view_dataframe_cached(wells_df, category_mode, color_mode, label_mode, clasificacion_mode, soporta_marco)` (`L2618`).
- **Métodos Invocados (`Callees`)**:
  1. `src/loaders/inventario_loader.py::build_view_dataframe(wells_df, category_mode, color_mode, label_mode, clasificacion_mode)` (`L378`):
     - Selecciona `CatRes_PRMS_Previa/Nueva` si `clasificacion_mode == "PRMS"` o `CatRes_Previa/Nueva` si `"SEC"`.
     - Crea `df["Categoria_Activa"]`, `df["GrupoColor"]` y `df["TextoEtiqueta"]`.
  2. `app.py::_unify_nivel_column(view_df)` (`L2578`):
     - Guarda `out["Nivel_Original"] = out["Nivel"]`.
     - Traduce cada nivel único mediante `NIVEL_EQUIV_MAP.get(_norm_nivel_key(value))` a su `Nivel_Valido`.
     - Las variantes sin equivalencia pueden auditarse con `app.py::_nivel_sin_equivalencia(df)` (`L2598`).

#### Etapa 7 — Enriquecimiento Pivot, Filtrado, Exclusión de `UPS` y KPIs
1. **Enriquecimiento con Hub/AdR**:
   - `app.py` (`L20046`) invoca `app.py::_load_and_prepare_hub_adr_lookup(hub_adr_path)` (`L1796`) → que a su vez invoca `app.py::_cached_load_hub_adr_data` (`L1646`).
   - `app.py` (`L20063`) invoca `app.py::_attach_hub_adr_to_inventory(view_df, hub_adr_lookup)` (`L1960`).
2. **Aplicación de los 17 Filtros del Sidebar**:
   - `app.py` (`L20551`) invoca `app.py::_get_filtered_df_cached(excel_path, view_df, filter_kwargs)` → que delega en `src/filters/inventory_filters.py::apply_inventory_filters(...)` (`L4`).
3. **Exclusión de `UPS` y Cálculo de los 4 KPIs**:
   - `app.py::_render_mapeo_inventario_header(mostrar_cambios=True)` (`L21731`) invoca:
     - `app.py::_exclude_ups_from_mapeo(filtered_df, clasificacion_mode)` (`L21693`)
     - Calcula `total_pozos`, `total_pads`, `total_landings` y `longitud_promedio_ponderada` (mediana de `Long` por `__pozo_key__` único en `L21850-L21857`)
     - Renderiza las tarjetas vía `app.py::_render_kpi_row(kpis_header, columns=len(kpis_header))` (`L3437`) → `app.py::_render_kpi_card` (`L3350`).

---

## 3. Procesamiento de las Otras 5 Carpetas Locales: Métodos y Archivos Invocados

### 3.1 Carpeta `00-Archivos_Pivot/`

| Archivo Excel | Método Orquestador (`Caller`) | Métodos Ejecutores (`Callees`) | Maestro Generado y Columnas |
| --- | --- | --- | --- |
| `01_Hub y AdR.xlsx` (hoja `"AREAS"`) | `app.py` (`L20046` y `L20063`) | • `app.py::_load_and_prepare_hub_adr_lookup(hub_path)` (`L1796`)<br>• `app.py::_cached_load_hub_adr_data(hub_path_str, file_size, file_mtime)` (`L1646`)<br>• `app.py::_attach_hub_adr_to_inventory(df, hub_lookup)` (`L1960`) | **`hub_adr_lookup`** (`DataFrame`):<br>`__hub_archivo_key__`, `__hub_umr_key__`, `__hub_tipo_key__`, `AdR`, `Area`, `HUB`, `Tipo de Área`, `Tipo Inventario`. |
| `00_GOR_PoTi.xlsx` | `app.py` (en `tab_pt_gor`, `L27560+`) | • `app.py::_load_and_prepare_gor_poti_lookup(gor_path)` (`L1384`)<br>• `app.py::_cached_load_gor_poti_data(gor_path_str, file_size, file_mtime)` (`L1334`)<br>• `app.py::_attach_gor_poti_to_inventory(df, gor_lookup)` (`L1598`) | **`gor_lookup`** (`DataFrame`):<br>Claves normalizadas de archivo/Pozo Tipo y valor numérico de `GOR` inyectado al inventario. |

---

### 3.2 Carpeta `02-Agrupa Pozos/` (Genera 2 Maestros Distintos)

#### Maestro 3.2.A — Curvas de Pozos Tipo (`pozos_tipo_base_preparada` y `df_var`)
- **Cadena de invocación**:
  ```text
  app.py (L20012 / L20016 / tab_main_pt L27488)
   ├─► app.py::_get_loaded_pozos_tipo(excel_path) [L2389]
   │    ├─► app.py::_try_load_pozos_tipo_disk_cache(excel_path)
   │    └─► app.py::_cached_load_pozos_tipo_data(str(excel_path)) [L2023]
   │         └─► src/pozos_tipo_consolidador.py::consolidar_pozos_tipo_from_folder(folder_path) [L306]
   │              ├─► _es_hoja_pozos_tipo(sheet_name) [L46]
   │              ├─► _buscar_nombre_curva(df, gas_col, oil_col, data_start_row) [L87]
   │              └─► _leer_parametros_pozos_tipo_desde_df(df_raw, file_name) [L177]
   ├─► app.py::_get_pozos_tipo_base_preparada(pozos_tipo_df) [L2443]
   └─► app.py::_get_pozos_tipo_variante_preparada(df_pt_base, escenario_pt, sistema_unidades_pt) [L2513]
  ```
- **Cálculos en `_get_pozos_tipo_variante_preparada` (`app.py#L2513-L2575`)**:
  - `Factor_Escenario = 1 + df_var["Incr_P50/P90"]` si `escenario_pt == "P50"` sino `1.0`.
  - Escala `Oil` y `Gas` por `Factor_Escenario` y calcula `EUR Oil Km3`, `EUR Gas Mm3`, `EUR Oil kbbl`, `EUR Gas KBOE`, `Oil bbl/d`, `Gas KBOE/d` con `DIAS_PROMEDIO_MES = 30.4167` y `FACTOR_M3_A_BBL = 6.28935`.

#### Maestro 3.2.B — Volúmenes Técnicos (`df_tecnicos_all` → `df_tecnicos_canonical`)
- **Cadena de invocación**:
  ```text
  app.py (tab_main_tecnicos L32319)
   ├─► app.py::_tecnicos_folder_for_active_marco(marco_tecnicos_activo) [L32324]
   ├─► app.py::_tecnicos_source_signature(tecnicos_folder) [L32328]
   ├─► app.py::_get_tecnicos_session_database(str(tecnicos_folder), marco_tecnicos_activo, digest) [L12186]
   │    ├─► app.py::_try_load_tecnicos_disk_cache(marco_norm, source_digest) [L12221]
   │    ├─► app.py::_cached_load_tecnicos_database(folder_path_str, marco_norm, source_digest) [L12034]
   │    └─► app.py::_save_tecnicos_disk_cache(marco_norm, source_digest, df_all, diagnostics) [L12247]
   └─► app.py::_prepare_tecnicos_canonical_base(df_tecnicos_all, filtered_df, marco_tecnicos_activo, digest) [L12456]
  ```

---

### 3.3 Carpeta `03-RES-REC/`
- **Cadena de invocación**:
  ```text
  app.py (tab_main_resrec L31830)
   ├─► app.py::_resrec_folder_for_active_marco(excel_path, marco_resrec_activo) [L31836]
   ├─► app.py::_resrec_source_signature(resrec_folder) [L31841]
   ├─► app.py::_cached_load_resrec_database(str(resrec_folder), marco_resrec_activo, digest) [L14508]
   │    └─► app.py::_read_single_resrec_file(f, marco) [L14399] (lee .xlsx, .xlsm y .xlsb)
   ├─► app.py::_diagnose_resrec_files(resrec_folder, marco_resrec_activo) [L14558] (solo si queda vacío)
   └─► app.py::_filter_resrec_by_inventory_selection(df_resrec_all, filtered_df) [L14782]
  ```

---

### 3.4 Carpeta `04-Poligonos KMZ/`
- **Cadena de invocación**:
  ```text
  app.py (tab_mapeo_mapa L22016+ / render_year_animation L23017)
   ├─► map_enhancements.py::render_quick_layer_bar() [L232]
   ├─► app.py::_load_area_polygons_from_kmz_path(kmz_path_str, target_epsg) [L9610]
   │    ├─► _decode_kml_bytes(kml_bytes)
   │    ├─► _sanitize_kml_text(kml_text_raw)
   │    └─► _extract_kml_styles(kml_text_clean, default_color="#D55E00")
   └─► app.py::_add_area_polygons_to_map(fig, ...) [L10236]
  ```

---

### 3.5 Carpeta `05-PA/` (`DATOS PA.xlsx`)
- **Cadena de invocación**:
  ```text
  app.py (tab_mapeo_mapa L23229)
   └─► app.py::_render_pa_inline_section(inventory_df, filtered_inventory_df, marco) [L19930]
        └─► app.py::_render_pa_inline_content(...) [L19555]
             ├─► app.py::_load_pa_data(pa_path, file_signature) [L17349]
             │    └─► app.py::_norm_pa_key(value) [L17193]
             ├─► app.py::_prepare_pa_inventory_match(pa_df, inventory_df) [L17420]
             └─► app.py::_pa_only_wells(pa_unique) [L17212]
  ```

---

## 4. Tabla Maestra de Relaciones (Joins) con Métodos y Líneas Exactas

| # | Relación entre Maestros | Archivo y Método que Ejecuta el Join | Llaves Exactas de Cruce | Columnas / Resultado Generado |
| --- | --- | --- | --- | --- |
| **1** | `view_df` (`01-Inventarios`) ↔ `hub_adr_lookup` (`00-Archivos_Pivot/01_Hub y AdR.xlsx`) | `app.py::_attach_hub_adr_to_inventory(df, hub_lookup)` (`L1960`), invocado en `app.py` (`L20063`) | Cascada en 3 pasos:<br>1° `(__hub_archivo_key__, __hub_umr_key__)`<br>2° `(__hub_umr_key__, __hub_tipo_key__)`<br>3° `__hub_umr_key__` | Anexa `HUB`, `Tipo de Área`, `Tipo Inventario`, `AdR`, `Area` a `view_df`. |
| **2** | `filtered_df` (`01-Inventarios`) ↔ `gor_lookup` (`00-Archivos_Pivot/00_GOR_PoTi.xlsx`) | `app.py::_attach_gor_poti_to_inventory(df, gor_lookup)` (`L1598`), invocado en `tab_pt_gor` (`L27560+`) | `P Tipo` normalizado + `Archivo_Origen` / `Area` | Anexa `GOR` a cada pozo para el Mapa y análisis `GOR PoTi`. |
| **3** | `filtered_df` (`01-Inventarios`) ↔ `pozos_tipo_base_preparada` (`02-Agrupa Pozos`) | `app.py::_get_pozos_tipo_base_preparada` (`L2443`) + `_get_pozos_tipo_variante_preparada` (`L2513`), cruzado en `tab_mapeo_eur` (`L26244+`) y `tab_main_pt` (`L27488+`) | `(Archivo Key, P Tipo Key)` con fallback a `P Tipo Key` | Vincula cada pozo con su curva mensual y calcula `EUR Oil (Km3 / kbbl)` y `EUR Gas (Mm3 / KBOE)` en `P50` o `P90`. |
| **4A** | `filtered_df` (`01-Inventarios`) ↔ `df_resrec_all` (`03-RES-REC`) | `app.py::_filter_resrec_by_inventory_selection(df_resrec_all, filtered_df)` (`L14782`), invocado en `app.py` (`L31908`) | `UMR ID` activos en `filtered_df` + `marco_resrec_activo` (`SEC`/`PRMS`) | Genera `df_resrec_view` filtrado para la pestaña `Volumenes RES-REC`. |
| **4B** | `filtered_df` (`01-Inventarios`) ↔ `df_tecnicos_all` (`02-Agrupa Pozos`) | `app.py::_prepare_tecnicos_canonical_base(df_tecnicos_all, filtered_df, marco, digest)` (`L12456`), invocado en `app.py` (`L32391`) | `UMR ID` activos en `filtered_df` + `marco_tecnicos_activo` (`SEC`/`PRMS`) | Genera `df_tecnicos_canonical` filtrado para la pestaña `Volumenes TÉCNICOS`. |
| **5** | `wells_df` (`01-Inventarios`) ↔ Polígonos KMZ (`04-Poligonos KMZ/AREAS.kmz`) | `app.py::_load_area_polygons_from_kmz_path` (`L9610`) + `_add_area_polygons_to_map` (`L10236`) | Test espacial *Point-in-Polygon* sobre `(Coord_E-O_LP, Coord_N-S_LP)` en `EPSG:22182` | Identifica el `AdR` predominante de polígonos vecinos y superpone contornos KMZ en `build_map_figure` (`src/plots/map_plot.py#L332`). |
| **6** | `inventory_df` (`01-Inventarios`) ↔ `pa_df` (`05-PA/DATOS PA.xlsx`) | `app.py::_prepare_pa_inventory_match(pa_df, inventory_df)` (`L17420`) + `app.py::_pa_only_wells(pa_unique)` (`L17212`) | 1° Compuesta: `__pa_umr__ + "||" + __pa_dbu__`<br>2° Fallback: `__pa_dbu__` único en el inventario | Clasifica cada pozo en `En Reservas y PA`, `Solo en Reservas` o `Solo en PA` (usando `PA_Coord_*`). |

---

## 5. Invocación de Renderizado Gráfico desde `app.py` hacia `src/plots/` y `map_enhancements.py`

1. **Mapa 2D Principal (`tab_mapeo_mapa`)**:
   - `app.py` invoca `src/plots/map_plot.py::build_map_figure(...)` (`L332`), que internamente llama a:
     - `_prepare_plot_dataframe(wells_df, label_density)` (`L166`)
     - `_compute_axis_ranges(df, polygon_df, padding_meters)` (`L121`)
     - `_add_polygon_trace(fig, polygon_df)` (`L218`)
     - `_add_grouped_line_trace(fig, sub, group_name, color, line_width, opacity, custom_cols)` (`L238`)
     - `_add_label_trace(fig, label_df, label_size, resaltar_cambios)` (`L289`)
   - Luego `app.py` aplica las capas adicionales:
     - `app.py::_add_area_polygons_to_map(...)` (`L10236`) para los KMZ activos.
     - `map_enhancements.py::add_landing_points(fig, ...)` (`L276`) si `qb_landing` está activo.
     - `map_enhancements.py::force_svg_traces(fig)` (`L1066`) antes de `st.plotly_chart(fig)` (`app.py#L22849`) para evitar el límite de 16 contextos WebGL del navegador.
2. **Corte Estratigráfico Gun Barrel (`tab_mapeo_gun`)**:
   - `app.py` (`L25012+`) invoca `src/plots/gun_barrel_plot.py::build_gun_barrel_figure(...)` (`L25`), que a su vez invoca `build_band_map(landing_order)` (`L19`).
