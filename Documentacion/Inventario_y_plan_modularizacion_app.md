# Inventario de `app.py` y plan de modularización gradual

- **Corte de la línea de base inicial:** 2026-10-23
- **Actualización del inventario:** 2026-10-30
- **Rama observada:** `feature/356065-revamping`
- **Archivo analizado:** [`app.py`](../app.py)
**Estado:** relevamiento y propuesta; no implica aprobación de una nueva extracción.

> **Actualización de datos:** las carpetas fuente ahora están dentro de la raíz local del checkout. `.gitignore` excluye `01-Inventarios`, `02-Agrupa Pozos` y las cachés; algunos archivos de soporte de otras carpetas ya están versionados. Los párrafos posteriores que indican que los datos permanecen fuera del repositorio corresponden al corte del relevamiento (2026-10-23); no describen la ubicación local vigente.

> **Actualización 10/11/2026:** la nueva gestión de Inventario separa la carga y promoción en `src/loaders/` y sus pantallas en `src/ui/sections/`, mientras `app.py` mantiene navegación, estado y coordinación de lecturas. Es una funcionalidad local adicional, no una extracción completa del monolito ni un nuevo corte de las métricas históricas. Alcance, pruebas y límites: [Gestión de Inventario](gestion_inventario_carga_y_promocion.md).

## 1. Propósito y alcance

Este documento establece una línea de base verificable antes de continuar la modularización. Inventaría las definiciones de funciones y su responsabilidad aparente, las asignaciones de alcance de script, la configuración/cachés y las claves de `st.session_state` explícitas o asociadas a widgets.

El análisis usa el árbol sintáctico (AST) del `app.py` presente en el *working tree* al corte, que incluye cambios locales todavía no comprometidos. No interpreta el comportamiento de cada línea ni valida reglas de negocio. Los resúmenes sin docstring se infieren del nombre y de la sección; deben confirmarse al preparar una extracción.

No se inventarían parámetros ni variables locales de funciones, por el alcance acordado. Tampoco se propone como objetivo reducir líneas por sí mismo: el objetivo es hacer explícitos los límites, las dependencias y los contratos sin alterar el comportamiento.

## Actualización del corte actual (2026-10-30)

Esta actualización registra las métricas actuales de `app.py` y el candidato recomendado para la primera extracción acotada. El catálogo detallado y los rangos de línea de las secciones siguientes corresponden a cortes anteriores; no deben usarse como ubicaciones actuales sin volver a verificarlos.

| Indicador | Corte 2026-10-30 |
|---|---:|
| Líneas físicas de `app.py` | 26.403 |
| Definiciones de funciones, incluidas las anidadas | 311 |
| Funciones directamente en el cuerpo del módulo | 261 |
| Funciones fuera del cuerpo directo del módulo | 50 |

`app.py` continúa siendo el punto de entrada. Los renderers de resumen SEC/PRMS, balance de categorías, PA y los componentes UI de RES-REC que ya se extrajeron están en `src/ui/sections/`; la preparación agregada de volúmenes RES-REC quedó en `src/resrec/volume_summary.py`. El resto de los flujos RES-REC y de Volúmenes Técnicos continúa principalmente en `app.py`.

La extracción se validó con datos sintéticos y con AppTest usando las fuentes locales del repositorio. Azure Boards consultado por última vez el 30/10/2026: [358919](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/358919) y [358921](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/358921) estaban `In Progress`; 358921 conserva 40 h de estimación original y 26 h restantes. Tras este corte se intentó reestimar a 24 h, pero la herramienta de Azure Boards devolvió error y el cambio queda pendiente de sincronización. Su `Iteration Path` sigue en la raíz del proyecto. La Task no tiene un campo de criterios de aceptación propio; su descripción y los criterios del PBI padre siguen siendo la referencia.

## 2. Línea de base

| Indicador | Resultado |
|---|---:|
| Líneas físicas de `app.py` en este corte | 30.171 |
| Definiciones de funciones, incluidas las anidadas | 379 |
| Funciones directamente en el cuerpo del módulo | 324 |
| Funciones dentro de bloques del script (por ejemplo, `if`) | 35 |
| Funciones anidadas dentro de otras funciones | 20 |
| Clases definidas en `app.py` | 0 |
| Funciones con docstring | 242 (63,9 %) |
| Funciones sin docstring | 137 (36,1 %) |
| Nombres distintos asignados fuera de funciones | 910 |
| Nombres en mayúsculas / nombres privados con `_` | 72 / 10, con un nombre compartido |
| Funciones decoradas con `st.cache_data` | 12 |
| Claves literales de `st.session_state` accedidas explícitamente | 137 |
| Claves literales de widgets Streamlit (`key=`) | 149 |
| Claves literales explícitas o de widgets, sin duplicados | 218 |
| Expresiones dinámicas usadas como claves de widgets | 10 sitios |
| Accesos dinámicos a `st.session_state` | 31 sitios: 8 subíndices y 23 llamadas a métodos |

La tabla anterior corresponde a la **línea de base inicial**, antes de las extracciones de los candidatos 6 y 7. El corte del 23/10/2026 registró **28.256 líneas físicas**, **345 definiciones de funciones** incluidas las anidadas y **0 clases** en `app.py`; la actualización del 30/10 queda resumida arriba. Los demás indicadores de la tabla inicial no se han recalculado y deben leerse como históricos.

Las asignaciones fuera de funciones incluyen valores temporales del script que Streamlit vuelve a ejecutar; no significan que esos valores persistan entre interacciones. La persistencia entre reruns se implementa mediante `st.session_state`, las cachés de Streamlit y los archivos de caché locales, con ciclos de vida distintos.

## 3. Mapa de responsabilidades actual

Los rangos son límites de lectura para ordenar el inventario, no módulos ya definidos. Los cuerpos de UI de RES-REC y Volúmenes Técnicos están principalmente inline; por eso esos rangos tienen líneas pero no definiciones de funciones.

| Rango aproximado | Líneas | Funciones | Responsabilidad observada |
|---|---:|---:|---|
| 1–7.473 | 7.473 | 155 | Configuración/rutas, fuentes externas, cachés, filtros, estado, exportaciones, visualización y helpers compartidos/QA-QC. |
| 7.474–10.012 | 2.539 | 35 | Preparación de EUR/PoTi, KMZ/KML, geometrías, mapas y payloads visuales. |
| 10.013–12.427 | 2.415 | 54 | Lectura, normalización, consolidación y resúmenes de volúmenes técnicos y perfiles. |
| 12.428–16.140 | 3.713 | 55 | Lectura y preparación de RES-REC, detección de columnas, conversiones y resúmenes. |
| 16.141–17.114 | 974 | 22 | Datos PA, reglas de cruce con Inventario, agregados y contenido de RESERVAS vs PA. |
| 17.115–19.131 | 2.017 | 18 | Preparación compartida de fuentes, filtros, estado de selección y navegación principal. |
| 19.132–23.216 | 4.085 | 8 | Interfaz de Mapeo de Inventario, mapa, Gun Barrel y controles QA/QC. |
| 23.217–28.804 | 5.588 | 32 | Interfaz de EUR y Pozos Tipo: mapas, curvas, detalles y descargas. |
| 28.805–29.298 | 494 | 0 | Interfaz inline de Volúmenes RES-REC. |
| 29.299–30.158 | 860 | 0 | Interfaz inline de Volúmenes Técnicos. |
| 30.159–30.171 | 13 | 0 | Renderizado final del diagnóstico de performance. |

### Hallazgos de estructura y acoplamiento

- Las 379 funciones no son 379 componentes independientes: 20 están anidadas y varias dependen del estado de Streamlit, de dataframes preparados en el script o de helpers globales.
- Hay helpers transversales llamados desde numerosos lugares. Entre los de mayor fan-in estático aparecen `_perf_mark` (73 llamadas), `_mapeo_state_tuple_for_cache` (37), `_norm_tecnicos_text` y `_render_kpi_row` (19 cada uno), y `_get_options_for_key` / `_sync_selected_with_options` (17 cada uno). El conteo estático solo reconoce llamadas directas por nombre.
- Los bloques de UI de Mapeo, EUR/PoTi, RES-REC y Técnicos no tienen todos una función de render independiente. Moverlos sin definir entradas, salidas y propiedad del estado podría introducir importaciones circulares o dependencias ocultas.
- La navegación principal actual usa `st.segmented_control` con una selección de sección; el entrypoint mantiene el enrutamiento y un bloqueo visual de navegación durante la carga. La UI interna de Mapeo usa `st.tabs(on_change="rerun")` y renderiza contenido dentro de guardas `tab.open`.
- Hay un comentario próximo a la UI de Mapeo que afirma que todas las subpestañas se renderizan al inicio, pero el código actual condiciona su contenido por `tab.open`. El comentario y la explicación histórica deben mantenerse alineados con el comportamiento de la versión instalada y probarse antes de cualquier cambio.

## 4. Módulos que ya delimitan responsabilidades

Estos módulos existen en el corte; son puntos de apoyo y no requieren reextraer automáticamente la misma lógica.

| Módulo | Responsabilidad principal |
|---|---|
| [`src/config/settings.py`](../src/config/settings.py) | Resolución tipada de rutas y variables de entorno (`MAPEO_DATA_DIR`, `MAPEO_CACHE_DIR`). |
| [`src/cache/`](../src/cache/) | Resolución de la carpeta de caché, firmas de fuentes y lectura/escritura de pickle. |
| [`src/loaders/`](../src/loaders/) | Lectura/normalización del inventario y selección de versiones de fuente. |
| [`src/filters/inventory_filters.py`](../src/filters/inventory_filters.py) | Aplicación de filtros de inventario. |
| [`src/pozos_tipo_consolidador.py`](../src/pozos_tipo_consolidador.py) | Consolidación de archivos y hojas de Pozos Tipo. |
| [`src/plots/`](../src/plots/) | Construcción de figuras de mapa y Gun Barrel. |
| [`src/qa_qc/well_categories.py`](../src/qa_qc/well_categories.py) | Etiquetas y conteo QA/QC de categorías por pozo. |
| [`src/visualization/classifications.py`](../src/visualization/classifications.py) | Convenciones de clasificación, colores, orden y normalización visual. |
| [`src/ui/components/source_version_selector.py`](../src/ui/components/source_version_selector.py) | Selector reutilizable de fuentes actuales e históricas. |
| [`src/ui/sections/classification_summary.py`](../src/ui/sections/classification_summary.py) | Render de la sección de resumen SEC/PRMS. |
| [`src/ui/sections/category_balance.py`](../src/ui/sections/category_balance.py) | Render del balance de categorías Previa/Nueva. |
| [`src/ui/sections/pa_analysis.py`](../src/ui/sections/pa_analysis.py) | Render del análisis PA integrado y sus controles. |
| [`src/ui/sections/resrec_volumes.py`](../src/ui/sections/resrec_volumes.py) | Componentes UI de RES-REC: gráficos, KPIs, encabezado de contexto y nombre de archivo fuente. |
| [`src/ui/sections/resrec_volume_table.py`](../src/ui/sections/resrec_volume_table.py) | Constructor aislado del HTML para la tabla resumen de volúmenes RES-REC. |
| [`src/resrec/volume_summary.py`](../src/resrec/volume_summary.py) | Normalización de columnas y preparación agregada del resumen RES-REC. |
| [`src/utils/`](../src/utils/) | Helpers de texto y exportaciones. |

## 5. Catálogo de funciones

El catálogo siguiente —función, línea, alcance, presencia de docstring y resumen— es el snapshot AST de la línea de base inicial, anterior a las extracciones de los candidatos 6 y 7. Las funciones movidas se documentan en sus candidatos; sus filas y líneas son históricas, no ubicaciones actuales. Si una función carece de docstring, la descripción se marca explícitamente como inferida; no debe tratarse como contrato funcional confirmado.

### Base compartida: configuración, carga, cachés, filtros y helpers (155 funciones; 95 con docstring)

| Función | Línea | Alcance | Responsabilidad aparente |
|---|---:|---|---|
| &#96;_version_context_id&#96; | 117 | cuerpo de script | Identificador estable del conjunto de fuentes activo. |
| &#96;_clear_runtime_state_after_source_change&#96; | 126 | cuerpo de script | Limpia estado derivado sin borrar caches persistentes de otras versiones. |
| &#96;_cached_load_inventory_data&#96; | 263 | cuerpo de script | Sin docstring; Carga con caché inventory data (inferido). |
| &#96;_cached_load_gor_poti_data&#96; | 267 | cuerpo de script | Carga tabla externa de GOR_PoTi. |
| &#96;_norm_gor_merge_key&#96; | 300 | cuerpo de script | Normaliza claves de P Tipo para merge: |
| &#96;_load_and_prepare_gor_poti_lookup&#96; | 317 | cuerpo de script | Lee y prepara la tabla externa GOR_PoTi. |
| &#96;_attach_gor_poti_to_inventory&#96; | 531 | cuerpo de script | Agrega GOR_PoTi al dataframe del inventario usando P Tipo. |
| &#96;_cached_load_hub_adr_data&#96; | 579 | cuerpo de script | Lee AREAS y detecta automaticamente la fila real de encabezados. |
| &#96;_norm_hub_text_key&#96; | 618 | cuerpo de script | Normaliza claves textuales como UMR ID. |
| &#96;_norm_hub_file_key&#96; | 627 | cuerpo de script | Normaliza nombre de archivo para match. |
| &#96;_norm_hub_col_key&#96; | 662 | cuerpo de script | Normaliza nombres de columnas para busqueda flexible: |
| &#96;_find_hub_adr_column&#96; | 677 | cuerpo de script | Busca una columna usando nombres candidatos tolerando acentos y simbolos. |
| &#96;_load_and_prepare_hub_adr_lookup&#96; | 689 | cuerpo de script | Lee y prepara tabla externa 01_Hub y AdR.xlsx. |
| &#96;_attach_hub_adr_to_inventory&#96; | 809 | cuerpo de script | Anexa HUB, Tipo de Area y Tipo Inventario al inventario. |
| &#96;_cached_load_pozos_tipo_data&#96; | 863 | cuerpo de script | Sin docstring; Carga con caché pozos tipo data (inferido). |
| &#96;request_inventory_reload&#96; | 866 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: request inventory reload. |
| &#96;_clear_tecnicos_runtime_caches&#96; | 931 | cuerpo de script | Limpia solo caches derivados de Volumenes TECNICOS. |
| &#96;_reload_inventory_only&#96; | 946 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: reload inventory only. |
| &#96;_reload_pozos_tipo_only&#96; | 973 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: reload pozos tipo only. |
| &#96;_reload_resrec_only&#96; | 992 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: reload resrec only. |
| &#96;_clear_tecnicos_disk_cache&#96; | 1002 | cuerpo de script | Elimina solamente los archivos persistentes de Agrupa Pozos. |
| &#96;_reload_tecnicos_only&#96; | 1023 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: reload tecnicos only. |
| &#96;_clear_kmz_only&#96; | 1032 | cuerpo de script | Limpia solamente caches KMZ y figuras que incorporan capas KMZ. |
| &#96;_set_choice&#96; | 1079 | cuerpo de script | Sin docstring; Establece choice (inferido). |
| &#96;_choice_buttons_vertical&#96; | 1083 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: choice buttons vertical. |
| &#96;_choice_buttons_horizontal&#96; | 1101 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: choice buttons horizontal. |
| &#96;_choice_buttons_horizontal_alias&#96; | 1132 | cuerpo de script | Botonera horizontal que usa un estado real compartido, |
| &#96;_get_loaded_inventory&#96; | 1186 | cuerpo de script | Sin docstring; Obtiene loaded inventory (inferido). |
| &#96;_get_loaded_pozos_tipo&#96; | 1229 | cuerpo de script | Sin docstring; Obtiene loaded pozos tipo (inferido). |
| &#96;_get_pozos_tipo_cache_key&#96; | 1268 | cuerpo de script | Key estable para cache interno de Pozos Tipo dentro de session_state. |
| &#96;_get_pozos_tipo_base_preparada&#96; | 1283 | cuerpo de script | Normaliza Pozos Tipo una sola vez por carga. |
| &#96;_norm_txt_local&#96; | 1300 | anidada en &#96;_get_pozos_tipo_base_preparada&#96; | Sin docstring; Normaliza txt local (inferido). |
| &#96;_norm_file_local&#96; | 1305 | anidada en &#96;_get_pozos_tipo_base_preparada&#96; | Sin docstring; Normaliza file local (inferido). |
| &#96;_get_pozos_tipo_variante_preparada&#96; | 1353 | cuerpo de script | Prepara una variante de Pozos Tipo: |
| &#96;_get_view_dataframe_cached&#96; | 1418 | cuerpo de script | Sin docstring; Obtiene view dataframe cached (inferido). |
| &#96;_infer_unique_text&#96; | 1443 | cuerpo de script | Sin docstring; Infiere unique text (inferido). |
| &#96;_to_txt&#96; | 1458 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: to txt. |
| &#96;_df_to_excel_bytes&#96; | 1468 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: df to excel bytes. |
| &#96;_render_resumen_pt_table&#96; | 1475 | cuerpo de script | Renderiza la tabla Resumen por Pozo Tipo de forma reutilizable. |
| &#96;_df_to_tsv_bytes&#96; | 1581 | cuerpo de script | Exporta un dataframe como TXT tabulado real usando separador TAB. |
| &#96;_datos_state_tuple_for_cache&#96; | 1596 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: datos state tuple for cache. |
| &#96;_build_datos_download_cache_key&#96; | 1605 | cuerpo de script | Key para cachear archivos de descarga de la pestaña Datos. |
| &#96;_get_cached_datos_download_bytes&#96; | 1653 | cuerpo de script | Obtiene bytes de descarga desde cache o los construye una sola vez. |
| &#96;_format_int_comma&#96; | 1676 | cuerpo de script | Formatea enteros con separador de miles. |
| &#96;_get_path_size_mb&#96; | 1688 | cuerpo de script | Calcula tamaño en MB. |
| &#96;_inventory_cache_dir&#96; | 1720 | cuerpo de script | Carpeta local para cache persistente. |
| &#96;_inventory_source_signature&#96; | 1736 | cuerpo de script | Firma liviana del origen de datos. |
| &#96;_inventory_disk_cache_file&#96; | 1752 | cuerpo de script | Archivo .pkl de cache persistente asociado a la ruta del inventario. |
| &#96;_try_load_inventory_disk_cache&#96; | 1765 | cuerpo de script | Intenta leer wells_df y polygon_df desde cache persistente. |
| &#96;_save_inventory_disk_cache&#96; | 1790 | cuerpo de script | Guarda wells_df y polygon_df en cache persistente. |
| &#96;_pozos_tipo_disk_cache_file&#96; | 1815 | cuerpo de script | Archivo .pkl de cache persistente para Pozos Tipo. |
| &#96;_try_load_pozos_tipo_disk_cache&#96; | 1829 | cuerpo de script | Intenta leer Pozos Tipo desde cache persistente. |
| &#96;_save_pozos_tipo_disk_cache&#96; | 1855 | cuerpo de script | Guarda Pozos Tipo consolidado en cache persistente. |
| &#96;_dashboard_visual_cache_dir&#96; | 1882 | cuerpo de script | Carpeta local para caches visuales pesados. |
| &#96;_safe_tuple_from_state&#96; | 1900 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: safe tuple from state. |
| &#96;_filtered_pt_signature&#96; | 1909 | cuerpo de script | Firma liviana del inventario filtrado relevante para curvas de Pozos Tipo. |
| &#96;_pt_fig_cache_context_key&#96; | 1955 | cuerpo de script | Key general del contexto de consulta para cache persistente de figuras PT. |
| &#96;_pt_fig_cache_file&#96; | 1995 | cuerpo de script | Archivo .pkl asociado al contexto actual de Pozos Tipo. |
| &#96;_restore_pt_fig_cache_for_context&#96; | 2008 | cuerpo de script | Restaura pt_fig_cache desde disco si el contexto actual ya fue calculado. |
| &#96;_persist_pt_fig_cache_for_context&#96; | 2064 | cuerpo de script | Guarda pt_fig_cache en disco para reutilizar figuras entre reruns/sesiones. |
| &#96;clear_inventory_disk_cache&#96; | 2099 | cuerpo de script | Borra archivos de cache persistente del inventario y Pozos Tipo. |
| &#96;clear_visual_cache_callback&#96; | 2113 | cuerpo de script | Limpia caches visuales de la sesión actual. |
| &#96;_render_kpi_card&#96; | 2162 | cuerpo de script | Tarjeta KPI compacta y reutilizable para toda la app. |
| &#96;_render_kpi_row&#96; | 2238 | cuerpo de script | Renderiza una fila de KPIs. |
| &#96;_hex_to_rgb&#96; | 2269 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: hex to rgb. |
| &#96;_contrast_text_color&#96; | 2277 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: contrast text color. |
| &#96;_get_trace_color&#96; | 2282 | cuerpo de script | Intenta extraer el color real usado por una traza de Plotly. |
| &#96;_extract_color_map_from_figure&#96; | 2318 | cuerpo de script | Lee del mapa los colores efectivamente usados por cada categoría. |
| &#96;_align_color_ref_with_map&#96; | 2362 | cuerpo de script | Reemplaza los colores de la leyenda por los colores reales usados en el mapa. |
| &#96;_enhance_map_marker_contrast&#96; | 2394 | cuerpo de script | Refuerza marcadores del mapa sin cambiar los colores originales. |
| &#96;_vspace&#96; | 2429 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: vspace. |
| &#96;_section_title&#96; | 2435 | cuerpo de script | Título principal de sección, con estilo consistente. |
| &#96;_subsection_title&#96; | 2488 | cuerpo de script | Título secundario dentro de una sección QA/QC. |
| &#96;_clasificar_alerta_y&#96; | 2541 | cuerpo de script | metric_ratio = (Cambio - Long) / Long |
| &#96;_build_coords_y_summary&#96; | 2563 | cuerpo de script | Resumen por Área de cantidad de pozos por alerta en Coordenadas Y. |
| &#96;_severity_indicator&#96; | 2605 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: severity indicator. |
| &#96;_build_nulls_severity_summary&#96; | 2614 | cuerpo de script | Resumen por Área de severidad para Completitud de datos críticos. |
| &#96;_show_qaqc_table&#96; | 2682 | cuerpo de script | Muestra tabla QA/QC ordenable y con exportación TXT / Excel. |
| &#96;_build_missing_summary&#96; | 2865 | cuerpo de script | Resume completitud por Area: |
| &#96;_init_state&#96; | 2985 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: init state. |
| &#96;_get_change_mask&#96; | 3069 | cuerpo de script | Máscara estable para "Solo cambios". |
| &#96;_norm_series&#96; | 3111 | anidada en &#96;_get_change_mask&#96; | Sin docstring; Normaliza series (inferido). |
| &#96;_apply_only_changes_filter&#96; | 3173 | cuerpo de script | Aplica Solo cambios en un único punto lógico. |
| &#96;clear_all_filters_callback&#96; | 3180 | cuerpo de script | Limpia filtros sin borrar caches pesados. |
| &#96;activar_qaqc_detallado_callback&#96; | 3197 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: activar qaqc detallado callback. |
| &#96;desactivar_qaqc_detallado_callback&#96; | 3203 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: desactivar qaqc detallado callback. |
| &#96;_filter_cache_store&#96; | 3208 | cuerpo de script | Cache de textos y máscaras de filtros para la base visible actual. |
| &#96;_filter_text_series&#96; | 3224 | cuerpo de script | Sin docstring; Filtra text series (inferido). |
| &#96;_filter_mask_for_key&#96; | 3231 | cuerpo de script | Sin docstring; Filtra mask for key (inferido). |
| &#96;_combined_filter_mask&#96; | 3246 | cuerpo de script | Combina las máscaras activas. Devuelve None si no hay filtros activos. |
| &#96;_apply_current_filters&#96; | 3262 | cuerpo de script | Sin docstring; Aplica current filters (inferido). |
| &#96;_sort_cat_res_values&#96; | 3284 | cuerpo de script | Ordena categorías CAT_RES / CAT_PRMS según CAT_RES_ORDER. |
| &#96;_get_options_for_key&#96; | 3299 | cuerpo de script | Sin docstring; Obtiene options for key (inferido). |
| &#96;_sync_selected_with_options&#96; | 3344 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: sync selected with options. |
| &#96;_mapeo_state_tuple_for_cache&#96; | 3351 | cuerpo de script | Sin docstring; Mapea eo state tuple for cache (inferido). |
| &#96;_filtered_df_signature_for_mapeo&#96; | 3359 | cuerpo de script | Firma liviana y hashable del dataframe filtrado para cache visual de Mapeo. |
| &#96;_polygon_df_signature_for_mapeo&#96; | 3421 | cuerpo de script | Firma liviana y hashable de polígonos usados por el mapa. |
| &#96;_build_mapeo_map_cache_key&#96; | 3436 | cuerpo de script | Key para cachear fig_mapa de Mapeo. |
| &#96;_mapeo_figure_has_well_data&#96; | 3571 | cuerpo de script | Verifica que una figura cacheada tenga datos graficos de pozos. |
| &#96;_mapeo_cache_context_debug&#96; | 3640 | cuerpo de script | Resumen liviano del contexto para diagnostico opcional. |
| &#96;_get_mapeo_map_fig_cache&#96; | 3676 | cuerpo de script | Sin docstring; Obtiene mapeo map fig cache (inferido). |
| &#96;_set_mapeo_map_fig_cache&#96; | 3680 | cuerpo de script | Sin docstring; Establece mapeo map fig cache (inferido). |
| &#96;_build_mapeo_activity_cache_key&#96; | 3691 | cuerpo de script | Key para cachear el gráfico de actividad por año. |
| &#96;_get_mapeo_activity_fig_cache&#96; | 3741 | cuerpo de script | Sin docstring; Obtiene mapeo activity fig cache (inferido). |
| &#96;_set_mapeo_activity_fig_cache&#96; | 3745 | cuerpo de script | Sin docstring; Establece mapeo activity fig cache (inferido). |
| &#96;_build_eur_map_cache_key&#96; | 3758 | cuerpo de script | Key para cachear figuras de Mapa EUR. |
| &#96;_get_eur_map_payload_cache&#96; | 3880 | cuerpo de script | Sin docstring; Obtiene eur map payload cache (inferido). |
| &#96;_set_eur_map_payload_cache&#96; | 3884 | cuerpo de script | Sin docstring; Establece eur map payload cache (inferido). |
| &#96;_pt_payload_state_tuple_for_cache&#96; | 3910 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: pt payload state tuple for cache. |
| &#96;_build_pt_payload_key&#96; | 3919 | cuerpo de script | Key general para payload completo de Pozos Tipo. |
| &#96;_get_pt_payload_cache&#96; | 4020 | cuerpo de script | Sin docstring; Obtiene pt payload cache (inferido). |
| &#96;_set_pt_payload_cache&#96; | 4024 | cuerpo de script | Sin docstring; Establece pt payload cache (inferido). |
| &#96;_state_tuple_for_cache&#96; | 4038 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: state tuple for cache. |
| &#96;_build_filtered_df_cache_key&#96; | 4047 | cuerpo de script | Key estable para cachear filtered_df por contexto de filtros. |
| &#96;_get_filtered_df_cached&#96; | 4107 | cuerpo de script | Devuelve filtered_df usando cache por estado de filtros. |
| &#96;_build_resumen_cambios_html&#96; | 4165 | cuerpo de script | Tabla histórica para Resumen de cambios. |
| &#96;_split_legend_source_by_fluid&#96; | 4245 | cuerpo de script | Separa la fuente de leyenda en orden Oil, Gas y Otros. |
| &#96;_legend_fluid_header_html&#96; | 4264 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: legend fluid header html. |
| &#96;_build_selector_legend_html&#96; | 4276 | cuerpo de script | Leyenda simple: |
| &#96;_legend_pa_lookup&#96; | 4480 | anidada en &#96;_build_selector_legend_html&#96; | Sin docstring; responsabilidad inferida del nombre: legend pa lookup. |
| &#96;_get_color_legend_components&#96; | 4664 | cuerpo de script | Sin docstring; Obtiene color legend components (inferido). |
| &#96;_build_simple_legend_dataframe&#96; | 4725 | cuerpo de script | Sin docstring; Construye simple legend dataframe (inferido). |
| &#96;_build_double_entry_legend_dataframe&#96; | 4813 | cuerpo de script | Construye tabla doble entrada: |
| &#96;_build_color_reference_html&#96; | 4928 | cuerpo de script | Sin docstring; Construye color reference html (inferido). |
| &#96;_render_static_html_panel&#96; | 4971 | cuerpo de script | Render trusted application HTML as sanitized, scrollable static content. |
| &#96;_build_double_entry_legend_html&#96; | 4989 | cuerpo de script | Sin docstring; Construye double entry legend html (inferido). |
| &#96;_pick_group_label_xy_columns&#96; | 5133 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: pick group label xy columns. |
| &#96;_label_density_ui_to_step&#96; | 5145 | cuerpo de script | Convierte la densidad visual a la lógica interna. |
| &#96;_get_label_shift&#96; | 5159 | cuerpo de script | Desplazamiento visual de etiqueta en pixeles para evitar superposición con ramas/curvas. |
| &#96;_apply_label_options_to_figure&#96; | 5178 | cuerpo de script | Aplica orientación/posición a anotaciones existentes del mapa principal. |
| &#96;_build_activity_cat_res_legend_html&#96; | 5200 | cuerpo de script | Leyenda custom para gráfico Actividad por Año cuando Color por = CAT_RES. |
| &#96;_clean_category_series&#96; | 5419 | cuerpo de script | Normaliza categorías sin alterar sus códigos oficiales. |
| &#96;_category_balance_columns&#96; | 5435 | cuerpo de script | Devuelve las columnas Previa/Nueva según SEC o PRMS. |
| &#96;_prepare_category_transition_data&#96; | 5443 | cuerpo de script | Prepara una fila por posición para analizar transiciones. |
| &#96;_build_all_categories_balance&#96; | 5473 | cuerpo de script | Balance reconciliado para todas las categorías presentes. |
| &#96;_build_category_position_detail&#96; | 5529 | cuerpo de script | Construye tres vistas para la categoría elegida: |
| &#96;_build_group_summary&#96; | 5591 | anidada en &#96;_build_category_position_detail&#96; | Sin docstring; Construye group summary (inferido). |
| &#96;_build_category_waterfall_figure&#96; | 5626 | cuerpo de script | Cascada de una categoría: |
| &#96;_pct_base_previa&#96; | 5670 | anidada en &#96;_build_category_waterfall_figure&#96; | Sin docstring; responsabilidad inferida del nombre: pct base previa. |
| &#96;_movement_text&#96; | 5675 | anidada en &#96;_build_category_waterfall_figure&#96; | Sin docstring; responsabilidad inferida del nombre: movement text. |
| &#96;_render_category_balance_section&#96; | 5898 | cuerpo de script | Render a demanda del análisis completa de categorías. |
| &#96;_build_activity_by_year_figure&#96; | 6165 | cuerpo de script | Gráfico profesional de barras apiladas por Año. |
| &#96;_add_group_center_labels&#96; | 6518 | cuerpo de script | Etiqueta grupal moderna/liviana por Área o AdR. |
| &#96;_get_group_label_shift&#96; | 6594 | anidada en &#96;_add_group_center_labels&#96; | Sin docstring; Obtiene group label shift (inferido). |
| &#96;_prepare_map_geometry_view&#96; | 6642 | cuerpo de script | Prepara una copia del dataframe para controlar qué parte de la geometría |
| &#96;_build_geometry_mode_map_figure&#96; | 6700 | cuerpo de script | Mapa liviano para modos geométricos parciales. |
| &#96;_add_geometry_trace&#96; | 6826 | anidada en &#96;_build_geometry_mode_map_figure&#96; | Sin docstring; Agrega geometry trace (inferido). |
| &#96;_add_degenerate_geometry_markers&#96; | 7001 | cuerpo de script | Agrega un punto visible para pozos cuya geometría completa queda colapsada. |
| &#96;_qaqc_float_like&#96; | 7133 | cuerpo de script | Convierte una columna imitando float(valor) de Python fila por fila. |
| &#96;detectar_anomalias&#96; | 7161 | cuerpo de script | Detecta anomalias de calidad de datos. |
| &#96;_col_obj&#96; | 7200 | anidada en &#96;detectar_anomalias&#96; | Sin docstring; responsabilidad inferida del nombre: col obj. |
| &#96;_percentiles&#96; | 7225 | anidada en &#96;detectar_anomalias&#96; | Sin docstring; responsabilidad inferida del nombre: percentiles. |
| &#96;_get_anomalous_wells&#96; | 7371 | cuerpo de script | Devuelve set de pozos con anomalías según selección QA/QC. |
| &#96;_pick_highlight_xy_columns&#96; | 7423 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: pick highlight xy columns. |
| &#96;_add_qaqc_overlay&#96; | 7435 | cuerpo de script | Sin docstring; Agrega qaqc overlay (inferido). |

### Preparación EUR/PoTi, KMZ/KML y mapas (35 funciones; 21 con docstring)

| Función | Línea | Alcance | Responsabilidad aparente |
|---|---:|---|---|
| &#96;_pick_xy_columns&#96; | 7494 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: pick xy columns. |
| &#96;_compute_axis_ranges_points&#96; | 7505 | cuerpo de script | Sin docstring; Calcula axis ranges points (inferido). |
| &#96;_eur_colorbar_config&#96; | 7519 | cuerpo de script | Configuración única de colorbar para mapas EUR. |
| &#96;_build_eur_map_figure&#96; | 7603 | cuerpo de script | Sin docstring; Construye eur map figure (inferido). |
| &#96;_clean_kml_text_value&#96; | 7726 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: clean kml text value. |
| &#96;_decode_kml_bytes&#96; | 7735 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: decode kml bytes. |
| &#96;_sanitize_kml_text&#96; | 7746 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: sanitize kml text. |
| &#96;_kml_color_to_hex&#96; | 7771 | cuerpo de script | KML usa AABBGGRR. |
| &#96;_kml_color_to_rgba&#96; | 7794 | cuerpo de script | KML usa AABBGGRR. |
| &#96;_extract_style_from_kml_block&#96; | 7823 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: extract style from kml block. |
| &#96;_extract_kml_styles&#96; | 7863 | cuerpo de script | Extrae estilos KML: |
| &#96;_extract_placemark_style&#96; | 7980 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: extract placemark style. |
| &#96;_fluidos_color_by_name&#96; | 8010 | cuerpo de script | Fallback manual por nombre de capa/línea. |
| &#96;_parse_coordinates_text&#96; | 8033 | cuerpo de script | Sin docstring; Interpreta coordinates text (inferido). |
| &#96;_load_area_polygons_from_kmz_path&#96; | 8064 | cuerpo de script | Lee KML/KMZ vectorial: |
| &#96;_simplify_xy_by_max_points&#96; | 8428 | cuerpo de script | Simplificación liviana por muestreo uniforme. |
| &#96;_points_inside_polygon_numpy&#96; | 8457 | cuerpo de script | Ray casting vectorizado para identificar puntos dentro de un polígono. |
| &#96;_identify_adr_labels_spatially&#96; | 8484 | cuerpo de script | Asocia cada polígono KMZ con el AdR predominante de los pozos contenidos. |
| &#96;_add_neighbor_adr_name_labels&#96; | 8611 | cuerpo de script | Agrega solo nombres de AdR vecinas inferidos espacialmente. |
| &#96;_add_area_polygons_to_map&#96; | 8682 | cuerpo de script | Agrega geometrías KMZ al mapa de forma optimizada. |
| &#96;_add_rp_gs_zone_polygons_to_map&#96; | 8852 | cuerpo de script | Dibuja RP_GS y RP_OIL sin simplificar los anillos. |
| &#96;_ring_to_svg_path&#96; | 8872 | anidada en &#96;_add_rp_gs_zone_polygons_to_map&#96; | Sin docstring; responsabilidad inferida del nombre: ring to svg path. |
| &#96;_load_and_add_uncertainty_kmz&#96; | 8973 | cuerpo de script | Carga y agrega una capa KMZ de incertidumbre. |
| &#96;_add_shared_kmz_layers_to_map&#96; | 9016 | cuerpo de script | Agrega al mapa las capas compartidas de Areas y Fluidos KMZ. |
| &#96;_add_shared_group_label_to_map&#96; | 9115 | cuerpo de script | Aplica a mapas PoTi la misma Etiqueta grupal del mapa principal. |
| &#96;_clear_map_well_locator&#96; | 9162 | cuerpo de script | Limpia busquedas por Pozo DBU y PAD mediante callback. |
| &#96;_add_well_locator_overlay&#96; | 9169 | cuerpo de script | Resalta multiples pozos y/o todos los pozos de uno o varios PAD sin filtrar. |
| &#96;_extract_selected_wells_from_plotly_event&#96; | 9303 | cuerpo de script | Extrae Pozo DBU desde el evento de selección de st.plotly_chart. |
| &#96;_get_gun_selection_xy_from_geometry&#96; | 9346 | cuerpo de script | Define qué coordenada se usa para seleccionar interactivamente en el mapa |
| &#96;_build_gun_barrel_selection_map&#96; | 9366 | cuerpo de script | Mapa auxiliar para Gun Barrel. |
| &#96;_build_hover_and_customdata&#96; | 9543 | anidada en &#96;_build_gun_barrel_selection_map&#96; | Sin docstring; Construye hover and customdata (inferido). |
| &#96;_add_geometry_trace&#96; | 9581 | anidada en &#96;_build_gun_barrel_selection_map&#96; | Sin docstring; Agrega geometry trace (inferido). |
| &#96;_perf_new_run&#96; | 9849 | cuerpo de script | Sin docstring; Registra/consulta performance new run (inferido). |
| &#96;_perf_mark&#96; | 9855 | cuerpo de script | Sin docstring; Registra/consulta performance mark (inferido). |
| &#96;_render_performance_diagnostics&#96; | 9860 | cuerpo de script | Diagnóstico único de performance. |

### Preparación de Volúmenes Técnicos (54 funciones; 42 con docstring)

| Función | Línea | Alcance | Responsabilidad aparente |
|---|---:|---|---|
| &#96;_tecnicos_folder_for_active_marco&#96; | 10016 | cuerpo de script | Devuelve la carpeta SEC o PRMS de la versión activa de Agrupa Pozos. |
| &#96;_tecnicos_excel_files&#96; | 10025 | cuerpo de script | Lista Excel validos, excluyendo temporales de Office. |
| &#96;_tecnicos_source_signature&#96; | 10048 | cuerpo de script | Firma liviana de los Excel tecnicos. |
| &#96;_tecnicos_excel_engine&#96; | 10114 | cuerpo de script | Motor de lectura segun extension. |
| &#96;_norm_tecnicos_text&#96; | 10124 | cuerpo de script | Normaliza textos para comparar hojas y columnas. |
| &#96;_norm_tecnicos_umr_key&#96; | 10143 | cuerpo de script | Clave UMR estable para vincular Tecnicos con Inventario. |
| &#96;_find_tecnicos_sheet_name&#96; | 10157 | cuerpo de script | Busca Salida_Inventario tolerando espacios y guiones. |
| &#96;_find_tecnicos_header_row&#96; | 10176 | cuerpo de script | Busca UMR ID en las primeras 40 filas y devuelve |
| &#96;_find_tecnicos_umr_column&#96; | 10203 | cuerpo de script | Encuentra la columna UMR ID luego de leer encabezados. |
| &#96;_read_single_tecnicos_file&#96; | 10217 | cuerpo de script | Lee un archivo tecnico y devuelve dataframe + diagnostico. |
| &#96;_cached_load_tecnicos_database&#96; | 10323 | cuerpo de script | Consolida Agrupa Pozos. |
| &#96;_tecnicos_disk_cache_dir&#96; | 10363 | cuerpo de script | Cache persistente de Agrupa Pozos junto al cache del tablero. |
| &#96;_tecnicos_disk_cache_file&#96; | 10381 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: tecnicos disk cache file. |
| &#96;_try_load_tecnicos_disk_cache&#96; | 10397 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: try load tecnicos disk cache. |
| &#96;_save_tecnicos_disk_cache&#96; | 10435 | cuerpo de script | Sin docstring; Guarda tecnicos disk cache (inferido). |
| &#96;_get_tecnicos_session_database&#96; | 10487 | cuerpo de script | Prioridad de carga: |
| &#96;_filter_tecnicos_by_inventory_selection&#96; | 10571 | cuerpo de script | Filtra Tecnicos por las UMR presentes en filtered_df. |
| &#96;_find_tecnicos_column&#96; | 10653 | cuerpo de script | Busca columnas tolerando espacios, tildes y símbolos. |
| &#96;_parse_tecnicos_fecha_series&#96; | 10674 | cuerpo de script | Convierte fechas Excel/texto sin modificar la fuente. |
| &#96;_tecnicos_inventory_signature&#96; | 10701 | cuerpo de script | Firma compacta de la selección de UMR del inventario. |
| &#96;_get_tecnicos_canonical_cache&#96; | 10732 | cuerpo de script | Sin docstring; Obtiene tecnicos canonical cache (inferido). |
| &#96;_tecnicos_canonical_cache_key&#96; | 10738 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: tecnicos canonical cache key. |
| &#96;_prepare_tecnicos_canonical_base&#96; | 10757 | cuerpo de script | Prepara una sola vez por selección: |
| &#96;_get_tecnicos_variant_cache&#96; | 10960 | cuerpo de script | Sin docstring; Obtiene tecnicos variant cache (inferido). |
| &#96;_prepare_tecnicos_variant&#96; | 10967 | cuerpo de script | Variante liviana: no recalcula conversiones ni FC. |
| &#96;_tecnicos_control_columns&#96; | 11075 | cuerpo de script | Columnas compactas para la tabla de control de Etapa 2. |
| &#96;_tecnicos_clean_values&#96; | 11101 | cuerpo de script | Valores limpios, unicos y ordenados para multiselect. |
| &#96;_tecnicos_category_values&#96; | 11117 | cuerpo de script | Categorias ordenadas por el orden oficial CAT_RES. |
| &#96;_tecnicos_month_options&#96; | 11123 | cuerpo de script | Meses disponibles entre la fecha minima y maxima real. |
| &#96;_tecnicos_month_label&#96; | 11148 | cuerpo de script | Etiqueta mensual corta en espanol. |
| &#96;_tecnicos_filter_context_key&#96; | 11163 | cuerpo de script | Detecta cambios reales de contexto para reiniciar Inicio/Fin. |
| &#96;_sync_tecnicos_month_state&#96; | 11197 | cuerpo de script | Inicio=minimo y Fin=maximo cuando cambia el contexto. |
| &#96;_apply_tecnicos_date_range_callback&#96; | 11250 | cuerpo de script | Sin docstring; Aplica tecnicos date range callback (inferido). |
| &#96;_apply_tecnicos_internal_filters&#96; | 11270 | cuerpo de script | Aplica Documento, Cat_Actual y rango mensual. |
| &#96;_tecnicos_dataframe_signature&#96; | 11361 | cuerpo de script | Firma compacta para caches de resumen y perfiles. |
| &#96;_get_tecnicos_summary_cache&#96; | 11419 | cuerpo de script | Sin docstring; Obtiene tecnicos summary cache (inferido). |
| &#96;_get_tecnicos_profile_cache&#96; | 11426 | cuerpo de script | Sin docstring; Obtiene tecnicos profile cache (inferido). |
| &#96;_tecnicos_summary_group_columns&#96; | 11433 | cuerpo de script | Columnas de agrupacion disponibles para la tabla resumen. |
| &#96;_build_tecnicos_summary&#96; | 11460 | cuerpo de script | Agrega los seis fluidos por AdR y Cat_Actual. |
| &#96;_format_tecnicos_summary_for_display&#96; | 11555 | cuerpo de script | Formatea solo la copia visible; no altera la base numerica. |
| &#96;_tecnicos_html_number&#96; | 11575 | cuerpo de script | Formato de tabla: guion para cero y dos decimales. |
| &#96;_build_tecnicos_corporate_table_html&#96; | 11588 | cuerpo de script | Tabla corporativa jerarquica: |
| &#96;_tecnicos_title_context&#96; | 11819 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: tecnicos title context. |
| &#96;_build_tecnicos_monthly_base&#96; | 11837 | cuerpo de script | Agrega los volumenes visibles por mes. |
| &#96;_tecnicos_unit_from_label&#96; | 11880 | cuerpo de script | Obtiene la unidad de una columna técnica, por ejemplo Km3 o Mm3. |
| &#96;_build_single_tecnicos_profile&#96; | 11896 | cuerpo de script | Construye perfil mensual o tasa diaria, total o apilado por categoría. |
| &#96;_tecnicos_unique_text&#96; | 12013 | cuerpo de script | Devuelve un único valor de contexto o None. |
| &#96;_tecnicos_unique_date&#96; | 12032 | cuerpo de script | Devuelve una única fecha normalizada o None. |
| &#96;_tecnicos_source_files&#96; | 12051 | cuerpo de script | Lista ordenada de archivos técnicos presentes en el contexto. |
| &#96;_render_tecnicos_final_header&#96; | 12070 | cuerpo de script | Contexto tecnico con el mismo estilo de Mapeo. |
| &#96;_tecnicos_prepare_download_df&#96; | 12159 | cuerpo de script | Prepara la vista y exportacion de Datos completos. |
| &#96;_tecnicos_download_context_name&#96; | 12346 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: tecnicos download context name. |
| &#96;_get_tecnicos_download_cache&#96; | 12366 | cuerpo de script | Sin docstring; Obtiene tecnicos download cache (inferido). |
| &#96;_get_tecnicos_download_bytes&#96; | 12373 | cuerpo de script | Construye TXT/Excel una sola vez por contexto filtrado. |

### Preparación de Volúmenes RES-REC (55 funciones; 47 con docstring)

| Función | Línea | Alcance | Responsabilidad aparente |
|---|---:|---|---|
| &#96;_resrec_excel_engine&#96; | 12441 | cuerpo de script | Define engine de lectura según extensión. |
| &#96;_norm_resrec_sheet_name&#96; | 12457 | cuerpo de script | Normaliza nombres de hoja para encontrar 'Reservas y Recursos' |
| &#96;_find_resrec_sheet_name&#96; | 12473 | cuerpo de script | Busca la hoja RES-REC de forma flexible. |
| &#96;_norm_resrec_umr_key&#96; | 12500 | cuerpo de script | Normaliza UMR ID para match entre inventario y RES-REC. |
| &#96;_resrec_root_from_excel_path&#96; | 12527 | cuerpo de script | Devuelve la carpeta raíz MAPEO PRELIMINAR para ubicar Res-Rec. |
| &#96;_resrec_folder_for_active_marco&#96; | 12551 | cuerpo de script | Devuelve la carpeta SEC o PRMS de la versión activa de RES-REC. |
| &#96;_resrec_source_signature&#96; | 12560 | cuerpo de script | Firma liviana de archivos RES-REC. |
| &#96;_clean_resrec_column_name&#96; | 12608 | cuerpo de script | Limpia nombres de columnas RES-REC: |
| &#96;_find_resrec_header_row&#96; | 12625 | cuerpo de script | Busca la fila de encabezados de la hoja RES-REC. |
| &#96;_read_single_resrec_file&#96; | 12685 | cuerpo de script | Lee un Excel RES-REC y devuelve dataframe normalizado. |
| &#96;_cached_load_resrec_database&#96; | 12794 | cuerpo de script | Carga consolidada RES-REC para un marco activo. |
| &#96;_diagnose_resrec_files&#96; | 12844 | cuerpo de script | Diagnostico liviano por archivo RES-REC. |
| &#96;_build_resrec_context_from_inventory&#96; | 13008 | cuerpo de script | Arma contexto único por UMR ID desde el inventario filtrado. |
| &#96;_filter_resrec_by_inventory_selection&#96; | 13068 | cuerpo de script | Filtra RES-REC por UMR ID presentes en la selección actual del inventario. |
| &#96;_norm_resrec_group&#96; | 13248 | cuerpo de script | Normaliza el grupo Res/Rec. |
| &#96;_resrec_group_sort_token&#96; | 13270 | cuerpo de script | Orden para ResRec: |
| &#96;_filter_resrec_scope_df&#96; | 13291 | cuerpo de script | Filtra una base RES-REC según Res / Rec / Ambos. |
| &#96;_filter_resrec_grouped_scope&#96; | 13335 | cuerpo de script | Filtra un dataframe agregado RES-REC por Res / Rec / Ambos. |
| &#96;_resrec_category_sort_token&#96; | 13370 | cuerpo de script | Ordena categorías de RES-REC usando CAT_RES_ORDER. |
| &#96;_norm_col_key_for_match&#96; | 13391 | cuerpo de script | Sin docstring; Normaliza col key for match (inferido). |
| &#96;_find_resrec_column&#96; | 13399 | cuerpo de script | Sin docstring; Busca resrec column (inferido). |
| &#96;_infer_resrec_operator&#96; | 13417 | cuerpo de script | Detecta Operador en la base RES-REC filtrada. |
| &#96;_infer_resrec_participacion&#96; | 13470 | cuerpo de script | Detecta Participacion en la base RES-REC filtrada. |
| &#96;_format_unique_or_multiple_from_df&#96; | 13555 | cuerpo de script | Devuelve valor único, múltiples valores concatenados o N/D. |
| &#96;_format_unique_date_from_df&#96; | 13604 | cuerpo de script | Devuelve una fecha única en formato dd/mm/yyyy. |
| &#96;_render_resrec_context_header&#96; | 13637 | cuerpo de script | Renderiza subtítulos de contexto para Volumenes RES-REC. |
| &#96;_render_resrec_archivo_fuente&#96; | 13724 | cuerpo de script | Renderiza Archivo fuente RES-REC. |
| &#96;_get_resrec_volume_options&#96; | 13783 | cuerpo de script | Devuelve opciones disponibles para Gross o Net según columnas existentes. |
| &#96;_order_resrec_products&#96; | 13809 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: order resrec products. |
| &#96;_format_resrec_volume&#96; | 13830 | cuerpo de script | Sin docstring; Formatea resrec volume (inferido). |
| &#96;_render_resrec_fluid_kpis&#96; | 13846 | cuerpo de script | Renderiza KPIs de volumen por fluido/producto. |
| &#96;_norm_resrec_product_name&#96; | 13987 | cuerpo de script | Normaliza nombres de fluido/producto RES-REC para asignar colores. |
| &#96;_resrec_product_color&#96; | 14002 | cuerpo de script | Colores oficiales por fluido/producto RES-REC. |
| &#96;_is_resrec_gas_product&#96; | 14042 | cuerpo de script | Clasifica si el producto RES-REC corresponde a gas. |
| &#96;_resrec_unit_for_product&#96; | 14074 | cuerpo de script | Devuelve unidad según tipo de volumen seleccionado y producto. |
| &#96;_resrec_yaxis_title_for_volume&#96; | 14102 | cuerpo de script | Título de eje Y según el tipo de volumen seleccionado. |
| &#96;_build_resrec_stacked_bar_by_fluid&#96; | 14123 | cuerpo de script | Barras apiladas por Categoria Reservas y fluido/producto. |
| &#96;_build_resrec_waterfall_res_rec_by_fluid&#96; | 14321 | cuerpo de script | Gráfico 3: |
| &#96;_render_resrec_volume_charts&#96; | 14511 | cuerpo de script | Renderiza gráficos desplegables para RES-REC. |
| &#96;_resrec_total_general_unit&#96; | 14604 | cuerpo de script | Unidad del Total general. |
| &#96;_build_resrec_volume_summary&#96; | 14627 | cuerpo de script | Construye base agregada para tabla resumen RES-REC. |
| &#96;_render_resrec_volume_summary_html&#96; | 14850 | cuerpo de script | Renderiza tabla RES-REC estilo pivot. |
| &#96;_header_label_with_unit&#96; | 14883 | anidada en &#96;_render_resrec_volume_summary_html&#96; | Sin docstring; responsabilidad inferida del nombre: header label with unit. |
| &#96;_sum_by_product&#96; | 14894 | anidada en &#96;_render_resrec_volume_summary_html&#96; | Sin docstring; responsabilidad inferida del nombre: sum by product. |
| &#96;_norm_pa_key&#96; | 15472 | cuerpo de script | Normaliza llaves PA sin eliminar sufijos técnicos del nombre del pozo. |
| &#96;_load_pa_data&#96; | 15483 | cuerpo de script | Carga y normaliza 05-PA/DATOS PA.xlsx, hoja PA. |
| &#96;_prepare_pa_inventory_match&#96; | 15535 | cuerpo de script | Cruce vectorizado y cacheable: UMR+DBU, respaldo por DBU único. |
| &#96;_pa_category_column&#96; | 15601 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: pa category column. |
| &#96;_pa_category_color&#96; | 15608 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: pa category color. |
| &#96;_pa_add_well_lines&#96; | 15616 | cuerpo de script | Dibuja los pozos PA agrupando por categoría y fluido (pocas trazas). |
| &#96;_build_pa_map_figure&#96; | 15692 | cuerpo de script | Mapa Full Field categorizado, ramas completas y PA con borde resaltado. |
| &#96;_render_pa_map_legend&#96; | 15746 | cuerpo de script | Leyenda lateral compacta, coherente con los mapas del tablero. |
| &#96;_render_pa_summary_tables&#96; | 15801 | cuerpo de script | Tablas compactas de cobertura por categoría, área y estado PEM. |
| &#96;_render_pa_section&#96; | 15870 | cuerpo de script | Vista ejecutiva inicial de RESERVAS vs PA. |
| &#96;_get_pa_context_for_filtered_inventory&#96; | 16070 | cuerpo de script | Devuelve PA cruzado y limitado al universo de filtros generales. |

### PA y relación Reservas vs PA (22 funciones; 18 con docstring)

| Función | Línea | Alcance | Responsabilidad aparente |
|---|---:|---|---|
| &#96;_pa_selected_years_from_state&#96; | 16146 | cuerpo de script | Años PEM elegidos en la sección RESERVAS vs PA. None = todos. |
| &#96;_build_pa_universe&#96; | 16157 | cuerpo de script | Base única de PA: un registro por pozo. |
| &#96;_pa_series_color&#96; | 16231 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: pa series color. |
| &#96;_pa_sorted_series&#96; | 16242 | cuerpo de script | Mismo orden de importancia que la leyenda del mapa: Oil y luego Gas. |
| &#96;_pa_category_sort_key&#96; | 16247 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: pa category sort key. |
| &#96;_pa_legend_counts&#96; | 16253 | cuerpo de script | Conteo PA por fluido/categoría para la columna PA de la leyenda del mapa. |
| &#96;_dim_non_pa_traces&#96; | 16272 | cuerpo de script | Atenúa los pozos que no están en el PA, sin tocar KMZ ni localizador. |
| &#96;_build_pa_year_category_figure&#96; | 16289 | cuerpo de script | Barras apiladas por Año PEM, orden de categorías del mapa y valores chicos visibles. |
| &#96;_build_pa_area_coverage_figure&#96; | 16391 | cuerpo de script | Cobertura por Área: cantidad dentro de cada tramo y total al final. |
| &#96;_pa_is_reserve_category&#96; | 16469 | cuerpo de script | True si la categoría es de Reservas (Probadas, Probables o Posibles). |
| &#96;_pa_level_year_base&#96; | 16479 | cuerpo de script | Conteo base Nivel × Año × Categoría (pozos únicos). Cacheado. |
| &#96;_pa_level_year_table&#96; | 16497 | cuerpo de script | Tabla con subtotales por Nivel y total general. Cacheada. |
| &#96;_pa_level_year_excel&#96; | 16535 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: pa level year excel. |
| &#96;_pa_level_year_html&#96; | 16539 | cuerpo de script | Tabla HTML liviana (mucho más rápida que st.dataframe con estilos). |
| &#96;_build_pa_level_year_figure&#96; | 16575 | cuerpo de script | Barras horizontales apiladas: Nivel en el eje, un panel por Año PEM. |
| &#96;_render_pa_level_year_category&#96; | 16626 | cuerpo de script | Cantidad de pozos PA por Nivel, Año PEM y Categoría (pozos únicos). |
| &#96;_pa_no_category_counts&#96; | 16692 | cuerpo de script | Devuelve (pozos Sin categoría, de ellos sin cruce con inventario). |
| &#96;_render_pa_note&#96; | 16704 | cuerpo de script | Nota naranja compacta: solo aparece si hay pozos Sin categoría. |
| &#96;_render_pa_no_category_note&#96; | 16729 | cuerpo de script | Sin docstring; Renderiza pa no category note (inferido). |
| &#96;_build_pa_schedule_figure&#96; | 16734 | cuerpo de script | Calendario PEM mensual: cantidad dentro de cada tramo y total arriba. |
| &#96;_render_pa_inline_content&#96; | 16794 | cuerpo de script | Sección RESERVAS vs PA integrada debajo del Balance de Categorías. |
| &#96;_render_pa_inline_section&#96; | 17042 | cuerpo de script | Contenedor desplegable y cálculo bajo demanda de RESERVAS vs PA. |

### Fuentes, filtros globales y navegación (18 funciones; 12 con docstring)

| Función | Línea | Alcance | Responsabilidad aparente |
|---|---:|---|---|
| &#96;_render_context_subtitles_uniform&#96; | 17886 | cuerpo de script | Render unico para subtitulos de Mapeo, RES-REC y Tecnicos. |
| &#96;_normalize_reserve_resource_category&#96; | 17972 | cuerpo de script | Normaliza guiones, guiones bajos y prefijos visuales Oil/Gas. |
| &#96;_classification_source_column&#96; | 17987 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: classification source column. |
| &#96;_summary_unique_count&#96; | 17995 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: summary unique count. |
| &#96;_summary_table&#96; | 18010 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: summary table. |
| &#96;_render_summary_table&#96; | 18027 | cuerpo de script | Tabla HTML compacta y alineada con el estilo corporativo del tablero. |
| &#96;_render_summary_note&#96; | 18120 | cuerpo de script | Nota destacada y compatible con HTML en su contenido. |
| &#96;_summary_palette&#96; | 18150 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: summary palette. |
| &#96;_render_vertical_total_chart&#96; | 18154 | cuerpo de script | Gráfico vertical total. |
| &#96;_render_total_and_fluid_charts&#96; | 18374 | cuerpo de script | Muestra Total y, cuando corresponda, la discriminación Oil/Gas. |
| &#96;_render_vertical_fluid_charts&#96; | 18413 | cuerpo de script | Gráficos verticales debajo de la tabla, uno por fluido visible. |
| &#96;_render_table_then_charts&#96; | 18459 | cuerpo de script | Orden solicitado: primero tabla, luego gráficos verticales. |
| &#96;_render_classification_summary&#96; | 18482 | cuerpo de script | Resumen SEC o PRMS, sin mezclar marcos y con acumulados por pozos. |
| &#96;_format_subtitle_item&#96; | 18778 | cuerpo de script | Formatea etiquetas principales del subtítulo: |
| &#96;_label_value_html&#96; | 18789 | anidada en &#96;_format_subtitle_item&#96; | Sin docstring; responsabilidad inferida del nombre: label value html. |
| &#96;_exclude_ups_from_mapeo&#96; | 18832 | cuerpo de script | Excluye filas cuya Categoría Nueva activa sea UPS. |
| &#96;_render_mapeo_inventario_header&#96; | 18870 | cuerpo de script | Renderiza subtítulos y KPI basados en el inventario filtrado. |
| &#96;_preload_tecnicos_sources&#96; | 19059 | cuerpo de script | Sin docstring; Precarga tecnicos sources (inferido). |

### UI de Mapeo de Inventario y QA/QC (8 funciones; 3 con docstring)

| Función | Línea | Alcance | Responsabilidad aparente |
|---|---:|---|---|
| &#96;_get_categoria_nueva_col_for_qaqc&#96; | 21107 | bloque de script | Devuelve la columna de Categoría Nueva según el marco activo. |
| &#96;_join_unique_text&#96; | 21163 | bloque de script | Sin docstring; responsabilidad inferida del nombre: join unique text. |
| &#96;_tipo_inconsistencia&#96; | 21383 | bloque de script | Sin docstring; responsabilidad inferida del nombre: tipo inconsistencia. |
| &#96;_find_categoria_nueva_col&#96; | 21695 | bloque de script | Detecta la columna de Categoría Nueva aunque venga con nombres internos. |
| &#96;_series_or_default&#96; | 21801 | bloque de script | Sin docstring; responsabilidad inferida del nombre: series or default. |
| &#96;_resolve_gun_axis_mode&#96; | 22249 | bloque de script | Devuelve el eje horizontal efectivo para el Gun Barrel. |
| &#96;box_start&#96; | 23205 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: box start. |
| &#96;box_end&#96; | 23212 | cuerpo de script | Sin docstring; responsabilidad inferida del nombre: box end. |

### UI de EUR y Pozos Tipo (32 funciones; 4 con docstring)

| Función | Línea | Alcance | Responsabilidad aparente |
|---|---:|---|---|
| &#96;_eur_kpi_value_and_label&#96; | 23291 | bloque de script | Devuelve: |
| &#96;_get_eur_plot_column_and_title&#96; | 23661 | bloque de script | Sin docstring; Obtiene eur plot column and title (inferido). |
| &#96;_force_eur_colorbar_title&#96; | 23676 | bloque de script | Sin docstring; responsabilidad inferida del nombre: force eur colorbar title. |
| &#96;_apply_eur_map_title&#96; | 23692 | bloque de script | Agrega título claro al Mapa de EUR. |
| &#96;_build_eur_bubble_map_figure&#96; | 23719 | bloque de script | Sin docstring; Construye eur bubble map figure (inferido). |
| &#96;convert_units&#96; | 24256 | bloque de script | Sin docstring; responsabilidad inferida del nombre: convert units. |
| &#96;calc_stats&#96; | 24272 | bloque de script | Sin docstring; Calcula stats (inferido). |
| &#96;interpretar&#96; | 24291 | bloque de script | Sin docstring; responsabilidad inferida del nombre: interpretar. |
| &#96;plot_hist&#96; | 24336 | bloque de script | Sin docstring; responsabilidad inferida del nombre: plot hist. |
| &#96;label&#96; | 24357 | anidada en &#96;plot_hist&#96; | Sin docstring; responsabilidad inferida del nombre: label. |
| &#96;bloque_fluido&#96; | 24394 | bloque de script | Sin docstring; responsabilidad inferida del nombre: bloque fluido. |
| &#96;_force_gor_colorbar_title&#96; | 24833 | bloque de script | Sin docstring; responsabilidad inferida del nombre: force gor colorbar title. |
| &#96;_apply_gor_map_title&#96; | 24850 | bloque de script | Sin docstring; Aplica gor map title (inferido). |
| &#96;_build_gor_bubble_map_figure&#96; | 24881 | bloque de script | Sin docstring; Construye gor bubble map figure (inferido). |
| &#96;_norm_txt&#96; | 25628 | bloque de script | Sin docstring; Normaliza txt (inferido). |
| &#96;_norm_file&#96; | 25633 | bloque de script | Sin docstring; Normaliza file (inferido). |
| &#96;_join_unique&#96; | 25861 | bloque de script | Sin docstring; responsabilidad inferida del nombre: join unique. |
| &#96;_first_valid_numeric_mapa&#96; | 25877 | bloque de script | Sin docstring; responsabilidad inferida del nombre: first valid numeric mapa. |
| &#96;_norm_col_name_long_kpi&#96; | 26167 | bloque de script | Sin docstring; Normaliza col name long kpi (inferido). |
| &#96;_first_valid_numeric_long_kpi&#96; | 26178 | bloque de script | Sin docstring; responsabilidad inferida del nombre: first valid numeric long kpi. |
| &#96;_norm_col_name_local&#96; | 26458 | bloque de script | Sin docstring; Normaliza col name local (inferido). |
| &#96;_first_valid_numeric_local&#96; | 26469 | bloque de script | Sin docstring; responsabilidad inferida del nombre: first valid numeric local. |
| &#96;_weighted_mean_indicator&#96; | 27006 | bloque de script | Sin docstring; responsabilidad inferida del nombre: weighted mean indicator. |
| &#96;_get_t_for_qmax&#96; | 27081 | bloque de script | Sin docstring; Obtiene t for qmax (inferido). |
| &#96;_pt_curve_header_html&#96; | 27120 | bloque de script | Sin docstring; responsabilidad inferida del nombre: pt curve header html. |
| &#96;_info_icon&#96; | 27128 | anidada en &#96;_pt_curve_header_html&#96; | Sin docstring; responsabilidad inferida del nombre: info icon. |
| &#96;_build_pt_curve_fig&#96; | 27226 | bloque de script | Sin docstring; Construye pt curve fig (inferido). |
| &#96;_thin_curve_for_plot&#96; | 27295 | anidada en &#96;_build_pt_curve_fig&#96; | Reduce puntos solo para visualización. |
| &#96;_norm_txt_pt_eur&#96; | 28033 | bloque de script | Sin docstring; Normaliza txt pt eur (inferido). |
| &#96;_norm_file_pt_eur&#96; | 28039 | bloque de script | Sin docstring; Normaliza file pt eur (inferido). |
| &#96;_build_mapa_eur_poti_df&#96; | 28069 | bloque de script | Sin docstring; Construye mapa eur poti df (inferido). |
| &#96;_render_single_mapa_eur_poti&#96; | 28240 | bloque de script | Renderiza un mapa EUR PoTi para una columna específica. |

### UI inline de Volúmenes RES-REC (0 funciones; 0 con docstring)

Sin definiciones de función en este rango; el renderizado es inline.

### UI inline de Volúmenes Técnicos (0 funciones; 0 con docstring)

Sin definiciones de función en este rango; el renderizado es inline.

### Diagnóstico de performance (0 funciones; 0 con docstring)

Sin definiciones de función en este rango; el renderizado es inline.


## 6. Variables, configuración, cachés y estado

### 6.1 Asignaciones de alcance de script

El AST encontró 910 nombres distintos asignados fuera de funciones. De ellos, 72 están escritos completamente en mayúsculas y 10 comienzan con `_`; `_DATA_ROOT_OVERRIDE` pertenece a ambos grupos. Los restantes 829 son principalmente nombres temporales de preparación de datos, resultados intermedios y valores consumidos por la UI inline. No se listan uno por uno porque no constituyen por sí mismos un contrato de configuración persistente; se resume su distribución por zona en el apéndice.

Las mayúsculas son una convención de nombre, no garantía de inmutabilidad: algunos valores se asignan dentro de bloques de UI. Las rutas principales y el entorno ya se resuelven mediante `AppSettings`, pero siguen existiendo constantes de negocio, paletas, factores y nombres de fuentes en el script.

| Grupo inferido | Nombre | Primera asignación |
|---|---|---:|
| Clasificación y presentación | &#96;PRIMARY_COLOR&#96; | 78 |
| Constantes/valores de sección | &#96;PRIMARY_DARK&#96; | 79 |
| Constantes/valores de sección | &#96;PRIMARY_BG&#96; | 80 |
| Clasificación y presentación | &#96;PRIMARY_BORDER&#96; | 81 |
| Conversiones, tolerancias y umbrales | &#96;COORD_ALERT_RATIO&#96; | 82 |
| Configuración y rutas de ejecución | &#96;SETTINGS&#96; | 86 |
| Configuración y rutas de ejecución | &#96;APP_DIR&#96; | 87 |
| Configuración y rutas de ejecución | &#96;CACHE_DIR&#96; | 88 |
| Configuración y rutas de ejecución | &#96;_DATA_ROOT_OVERRIDE&#96; | 94 |
| Configuración y rutas de ejecución | &#96;DATA_DIR&#96; | 95 |
| Fuentes, rutas y archivos | &#96;PIVOT_FOLDER&#96; | 101 |
| Fuentes, rutas y archivos | &#96;INVENTORY_FOLDER&#96; | 102 |
| Fuentes, rutas y archivos | &#96;AGRUPA_POZOS_FOLDER&#96; | 103 |
| Fuentes, rutas y archivos | &#96;RESREC_FOLDER&#96; | 104 |
| Fuentes, rutas y archivos | &#96;KMZ_FOLDER&#96; | 105 |
| Fuentes, rutas y archivos | &#96;INVENTORY_HISTORY_FOLDER&#96; | 112 |
| Fuentes, rutas y archivos | &#96;AGRUPA_HISTORY_FOLDER&#96; | 113 |
| Fuentes, rutas y archivos | &#96;RESREC_HISTORY_FOLDER&#96; | 114 |
| Fuentes, rutas y archivos | &#96;GOR_POTI_DEFAULT&#96; | 164 |
| Fuentes, rutas y archivos | &#96;HUB_ADR_DEFAULT&#96; | 165 |
| Fuentes, rutas y archivos | &#96;AGRUPA_POZOS_SHEET_NAME&#96; | 167 |
| Fuentes, rutas y archivos | &#96;KMZ_FILENAME&#96; | 174 |
| Fuentes, rutas y archivos | &#96;FLUIDOS_KMZ_FILENAME&#96; | 175 |
| Fuentes, rutas y archivos | &#96;AREA_KMZ_DEFAULT&#96; | 177 |
| Fuentes, rutas y archivos | &#96;FLUIDOS_KMZ_DEFAULT&#96; | 178 |
| Fuentes, rutas y archivos | &#96;RP_GS_ZONA_A_FILENAME&#96; | 185 |
| Fuentes, rutas y archivos | &#96;RP_GS_ZONA_B_FILENAME&#96; | 186 |
| Fuentes, rutas y archivos | &#96;RP_GS_ZONA_C_FILENAME&#96; | 187 |
| Fuentes, rutas y archivos | &#96;RP_GS_ZONA_A_DEFAULT&#96; | 189 |
| Fuentes, rutas y archivos | &#96;RP_GS_ZONA_B_DEFAULT&#96; | 190 |
| Fuentes, rutas y archivos | &#96;RP_GS_ZONA_C_DEFAULT&#96; | 191 |
| Fuentes, rutas y archivos | &#96;RP_OIL_COI_ZONA_A_FILENAME&#96; | 198 |
| Fuentes, rutas y archivos | &#96;RP_OIL_COI_ZONA_B_FILENAME&#96; | 202 |
| Fuentes, rutas y archivos | &#96;RP_OIL_COI_ZONA_C_FILENAME&#96; | 206 |
| Fuentes, rutas y archivos | &#96;RP_OIL_COI_ZONA_A_DEFAULT&#96; | 210 |
| Fuentes, rutas y archivos | &#96;RP_OIL_COI_ZONA_B_DEFAULT&#96; | 214 |
| Fuentes, rutas y archivos | &#96;RP_OIL_COI_ZONA_C_DEFAULT&#96; | 218 |
| Fuentes, rutas y archivos | &#96;RP_OIL_RESTO_ZONA_A_FILENAME&#96; | 227 |
| Fuentes, rutas y archivos | &#96;RP_OIL_RESTO_ZONA_B_FILENAME&#96; | 231 |
| Fuentes, rutas y archivos | &#96;RP_OIL_RESTO_ZONA_C_FILENAME&#96; | 235 |
| Fuentes, rutas y archivos | &#96;RP_OIL_RESTO_ZONA_A_DEFAULT&#96; | 239 |
| Fuentes, rutas y archivos | &#96;RP_OIL_RESTO_ZONA_B_DEFAULT&#96; | 243 |
| Fuentes, rutas y archivos | &#96;RP_OIL_RESTO_ZONA_C_DEFAULT&#96; | 247 |
| Fuentes, rutas y archivos | &#96;HUB_ADR_FILENAME&#96; | 251 |
| Fuentes, rutas y archivos | &#96;HUB_ADR_SHEET_NAME&#96; | 252 |
| Constantes/valores de sección | &#96;FILTER_KEYS&#96; | 2944 |
| Clasificación y presentación | &#96;COLUMN_BY_KEY&#96; | 2964 |
| Clasificación y presentación | &#96;PALETTE_OPTIONS&#96; | 7476 |
| Reglas y formatos de dominio | &#96;TECNICOS_FLUID_COLUMNS&#96; | 10607 |
| Reglas y formatos de dominio | &#96;TECNICOS_LIQUID_FLUIDS&#96; | 10636 |
| Reglas y formatos de dominio | &#96;TECNICOS_GAS_FLUIDS&#96; | 10643 |
| Reglas y formatos de dominio | &#96;TECNICOS_KM3_TO_KBBL&#96; | 10648 |
| Reglas y formatos de dominio | &#96;TECNICOS_MM3_TO_MMSCF&#96; | 10649 |
| Reglas y formatos de dominio | &#96;TECNICOS_MM3_TO_KBOE&#96; | 10650 |
| Clasificación y presentación | &#96;TECNICOS_PROFILE_COLORS&#96; | 11351 |
| Fuentes, rutas y archivos | &#96;RESREC_SHEET_NAME&#96; | 12430 |
| Clasificación y presentación | &#96;RESREC_UMR_COL_CANDIDATES&#96; | 12432 |
| Clasificación y presentación | &#96;RESREC_VOLUME_COLUMN_CANDIDATES&#96; | 13144 |
| Clasificación y presentación | &#96;RESREC_PRODUCT_COL_CANDIDATES&#96; | 13177 |
| Clasificación y presentación | &#96;RESREC_CATEGORY_COL_CANDIDATES&#96; | 13200 |
| Clasificación y presentación | &#96;RESREC_PRODUCT_ORDER&#96; | 13229 |
| Clasificación y presentación | &#96;RESREC_RESREC_ORDER&#96; | 13242 |
| Conversiones, tolerancias y umbrales | &#96;RESREC_ZERO_TOL&#96; | 13823 |
| Fuentes, rutas y archivos | &#96;ACTIVE_INVENTORY_FOLDER&#96; | 15382 |
| Fuentes, rutas y archivos | &#96;ACTIVE_AGRUPA_POZOS_FOLDER&#96; | 15383 |
| Fuentes, rutas y archivos | &#96;ACTIVE_RESREC_FOLDER&#96; | 15384 |
| Clasificación y presentación | &#96;PA_NO_CATEGORY_COLOR&#96; | 15605 |
| Conversiones, tolerancias y umbrales | &#96;PA_SMALL_SEGMENT_RATIO&#96; | 16143 |
| Reglas y formatos de dominio | &#96;PA_RESERVE_CATEGORIES&#96; | 16460 |
| Conversiones, tolerancias y umbrales | &#96;FACTOR_M3_A_BBL_KPI&#96; | 23289 |
| Conversiones, tolerancias y umbrales | &#96;FACTOR_M3_A_BBL&#96; | 23608 |
| Conversiones, tolerancias y umbrales | &#96;FACTOR_M_A_FT&#96; | 26157 |

Nombres privados de alcance de script (algunos solo viven durante el rerun):

| Nombre | Primera asignación |
|---|---:|
| &#96;_DATA_ROOT_OVERRIDE&#96; | 94 |
| &#96;_hub_stat&#96; | 17208 |
| &#96;_hub_sig&#96; | 17209 |
| &#96;_view_hub_cache&#96; | 17212 |
| &#96;_view_hub_key&#96; | 17213 |
| &#96;_view_hub_entry&#96; | 17214 |
| &#96;_view_df_base&#96; | 17218 |
| &#96;_pa_info_map&#96; | 19895 |
| &#96;_pa_rows_map&#96; | 19895 |
| &#96;_pa_stats_map&#96; | 19895 |

Nombres ordinarios de flujo (no listados individualmente):

| Zona de primera asignación | Nombres distintos | Ejemplos |
|---|---:|---|
| Base compartida: configuración, carga, cachés, filtros y helpers | 2 | &#96;logger&#96;, &#96;app_styles&#96; |
| Preparación de Volúmenes RES-REC | 27 | &#96;perf&#96;, &#96;advanced_versions&#96;, &#96;active_inventory_folder&#96;, &#96;active_agrupa_folder&#96;, &#96;active_resrec_folder&#96;, &#96;source_metadata&#96; |
| PA y relación Reservas vs PA | 6 | &#96;main_section&#96;, &#96;navigation_lock_script&#96;, &#96;previous_main_section&#96;, &#96;main_section_changed&#96;, &#96;main_section_loading_placeholder&#96;, &#96;loading_label&#96; |
| Fuentes, filtros globales y navegación | 102 | &#96;excel_path&#96;, &#96;gor_poti_default_path&#96;, &#96;hub_adr_default_path&#96;, &#96;t0&#96;, &#96;polygon_df&#96;, &#96;wells_df&#96; |
| UI de Mapeo de Inventario y QA/QC | 285 | &#96;tab_mapeo_datos&#96;, &#96;tab_mapeo_eur&#96;, &#96;tab_mapeo_gun&#96;, &#96;tab_mapeo_mapa&#96;, &#96;t0_tab_mapa&#96;, &#96;t0_map&#96; |
| UI de EUR y Pozos Tipo | 287 | &#96;eur_candidates&#96;, &#96;eur_unit_system_kpi&#96;, &#96;eur_view_mode_kpi&#96;, &#96;eur_display_to_col_kpi&#96;, &#96;eur_single_display_kpi&#96;, &#96;eur_single_col_kpi&#96; |
| UI inline de Volúmenes RES-REC | 43 | &#96;marco_resrec_activo&#96;, &#96;resrec_folder&#96;, &#96;resrec_sig&#96;, &#96;t0_resrec_load&#96;, &#96;df_resrec_all&#96;, &#96;diag_resrec_df&#96; |
| UI inline de Volúmenes Técnicos | 77 | &#96;t0_tecnicos_section&#96;, &#96;marco_tecnicos_activo&#96;, &#96;tecnicos_folder&#96;, &#96;tecnicos_sig&#96;, &#96;t0_tecnicos_load&#96;, &#96;df_tecnicos_all&#96; |

### 6.2 Cachés de Streamlit

Se identificaron las funciones decoradas con `st.cache_data`. No se detectó `st.cache_resource` en `app.py`. Esto es distinto de los archivos `.pkl` y de los diccionarios/cachés guardados en `st.session_state`.

| Decorador desde línea | Función | Definición | Configuración |
|---:|---|---:|---|
| 262 | &#96;_cached_load_inventory_data&#96; | 263 | &#96;st.cache_data(show_spinner=False)&#96; |
| 266 | &#96;_cached_load_gor_poti_data&#96; | 267 | &#96;st.cache_data(show_spinner=False)&#96; |
| 578 | &#96;_cached_load_hub_adr_data&#96; | 579 | &#96;st.cache_data(show_spinner=False)&#96; |
| 862 | &#96;_cached_load_pozos_tipo_data&#96; | 863 | &#96;st.cache_data(show_spinner=False)&#96; |
| 8063 | &#96;_load_area_polygons_from_kmz_path&#96; | 8064 | &#96;st.cache_data(show_spinner=False)&#96; |
| 8483 | &#96;_identify_adr_labels_spatially&#96; | 8484 | &#96;st.cache_data(show_spinner=False)&#96; |
| 10322 | &#96;_cached_load_tecnicos_database&#96; | 10323 | &#96;st.cache_data(show_spinner=False)&#96; |
| 12793 | &#96;_cached_load_resrec_database&#96; | 12794 | &#96;st.cache_data(show_spinner=False)&#96; |
| 15482 | &#96;_load_pa_data&#96; | 15483 | &#96;st.cache_data(show_spinner=False)&#96; |
| 16478 | &#96;_pa_level_year_base&#96; | 16479 | &#96;st.cache_data(show_spinner=False, max_entries=24)&#96; |
| 16496 | &#96;_pa_level_year_table&#96; | 16497 | &#96;st.cache_data(show_spinner=False, max_entries=24)&#96; |
| 16534 | &#96;_pa_level_year_excel&#96; | 16535 | &#96;st.cache_data(show_spinner=False, max_entries=12)&#96; |

### 6.3 Claves de `st.session_state` y widgets

El inventario estático incluye claves literales accedidas en `st.session_state` y claves literales `key=` de widgets. Una misma clave puede estar en ambos grupos; las claves de widget son gestionadas por Streamlit aunque el script no las lea manualmente. El grupo funcional de cada clave se infiere de su nombre y uso visible, no es un contrato de negocio confirmado. Los accesos calculados en runtime se documentan aparte, porque no se pueden enumerar como una lista fija.

| Grupo | Clave | Primera referencia | Acceso explícito | Widget `key=` |
|---|---|---:|---|---:|
| Carga y cachés | &#96;_filter_mask_cache&#96; | 3210 | setdefault | — |
| Navegación | &#96;_last_main_section&#96; | 17080 | [], get | — |
| Fuentes y contexto | &#96;active_source_context&#96; | 15388 | [], get | — |
| Fuentes y contexto | &#96;active_source_metadata&#96; | 15385 | [], get | — |
| UI / otros | &#96;activity_label_mode&#96; | 3040 | setdefault | 17616 |
| UI / otros | &#96;activity_label_orientation&#96; | 3042 | setdefault | 17630 |
| UI / otros | &#96;activity_label_position&#96; | 3041 | setdefault | 17623 |
| Filtros y criterios globales | &#96;adr_sel&#96; | 4133 | get | 17295 |
| UI / otros | &#96;advanced_source_selection&#96; | 15331 | sin acceso explícito; gestionada por widget | 15331 |
| Filtros y criterios globales | &#96;anios_sel&#96; | 17668 | get | 17307 |
| Filtros y criterios globales | &#96;archivo_fuente_sel&#96; | 17680 | get | 17298 |
| Mapeo / visualización | &#96;area_polygons_line_width&#96; | 2999 | get, setdefault | 17540 |
| Mapeo / visualización | &#96;area_polygons_max_points&#96; | 3031 | get, setdefault | 17530 |
| Mapeo / visualización | &#96;area_polygons_target_epsg&#96; | 3032 | get, setdefault | 17558 |
| Filtros y criterios globales | &#96;areas_sel&#96; | 12083 | get | 17296 |
| UI / otros | &#96;btn_calcular_qaqc_detallado&#96; | 20684 | sin acceso explícito; gestionada por widget | 20684 |
| Mapeo / visualización | &#96;btn_clear_kmz_only&#96; | 17354 | sin acceso explícito; gestionada por widget | 17354 |
| UI / otros | &#96;btn_desactivar_qaqc_detallado&#96; | 20693 | sin acceso explícito; gestionada por widget | 20693 |
| UI / otros | &#96;btn_reload_inventory_only&#96; | 17317 | sin acceso explícito; gestionada por widget | 17317 |
| UI / otros | &#96;btn_reload_pozos_tipo_only&#96; | 17324 | sin acceso explícito; gestionada por widget | 17324 |
| UI / otros | &#96;btn_reload_resrec_only&#96; | 17331 | sin acceso explícito; gestionada por widget | 17331 |
| UI / otros | &#96;btn_reload_tecnicos_only&#96; | 17338 | sin acceso explícito; gestionada por widget | 17338 |
| UI / otros | &#96;btn_update_visuals_only&#96; | 17347 | sin acceso explícito; gestionada por widget | 17347 |
| Mapeo / visualización | &#96;calcular_analisis_eur_fluido&#96; | 24221 | sin acceso explícito; gestionada por widget | 24221 |
| UI / otros | &#96;calcular_analisis_gor_poti&#96; | 25497 | sin acceso explícito; gestionada por widget | 25497 |
| Mapeo / visualización | &#96;calcular_gun_barrel&#96; | 3064 | get, setdefault | 22007 |
| QA/QC | &#96;calcular_qaqc_detallado&#96; | 3060 | [], get, setdefault | — |
| UI / otros | &#96;calculate_category_balance&#96; | 5913 | sin acceso explícito; gestionada por widget | 5913 |
| UI / otros | &#96;calculate_pa_inline&#96; | 16800 | sin acceso explícito; gestionada por widget | 16800 |
| Filtros y criterios globales | &#96;cambio_sel&#96; | 17670 | get | 17309 |
| Filtros y criterios globales | &#96;categorias_sel&#96; | 17665 | get | 17304 |
| UI / otros | &#96;category_balance_target&#96; | 5947 | [], get | 5952 |
| Filtros y criterios globales | &#96;category_mode_ui&#96; | 4060 | get | — |
| Filtros y criterios globales | &#96;clasificacion_mode_ui&#96; | 4063 | get | — |
| Mapeo / visualización | &#96;clear_map_well_locator&#96; | 19215 | sin acceso explícito; gestionada por widget | 19215 |
| Filtros y criterios globales | &#96;color_mode_ui&#96; | 4061 | get | — |
| Carga y cachés | &#96;datos_download_bytes_cache&#96; | 1658 | setdefault | — |
| UI / otros | &#96;datos_preparar_descargas&#96; | 23088 | sin acceso explícito; gestionada por widget | 23088 |
| UI / otros | &#96;datos_ver_tabla_completa&#96; | 3048 | get, setdefault | 22960 |
| UI / otros | &#96;download_datos_excel&#96; | 23186 | sin acceso explícito; gestionada por widget | 23186 |
| UI / otros | &#96;download_datos_txt_tabulado&#96; | 23167 | sin acceso explícito; gestionada por widget | 23167 |
| Mapeo / visualización | &#96;download_mapa_eur_poti&#96; | 28784 | sin acceso explícito; gestionada por widget | 28784 |
| UI / otros | &#96;download_pa_level_year&#96; | 16680 | sin acceso explícito; gestionada por widget | 16680 |
| UI / otros | &#96;download_resrec_xlsx&#96; | 29279 | sin acceso explícito; gestionada por widget | 29279 |
| UI / otros | &#96;download_tecnicos_txt&#96; | 30101 | sin acceso explícito; gestionada por widget | 30101 |
| UI / otros | &#96;download_tecnicos_xlsx&#96; | 30120 | sin acceso explícito; gestionada por widget | 30120 |
| Carga y cachés | &#96;eur_map_payload_cache&#96; | 1064 | pop, setdefault | — |
| Mapeo / visualización | &#96;eur_map_style&#96; | 23590 | sin acceso explícito; gestionada por widget | 23590 |
| Mapeo / visualización | &#96;eur_palette_name&#96; | 3052 | setdefault | 23576 |
| Mapeo / visualización | &#96;eur_scale_pos&#96; | 3053 | setdefault | 23583 |
| Mapeo / visualización | &#96;eur_single_var&#96; | 3054 | [], get, setdefault | — |
| Mapeo / visualización | &#96;eur_single_var_display&#96; | 23273 | get | — |
| Mapeo / visualización | &#96;eur_view_mode&#96; | 3051 | get, setdefault | — |
| Fuentes y contexto | &#96;excel_path&#96; | 15394 | [], get, setdefault | — |
| Carga y cachés | &#96;filtered_df_cache&#96; | 4116 | setdefault | — |
| Filtros y criterios globales | &#96;fluidos_sel&#96; | 17677 | get | 17297 |
| Fuentes y contexto | &#96;force_inventory_reload&#96; | 161 | [], get | — |
| Mapeo / visualización | &#96;gor_map_style&#96; | 24812 | sin acceso explícito; gestionada por widget | 24812 |
| UI / otros | &#96;gor_palette_name_gor&#96; | 24797 | sin acceso explícito; gestionada por widget | 24797 |
| Pozos Tipo | &#96;gor_poti_info&#96; | 17776 | [], get | — |
| Pozos Tipo | &#96;gor_poti_path&#96; | 17156 | [], get | — |
| UI / otros | &#96;gor_scale_pos&#96; | 24805 | sin acceso explícito; gestionada por widget | 24805 |
| Mapeo / visualización | &#96;gun_axis_mode&#96; | 22067 | sin acceso explícito; gestionada por widget | 22067 |
| Mapeo / visualización | &#96;gun_clear_selection_near_map&#96; | 22878 | sin acceso explícito; gestionada por widget | 22878 |
| Mapeo / visualización | &#96;gun_guide_mode&#96; | 22060 | sin acceso explícito; gestionada por widget | 22060 |
| Mapeo / visualización | &#96;gun_interactive_selected_wells&#96; | 22101 | [], get, in | — |
| Mapeo / visualización | &#96;gun_map_reset_id&#96; | 22104 | [], get, in | — |
| Mapeo / visualización | &#96;gun_selected_label_mode&#96; | 22053 | sin acceso explícito; gestionada por widget | 22053 |
| Mapeo / visualización | &#96;gun_selection_tolerance&#96; | 22082 | sin acceso explícito; gestionada por widget | 22082 |
| Mapeo / visualización | &#96;gun_selection_x_value&#96; | 22152 | sin acceso explícito; gestionada por widget | 22152 |
| Mapeo / visualización | &#96;gun_selection_y_value&#96; | 22187 | sin acceso explícito; gestionada por widget | 22187 |
| Mapeo / visualización | &#96;gun_show_point_values&#96; | 22409 | sin acceso explícito; gestionada por widget | 22409 |
| UI / otros | &#96;hub_adr_info&#96; | 17229 | [] | — |
| UI / otros | &#96;hub_adr_path&#96; | 17155 | [], get | — |
| Filtros y criterios globales | &#96;hub_sel&#96; | 17715 | get | 17293 |
| Filtros y criterios globales | &#96;label_mode_ui&#96; | 4062 | get | — |
| UI / otros | &#96;last_filter_action&#96; | 3195 | [], pop | — |
| Mapeo / visualización | &#96;legend_table_mode&#96; | 3035 | [], get, setdefault | 17417 |
| UI / otros | &#96;load_pa_analysis&#96; | 15873 | sin acceso explícito; gestionada por widget | 15873 |
| Carga y cachés | &#96;loaded_inventory_cache_file&#96; | 1219 | [] | — |
| Carga y cachés | &#96;loaded_inventory_cache_mode&#96; | 1218 | [] | — |
| Carga y cachés | &#96;loaded_inventory_path&#96; | 1187 | [], get | — |
| Carga y cachés | &#96;loaded_inventory_timestamp&#96; | 1217 | [] | — |
| Carga y cachés | &#96;loaded_polygon_df&#96; | 1193 | [], in | — |
| Carga y cachés | &#96;loaded_pozos_tipo_cache_file&#96; | 1264 | [] | — |
| Carga y cachés | &#96;loaded_pozos_tipo_cache_mode&#96; | 1261 | [] | — |
| Carga y cachés | &#96;loaded_pozos_tipo_df&#96; | 1235 | [], in | — |
| Carga y cachés | &#96;loaded_pozos_tipo_path&#96; | 1230 | [], get | — |
| Carga y cachés | &#96;loaded_pozos_tipo_timestamp&#96; | 1258 | [], get | — |
| Carga y cachés | &#96;loaded_wells_df&#96; | 1192 | [], in | — |
| Navegación | &#96;main_sections&#96; | 17058 | sin acceso explícito; gestionada por widget | 17058 |
| Mapeo / visualización | &#96;map_geometry_mode&#96; | 3043 | get, setdefault | 17429 |
| Mapeo / visualización | &#96;map_group_label_highlight&#96; | 3037 | get, setdefault | 17607 |
| Mapeo / visualización | &#96;map_group_label_mode&#96; | 3036 | get, setdefault | 17574 |
| Mapeo / visualización | &#96;map_group_label_offset&#96; | 3039 | get, setdefault | 17597 |
| Mapeo / visualización | &#96;map_group_label_position&#96; | 3038 | get, setdefault | 17580 |
| Mapeo / visualización | &#96;map_label_orientation&#96; | 3044 | get, setdefault | 17381 |
| Mapeo / visualización | &#96;map_label_position&#96; | 3045 | get, setdefault | 17387 |
| Mapeo / visualización | &#96;map_well_locator&#96; | 19175 | in, pop | — |
| Mapeo / visualización | &#96;map_well_locator_pads&#96; | 9165 | [], get | 19200 |
| Mapeo / visualización | &#96;map_well_locator_wells&#96; | 9164 | [], get | 19192 |
| Mapeo / visualización | &#96;map_well_locator_zoom&#96; | 9166 | [], get | 19210 |
| Carga y cachés | &#96;mapeo_activity_fig_cache&#96; | 3742 | setdefault | — |
| Carga y cachés | &#96;mapeo_map_fig_cache&#96; | 1059 | pop, setdefault | — |
| Filtros y criterios globales | &#96;niveles_sel&#96; | 17664 | get | 17302 |
| PA / Reservas vs PA | &#96;pa_areas&#96; | 15933 | sin acceso explícito; gestionada por widget | 15933 |
| PA / Reservas vs PA | &#96;pa_dim_non_pa&#96; | 16838 | get | 16836 |
| PA / Reservas vs PA | &#96;pa_inline_years&#96; | 16148 | get | 16821 |
| PA / Reservas vs PA | &#96;pa_level_year_enabled&#96; | 16628 | sin acceso explícito; gestionada por widget | 16628 |
| PA / Reservas vs PA | &#96;pa_level_year_fluid&#96; | 16652 | sin acceso explícito; gestionada por widget | 16652 |
| PA / Reservas vs PA | &#96;pa_level_year_layout&#96; | 16656 | sin acceso explícito; gestionada por widget | 16656 |
| PA / Reservas vs PA | &#96;pa_level_year_show&#96; | 16654 | sin acceso explícito; gestionada por widget | 16654 |
| PA / Reservas vs PA | &#96;pa_map_mode&#96; | 15982 | sin acceso explícito; gestionada por widget | 15982 |
| PA / Reservas vs PA | &#96;pa_marco&#96; | 15927 | sin acceso explícito; gestionada por widget | 15927 |
| PA / Reservas vs PA | &#96;pa_show_areas_kmz&#96; | 15988 | sin acceso explícito; gestionada por widget | 15988 |
| PA / Reservas vs PA | &#96;pa_show_fluids_kmz&#96; | 15989 | sin acceso explícito; gestionada por widget | 15989 |
| PA / Reservas vs PA | &#96;pa_show_labels&#96; | 15987 | sin acceso explícito; gestionada por widget | 15987 |
| PA / Reservas vs PA | &#96;pa_years&#96; | 15930 | sin acceso explícito; gestionada por widget | 15930 |
| PA / Reservas vs PA | &#96;pads_sel&#96; | 17666 | get | 17305 |
| Pozos Tipo | &#96;poti_sel&#96; | 4134 | get | 17303 |
| Filtros y criterios globales | &#96;pozos_sel&#96; | 17667 | get | 17306 |
| Pozos Tipo | &#96;pt_escenario&#96; | 25702 | get | — |
| Pozos Tipo | &#96;pt_eur_kmz_warnings&#96; | 1074 | [], get, pop | — |
| Carga y cachés | &#96;pt_eur_poti_df_cache&#96; | 28046 | setdefault | — |
| Carga y cachés | &#96;pt_eur_poti_fig_cache&#96; | 1069 | pop, setdefault | — |
| Pozos Tipo | &#96;pt_eur_poti_map_style&#96; | 27988 | sin acceso explícito; gestionada por widget | 27988 |
| Pozos Tipo | &#96;pt_eur_poti_palette&#96; | 27972 | sin acceso explícito; gestionada por widget | 27972 |
| Pozos Tipo | &#96;pt_eur_poti_scale_position&#96; | 27980 | sin acceso explícito; gestionada por widget | 27980 |
| Pozos Tipo | &#96;pt_eur_poti_view_mode&#96; | 27948 | get | — |
| Carga y cachés | &#96;pt_fig_cache&#96; | 2027 | [], get, in, setdefault | — |
| Carga y cachés | &#96;pt_fig_cache_context_key&#96; | 2026 | [], get | — |
| Carga y cachés | &#96;pt_fig_cache_loaded_from_disk&#96; | 2043 | [] | — |
| Carga y cachés | &#96;pt_internal_cache&#96; | 1289 | setdefault | — |
| Pozos Tipo | &#96;pt_modo_rapido_curvas&#96; | 25710 | get | 27660 |
| Pozos Tipo | &#96;pt_mostrar_detalle_mensual&#96; | 27688 | sin acceso explícito; gestionada por widget | 27688 |
| Pozos Tipo | &#96;pt_mostrar_diagnostico_filtros&#96; | 26365 | sin acceso explícito; gestionada por widget | 26365 |
| Carga y cachés | &#96;pt_payload_cache&#96; | 4021 | setdefault | — |
| Pozos Tipo | &#96;pt_sistema_unidades&#96; | 25693 | get | — |
| Pozos Tipo | &#96;pt_usar_solo_curvas_filtradas&#96; | 25771 | setdefault | 25773 |
| QA/QC | &#96;qaqc_detallado_calculado&#96; | 3061 | [], setdefault | — |
| QA/QC | &#96;qaqc_detallado_info&#96; | 3062 | [], get, setdefault | — |
| QA/QC | &#96;qaqc_resaltar_mapa&#96; | 3057 | get, setdefault | 17638 |
| QA/QC | &#96;qaqc_solo_mapa&#96; | 3058 | get, setdefault | 17639 |
| QA/QC | &#96;qaqc_tipos_mapa&#96; | 3059 | [], get, setdefault | 17654 |
| Mapeo / visualización | &#96;render_pa_map&#96; | 15995 | sin acceso explícito; gestionada por widget | 15995 |
| Filtros y criterios globales | &#96;resaltar_cambios&#96; | 2990 | [], get, setdefault | 17312 |
| RES-REC | &#96;resrec_archivo_sel_single&#96; | 29227 | sin acceso explícito; gestionada por widget | 29227 |
| RES-REC | &#96;resrec_gross_scope_filter&#96; | 28949 | sin acceso explícito; gestionada por widget | 28949 |
| RES-REC | &#96;resrec_gross_volume_type_radio&#96; | 28969 | sin acceso explícito; gestionada por widget | 28969 |
| RES-REC | &#96;resrec_mostrar_graficos_gross&#96; | 29046 | sin acceso explícito; gestionada por widget | 29046 |
| RES-REC | &#96;resrec_mostrar_graficos_net&#96; | 29166 | sin acceso explícito; gestionada por widget | 29166 |
| RES-REC | &#96;resrec_net_scope_filter&#96; | 29069 | sin acceso explícito; gestionada por widget | 29069 |
| RES-REC | &#96;resrec_net_volume_type_radio&#96; | 29089 | sin acceso explícito; gestionada por widget | 29089 |
| RES-REC | &#96;resrec_show_base_table&#96; | 29186 | sin acceso explícito; gestionada por widget | 29186 |
| QA/QC | &#96;resumen_cambios_mostrar_tabla_completa&#96; | 20473 | sin acceso explícito; gestionada por widget | 20473 |
| QA/QC | &#96;resumen_cambios_preparar_descargas&#96; | 20542 | sin acceso explícito; gestionada por widget | 20542 |
| Mapeo / visualización | &#96;show_area_polygons_kmz&#96; | 2994 | get, setdefault | 17447 |
| UI / otros | &#96;show_classification_summary&#96; | 20284 | sin acceso explícito; gestionada por widget | 20284 |
| Mapeo / visualización | &#96;show_fluidos_polygons_kmz&#96; | 2996 | get, setdefault | 17463 |
| UI / otros | &#96;show_neighbor_adr_names&#96; | 2995 | get, setdefault | 17452 |
| Mapeo / visualización | &#96;show_pa_on_main_map&#96; | 16831 | get | 16829 |
| Mapeo / visualización | &#96;show_rp_gs_zona_a_kmz&#96; | 3002 | get, setdefault | 17470 |
| Mapeo / visualización | &#96;show_rp_gs_zona_b_kmz&#96; | 3003 | get, setdefault | 17476 |
| Mapeo / visualización | &#96;show_rp_gs_zona_c_kmz&#96; | 3004 | get, setdefault | 17482 |
| Mapeo / visualización | &#96;show_rp_oil_coi_zona_a_kmz&#96; | 3007 | get, setdefault | 17490 |
| Mapeo / visualización | &#96;show_rp_oil_coi_zona_b_kmz&#96; | 3008 | get, setdefault | 17496 |
| Mapeo / visualización | &#96;show_rp_oil_coi_zona_c_kmz&#96; | 3012 | get, setdefault | 17502 |
| Mapeo / visualización | &#96;show_rp_oil_resto_zona_a_kmz&#96; | 3018 | get, setdefault | 17511 |
| Mapeo / visualización | &#96;show_rp_oil_resto_zona_b_kmz&#96; | 3022 | get, setdefault | 17517 |
| Mapeo / visualización | &#96;show_rp_oil_resto_zona_c_kmz&#96; | 3026 | get, setdefault | 17523 |
| Mapeo / visualización | &#96;show_side_legend&#96; | 2991 | setdefault | 17409 |
| Filtros y criterios globales | &#96;solo_con_cambio&#96; | 1635 | [], get, setdefault | 17311 |
| Fuentes y contexto | &#96;source_mode_inventory&#96; | 17128 | [] | — |
| Volúmenes Técnicos | &#96;tecnicos_aplicar_rango_fechas&#96; | 29643 | sin acceso explícito; gestionada por widget | 29643 |
| Volúmenes Técnicos | &#96;tecnicos_applied_date_context_key&#96; | 11230 | [], get | — |
| Volúmenes Técnicos | &#96;tecnicos_applied_fin_mes&#96; | 11226 | [], get | — |
| Volúmenes Técnicos | &#96;tecnicos_applied_inicio_mes&#96; | 11222 | [], get | — |
| Carga y cachés | &#96;tecnicos_canonical_cache&#96; | 10733 | setdefault | — |
| Volúmenes Técnicos | &#96;tecnicos_cat_actual_sel&#96; | 29498 | [], get | 29580 |
| Carga y cachés | &#96;tecnicos_database_session_cache&#96; | 10502 | setdefault | — |
| Volúmenes Técnicos | &#96;tecnicos_documento_sel&#96; | 29491 | [], get | 29572 |
| Carga y cachés | &#96;tecnicos_download_cache&#96; | 12367 | setdefault | — |
| Volúmenes Técnicos | &#96;tecnicos_fin_mes&#96; | 11218 | [], get | 29636 |
| Volúmenes Técnicos | &#96;tecnicos_horizonte_radio&#96; | 29396 | get | 29433 |
| Volúmenes Técnicos | &#96;tecnicos_inicio_mes&#96; | 11214 | [], get | 29628 |
| Volúmenes Técnicos | &#96;tecnicos_month_context_key&#96; | 11205 | [], get | — |
| Carga y cachés | &#96;tecnicos_preloaded_sources&#96; | 19060 | get, setdefault | — |
| Carga y cachés | &#96;tecnicos_profile_cache&#96; | 11427 | setdefault | — |
| Volúmenes Técnicos | &#96;tecnicos_profile_rate_mode&#96; | 29849 | sin acceso explícito; gestionada por widget | 29849 |
| Volúmenes Técnicos | &#96;tecnicos_show_associated_liquids&#96; | 29840 | sin acceso explícito; gestionada por widget | 29840 |
| Volúmenes Técnicos | &#96;tecnicos_show_full_data&#96; | 30062 | sin acceso explícito; gestionada por widget | 30062 |
| Volúmenes Técnicos | &#96;tecnicos_show_main_profiles&#96; | 29834 | sin acceso explícito; gestionada por widget | 29834 |
| Volúmenes Técnicos | &#96;tecnicos_show_post_fc_profiles&#96; | 29970 | sin acceso explícito; gestionada por widget | 29970 |
| Volúmenes Técnicos | &#96;tecnicos_sistema_unidades_radio&#96; | 29391 | get | 29421 |
| Carga y cachés | &#96;tecnicos_sources_warmed&#96; | 19104 | [], get | — |
| Volúmenes Técnicos | &#96;tecnicos_stack_profile_categories&#96; | 29858 | sin acceso explícito; gestionada por widget | 29858 |
| Carga y cachés | &#96;tecnicos_summary_cache&#96; | 11420 | setdefault | — |
| Carga y cachés | &#96;tecnicos_variant_cache&#96; | 10961 | setdefault | — |
| Filtros y criterios globales | &#96;tipo_area_sel&#96; | 17729 | get | 17294 |
| Filtros y criterios globales | &#96;tipo_inventario_sel&#96; | 17743 | get | 17299 |
| Filtros y criterios globales | &#96;trimestres_sel&#96; | 17683 | get | 17301 |
| QA/QC | &#96;txt_consistencia_pozos_resumen&#96; | 21595 | sin acceso explícito; gestionada por widget | 21595 |
| QA/QC | &#96;txt_coords_y_resumen&#96; | 20909 | sin acceso explícito; gestionada por widget | 20909 |
| UI / otros | &#96;txt_resumen_cambios&#96; | 20592 | sin acceso explícito; gestionada por widget | 20592 |
| QA/QC | &#96;txt_resumen_nulls&#96; | 21886 | sin acceso explícito; gestionada por widget | 21886 |
| UI / otros | &#96;txt_resumen_severidad_nulls&#96; | 21928 | sin acceso explícito; gestionada por widget | 21928 |
| Filtros y criterios globales | &#96;umr_id_sel&#96; | 17701 | get | 17300 |
| Filtros y criterios globales | &#96;unit_system&#96; | 23258 | get | — |
| Carga y cachés | &#96;view_cache&#96; | 1220 | [], setdefault | — |
| Carga y cachés | &#96;view_hub_cache&#96; | 17212 | setdefault | — |
| Carga y cachés | &#96;visual_cache_message&#96; | 2154 | [] | — |
| Carga y cachés | &#96;visual_cache_version&#96; | 2150 | [], get, setdefault | — |
| QA/QC | &#96;xlsx_consistencia_pozos_resumen&#96; | 21605 | sin acceso explícito; gestionada por widget | 21605 |
| QA/QC | &#96;xlsx_coords_y_resumen&#96; | 20918 | sin acceso explícito; gestionada por widget | 20918 |
| UI / otros | &#96;xlsx_resumen_cambios&#96; | 20602 | sin acceso explícito; gestionada por widget | 20602 |
| QA/QC | &#96;xlsx_resumen_nulls&#96; | 21895 | sin acceso explícito; gestionada por widget | 21895 |
| UI / otros | &#96;xlsx_resumen_severidad_nulls&#96; | 21937 | sin acceso explícito; gestionada por widget | 21937 |
| Filtros y criterios globales | &#96;zonas_sel&#96; | 17669 | get | 17308 |

### 6.4 Accesos dinámicos de estado y claves de widgets

Los sitios siguientes construyen o reciben claves en runtime. Son una dependencia que debe quedar visible al definir contratos de estado; no se recomienda renombrarlas ni centralizarlas de forma masiva como parte de una extracción inicial.

#### Accesos dinámicos de `st.session_state`

| Línea | Operación | Expresión |
|---:|---|---|
| 129 | subscript | &#96;st.session_state[key]&#96; |
| 159 | pop | &#96;st.session_state.pop(key)&#96; |
| 928 | pop | &#96;st.session_state.pop(k)&#96; |
| 943 | pop | &#96;st.session_state.pop(key)&#96; |
| 968 | pop | &#96;st.session_state.pop(key)&#96; |
| 989 | pop | &#96;st.session_state.pop(key)&#96; |
| 1000 | pop | &#96;st.session_state.pop(key)&#96; |
| 1056 | pop | &#96;st.session_state.pop(key)&#96; |
| 1080 | subscript | &#96;st.session_state[key]&#96; |
| 1085 | get | &#96;st.session_state.get(key)&#96; |
| 1088 | subscript | &#96;st.session_state[key]&#96; |
| 1099 | get | &#96;st.session_state.get(key)&#96; |
| 1104 | get | &#96;st.session_state.get(key)&#96; |
| 1111 | subscript | &#96;st.session_state[key]&#96; |
| 1129 | get | &#96;st.session_state.get(key)&#96; |
| 1157 | get | &#96;st.session_state.get(state_key)&#96; |
| 1164 | subscript | &#96;st.session_state[state_key]&#96; |
| 1181 | get | &#96;st.session_state.get(state_key)&#96; |
| 1597 | get | &#96;st.session_state.get(key)&#96; |
| 1901 | get | &#96;st.session_state.get(key)&#96; |
| 2146 | pop | &#96;st.session_state.pop(key)&#96; |
| 2148 | subscript | &#96;st.session_state[key]&#96; |
| 2987 | setdefault | &#96;st.session_state.setdefault(k)&#96; |
| 3188 | subscript | &#96;st.session_state[k]&#96; |
| 3254 | get | &#96;st.session_state.get(key)&#96; |
| 3273 | get | &#96;st.session_state.get(key)&#96; |
| 3345 | get | &#96;st.session_state.get(key)&#96; |
| 3346 | subscript | &#96;st.session_state[key]&#96; |
| 3352 | get | &#96;st.session_state.get(key)&#96; |
| 3911 | get | &#96;st.session_state.get(key)&#96; |
| 4039 | get | &#96;st.session_state.get(key)&#96; |

#### Claves dinámicas de widgets

| Línea | Widget | Expresión de `key=` |
|---:|---|---|
| 1091 | &#96;button&#96; | &#96;f'{key}_{opt}'&#96; |
| 1120 | &#96;button&#96; | &#96;f'{key}_{opt}'&#96; |
| 1172 | &#96;button&#96; | &#96;f'{widget_key_prefix}_{opt}'&#96; |
| 1526 | &#96;checkbox&#96; | &#96;f'mostrar_resumen_pt_completo_{key_suffix}'&#96; |
| 2841 | &#96;download_button&#96; | &#96;f'txt_{title_key}'&#96; |
| 2851 | &#96;download_button&#96; | &#96;f'xlsx_{title_key}'&#96; |
| 14579 | &#96;selectbox&#96; | &#96;f'resrec_waterfall_product_{section_title}'&#96; |
| 18543 | &#96;checkbox&#96; | &#96;f'summary_include_proved_developed_{marco}_{category_mode}'&#96; |
| 18550 | &#96;checkbox&#96; | &#96;f'summary_open_proved_{marco}_{category_mode}'&#96; |
| 24434 | &#96;slider&#96; | &#96;f'bins_{col}'&#96; |

## 7. Mapas de dependencias y contratos de candidatos

### Candidato 1: preparación tabular del resumen SEC/PRMS (extraído)

El candidato fue aceptado y se extrajo en la fase siguiente. El mapa de dependencias refleja su ubicación original en `app.py`; las funciones ahora viven en un módulo de cálculo. Producen resultados verificables con dataframes sintéticos y no acceden directamente a Streamlit ni a la sesión. Aunque `_summary_unique_count` tenía 11 sitios de llamada estáticos, todos pertenecían a este mismo subflujo de resumen (tabla/KPI/gráficos), no a secciones funcionales independientes; se preservaron esos sitios de consumo mediante alias de importación.

El candidato es una **capa de cálculo**, no toda la sección visual. No incluye `_render_classification_summary`, la interacción del expander/toggle, los gráficos, los mensajes ni los controles. La propuesta evita mover UI y lógica de negocio a la vez.

| Función trasladada | Líneas originales de `app.py` | Contrato observado | Consumidor |
|---|---:|---|---|
| [`normalize_reserve_resource_category`](../src/visualization/classification_summary.py#L13) | 17.972–17.984 | Recibe un valor escalar de categoría; devuelve `""` para valores nulos y normaliza prefijos `Oil/Gas`, espacios, guiones bajos/guiones y alias `C1P`/`C1SD` y equivalentes. Preserva categorías no reconocidas tras normalizar su formato. | Se pasa como función a `Series.map` en `_render_classification_summary` (una referencia, no una llamada AST directa). |
| [`classification_source_column`](../src/visualization/classification_summary.py#L32) | 17.987–17.992 | Recibe marco y momento; devuelve el nombre de columna SEC/PRMS y NUEVA/PREVIA. Los valores vacíos usan SEC/NUEVA; los no reconocidos siguen la rama SEC/NUEVA. | `_render_classification_summary` (una llamada). |
| [`summary_unique_count`](../src/visualization/classification_summary.py#L44) | 17.995–18.007 | Recibe dataframe, categorías y fluido opcional; devuelve un `int`. Filtra por columnas internas de resumen y, si existe `Pozo DBU`, cuenta IDs únicos no nulos/no vacíos; si esa columna falta, cuenta filas. `None` y dataframes vacíos devuelven cero. | 11 expresiones de llamada: `_summary_table` (2), `_render_vertical_total_chart` (4), `_render_vertical_fluid_charts` (1) y `_render_classification_summary` (4). |
| [`build_summary_table`](../src/visualization/classification_summary.py#L64) | 18.010–18.024 | Recibe dataframe, definiciones `(etiqueta, categorías, color_key)` y una lista ordenada de fluidos; devuelve un dataframe con conteos por definición y columnas de conteo por fluido. El elemento `color_key` se desempaca pero no se usa en el cálculo. | `_render_table_then_charts` y `_render_classification_summary` (dos sitios de llamada). |

### Flujo del dato y grafo de llamadas

1. La sección Mapeo aplica filtros a `view_df`, obtiene `filtered_df` mediante `_get_filtered_df_cached`, aplica los criterios livianos UMR/HUB/tipo de área/tipo de inventario y adjunta el lookup GOR PoTi.
2. Dentro del mapa de Mapeo, el expander de resumen se calcula solo cuando se activa el toggle de widget `show_classification_summary`.
3. El único sitio de llamada a `_render_classification_summary` le pasa `filtered_df`, `clasificacion_mode` y `category_mode`.
4. El renderer valida que haya datos y que exista la columna, copia el dataframe, prepara `__summary_category__` y `__summary_fluid__`, cuenta y excluye UPS, arma las categorías y presenta las salidas. Esta orquestación/UI queda fuera del candidato.
5. Los helpers de conteo/tabla son usados por el renderer y por los renderers de gráficos verticales. Los renderers consumen esos resultados; no forman parte de la extracción propuesta.

```text
filtered_df + marco + momento
              |
              v
_render_classification_summary  [Streamlit; permanece en app.py]
   |-- _classification_source_column
   |-- Series.map(_normalize_reserve_resource_category)
   |-- _summary_unique_count --------------------+
   |-- _summary_table ----------------------------+--> dataframe(s) de conteos
   |        `-- _summary_unique_count ------------+
   `-- renderers de tabla/KPI/gráficos [Streamlit; permanecen en app.py]

_render_vertical_total_chart --------------------> _summary_unique_count
_render_vertical_fluid_charts -------------------> _summary_unique_count
_render_table_then_charts -----------------------> _summary_table
```

El grafo anterior describe llamadas/referencias estáticas conocidas en el corte; no representa callbacks internos de Streamlit ni llamadas indirectas.

### Dependencias y efectos

| Aspecto | Resultado del rastreo |
|---|---|
| Dependencias de datos | pandas (`pd.isna`, `pd.NA`, `DataFrame`) y `re` para la normalización. `_summary_table` depende internamente de `_summary_unique_count`. |
| Dependencias de aplicación | Ninguna de las cuatro funciones usa directamente `st`, `st.session_state`, Plotly, `Path`, archivos, red, logger ni cachés. |
| Dependencias globales | Las cuatro funciones usan parámetros/locales y `pd`/`re`; no leen constantes de negocio globales. |
| Estado/widget | Los helpers no leen ni escriben estado. El consumidor visual tiene el widget `show_classification_summary`; los modos SEC/PRMS y NUEVA/PREVIA se pasan como argumentos. |
| Mutación | `_summary_unique_count` filtra sin asignar a columnas; `_summary_table` crea una lista y un dataframe nuevos. El renderer copia el `source_df` antes de agregar columnas internas. Preservar esta separación. |
| Persistencia/caché | No hay decoradores de caché ni escritura/lectura persistente en el candidato. El cálculo se activa bajo demanda por el toggle del renderer. |

### Contrato de prueba y resultado de la extracción

Las pruebas propuestas deben fijar el comportamiento actual, no cambiarlo:

1. **Normalización:** nulos, prefijo `Oil |`/`Gas |`, espacios, `_`/`-`, alias `C1P`/`C1SD` y categoría desconocida. La transformación opera sobre valores escalares de una columna.
2. **Selección de columna:** las cuatro combinaciones SEC/PRMS × NUEVA/PREVIA y los defaults actuales para valores vacíos/no reconocidos.
3. **Conteo:** dataframe nulo/vacío; categorías; filtro por fluido; IDs repetidos, nulos y en blanco; y el fallback existente a cantidad de filas si falta `Pozo DBU`.
4. **Tabla:** orden de definiciones y fluidos, nombres de columnas, conteos y dataframe de salida; también caracterizar qué devuelve con `definitions` vacío.
5. **No mutación:** comparar el dataframe de entrada antes/después con `assert_frame_equal`.

Se usaron datos sintéticos en [`tests/test_classification_summary.py`](../tests/test_classification_summary.py); no se requieren Excel corporativos para la capa pura. El módulo [`src/visualization/classification_summary.py`](../src/visualization/classification_summary.py) no importa ni inicializa UI o paletas globales. `app.py` importa los nombres públicos del módulo con alias privados para mantener intactos los sitios de llamada existentes.

**Validación de esta extracción:** `pytest tests/test_classification_summary.py tests/test_classifications.py` aprobó **22 pruebas**; `compileall` y `git diff --check` pasaron. No se cambió el renderer ni la navegación; el AppTest de navegación requiere `MAPEO_DATA_DIR`, que no está configurado en este entorno.

### Resultado y límite de la extracción

El destino aplicado es `src/visualization/classification_summary.py`. No se agregaron las funciones a `src/visualization/classifications.py`: ese módulo contiene convenciones, orden y paletas, mientras que este grupo agrega conteos/tablas de una vista. `_summary_palette` y los renderers de Streamlit/Plotly quedaron en `app.py` por ser soporte de presentación.

La extracción mantiene las reglas, el orden de salida y los argumentos de los sitios de llamada; solo se añadieron anotaciones de tipos en el módulo nuevo. No se modificaron los filtros, el estado, los datos ni el comportamiento visual. Este contrato cubre esta unidad; otras extracciones requieren su propio mapa y revisión.

### Candidato 2: normalización de claves y cruce PA–Inventario (extraído)

**Estado:** aprobado y extraído; se preservaron los consumidores de `app.py` mediante aliases. El mapa registra las posiciones y dependencias originales observadas antes del traslado.

La unidad extraída contiene `normalize_pa_key` y `prepare_pa_inventory_match` en `src/pa/matching.py`; originalmente correspondía a `_norm_pa_key` (línea 15.478) y `_prepare_pa_inventory_match` (línea 15.541) de `app.py`. Mover ambas funciones juntas evita que la lógica de cruce dependa de un helper definido en el entrypoint. `app.py` importa las nuevas funciones con alias privados para preservar sus usos existentes.

#### Flujo del dato y grafo de llamadas

1. `_load_pa_data` lee y normaliza la hoja PA desde Excel bajo `st.cache_data`; crea `__pa_umr__`, `__pa_dbu__`, `__pa_comp__` y `__pa_row__` usando `_norm_pa_key`. El loader, la lectura y la caché quedan en `app.py`.
2. `_render_pa_section` carga el análisis bajo demanda y llama directamente a `_prepare_pa_inventory_match`; luego limita las coincidencias al inventario filtrado y presenta controles, métricas y resultados.
3. `_get_pa_context_for_filtered_inventory` carga el mismo conjunto, llama a `_prepare_pa_inventory_match` y aplica los filtros generales. Conserva también los registros PA sin cruce y los selecciona por UMR.
4. `_build_pa_universe` consume el contexto filtrado y prepara el universo para KPIs, gráficos, tablas, mapa y leyenda. Permanece fuera del candidato.
5. En el corte previo a la extracción, `_norm_pa_key` tenía 18 referencias de uso estáticas en `app.py`, todas dentro de los flujos de PA, filtrado del inventario, mapa y preparación del universo. Dos referencias se trasladaron con la función de cruce; las 16 referencias restantes siguen usando el alias importado.

```text
_load_pa_data [Excel + caché; queda en app.py]
   `-- normalize_pa_key [genera claves internas]

_render_pa_section ------------------+
                                     +--> prepare_pa_inventory_match
_get_pa_context_for_filtered_inventory
   `-- _build_pa_universe [permanece en app.py]
```

El diagrama representa referencias estáticas conocidas. No incluye los filtros visuales posteriores ni los renderers de la sección.

#### Contrato observado

| Elemento | Comportamiento actual que debe conservarse |
|---|---|
| `normalize_pa_key(value)` | Recibe un valor escalar; devuelve `""` para nulos; recorta extremos, colapsa espacios internos y convierte a mayúsculas. Si el texto completo es un entero terminado en `.0`, quita ese sufijo. Conserva sufijos técnicos del nombre del pozo. |
| Precondición de `prepare_pa_inventory_match` | Para un `pa_df` no vacío, espera las columnas internas `__pa_comp__`, `__pa_dbu__` y `__pa_row__`, generadas por `_load_pa_data`. No se agregan validaciones que disimulen su ausencia. |
| Cruce principal | Copia el inventario, normaliza UMR y Pozo DBU, consolida por clave compuesta UMR+DBU y hace un `left merge`. Los registros encontrados reciben `Estado cruce = "UMR ID + Pozo DBU"`. |
| Respaldo | Solo para filas sin cruce principal, usa Pozo DBU si ese DBU identifica exactamente una clave compuesta en el inventario. El estado resultante es `"Pozo DBU"`; los restantes quedan como `"No encontrado"`. |
| Columnas de salida | Conserva las filas/columnas PA y agrega columnas `INV_<nombre>` solo para los campos de inventario disponibles en la lista de payload. Elimina la clave temporal `__inv_comp__`. |
| Diagnóstico | En el flujo normal devuelve `matched`, `unmatched`, `conflicts` y `pa_duplicates`; el valor actual de `conflicts` es siempre 0. Con PA vacío devuelve un dataframe vacío y `{}`. Con inventario vacío devuelve una copia del PA con estado `"Inventario vacío"` y su forma actual de diagnóstico, incluido `pa_duplicates = 0`. |
| Efectos | No usa `st`, estado de sesión, archivos ni caché; trabaja sobre copias y no debe mutar los dataframes de entrada. |

Las dependencias de cálculo son pandas, NumPy y `re`. La normalización también es consumida fuera del cruce, por eso se propone moverla junto con la función y mantener un alias en `app.py`.

#### Contrato de prueba y resultado de la extracción

`tests/test_pa_matching.py` usa dataframes sintéticos para cubrir:

1. Claves nulas, espacios, mayúsculas/minúsculas, identificadores numéricos terminados en `.0` y preservación de sufijos técnicos.
2. Coincidencia exacta UMR+DBU, respaldo por DBU único y ausencia de respaldo para DBU ambiguo.
3. Filas no encontradas, deduplicación del inventario por clave compuesta y campos de payload opcionales.
4. Entradas PA vacías y entradas de inventario vacío, preservando sus formas de retorno y diagnósticos distintos.
5. Contadores y estados de cruce, y no mutación de ambos dataframes de entrada.

**Validación:** `pytest tests/test_pa_matching.py tests/test_classification_summary.py tests/test_classifications.py` aprobó **33 pruebas** (11 de PA y 22 de clasificación); `compileall` y la verificación estática de los aliases pasaron. No se ejecutó AppTest: la extracción no cambia UI, y el entorno no tiene configurado `MAPEO_DATA_DIR`.

No se incluyeron en la extracción la lectura/caché de Excel, la selección por filtros generales, `_get_pa_context_for_filtered_inventory`, `_build_pa_universe`, la UI, las claves de widgets ni el renderizado.

### Candidato 3: asociación espacial de polígonos con etiquetas AdR (extraído)

**Estado:** aprobado y extraído a `src/visualization/spatial_labels.py`. La caché de Streamlit y el nombre del consumidor se conservaron en `app.py`.

La unidad extraída combina `_points_inside_polygon_numpy` (línea 8.467) y el cálculo de `_identify_adr_labels_spatially` (línea 8.494) en el corte anterior al traslado. El primero implementa el ray casting vectorizado; el segundo determina la etiqueta AdR con mayor soporte dentro de cada polígono.

`_identify_adr_labels_spatially` mantiene `@st.cache_data(show_spinner=False)` en `app.py`; su envoltura llama a `identify_adr_labels_spatially` en el módulo nuevo. `_add_neighbor_adr_name_labels` conserva su llamada y renderizado sin cambios. `_simplify_xy_by_max_points` quedó fuera: simplifica geometrías para dibujarlas y tiene otra responsabilidad.

#### Flujo del dato y grafo de llamadas

1. `_load_area_polygons_from_kmz_path` produce diccionarios de geometría en coordenadas XY, con `geometry_type`, `x`, `y` y `holes_xy`. La lectura de KMZ/KML y la transformación de coordenadas quedan en `app.py`.
2. `_add_neighbor_adr_name_labels` selecciona las columnas de coordenadas disponibles del inventario, renombra a `X`/`Y`, elimina duplicados y llama a `_identify_adr_labels_spatially`.
3. La envoltura cacheada en `app.py` delega a `identify_adr_labels_spatially` en `src/visualization/spatial_labels.py`.
4. El cálculo descarta puntos inválidos, filtra candidatos por caja delimitadora, aplica ray casting al anillo exterior y excluye los puntos dentro de los huecos.
5. Para cada polígono elige el AdR predominante si alcanza al menos 50 % de soporte. Devuelve una sola etiqueta por AdR, priorizando el polígono con más pozos y luego mayor confianza.

```text
_load_area_polygons_from_kmz_path [KMZ/KML + proyección; permanece en app.py]
                  |
                  v
_add_neighbor_adr_name_labels [selección/deduplicación; permanece en app.py]
                  |
                  v
_identify_adr_labels_spatially [envoltura @st.cache_data; permanece en app.py]
                  |
                  v
identify_adr_labels_spatially [cálculo puro en src/visualization/spatial_labels.py]
   `-- points_inside_polygon [ray casting; anillo exterior y huecos]
```

`points_inside_polygon` tiene dos referencias estáticas en el cálculo (anillo exterior y huecos); `identify_adr_labels_spatially` tiene un consumidor directo en `_add_neighbor_adr_name_labels`. El módulo no importaría `app.py` ni Streamlit.

#### Contrato observado

| Elemento | Comportamiento actual que debe conservarse |
|---|---|
| `points_inside_polygon(x_points, y_points, poly_x, poly_y)` | Convierte las entradas a arreglos NumPy de tipo float, ignora vértices no finitos y devuelve un arreglo booleano. Con menos de tres vértices válidos o sin puntos, devuelve `False` para cada punto. Usa ray casting y la regla actual de comparación estricta en las intersecciones; no se cambiará el tratamiento de los bordes. |
| `identify_adr_labels_spatially(area_polygons, inventory_points)` | Requiere una lista de geometrías y un dataframe con `AdR`, `X` e `Y`. Devuelve `[]` si no hay polígonos, datos utilizables o columnas requeridas. Ignora geometrías que no sean polígonos y descarta coordenadas inválidas o AdR vacías/genéricas. |
| Polígonos | Cada elemento usa `geometry_type`, `x`, `y` y, opcionalmente, `holes_xy`; cada hueco contiene `x` e `y`. Las coordenadas de puntos, anillos y huecos deben estar en el mismo sistema XY, preparado aguas arriba por el loader. |
| Salida | Lista ordenada por nombre AdR, con diccionarios que contienen `adr`, `x`, `y`, `wells`, `total_wells`, `confidence` y `polygon_index`. La posición es la mediana de las coordenadas de los pozos del AdR ganador. |
| Desempate/selección | Se conserva el primer ganador del agrupamiento en los empates locales; por AdR se elige la geometría con más pozos y luego mayor confianza. Solo se etiqueta con confianza `>= 0.50`. |
| Estado y efectos | El cálculo no lee sesión ni modifica los dataframes/listas de entrada. La caché de Streamlit, la elección de coordenadas y la creación de anotaciones quedan fuera del módulo. |

#### Contrato de prueba y resultado de la extracción

`tests/test_spatial_labels.py` usa polígonos y puntos sintéticos para cubrir:

1. Ray casting sobre puntos dentro/fuera de un polígono simple, vértices inválidos y polígonos con menos de tres vértices.
2. Asociación de etiquetas con coordenadas válidas, nombres vacíos y geometrías no poligonales.
3. Exclusión de puntos dentro de `holes_xy` y conservación de la regla de borde existente.
4. Umbral de confianza, selección de la parte con mayor soporte, orden de salida y esquema de cada etiqueta.
5. Entradas vacías y no mutación de las estructuras recibidas.

La suite focalizada `pytest tests/test_spatial_labels.py tests/test_pa_matching.py tests/test_classification_summary.py tests/test_classifications.py` aprobó **43 pruebas** (10 espaciales, 11 de PA y 22 de clasificación). `compileall` y la verificación estática confirmaron que la envoltura y el decorador de caché permanecen en `app.py`, y que el módulo puro no importa Streamlit. No se ejecutó AppTest: no se cambió la UI y `MAPEO_DATA_DIR` no está configurado.

### Candidato 4: límites de caché persistente de Inventario y Pozos Tipo (aprobado y extraído)

#### Resultado del relevamiento de configuración y datos

- `AppSettings` ya centraliza `MAPEO_DATA_DIR`, `MAPEO_CACHE_DIR` y las rutas de carpetas de datos. `app.py` conserva la validación que muestra un error de Streamlit cuando el override de datos no existe; no se observó una segunda implementación de resolución de rutas que justifique otra extracción.
- La lectura y normalización del Inventario, la construcción de su dataframe de vista, la aplicación de filtros, la firma genérica de fuentes y la serialización pickle ya están delimitadas en `src/loaders/`, `src/filters/` y `src/cache/`.
- `app.py` todavía implementa el envoltorio de `@st.cache_data`, la coordinación con `st.session_state` y el ciclo de vida de las cachés persistentes específicas de Inventario/Pozos Tipo. La coordinación de Streamlit debe quedarse en el entrypoint; las operaciones de persistencia por dominio no acceden a `st` y forman una unidad separable.
- `_get_filtered_df_cached` combina el helper de filtros con estado de widgets, claves de caché y filtros complementarios. No es una duplicación del filtro puro; moverlo ahora acoplaría el módulo de filtros a la sesión de Streamlit.
- Observación separada para validar antes de tocar formatos: `valid_excel_files` y el selector histórico consideran `.xls` y `.xlsb`, pero `load_inventory_data` solo lee `.xlsx` y `.xlsm`. El selector se comparte con Inventario, Agrupa Pozos y RES-REC, por lo que no se cambiará su criterio global dentro de esta extracción.

#### Flujo y límite aplicado

```text
render_source_version_selector / estado de fuente
                  |
                  v
_get_loaded_inventory / _get_loaded_pozos_tipo [app.py: session_state y spinner]
                  |
         cache persistente
                  v
funciones de ruta, firma, carga, guardado e invalidación [propuesta: src/cache/inventory_cache.py]
          |                                  |
          v                                  v
build_source_signature                 pickle_store
                  |
          ante cache miss
                  v
@st.cache_data -> load_inventory_data / consolidar_pozos_tipo_from_folder
```

Se movieron las funciones de caché persistente agrupadas en `app.py` (`_inventory_cache_dir`, `_inventory_source_signature`, las funciones de ruta/lectura/guardado de los dos payloads y `clear_inventory_disk_cache`) a `src/cache/inventory_cache.py`. La carpeta de caché se recibe como argumento explícito. `app.py` importa las funciones con aliases para conservar los nombres de sus consumidores y mantiene los decoradores de Streamlit, los loaders, las decisiones de cache hit/miss en sesión, los spinners, la invalidación de caché de Streamlit y el control de estado.

#### Contrato que debe preservar la extracción

| Elemento | Comportamiento actual que debe conservarse |
|---|---|
| Clave de Inventario | `inventory_v2_umr_id_{hash_de_ruta}_{digest_de_fuente}.pkl`; conservar el marcador `v2_umr_id` para no reutilizar payloads previos al campo UMR ID. |
| Payload de Inventario | Diccionario con `created_at`, `source_signature`, `wells_df` y `polygon_df`. Solo hay cache hit si ambos dataframes tienen el tipo esperado. |
| Clave de Pozos Tipo | `pozos_tipo_{hash_de_ruta}_{digest_de_fuente}.pkl`, basada en la misma firma de la fuente. |
| Payload de Pozos Tipo | Diccionario con `created_at`, `source_signature` y `pozos_tipo_df`; solo hay cache hit si el dataframe tiene el tipo esperado. |
| Miss o pickle inválido | Emitir el warning actual con contexto de excepción y retornar el resultado de miss, para que `app.py` reconstruya el dato desde la fuente. |
| Error al guardar | Emitir el warning actual y retornar `None`; preservar la continuidad sin caché persistente. La firma de fuente que falla antes de la escritura conserva su error explícito. |
| Invalidación | El borrado elimina solo `inventory_*.pkl` y `pozos_tipo_*.pkl`; no afecta cachés visuales ni las de otras secciones. La escritura sigue delegada al guardado atómico ya existente en `src/cache/pickle_store.py`. |
| Dependencias | El módulo nuevo no importa `app.py` ni Streamlit; recibe las rutas necesarias y reutiliza `build_source_signature`, `load_pickle_cache` y `save_pickle_cache`. |

#### Contrato de prueba y resultado de la extracción

`tests/test_inventory_cache.py` cubre la estabilidad/invalidez de claves por cambios de fuente, round-trip de ambos dataframes, misses por pickle corrupto o payload inválido, errores explícitos para fuentes ausentes, fallas de guardado registradas y borrado limitado a los dos patrones de caché.

La validación focalizada `pytest tests/test_inventory_cache.py tests/test_cache_persistence.py tests/test_inventario_loader.py tests/test_source_versions.py tests/test_inventory_filters.py` aprobó **31 pruebas** (11 nuevas de caché de Inventario/Pozos Tipo y 20 existentes). `compileall` y `git diff --check` pasaron. La búsqueda estática confirmó que el módulo nuevo no importa Streamlit ni `app.py` y que los helpers extraídos ya no están definidos en el entrypoint. La extracción conserva las claves, el formato de payload, los límites de invalidación y el comportamiento ante fallas.

**Resultado:** extracción aprobada y completada. La compatibilidad de extensiones del selector histórico queda como observación separada, sin cambio de comportamiento en esta etapa.

### Candidato 5: preparación de datos del resumen SEC/PRMS (aprobado y extraído en módulo existente)

**Destino aplicado:** se amplió `src/visualization/classification_summary.py`; no se creó otro archivo.

#### Flujo y límite aplicado

```text
toggle "Calcular y mostrar resumen"
                  |
                  v
_render_classification_summary(filtered_df, marco, categoría)
                  |
         validación y mensajes UI [permanecen en app.py]
                  |
                  v
preparación de `work`, UPS, fluidos visibles y total de pozos
                  |
                  v
KPIs, tablas y gráficos Streamlit/Plotly [permanecen en app.py]
```

El renderer ya reutilizaba `classification_source_column`, `normalize_reserve_resource_category`, `summary_unique_count` y `build_summary_table` desde `src/visualization/classification_summary.py`. Se trasladó a ese módulo la preparación del dataframe de trabajo, la normalización del fluido para el resumen, la exclusión de UPS y el cálculo de los fluidos visibles y la base de pozos.

#### Contrato preservado en la extracción

| Elemento | Comportamiento actual que debe conservarse |
|---|---|
| Entrada | El renderer recibe el dataframe ya filtrado, el marco SEC/PRMS y el modo NUEVA/PREVIA. La comprobación de dataframe vacío y de columna inexistente, junto con sus mensajes de Streamlit, se mantiene en `app.py`. |
| Categoría | Copia el dataframe y agrega `__summary_category__` usando la normalización ya existente. |
| Fluido | Agrega `__summary_fluid__` con la normalización de fluido ya usada por las paletas; si falta `Fluido Principal`, clasifica todas las filas como `Otros`. |
| UPS | Cuenta las filas UPS antes de excluirlas del dataframe de trabajo; el conteo es de filas, no de pozos únicos. |
| Fluidos visibles | Lista en orden fijo `Oil`, `Gas`, `Otros`, incluyendo solo los que aparecen después de excluir UPS. |
| Base de pozos | Cuenta `Pozo DBU` distintos, no nulos ni vacíos después de excluir UPS; si no existe esa columna, usa el número de filas. |
| Efectos | No modifica el dataframe recibido ni usa Streamlit, Plotly, sesión, cachés o archivos. El renderer mantiene controles, mensajes, KPI, tablas y gráficos. |

La función reutiliza la normalización de fluido de `src/visualization/classifications.py`. El rastreo y las pruebas confirmaron que no hay importación circular ni inicialización de paletas al importar el módulo de resumen. La dependencia desde el resumen hacia el módulo de convenciones y defaults de gráficos queda explícita; la inicialización de paletas no se trasladó.

#### Pruebas y resultado

Se añadieron pruebas para la normalización y exclusión de UPS, orden de fluidos visibles, conteo de pozos únicos no vacíos, fallback a número de filas sin `Pozo DBU`, fluido ausente, no mutación y columna fuente inexistente. La validación `pytest tests/test_classification_summary.py tests/test_classifications.py` aprobó **25 pruebas** (3 nuevas y 22 existentes); `compileall` y `git diff --check` pasaron.

**Resultado:** se amplió el módulo existente sin mover el renderer, controles, mensajes, tablas ni gráficos de Streamlit/Plotly.

### Candidato 6: UI del resumen SEC/PRMS (extraído)

**Destino:** `src/ui/sections/classification_summary.py`. Se reutiliza la preparación y el conteo de `src/visualization/classification_summary.py`; no se mezclan la capa de datos y la UI.

#### Mapa y contrato

```text
app.py: expander + toggle show_classification_summary
                  |
                  v
render_classification_summary(filtered_df, marco, categoría)
                  |
                  +--> preparation and counts
                  |    src/visualization/classification_summary.py
                  |
                  +--> controls, notes, tables and Plotly charts
                       src/ui/sections/classification_summary.py
```

| Elemento | Contrato actual |
|---|---|
| Entrada | El renderer recibe el dataframe filtrado, el marco SEC/PRMS y el modo NUEVA/PREVIA. `app.py` mantiene el expander, el toggle y su clave de sesión `show_classification_summary`. |
| UI propia de la sección | El módulo renderiza los controles de apertura de Probadas, la nota de alcance, los KPI, tablas, gráficos y bloques específicos de recursos PRMS y categorías no clasificadas. |
| Dependencias compartidas | Los renderers genéricos de título de sección, subtítulo y fila de KPI se inyectan desde `app.py`; el módulo no importa el entrypoint. |
| Cálculo | Se conserva en `src/visualization/classification_summary.py` la selección de columna, normalización, conteo de pozos y preparación de tabla. |
| Compatibilidad | Se mantienen los textos, claves de widgets y gráficos existentes; no se cambian reglas SEC/PRMS, filtros ni datos recibidos. |

`tests/test_classification_summary_ui.py` usa `AppTest` con datos sintéticos para comprobar el render del resumen SEC, sus controles y gráficos, la interacción de desglose de Probadas y las secciones de recursos PRMS. La validación combinada `pytest tests/test_classification_summary_ui.py tests/test_classification_summary.py tests/test_classifications.py` aprobó **27 pruebas**. Además, `AppTest.from_file("app.py")`, con `MAPEO_DATA_DIR` configurado y el resumen activado, terminó sin excepciones y renderizó nueve gráficos. La integración mantiene la preparación pura separada de Streamlit y los renderers compartidos explícitos.

**Resultado:** extracción de la UI del resumen completada. El entrypoint conserva la navegación y el control de demanda; las demás secciones quedan pendientes de relevamiento individual antes de extraerlas.

### Candidato 7: balance de categorías Previa vs Nueva (extraído)

**Destinos:** `src/visualization/category_balance.py` para preparación, agregaciones y figura; `src/ui/sections/category_balance.py` para el renderer Streamlit.

#### Flujo y límite aplicado

```text
app.py: medición de rendimiento de la sección
                  |
                  v
render_category_balance_section(filtered_df, marco, render_kpi_row)
                  |
                  +--> preparación de transiciones por posición
                  +--> agregados por categoría, nivel y pozo
                  +--> figura de cascada + resumen de control
                  |
                  v
UI de KPI, selector, detalle por tabs y tabla conciliada
```

| Elemento | Contrato preservado |
|---|---|
| Entrada | Recibe el inventario ya filtrado y el marco SEC/PRMS. La medición externa con `_perf_mark` permanece en `app.py`. |
| Preparación | Resuelve las columnas Previa/Nueva según el marco, copia el dataframe, normaliza vacíos y asigna un identificador secuencial por fila. Cada fila representa una posición; no se cambia a conteo de pozos únicos. |
| Balance | Para cada categoría conserva total previo, entradas, salidas, posiciones sin cambio, total nuevo, variación y porcentajes; verifica `previo + entradas - salidas = nuevo`. |
| Detalle | Produce filas de posiciones modificadas y agrupaciones por Nivel y Pozo. El porcentaje de aporte sigue usando el total previo como denominador. |
| Cascada | Devuelve la figura Plotly, el resumen numérico/control y las filas de movimientos, con el orden previo, entradas, salidas y nuevo. |
| Estado UI | Se mantienen las claves `calculate_category_balance`, `category_balance_target` y `category_change_detail_tabs`, incluido el cálculo desactivado por defecto. |
| Dependencias | El renderer recibe el helper compartido de KPI como argumento; los módulos no importan `app.py`. |

`tests/test_category_balance.py` cubre selección SEC/PRMS, validaciones de entrada, no mutación, conciliación, detalles y datos de la cascada. `tests/test_category_balance_ui.py` usa `AppTest` con datos sintéticos para verificar el estado desactivado, el render y la interacción del selector. La regresión combinada de balance y resumen aprobó **38 pruebas**. Además, `AppTest.from_file("app.py")` con fuentes configuradas activó el balance y terminó sin excepciones.

**Resultado:** el subflujo de balance quedó separado sin cambiar las claves, reglas, cálculos, filtros ni la medición del entrypoint.

### Candidato 8: RESERVAS vs PA integrado en Mapeo (extracción completada; UI y figuras en módulos)

**Corte AST posterior al primer movimiento:** `app.py` tiene 28.199 líneas y 345 definiciones de funciones, incluidas las anidadas. La tabla de la sección 2 conserva la línea de base inicial; este relevamiento usa las ubicaciones actuales.

#### Flujo activo y dependencias

```text
app.py: despacho de Mapeo, línea actual 18354
  _render_pa_inline_section(view_df, filtered_df, clasificacion_mode)
      -> _render_pa_inline_content
          -> _build_pa_universe
              -> _get_pa_context_for_filtered_inventory
                  -> _load_pa_data + prepare_pa_inventory_match
          -> KPI, gráficos, tablas, detalle, QA/QC y conclusiones

app.py: overlay del mapa, línea actual 17919
  -> _build_pa_universe(view_df, filtered_df, clasificacion_mode, años de sesión)
  -> resaltado PA, atenuación fuera de PA y conteos de leyenda
```

| Función o recurso | Ubicación actual / contrato |
|---|---|
| `_load_pa_data` | `app.py:14438–14487`. Lee `DATA_DIR/05-PA/DATOS PA.xlsx`, hoja `PA`, y exige `POZO PA`, `FECHA_PEM_PA`, `UMR ID` y `Pozo DBU`. Normaliza fechas, claves, año, mes, trimestre, días y estado PEM; está envuelta en `st.cache_data`. |
| `prepare_pa_inventory_match` | `src/pa/matching.py`. Cruza primero por UMR ID + Pozo DBU; el fallback por Pozo DBU solo se admite cuando ese identificador es único en el inventario. |
| `_get_pa_context_for_filtered_inventory` | `app.py:14959–15026`. Limita los cruces a los filtros generales; asigna los PA sin cruce por UMR ID y completa Área/AdR cuando puede. |
| Núcleo extraído `build_pa_universe` | `src/pa/analysis.py`. Recibe los registros PA ya cruzados, metadatos de carga, marco y años; devuelve pozos únicos, filas de detalle, metadatos y estadísticas. La transformación no depende de Streamlit. |
| Wrapper `_build_pa_universe` | `app.py:15046–15059`. Mantiene la carga y el filtrado del contexto en el entrypoint y delega la preparación común al núcleo. Lo comparten la UI PA y el overlay del mapa. |
| Renderer activo | `render_pa_inline_section` reside en `src/ui/sections/pa_analysis.py` y se invoca desde `app.py`. Recibe explícitamente `DATA_DIR`, el wrapper `_build_pa_universe` y `_render_kpi_row`; el expander, el cálculo bajo demanda y las claves de sesión se conservaron. |
| Figuras y helpers PA compartidos | `src/visualization/pa_dashboard.py` contiene las figuras, tablas, ordenamiento y color PA; también conserva `_pa_category_color`, `_pa_legend_counts` y `_dim_non_pa_traces`, que utiliza el overlay del mapa. |
| Estado de sesión activo | `calculate_pa_inline`, `pa_inline_years`, `show_pa_on_main_map`, `pa_dim_non_pa`, `reservas_pa_dashboard_tabs`, `pa_level_year_enabled`, `pa_level_year_fluid`, `pa_level_year_show` y `pa_level_year_layout`. El mapa lee los mismos años y toggles que controla el renderer. |
| Cálculo compartido del mapa | `_build_pa_universe` permanece en `app.py` y se comparte entre la UI y el overlay. La UI inyecta el wrapper; color, atenuación y conteo de leyenda siguen disponibles para el mapa desde `src/visualization/pa_dashboard.py`. |
| Cobertura de pruebas actual | `tests/test_pa_matching.py` cubre el cruce; `tests/test_pa_analysis.py` caracteriza años, marcos SEC/PRMS, deduplicación por fecha, UPS, no encontrados, entradas vacías y no mutación. `tests/test_pa_analysis_ui.py` verifica el estado inicial bajo demanda, el render con datos sintéticos, la propagación de años y el control compartido del mapa. `tests/test_pa_dashboard.py` cubre la leyenda, atenuación del overlay y exportación Excel; `tests/test_visualization_colors.py` cubre los colores compartidos. `AppTest` con `MAPEO_DATA_DIR` apuntando al directorio externo real, y con PA/overlay habilitados, terminó con 0 excepciones, 5 gráficos y 4 dataframes. Los datos pesados permanecen fuera del repositorio. |

#### Límite aplicado a la UI

La extracción conserva la salida, el ordenamiento por la fecha PEM más temprana y los conteos existentes; las pruebas sintéticas cubren la transformación común que alimenta mapa y tablero. La lectura/caché y las claves de sesión continúan con el mismo ciclo de vida. El renderer no importa `app.py`: recibe el acceso a datos, el constructor del universo y el renderer de KPI mediante parámetros. Los datos de negocio se mantienen fuera del checkout y se seleccionan mediante `MAPEO_DATA_DIR`.

`_render_pa_section` (`app.py:14759–14956`) no tiene llamadas directas en el AST actual y su renderer parece un flujo anterior; se excluye del candidato activo y no se elimina como parte de esta etapa. `_load_pa_data` sí sigue en uso por el contexto PA activo.

**Resultado de esta etapa:** el núcleo de preparación compartido quedó en `src/pa/analysis.py`; la interfaz está en `src/ui/sections/pa_analysis.py` y las figuras/helpers de mapa en `src/visualization/pa_dashboard.py`. `app.py` conserva la carga, el filtrado del contexto y el wrapper compartido. El AppTest sintético cubre el estado inicial bajo demanda, el render de la sección y la propagación de controles al mapa; el smoke test de `app.py` con el directorio externo real terminó sin excepciones.

### Candidato 9: preparación del resumen agregado de volúmenes RES-REC (extraído)

**Resultado al corte 2026-10-30:** `build_resrec_volume_summary` reside en `src/resrec/volume_summary.py:98–298`. `app.py` conserva los dos puntos de integración para volumen bruto y neto (`app.py:25169` y `app.py:25302`) mediante el alias `_build_resrec_volume_summary`.

#### Contrato y dependencias

- El módulo recibe el dataframe y la columna de volumen elegida; devuelve el dataframe agrupado y el diagnóstico (`error`, `warning` y nombres de columnas detectadas). No accede a Streamlit ni a archivos.
- Los helpers compartidos (`find_resrec_column`, `normalize_column_key_for_match`, `normalize_resrec_group`) y las constantes usadas por otros flujos RES-REC viven una sola vez en el módulo. `app.py` conserva aliases para sus consumidores existentes; el módulo no importa el entrypoint.
- La transformación trabaja sobre una copia, normaliza valores y grupos Res/Rec, agrega por AdR, Res/Rec, categoría y producto, y conserva la tolerancia `RESREC_ZERO_TOL`.

#### Pruebas y resultado

`tests/test_resrec_volume_summary.py` cubre detección y normalización de columnas, entradas vacías y columnas ausentes, agregación, normalización Res/Rec, tolerancia de ceros, advertencias y no mutación. Las pruebas focalizadas finalizaron con **14 passed**. `tests/test_app_navigation.py` también pasó con `MAPEO_DATA_DIR` en la raíz del repositorio: navegó Mapeo, Pozos Tipo, RES-REC y Volúmenes Técnicos sin excepciones. Esta validación no compara todos los resultados históricos con una ejecución anterior.

### Candidato 10: etiqueta de archivo fuente en la UI RES-REC (primer corte extraído)

**Resultado al corte 2026-10-30:** `render_resrec_source_file` reside en `src/ui/sections/resrec_volumes.py:284–328`; `app.py` conserva su punto de llamada (`app.py:25098`) mediante el alias `_render_resrec_archivo_fuente`. El componente recibe el dataframe ya preparado y no carga datos ni lee estado global.

El comportamiento preservado muestra `N/D` si el dataframe está vacío o no contiene `Archivo_Origen_RESREC`; si hay nombres, los deduplica, ordena y escapa antes de renderizar. El resto del bloque de UI RES-REC permanece en `app.py` y requiere un mapa de dependencias antes de extraerlo.

`tests/test_resrec_ui.py` cubre los casos vacío, columna ausente y nombres ordenados/deduplicados con escape HTML mediante AppTest. El conjunto de datos y UI RES-REC finalizó con **22 passed**. El AppTest completo de navegación, ejecutado con fuentes locales, finalizó con **1 passed** e incluyó RES-REC y Volúmenes Técnicos.

### Candidato 11: encabezado de contexto RES-REC (extraído)

**Resultado al corte 2026-10-30:** `render_resrec_context_header` reside en `src/ui/sections/resrec_volumes.py:221–281`; `app.py` conserva su punto de llamada (`app.py:25083`). La selección de AdR/Área continúa siendo propiedad del entrypoint: `app.py` lee `adr_sel` y `areas_sel` y pasa esos valores junto con los helpers de inferencia, fecha y render como dependencias explícitas.

El renderer preserva la regla de mostrar el encabezado solo cuando hay una AdR o Área única y mantiene los subtítulos de Fin de Concesión, Operador y Participación. El módulo no importa `app.py` ni lee `st.session_state` directamente. `tests/test_resrec_ui.py` verifica el estado oculto sin selección única y los caminos de AdR seleccionada/Área inferida y Área seleccionada/AdR inferida. La instancia de Streamlit ya abierta mostró un `ImportError` durante el hot reload del nuevo símbolo; tras reiniciar el proceso, se verificaron de nuevo la importación, la vista RES-REC en navegador y la salud del endpoint, sin excepciones.

### Candidato 12: KPIs de volumen RES-REC por producto (extraído)

**Resultado al corte 2026-10-30:** `render_resrec_fluid_kpis` reside en `src/ui/sections/resrec_volumes.py:100–218`. `app.py` conserva la orquestación GROSS y NET, con los puntos de llamada en `app.py:25186` y `app.py:25319`; inyecta el orden de productos, las inferencias de Operador/Participación, la asignación de unidades y el renderer de KPI. El módulo reutiliza el resolvedor de columnas y la tolerancia de cero de `src/resrec/volume_summary.py`, y no depende del estado global ni carga fuentes.

El renderer mantiene el agregado por producto, el orden existente, las unidades según selección y producto, la inclusión de Operador/Participación y el umbral `RESREC_ZERO_TOL`. `tests/test_resrec_ui.py` verifica los resultados GROSS métrico y NET BOE, el orden y las unidades, la tolerancia y las entradas vacías o con columnas faltantes. El conjunto focalizado de RES-REC finalizó con **22 passed**; `tests/test_app_navigation.py`, con fuentes locales, finalizó con **1 passed**.

### Candidato 13: gráficos desplegables de RES-REC (extraído)

**Resultado al corte 2026-10-30:** `render_resrec_volume_charts` reside en `src/ui/sections/resrec_volumes.py:17–97`. `app.py` conserva la condición de los checkboxes GROSS/NET y pasa el orden de productos y los constructores de barras apiladas y waterfall mediante dependencias explícitas (`app.py:25240` y `app.py:25373`).

Se preservan el expander cerrado por defecto, la selección de fluido y la clave existente `resrec_waterfall_product_{section_title}`. Los gráficos tienen textos alternativos descriptivos. `tests/test_resrec_ui.py` verifica los dos gráficos, el cambio de producto seleccionado y la salida sin gráficos para datos vacíos. Un AppTest adicional con `MAPEO_DATA_DIR` y ambos checkboxes activados generó los cuatro gráficos GROSS/NET sin excepciones.

### Candidato 14: tabla HTML resumen de volúmenes RES-REC (extraída)

**Resultado al corte 2026-10-30:** `build_resrec_volume_summary_html` reside en `src/ui/sections/resrec_volume_table.py:9–478`. Conserva el contrato de entrada del dataframe agrupado, título y etiqueta de volumen, y devuelve el HTML y su altura. `app.py` mantiene la visualización y el scrolling con los mismos valores; solo inyecta los helpers compartidos de orden, clasificación, unidades y formato (`app.py:25214` y `app.py:25347`).

La tabla conserva su orden por área, Res/Rec y categoría, unidades por producto, columna y fila de total general solo para BOE, escapes de valores dinámicos y cálculo de altura. `tests/test_resrec_volume_table.py` cubre HTML escapado, orden, unidades métricas/BOE, total BOE y entradas sin datos/productos.

El conjunto de datos/UI RES-REC y la navegación completa con `MAPEO_DATA_DIR` finalizaron con **30 passed**; compilación Python y `git diff --check` también pasaron. El cambio no activa el backend Parquet ni altera el recorrido de carga.

## 8. Plan propuesto, sujeto a revisión

### Principios

1. Mantener `app.py` como entrypoint Streamlit y orquestador mientras se define la separación; no hacer una reescritura completa.
2. Preservar el selector principal, navegación interna, filtros, reglas de negocio, unidades, exportaciones y claves de sesión existentes.
3. Separar primero lógica pura o de datos con entradas/salidas identificables; UI y estado se moverán solo cuando sus contratos estén claros.
4. No mezclar modularización con una iniciativa de optimización de performance. La reducción de reruns, los cambios de caché y la carga diferida tienen medición y criterios propios.
5. Evitar que módulos extraídos importen `app.py`. Las dependencias deben fluir desde `app.py` hacia `src/`, no crear un ciclo.

### Fases

| Fase | Trabajo | Salida / puerta de decisión |
|---|---|---|
| 0. Acordar este inventario | Revisar límites funcionales, alcance y hallazgos; decidir si el corte actual es la base aprobada. | Inventario y prioridades aceptados; sin cambios de comportamiento. |
| 1. Completar mapa de dependencias | **Completado para SEC/PRMS, PA–Inventario, asociación espacial AdR y preparación de datos del resumen SEC/PRMS**; ver sección 7. Los candidatos se aprobaron antes de editar. | Mapa de llamadas, datos, estado, efectos y pruebas antes de editar código. |
| 2. Extraer lógica pura de bajo acoplamiento | **Completado para el resumen SEC/PRMS, el cruce PA–Inventario y el universo PA, la asociación espacial AdR, la preparación del dataframe del resumen y el resumen agregado RES-REC**; ver sección 7. | Módulos enfocados; aliases de importación y caché preservados en `app.py`; pruebas focalizadas para las transformaciones extraídas. |
| 3. Consolidar límites de configuración/datos | **Completado para la caché persistente de Inventario/Pozos Tipo**; ver candidato 4. Configuración, loaders, filtros y primitives genéricas ya estaban delimitadas; se preservó en `app.py` el ciclo de vida de Streamlit. | Módulo de persistencia independiente de la UI; pruebas de hits, misses, invalidación y errores aprobadas. La compatibilidad de extensiones queda pendiente de revisión separada. |
| 4. Separar UI por sección, de manera escalonada | **Completado para el resumen SEC/PRMS, el balance Previa/Nueva y RESERVAS vs PA; iniciado para RES-REC con archivo fuente, encabezado de contexto, KPIs, gráficos y tabla de volúmenes**; ver candidatos 6, 7, 8 y 10–14. El trabajo continúa para el resto de RES-REC y las demás secciones funcionales. | AppTest sintético por sección/componente, dependencias inyectadas y claves de estado preservadas; el smoke test de navegación con un `MAPEO_DATA_DIR` válido terminó sin excepciones. |
| 5. Encapsular HTML dinámico de presentación | **Pendiente, como trabajo transversal posterior a las extracciones de secciones**. Incluye builders de markup y estilos inline asociados, por ejemplo `_build_activity_cat_res_legend_html`; los estilos globales ya residen en `assets/app.css`. | Inventariar cada builder por sección, conservar contenido dinámico y escape de valores, y validar la representación. No trasladar automáticamente markup dinámico a plantillas `.html` estáticas ni reemplazar UI nativa sin motivo. |
| 6. Simplificar el entrypoint | Dejar en `app.py` configuración inicial, inicialización de sesión, filtros comunes, navegación, despacho de secciones y diagnóstico; no fijar una meta arbitraria de líneas. | Responsabilidades distinguibles y explicación del flujo desde el entrypoint; documentación actualizada. |

### Criterios para elegir candidatos

- Responsabilidad funcional única, completa y verificable; no elegir por su ubicación ni por el número de líneas.
- Entradas y resultados delimitables sin depender de decenas de variables del script.
- Riesgo bajo respecto de los helpers de alto fan-in y del estado dinámico; si la unidad depende de ellos, documentar el acoplamiento antes de moverla.
- Posibilidad de caracterizar la salida con fixtures sintéticos o ejemplos autorizados, sin incluir datos corporativos en Git.
- Pruebas que demuestren equivalencia de comportamiento; errores visibles y sin defaults que oculten fallas.
- No duplicar módulos ya existentes ni trasladar código solamente para cambiar el número de líneas de `app.py`.

### Criterios de aceptación por extracción

- La navegación y la experiencia visibles no cambian.
- Las pruebas unitarias cubren la lógica trasladada; AppTest cubre la sección/flujo afectado cuando el entorno lo permite.
- Sin importaciones circulares ni dependencia inversa desde `src/` al entrypoint.
- Sin cambios involuntarios en las claves de widgets/estado, invalidación de caché, unidades, cálculos, filtros, descargas o diagnósticos.
- Compilación/sintaxis y las pruebas focalizadas pasan; los límites de validación con fuentes corporativas quedan anotados.
- La documentación funcional/técnica señala la nueva ubicación y cualquier supuesto pendiente.

### Fuera de alcance hasta una decisión separada

- Cambiar reglas de negocio o cálculos SEC/PRMS.
- Cambiar navegación a `st.navigation`/`st.Page`, rediseñar la UI o renombrar claves de widgets.
- Optimizar performance, alterar estrategia de precarga o cambiar formato/ciclo de vida de cachés.
- Reorganizar fuentes de datos, migrar a SQLite/SQL Server, desplegar o cambiar acceso de red.
- Extraer bloques adicionales antes de aprobar el inventario y el candidato con su contrato.

## 9. Referencias y límites

- El [relevamiento funcional y técnico](./Relevamiento_funcional_y_tecnico.md) describe pantallas, fuentes y cálculos observados. Algunas afirmaciones de navegación se actualizaron a partir del código vigente.
- El [plan de mejoras técnicas del PBI 357083](./Seguimiento_Epica_356065/plan-mejoras-tecnicas-357083.md) cubre rendimiento, cachés y operación; no sustituye este plan de modularización.
- La línea de base y el corte actual son fotografías AST del `app.py`, no análisis dinámico ni prueba de que cada variable/función sea usada en producción. El catálogo de la sección 5 conserva referencias históricas; volver a generarlo antes de usar líneas como guía de una extracción.
- Antes de implementar, volver a ejecutar el inventario si `app.py` cambió sustancialmente y verificar con pruebas el comportamiento observable de las secciones afectadas.
