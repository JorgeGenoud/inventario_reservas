# Especificación Técnica Reproducible: Procesamiento de Inventarios, Carpetas Locales y Maestros de Datos

> **Propósito para LLMs / Motores de Código:** Este documento especifica de manera determinista y sin ambigüedad todas las reglas de lectura de archivos, extracción de celdas, normalización, fórmulas matemáticas, estructuras de Maestros en memoria y llaves de cruce (Joins) implementadas en `app.py`, `src/loaders/inventario_loader.py` y `src/pozos_tipo_consolidador.py`. Cualquier implementación que siga esta especificación reproducirá exactamente el comportamiento del sistema original.

---

## 1. Topología de Carpetas Locales y Reglas Generales de Archivos

Todas las rutas se resuelven respecto a la raíz del proyecto (`APP_DIR`):

| Carpeta | Ruta Relativa | Subcarpetas por Marco / Histórico | Extensiones Válidas | Maestro(s) que Conforma |
| --- | --- | --- | --- | --- |
| **Pivot** | `00-Archivos_Pivot/` | No (siempre raíz) | `.xlsx` | 1. `hub_adr_lookup`<br>2. Maestro `GOR_PoTi` |
| **Inventarios** | `01-Inventarios/` | `HISTORICO/<Año>/<Versión>/` | `.xlsx`, `.xlsm` | Maestro Central de Pozos (`wells_df` → `view_df` → `filtered_df`) |
| **Agrupa Pozos** | `02-Agrupa Pozos/` | `SEC/`, `PRMS/`, `HISTORICO/<Año>/<Versión>/{SEC,PRMS}/` | `.xlsx`, `.xlsm` | 1. Maestro Pozos Tipo (`pozos_tipo_base_preparada` / `df_var`)<br>2. Maestro Volúmenes Técnicos (`df_tecnicos_canonical`) |
| **RES-REC** | `03-RES-REC/` | `SEC/`, `PRMS/`, `HISTORICO/<Año>/<Versión>/{SEC,PRMS}/` | `.xlsx`, `.xlsm`, `.xlsb` | Maestro Balances Volumétricos (`df_resrec_all` → `df_resrec_view`) |
| **Polígonos KMZ** | `04-Poligonos KMZ/` | No (siempre raíz) | `.kmz`, `.kml` | Maestro Geoespacial Vectorial (`geometries_lonlat` → `EPSG:22182`) |
| **Plan Anual** | `05-PA/` | No (`DATOS PA.xlsx`) | `.xlsx` | Maestro Plan Anual y Cruce (`pa_df` → `pa_matched` / `pa_unique`) |

**Regla universal de escaneo de archivos Excel:**
- Ignorar cualquier archivo cuyo nombre comience con `"~$"` (temporales de Office).
- Para invalidación de caché en memoria o disco (`.pkl`), la firma de un archivo o carpeta se compone de `(ruta_absoluta, st_size, st_mtime_ns)` o un hash SHA-256 sobre dichos metadatos.

---

## 2. Procesamiento Paso a Paso de 1 Archivo de Inventario (`01-Inventarios`)

Cada archivo Excel en `01-Inventarios/` atraviesa **7 etapas secuenciales**:

### Etapa 1 — Detección de Esquema del Libro Excel
1. Inspeccionar la lista de hojas (`xl.sheet_names`):
   - **Esquema Moderno**: contiene la hoja `"Inventario-Crono"`. La fila de encabezados es la **fila 2 de Excel** (`header=1` en índice 0-based).
   - **Esquema Legado**: contiene la hoja `"DATOS"`. Las columnas `A:R` corresponden a la tabla de pozos (`header=0`) y las columnas `T:U` corresponden a coordenadas `X, Y` del polígono del bloque.
2. Extraer el atributo `Ejercicio` desde el nombre del archivo (sin extensión) aplicando la expresión regular:
   ```python
   match = re.search(r"(Q.*)$", Path(excel_path).stem, flags=re.IGNORECASE)
   ejercicio_value = match.group(1).strip() if match else None
   ```

### Etapa 2 — Extracción de Metadatos Globales desde la Hoja `"Inicio"`
Si el libro contiene la hoja `"Inicio"`:
1. Leer el rango `B1:D4` (`header=None`, `usecols="B:D"`, `nrows=4`) y extraer por posición 0-based dentro de ese sub-rango:
   - `Area`: celda **`B1`** → `iloc[0, 0]`
   - `Fluido Principal`: celda **`B2`** → `iloc[1, 0]`
   - `Trimestre`: celda **`B3`** → `iloc[2, 0]`
   - `UMR ID`: celda **`D4`** → `iloc[3, 2]`
2. Si `Area` no es nulo, buscar en la misma hoja `"Inicio"` la primera fila donde la **Columna `X`** (índice 0-based `23`) coincida exactamente con `Area.strip()`. De esa fila extraer:
   - `AdR`: **Columna `V`** (índice 0-based `21`)
   - `Fin de Concesión`: **Columna `Y`** (índice 0-based `24`, convertido a `datetime` si es fecha válida)

### Etapa 3 — Normalización de Columnas y Sanitización Geométrica
1. Garantizar la existencia de las **13 columnas obligatorias** y **12 opcionales** (si alguna no viene en la hoja, crearla con `None`):
   - **Obligatorias (`REQUIRED_COLUMNS`)**:
     `["Pozo DBU", "Pad", "Nivel", "Zona", "CatRes_Previa", "CatRes_Nueva", "Año", "Coord_E-O_Boca", "Coord_N-S_Boca", "Coord_E-O_LP", "Coord_N-S_LP", "Coord_E-O_EP", "Coord_N-S_EP"]`
   - **Opcionales (`OPTIONAL_COLUMNS`)**:
     `["PEM", "Grosor", "Area", "UMR ID", "Ejercicio", "Fluido Principal", "Trimestre", "Archivo_Origen", "CatRes_PRMS_Previa", "CatRes_PRMS_Nueva", "AdR", "Fin de Concesión"]`
   - Conservar además cualquier columna técnica adicional presente en la hoja (ej. `"Long"`, `"P Tipo"`, `"EUR"`, etc.).
2. Rellenar (`fillna`) las columnas `Area`, `Ejercicio`, `Fluido Principal`, `Trimestre`, `UMR ID`, `AdR` y `Fin de Concesión` con los metadatos extraídos en las Etapas 1 y 2.
3. Limpiar strings (`str.strip()`, reemplazando `""`, `"nan"`, `"None"` por `None`).
4. Convertir a numérico (`pd.to_numeric(..., errors="coerce")`):
   `["Año", "Coord_E-O_Boca", "Coord_N-S_Boca", "Coord_E-O_LP", "Coord_N-S_LP", "Coord_E-O_EP", "Coord_N-S_EP"]`.
5. Convertir `"PEM"` a `datetime` y completar `"Año"` cuando venga vacío:
   ```python
   df["Año"] = df["Año"].fillna(df["PEM"].dt.year)
   ```
6. **Filtro de integridad geométrica**: descartar toda fila donde `"Pozo DBU"` o cualquiera de las 6 coordenadas (`Boca`, `LP`, `EP`) sea nula (`NaN`):
   ```python
   coord_cols = ["Coord_E-O_Boca", "Coord_N-S_Boca", "Coord_E-O_LP", "Coord_N-S_LP", "Coord_E-O_EP", "Coord_N-S_EP"]
   df = df.dropna(subset=["Pozo DBU"] + coord_cols).copy()
   ```

### Etapa 4 — Cálculo de Grosor Estratigráfico y Banderas de Cambio
1. **Grosor (`_compute_grosor`)**: ordenar alfabéticamente los valores únicos no vacíos de `df["Nivel"]` y asignarles la escala base `[2.2, 2.8, 3.4, 4.0, 4.6, 5.2, 5.8, 6.4]` (si hay más de 8 niveles, incrementar `+0.5` por cada nivel adicional; fallback `2.8`).
2. **Trazabilidad y migración de categoría**:
   ```python
   df["Archivo_Origen"] = Path(excel_path).name
   df["CambioFlag"] = df["CatRes_Previa"].fillna("") != df["CatRes_Nueva"].fillna("")
   df["CambioDetalle"] = df["CatRes_Previa"].fillna("(vacío)") + " > " + df["CatRes_Nueva"].fillna("(vacío)")
   ```

### Etapa 5 — Consolidación Multi-Archivo (`wells_df`)
Concatenar los DataFrames normalizados de todos los archivos Excel válidos de la carpeta activa en un único DataFrame maestro:
```python
wells_df = pd.concat(frames, ignore_index=True)
```

### Etapa 6 — Construcción del Maestro de Vista (`view_df`) y Estandarización `t_Nivel`
1. **Resolución de Marco (`SEC` vs `PRMS`) y Modo de Categoría (`NUEVA` vs `PREVIA`)**:
   - Si `clasificacion_mode == "PRMS"`: `previa_col = "CatRes_PRMS_Previa"`, `nueva_col = "CatRes_PRMS_Nueva"`.
   - Si `clasificacion_mode == "SEC"`: `previa_col = "CatRes_Previa"`, `nueva_col = "CatRes_Nueva"`.
   - `df["Categoria_Activa"] = df[nueva_col] if category_mode == "NUEVA" else df[previa_col]`.
2. **Estandarización de Niveles (`_unify_nivel_column`)**:
   - Copiar `df["Nivel"]` en `df["Nivel_Original"]`.
   - Normalizar cada valor único de `Nivel_Original` y buscarlo en el mapa de equivalencias `t_Nivel` (`NIVEL_EQUIV_MAP`). Si existe equivalencia, reemplazar `df["Nivel"]` por `Nivel_Valido` (ej. `"OMed"` → `"Orgánico Medio"`); si no existe, conservar el texto original (y reportarlo en QA/QC como nivel sin equivalencia).
3. **Asignación de `GrupoColor` y `TextoEtiqueta`**:
   - Según `color_mode`:
     - `"CAT_RES"` → `df["Categoria_Activa"]`
     - `"LANDING"` → `df["Nivel"]`
     - `"AREA"` → `df["Area"]`
     - `"POTI"` → `df["P Tipo"].fillna("(vacío)")`
     - `"AÑO"` → `df["Año"]` formateado como entero string o `"(vacío)"`
   - Según `label_mode`: `"PAD"` → `df["Pad"]`, `"POZO"` → `df["Pozo DBU"]`, `"NINGUNA"` → `""`.

### Etapa 7 — Exclusión de `UPS` y Cálculo de KPIs del Header
1. **Exclusión de `UPS` (`_exclude_ups_from_mapeo`)**: para los KPIs superiores, el Mapa 2D y las leyendas, excluir toda fila cuya categoría nueva activa (`CatRes_Nueva` en SEC o `CatRes_PRMS_Nueva` en PRMS) coincida con `"UPS"` o con la expresión regular `r"^(OIL|GAS)\s*\|\s*UPS$"`.
2. **Fórmulas exactas de los 4 KPIs principales** (sobre `kpi_df` ya sin `UPS`):
   - `Pozos`: `kpi_df["Pozo DBU"].nunique()`
   - `Pads`: `kpi_df["Pad"].nunique()`
   - `Landings`: `kpi_df["Nivel"].nunique()`
   - `Longitud Promedio Ponderada`:
     - Filtrar filas con `Long` numérico y `Long > 0`.
     - Agrupar por `Pozo DBU` limpio y calcular primero la **mediana** de `Long` por pozo único (para que pozos repetidos aporten una sola vez).
     - Calcular la **media aritmética** de esas medianas:
       ```python
       long_por_pozo = long_base.groupby("__pozo_key__")["__long_numeric__"].median()
       longitud_promedio_ponderada = float(long_por_pozo.mean())
       ```

---

## 3. Procesamiento de las Otras 5 Carpetas Locales y Esquema de sus Maestros

### 3.1 Carpeta `00-Archivos_Pivot/`
1. **Archivo `01_Hub y AdR.xlsx` (hoja `"AREAS"`) → Maestro `hub_adr_lookup`**:
   - Columnas requeridas: `UMR ID`, `AdR`, `Area`. Columnas opcionales: `Archivo_Origen` (o `Archivo`), `HUB`, `Tipo de Área`, `Tipo Inventario`.
   - Genera 3 llaves normalizadas por fila:
     - `__hub_archivo_key__`: nombre de archivo en mayúsculas sin ruta.
     - `__hub_umr_key__`: `UMR ID` limpio en mayúsculas.
     - `__hub_tipo_key__`: `Tipo Inventario` normalizado (o deducido del nombre del archivo si viene vacío).
   - Descarta filas sin `__hub_umr_key__` o sin `AdR`.
2. **Archivo `00_GOR_PoTi.xlsx` → Maestro `GOR_PoTi`**:
   - Tabla de referencia que vincula cada curva `Pozo Tipo` (`P Tipo`) y bloque con su relación Gas-Petróleo (`GOR`).

### 3.2 Carpeta `02-Agrupa Pozos/`
1. **Maestro de Curvas de Pozos Tipo (`pozos_tipo_base_preparada` y `df_var`)**:
   - Escanea los archivos Excel y selecciona las hojas cuyo nombre normalizado contenga `"POZOSTIPO"` o (`"POZOS"` y `"TIPO"`).
   - Detecta bloques verticales de curvas mensuales (`Periodo` numérico `1..N`, columna `Gas` en `Km³/d` y columna `Oil` en `m³/d`).
   - Busca hacia arriba desde el inicio de los datos el nombre del Pozo Tipo (`P Tipo`, priorizando textos que contengan `"PT"` y excluyendo encabezados como `"MES"`, `"GAS"`, `"OIL"`, `"QI/QMAX"`, `"DEI (ANUAL)"`, `"B"`, `"DEF (ANUAL)"`).
   - Extrae los 4 factores de cabecera de cada curva:
     - `Incr_P50/P90` (float, default `0.0`)
     - `Factor Fasb/BdP`
     - `Factor NGL/BdP (m3/Mm3)`
     - `Factor Gasol/BdP (m3/Mm3)`
   - **Cálculos de Escenario (`P50` vs `P90`) y Conversión de Unidades (`_get_pozos_tipo_variante_preparada`)**:
     ```python
     DIAS_PROMEDIO_MES = 30.4167
     FACTOR_M3_A_BBL = 6.28935

     Factor_Escenario = (1.0 + df["Incr_P50/P90"]) if escenario == "P50" else 1.0
     Oil_escalado = df["Oil"].fillna(0) * Factor_Escenario  # m3/d
     Gas_escalado = df["Gas"].fillna(0) * Factor_Escenario  # Km3/d

     # Volúmenes acumulados por período mensual:
     df["EUR Oil Km3"]  = Oil_escalado * DIAS_PROMEDIO_MES / 1000.0
     df["EUR Gas Mm3"]  = Gas_escalado * DIAS_PROMEDIO_MES / 1000.0
     df["EUR Oil kbbl"] = df["EUR Oil Km3"] * FACTOR_M3_A_BBL
     df["EUR Gas KBOE"] = df["EUR Gas Mm3"] * FACTOR_M3_A_BBL

     # Caudales diarios imperiales:
     df["Oil bbl/d"]  = Oil_escalado * FACTOR_M3_A_BBL
     df["Gas KBOE/d"] = Gas_escalado * FACTOR_M3_A_BBL / 1000.0
     ```
2. **Maestro de Volúmenes Técnicos (`df_tecnicos_all` → `df_tecnicos_canonical`)**:
   - Consolida las planillas de `02-Agrupa Pozos/<MARCO>/` (`SEC` o `PRMS`), almacenando caché en memoria y en disco (`.pkl` firmado por `source_digest`), y normaliza las series de producción técnica agrupadas por `UMR ID`.

### 3.3 Carpeta `03-RES-REC/`
- **Maestro de Balances Volumétricos (`df_resrec_all` → `df_resrec_view`)**:
  - Lee únicamente la subcarpeta del marco activo (`03-RES-REC/SEC/` o `03-RES-REC/PRMS/`, o su equivalente en `HISTORICO/`), soportando `.xlsx`, `.xlsm` y `.xlsb`.
  - Concatena todos los archivos válidos ordenados por nombre en `df_resrec_all`, estandarizando `UMR ID`, categorías de reservas/recursos y volúmenes por fluido.

### 3.4 Carpeta `04-Poligonos KMZ/`
- **Maestro Geoespacial Vectorial (`_load_area_polygons_from_kmz_path`)**:
  - Lee `.kml` directos o descomprime `.kmz` (ZIP en memoria, priorizando `doc.kml`).
  - Extrae estilos KML (`<LineStyle>`, `<PolyStyle>`) y bloques `<Placemark>`.
  - Distingue geometrías `<Polygon>` (cerradas) de `<LineString>` (abiertas, sin cerrarlas artificialmente).
  - Reproyecta las coordenadas `(Lon, Lat)` en `WGS84` hacia el CRS plano de destino (`target_epsg`, por defecto `EPSG:22182` Gauss-Krüger Faja 2) y submuestrea hasta `area_polygons_max_points` (`100..2000`).

### 3.5 Carpeta `05-PA/`
- **Maestro del Plan Anual (`_load_pa_data`)**:
  - Lee `05-PA/DATOS PA.xlsx`, hoja `"PA"`.
  - Valida las 4 columnas obligatorias: `["POZO PA", "FECHA_PEM_PA", "UMR ID", "Pozo DBU"]`.
  - Si el Excel incluye columnas de coordenadas (`Coord_E-O_Boca`, `Coord_N-S_Boca`, `Coord_E-O_LP`, `Coord_N-S_LP`, `Coord_E-O_EP`, `Coord_N-S_EP`), las conserva con prefijo **`PA_`** (`PA_Coord_E-O_Boca`, etc.) exclusivamente para dibujar los pozos `"Solo en PA"`.
  - Normaliza llaves con `_norm_pa_key` (trim, mayúsculas, colapso de espacios y eliminación de sufijo `".0"` en enteros):
    ```python
    pa["__pa_umr__"]  = pa["UMR ID"].map(_norm_pa_key)
    pa["__pa_dbu__"]  = pa["Pozo DBU"].map(_norm_pa_key)
    pa["__pa_comp__"] = pa["__pa_umr__"] + "||" + pa["__pa_dbu__"]
    ```
  - Calcula `Año PEM`, `Mes PEM`, `Trimestre PEM`, `Días a PEM = (FECHA_PEM_PA - hoy).days` y clasifica `Estado PEM`:
    - `FECHA_PEM_PA` nula → `"Sin fecha"`
    - `< 0` días → `"Vencida"`
    - `0..30` días → `"0-30 días"`
    - `31..90` días → `"31-90 días"`
    - `91..180` días → `"91-180 días"`
    - `> 180` días → `">180 días"`

---

## 4. Especificación de Relaciones y Llaves de Cruce entre Maestros (Joins)

```mermaid
flowchart LR
    PIV_HUB["00-Archivos_Pivot<br/>01_Hub y AdR.xlsx<br/>(hub_adr_lookup)"] -- "1° Archivo + UMR ID<br/>2° UMR ID + Tipo Inv<br/>3° UMR ID" --> INV["01-Inventarios<br/>MAESTRO INVENTARIO<br/>(wells_df / view_df / filtered_df)"]
    PIV_GOR["00-Archivos_Pivot<br/>00_GOR_PoTi.xlsx"] -- "P Tipo Key + Área/Archivo" --> INV
    AGR_PT["02-Agrupa Pozos<br/>Maestro Pozos Tipo<br/>(pozos_tipo_base_preparada)"] -- "Archivo Key + P Tipo Key<br/>(fallback: P Tipo Key)" --> INV
    INV -- "UMR IDs activos<br/>+ Marco (SEC/PRMS)" --> RESREC["03-RES-REC<br/>Maestro Volúmenes RES-REC<br/>(df_resrec_view)"]
    INV -- "UMR IDs activos<br/>+ Marco (SEC/PRMS)" --> TEC["02-Agrupa Pozos<br/>Maestro Volúmenes Técnicos<br/>(df_tecnicos_canonical)"]
    KMZ["04-Poligonos KMZ<br/>AREAS.kmz / FLUIDOS.kmz<br/>(EPSG:22182)"] -- "Point-in-Polygon<br/>(Coord_E-O_LP, Coord_N-S_LP)" --> INV
    PA["05-PA<br/>DATOS PA.xlsx<br/>(pa_df)"] -- "1° UMR ID || Pozo DBU<br/>2° Pozo DBU único" --> INV
```

### Reglas Exactas de los 6 Cruces (Joins)

#### Relación 1 — `view_df` ↔ `hub_adr_lookup` (`_attach_hub_adr_to_inventory`)
- **Tipo de relación**: Left Join jerárquico en cascada (1 a 1 por fila de `view_df`, sin multiplicar registros).
- **Orden de precedencia de llaves**:
  1. `(__hub_archivo_key__, __hub_umr_key__)` (`Archivo_Origen` + `UMR ID`)
  2. `(__hub_umr_key__, __hub_tipo_key__)` (`UMR ID` + `Tipo Inventario`)
  3. `(__hub_umr_key__)` (`UMR ID` solo)
- **Columnas propagadas a `view_df`**: `HUB`, `Tipo de Área`, `Tipo Inventario`, `AdR`, `Area`.

#### Relación 2 — `filtered_df` ↔ `00_GOR_PoTi.xlsx`
- **Llave**: `P Tipo` normalizado (+ `Archivo_Origen` / `Area`).
- **Efecto**: asocia el valor de `GOR` a cada pozo para el mapa espacial de GOR y el análisis estadístico de GOR por Pozo Tipo.

#### Relación 3 — `filtered_df` ↔ `pozos_tipo_base_preparada` (`02-Agrupa Pozos`)
- **Llave principal**: `(Archivo Key, P Tipo Key)` donde `Archivo Key = Path(Archivo).name.upper()` y `P Tipo Key = str(P Tipo).strip().upper()`.
- **Fallback**: `P Tipo Key` cuando el nombre del Pozo Tipo es único.
- **Efecto**: vincula cada pozo del inventario con su perfil mensual de producción `(Periodo, Oil, Gas)` y sus factores `Incr_P50/P90`, permitiendo sumarizar el `EUR Oil` y `EUR Gas` por pozo y graficar las curvas de declinación.

#### Relación 4 — `filtered_df` ↔ `df_resrec_all` (`03-RES-REC`) y `df_tecnicos_all` (`02-Agrupa Pozos`)
- **Llave de filtrado cruzado**: conjunto de `UMR ID` presentes en `filtered_df["UMR ID"].dropna().unique()` bajo el `clasificacion_mode` activo (`SEC` o `PRMS`).
- **Efecto**: filtra `df_resrec_all` → `df_resrec_view` y `df_tecnicos_all` → `df_tecnicos_canonical` para que las pestañas **Volumenes RES-REC** y **Volumenes TÉCNICOS** reflejen exactamente la selección activa de filtros del Sidebar.

#### Relación 5 — `wells_df` ↔ `04-Poligonos KMZ`
- **Llave espacial**: test geométrico *Point-in-Polygon* entre el Landing Point de cada pozo `(Coord_E-O_LP, Coord_N-S_LP)` del inventario completo y los polígonos cerrados de `AREAS.kmz` reproyectados a `EPSG:22182`.
- **Efecto**: calcula el `AdR` predominante dentro de cada polígono vecino para rotular en el mapa las concesiones adyacentes (`show_neighbor_adr_names`) sin contaminar los KPIs ni la leyenda del inventario filtrado.

#### Relación 6 — `inventory_df` ↔ `pa_df` (`05-PA/DATOS PA.xlsx` — `_prepare_pa_inventory_match`)
- **Orden de precedencia de llaves**:
  1. **Llave compuesta exacta**: `__pa_comp__ == __inv_comp__` (`UMR ID` normalizado + `"||"` + `Pozo DBU` normalizado).
  2. **Respaldo por DBU único**: para filas de PA sin match compuesto, si `__pa_dbu__` aparece exactamente 1 vez en el inventario, emparejar por `__pa_dbu__ == __inv_dbu__`. Si aparece en múltiples UMRs, marcar conflicto.
- **Clasificación resultante por pozo**:
  - **En Reservas y PA**: existe en ambos maestros (se dibuja en el mapa con su color de inventario y borde fucsia `#FF00A8` cuando coincide el año).
  - **Solo en Reservas**: está en `filtered_df` pero no en `pa_df`.
  - **Solo en PA**: está en `pa_df` pero su `Pozo DBU` está vacío o no existe en `inventory_df` (si tiene las 6 columnas `PA_Coord_*` completas, se dibuja en el mapa con traza negra `#000000` y borde fucsia `#FF00A8`).

---

## 5. Ejemplo Determinista de Trazabilidad de 1 Pozo (Caso de Prueba para LLM)

Dado un archivo `01-Inventarios/Inv_LomaCampana_Q3-26.xlsm`:

1. **Entrada en Hoja `Inicio`**:
   - `B1` = `"LOMA CAMPANA"`, `B2` = `"OIL"`, `B3` = `"3Q2026"`, `D4` = `"UMR-LC-01"`
   - En fila donde `Col X == "LOMA CAMPANA"` → `Col V` = `"LC-Norte"`, `Col Y` = `"2048-11-15"`
2. **Entrada en Hoja `Inventario-Crono` (Fila 3 de Excel, debajo del header en Fila 2)**:
   - `Pozo DBU` = `"YPF.Nq.LC-101H"`, `Pad` = `"PAD-LC-10"`, `Nivel` = `"Org. Inf."`, `Zona` = `"Zona A"`
   - `CatRes_Previa` = `"PND"`, `CatRes_Nueva` = `"PD"`, `CatRes_PRMS_Previa` = `"PND"`, `CatRes_PRMS_Nueva` = `"PD"`
   - `PEM` = `"2025-05-15"`, `Año` = `NaN`, `Long` = `2850`, `P Tipo` = `"PT-LC-OIL-01"`
   - Coordenadas: `Boca = (2531200, 5742100)`, `LP = (2531550, 5742400)`, `EP = (2534400, 5742480)`
3. **Transformaciones Internas del Inventario**:
   - `Ejercicio` = `"Q3-26"` (del nombre de archivo)
   - `Año` = `2025` (rellenado desde `PEM.dt.year`)
   - `CambioFlag` = `True`, `CambioDetalle` = `"PND > PD"`
   - `Nivel_Original` = `"Org. Inf."`, `Nivel` (`Nivel_Valido` vía `t_Nivel`) = `"Orgánico Inferior"`
4. **Cruces con los Otros 5 Maestros**:
   - **`00-Archivos_Pivot/01_Hub y AdR.xlsx`** (match por `"INV_LOMACAMPANA_Q3-26.XLSM" + "UMR-LC-01"`): inyecta `HUB = "HUB OIL NORTE"`, `Tipo de Área = "NOC"`, `Tipo Inventario = "Oficial"`.
   - **`00-Archivos_Pivot/00_GOR_PoTi.xlsx`** (match por `"PT-LC-OIL-01"`): asocia `GOR = 115 m³/m³`.
   - **`02-Agrupa Pozos`** (match por `("INV_LOMACAMPANA_Q3-26.XLSM", "PT-LC-OIL-01")`, con `Incr_P50/P90 = 0.18` y suma base P90 de `Oil = 102.8 Km³`):
     - En escenario **P90**: `Factor_Escenario = 1.00` → `EUR Oil = 102.8 Km³` (`646.5 kbbl`).
     - En escenario **P50**: `Factor_Escenario = 1.18` → `EUR Oil = 121.3 Km³` (`762.9 kbbl`).
   - **`03-RES-REC`** y **`02-Agrupa Pozos (Técnicos)`**: al estar activo el pozo, su `"UMR-LC-01"` filtra automáticamente los balances volumétricos y perfiles técnicos de ese UMR bajo el marco activo (`SEC` o `PRMS`).
   - **`05-PA/DATOS PA.xlsx`**: busca la llave compuesta `"UMR-LC-01||YPF.NQ.LC-101H"`. Si existe con `FECHA_PEM_PA = 2025-05-15`, el pozo queda clasificado como `"En Reservas y PA"` con el mismo año `2025` y se renderiza con borde fucsia `#FF00A8` en el mapa.
