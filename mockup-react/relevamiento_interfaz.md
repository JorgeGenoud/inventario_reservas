  ### 1. Interfaz Principal

  • app.py: Es la aplicación principal. Contiene la configuración inicial (st.set_page_config), la barra lateral con selectores de versiones de datos y
  filtros, la navegación por pestañas (Mapeo, Pozos Tipo, ResRec, Técnicos), tablas interactivas, métricas y el renderizado de gráficos Plotly.
  • map_enhancements.py: Módulo complementario de UI para el mapa. Aporta componentes visuales e interactivos en Streamlit (como la barra de capas rápidas
  render_quick_layer_bar(), el reproductor/animación temporal por año render_year_animation() y avisos de entorno).

  ### 2. Configuración y Estilos de Streamlit

  • .streamlit/config.toml: Configura el tema visual nativo de Streamlit (paletas claro/oscuro y color primario #156082).
  ──────
  ### 3. Scripts / Prototipos Secundarios en Streamlit

  • perfiles_debug.py: Aplicación auxiliar de Streamlit independiente (page_title="Perfiles Debug") diseñada para depuración, diagnóstico y visualización
  de curvas de perfiles y pozos tipo.
  • app_gun_barrel.py: Script/prototipo independiente de Streamlit enfocado exclusivamente en la visualización interactiva del gráfico Gun Barrel.
  ──────
  │ Note
  │ El resto del código bajo el directorio src/ (como src/plots/map_plot.py o src/loaders/inventario_loader.py) está desacoplado de la UI: se encarga
  │ exclusivamente de la lógica de negocio, filtros, procesamiento de datos y generación de objetos Plotly puros sin dependencias de Streamlit.

────────────────────────────────────────────────────────────
> quiero el listado de todo el codigo y la logica de negocia asociada

○ Thought for 7.5s (Initial inspection of the workspace reveals `app.py`, `app_gun_barrel.py`, and `map_enhancements.py`. Suspecting `app.py` contains t...)
● Ran (Get-ChildItem -Path .\src -Recurse -File | Select-Object FullName)
● Explored 7 files (inventario_loader.py, inventory_filters.py, gun_barrel_plot.py, +4)
● Ran 5 commands (+3 · Get-ChildItem -Path . -Directory | Select-Object Name · Get-ChildItem -Path .\Documentacion -Recurse -File | Select-Object FullName)
● Explored 1 file (definicion_proceso_negocio.md) (ctrl+o to expand)

▸ Thought for 14s

  A continuación se detalla el listado completo de los archivos de código del proyecto y la lógica de negocio petrolera/técnica asociada a cada uno.
  ──────
  ### 1. Directorio Raíz: Aplicación e Interfaces

   Archivo             │ Rol en el Sistema                                    │ Lógica de Negocio Asociada
  ─────────────────────┼──────────────────────────────────────────────────────┼───────────────────────────────────────────────────────────────────────────
   app.py              │ Orquestador principal monolítico en Streamlit        │ • Gestión de Versiones y Promoción: Permite alternar entre fuentes ACTUAL
                       │ (~33.000 líneas).                                    │ e HISTORICO (por año y versión) y gestionar la promoción de inventarios
                       │                                                      │ con verificación de firmas SHA-256.• Marcos Regulatorios: Conmuta entre
                       │                                                      │ marcos SEC y PRMS, ajustando dinámicamente las categorías de reservas
                       │                                                      │ (PD, PDNP, PND, PRO, POS, etc.).• Enriquecimiento de Pozos: Cruza en
                       │                                                      │ memoria el inventario con archivos pivot (01_Hub y AdR.xlsx y
                       │                                                      │ 00_GOR_PoTi.xlsx) para asociar HUB, Tipo de Área, AdR, GOR y Pozo Tipo.•
                       │                                                      │ Mapeo Espacial: Renderiza trayectorias de pozos (Boca → Landing Point →
                       │                                                      │ Ending Point) y capas de incertidumbre/concesiones KMZ.• Cruce Reservas
                       │                                                      │ vs Plan Anual (PA): Emparejamiento de pozos del inventario contra el plan
                       │                                                      │ de actividad según fecha de Puesta en Marcha (PEM) y estado de madurez.•
                       │                                                      │ Balances de Reservas y Recursos (RES-REC): Cuadros de volúmenes, cambios
                       │                                                      │ de reservas y balances por categoría.• Técnicos / Pozos Tipo:
                       │                                                      │ Visualización y cálculo de curvas de producción pronosticadas.
   map_enhancements.py │ Módulo desmontable de extensiones geoespaciales.     │ • Etiquetas AdR Destacadas: Calcula el centroide / mediana de los Landing
                       │                                                      │ Points de pozos agrupados por Área de Recolección (AdR) para posicionar
                       │                                                      │ etiquetas y conteos.• Reproductor Temporal de Desarrollo: Animación
                       │                                                      │ interactiva por Año de PEM (modo acumulado o anual) para visualizar la
                       │                                                      │ evolución del desarrollo del campo.• Control de Capas Rápidas:
                       │                                                      │ Activación/desactivación de límites de concesiones, fluidos y trazas
                       │                                                      │ directas (rama LP → EP).
   app_gun_barrel.py   │ Prototipo / visor independiente de Gun Barrel.       │ • Corte Transversal Estratigráfico (Gun Barrel): Proyección bidimensional
                       │                                                      │ para evaluar el espaciamiento horizontal y vertical entre ramas de pozos
                       │                                                      │ en formaciones no convencionales (Vaca Muerta), ordenados según la
                       │                                                      │ columna estratigráfica (Cocina, Berriasiano, Orgánico Sup/Med/Inf).
   perfiles_debug.py   │ Herramienta de diagnóstico de curvas de producción.  │ • Auditoría de Curvas de Pozos Tipo: Inspección directa de perfiles de
                       │                                                      │ declinación mensual de Gas (Km³/d) y Petróleo (m³/d), comprobación de
                       │                                                      │ saltos y consistencia de tablas Excel.
   test_import.py      │ Script de smoke test.                                │ • Verificación básica de resolución del árbol de dependencias e
                       │                                                      │ importación limpia de casos de uso.
  ──────
  ### 2. Directorio src/: Capa de Dominio y Servicios Especializados

   Archivo                          │ Rol en el Sistema                       │ Lógica de Negocio Asociada
  ──────────────────────────────────┼─────────────────────────────────────────┼───────────────────────────────────────────────────────────────────────────
   src/loaders/inventario_loader.py │ Cargador y normalizador de inventarios. │ • Extracción Multi-hoja: Detecta esquemas modernos (Inventario-Crono) y
                                    │                                         │ legados (DATOS), además de leer parámetros de concesión en la hoja Inicio
                                    │                                         │ (Área, Fluido Principal, Trimestre, UMR ID, AdR, Fin de Concesión).•
                                    │                                         │ Sanitización de Coordenadas: Valida coordenadas Gauss-Krüger / planas
                                    │                                         │ para Boca, Landing Point (LP) y Ending Point (EP).• Grosor
                                    │                                         │ Estratigráfico: Asigna grosores visuales automáticos a las trayectorias
                                    │                                         │ en función de la profundidad o nivel de landing.• Detección de Cambios:
                                    │                                         │ Evalúa transiciones entre CatRes_Previa y CatRes_Nueva para registrar
                                    │                                         │ banderas de migración de reservas.
   src/filters/inventory_filters.py │ Motor de filtrado del inventario.       │ • Filtrado Multidimensional: Aplica cortes lógicos concurrentes sobre el
                                    │                                         │ inventario por: Concesión/Área, Ejercicio, Fluido (Gas/Oil), Archivo
                                    │                                         │ fuente, Trimestre, Formación/Nivel, Categoría de Reserva, Pad (locación
                                    │                                         │ superficial), Pozo DBU individual, Año PEM, Zona geográfica y Pozos con
                                    │                                         │ cambio de categoría.
   src/plots/map_plot.py            │ Generador de mapas de pozos (Plotly).   │ • Geometría de Trayectorias Dirigidas: Construye polilíneas vectorizadas
                                    │                                         │ uniendo Boca → LP → EP separadas por puntos de ruptura (None) para
                                    │                                         │ optimizar el rendimiento gráfico con Scattergl.• Gestión de Leyendas y
                                    │                                         │ Paletas: Asigna colores estandarizados según normas de la compañía tanto
                                    │                                         │ para categorías de reservas (SEC/PRMS) como para zonas de landing.•
                                    │                                         │ Polígonos de Concesión y Densidad de Etiquetas: Dibuja límites de bloques
                                    │                                         │ y aplica algoritmos de muestreo para evitar saturación de texto sobre los
                                    │                                         │ pads.
   src/plots/gun_barrel_plot.py     │ Generador de diagramas Gun Barrel.      │ • Mapeo de Bandas Verticales: Transforma los niveles estratigráficos
                                    │                                         │ cualitativos en cotas relativas en el eje Y espaciadas uniformemente.•
                                    │                                         │ Posicionamiento Este-Oeste: Ubica los pozos en el eje X según su
                                    │                                         │ coordenada LP Este-Oeste para analizar densidades de perforación y well
                                    │                                         │ interference.
   src/pozos_tipo_consolidador.py   │ Consolidador de Pozos Tipo (Type        │ • Curvas Tipo: Parsea y unifica perfiles de producción mensual proyectada
                                    │ Wells).                                 │ (Gas Km³/d y Oil m³/d).• Factores Económicos y de Proceso: Extrae
                                    │                                         │ factores de encogimiento y subproductos (Factor Fasb/BdP, Factor NGL/BdP,
                                    │                                         │ Factor Gasol/BdP).• Parámetros de Declinación Arps: Lee parámetros de
                                    │                                         │ ajuste de curvas (tasa inicial Qi/Qmax, exponente b, tasas de declinación
                                    │                                         │ anual Dei, Def y tiempo de quiebre/switch).
   src/utils/export_helpers.py      │ Exportación de artefactos gráficos.     │ • Serializa figuras de Plotly a bytes PNG de alta resolución (utilizando
                                    │                                         │ plotly.io / kaleido) para descarga de reportes y presentaciones técnicas.
   src/utils/text_helpers.py        │ Helpers de formato y rotulado.          │ • Genera títulos contextuales dinámicos resumiendo el estado activo de
                                    │                                         │ los filtros (Área única, Fluido, Trimestre, Nivel y Categoría
                                    │                                         │ seleccionada).
  ──────
  ### 3. Directorio tests/: Validación Automatizada de Reglas de Negocio

  El conjunto de pruebas automatizadas documenta y valida los invariantes del negocio:

  • Inventario y Carga: tests/test_inventario_loader.py, tests/test_inventory_upload.py, tests/test_inventory_reload_semantics.py.
  • Versionado y Promoción: tests/test_source_versions.py, tests/test_source_version_selector.py, tests/test_inventory_promotion.py.
  • Clasificaciones y Balances: tests/test_classifications.py, tests/test_classification_summary.py, tests/test_category_balance.py.
  • Cruce con Plan Anual (PA): tests/test_pa_matching.py, tests/test_pa_analysis.py, tests/test_pa_dashboard.py.
  • Volúmenes de Reservas y Recursos: tests/test_resrec_volume_table.py, tests/test_resrec_volume_summary.py.
  • Pozos Tipo y Gráficos: tests/test_pozos_tipo_consolidador.py, tests/test_gun_barrel_plot.py, tests/test_visualization_colors.py.
  ──────
  ### Resumen de Conceptos Clave del Negocio

  │ Diagram exceeds terminal width (169 > 156 cols)
  │ Displayed as code block. Widen terminal to view inline.

    flowchart LR
        A["Archivos Fuente Excel<br/>(01-Inventarios / HISTORICO)"] --> B["inventario_loader.py<br/>(Normalización y Metadatos)"]
        C["00-Archivos_Pivot<br/>(Hub/AdR y GOR)"] --> D["app.py<br/>(Enriquecimiento de Pozos)"]
        B --> D
        D --> E["inventory_filters.py<br/>(Filtros Multicriterio)"]
        E --> F["map_plot.py / map_enhancements.py<br/>(Mapeo Espacial 2D y Animación)"]
        E --> G["gun_barrel_plot.py<br/>(Corte Gun Barrel)"]
        E --> H["Módulo PA<br/>(Cruce vs Plan Anual)"]
        E --> I["Módulo RES-REC<br/>(Balances Volumétricos)"]
        J["02-Agrupa Pozos<br/>(Curvas Declinación)"] --> K["pozos_tipo_consolidador.py<br/>(Consolidación Pozos Tipo)"]
        K --> D

  1. Pozo DBU / Pad: Identificador único del pozo en la base de datos corporativa y la plataforma o locación superficial (Pad) desde la cual se perforan
  varios pozos horizontales.
  2. Trayectoria Dirigida (Boca → LP → EP): Superficie (Boca), punto donde la trayectoria ingresa a la formación productiva (Landing Point) y fin de rama
  horizontal (Ending Point).
  3. Niveles / Landings: Formaciones geológicas del reservorio no convencional (ej. Berriasiano, Cocina, Orgánico Superior/Medio/Inferior).
  4. SEC vs PRMS: Marcos normativos internacionales que rigen el grado de certeza técnica y comercial de las reservas (Probadas Desarrolladas/No
  Desarrolladas, Probables, Posibles y Recursos Contingentes).
  5. Cruce Reservas vs PA: Validación de que los pozos planificados para perforar en el Plan Anual cuenten con respaldo de reservas certificadas asignadas.