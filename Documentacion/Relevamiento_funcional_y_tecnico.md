# Relevamiento funcional y técnico de App Reservas

**Fecha:** 20/10/2026
**Repositorio:** `App_Mapeo_Inventario_Reservas`
**Rama observada:** `feature/356065-revamping`
**Alcance:** describir el comportamiento implementado en el código y la ejecución local. Este relevamiento no evalúa ni prioriza mejoras.

## 1. Resumen ejecutivo

La aplicación es un tablero Streamlit para explorar inventarios de pozos y relacionarlos con varias fuentes de Reservas, Recursos, Pozos Tipo y perfiles técnicos. Usa filtros comunes del inventario y presenta tablas, indicadores, mapas y gráficos.

La entrada principal es [app.py](../app.py). La mayor parte de la navegación y la lógica está concentrada allí; algunos procesos están separados en módulos bajo `src/`, por ejemplo lectura/normalización de inventarios, consolidación de Pozos Tipo y armado de gráficos.

Las fuentes de negocio permanecen en la carpeta de datos indicada al iniciar la app. Los resultados intermedios se mantienen en memoria durante la sesión y algunos se serializan a archivos `.pkl` locales para reutilizarlos entre ejecuciones.

## 2. Por qué la primera carga demora

En el arranque se realizan varios trabajos antes de que todas las vistas queden listas:

1. Se lee y normaliza el inventario activo, salvo que exista una caché persistente válida.
2. Se buscan y consolidan las curvas y parámetros de Pozos Tipo.
3. Se prepara la base de Pozos Tipo para los escenarios y unidades que se consultan luego.
4. Se preparan opciones de filtros y se enriquece la vista con datos del archivo de HUB/AdR.
5. Se precargan las bases técnicas de **SEC y PRMS**, aunque el selector global tenga un solo marco activo.
6. Se carga la base RES-REC del marco activo y se procesan las secciones de la página.

La navegación principal usa `st.segmented_control` para seleccionar una sección. Dentro de Mapeo de Inventario se usan `st.tabs(on_change="rerun")` y comprobaciones de `.open` para condicionar el contenido de cada subpestaña. Por eso, el comportamiento vigente no se debe resumir como “todas las pestañas siempre se renderizan”: el código limita la ejecución de esos bloques, aunque queda pendiente validar los tiempos de primera apertura y los reruns con las fuentes reales. Hay comentarios antiguos cerca de ese código que todavía afirman que todas las subpestañas se renderizan al inicio.

El inventario de funciones, estado/configuración y el plan de modularización gradual están en el [inventario y plan de `app.py`](./Inventario_y_plan_modularizacion_app.md).

La carpeta observada de `02-Agrupa Pozos` contiene numerosos Excel. La aplicación inspecciona sus hojas, identifica encabezados y consolida filas por `UMR ID`; además, hace una precarga tanto de SEC como de PRMS. La lectura, normalización, uniones, transformaciones y figuras usan memoria y CPU.

Después de la primera ejecución, los `.pkl` persistentes evitan parte de la relectura y consolidación. No hacen que el proceso sea instantáneo: hay que verificar firmas de fuentes y, cuando se reutiliza un `.pkl`, cargar y deserializar los objetos en memoria. Además, las cachés `st.cache_data` y `st.session_state` viven en el proceso/sesión y tienen un ciclo de vida distinto al de los archivos `.pkl`.

La app incluye una sección plegable **Diagnóstico performance** que muestra duración del rerun, tiempos medidos por etapa, filas filtradas, tamaño de fuentes/dataframe y cantidad de trazas Plotly.

## 3. Qué es el `.pkl` que genera la app

`.pkl` es un archivo de **pickle**, un formato binario que serializa objetos Python. En esta aplicación se usa como caché local de resultados derivados de Excel, no como archivo fuente.

No es equivalente a SQLite:

| `.pkl` de esta aplicación | SQLite |
|---|---|
| Guarda objetos Python serializados, por ejemplo `DataFrame` de pandas. | Guarda tablas en una base relacional consultable con SQL. |
| Se carga el objeto serializado para volver a tenerlo disponible en Python. | Se consultan filas/columnas según tablas e índices. |
| No ofrece por sí mismo consultas SQL, índices, transacciones o edición multiusuario. | Ofrece esas capacidades propias de una base de datos. |

Los cachés persistentes identificados incluyen:

- `inventory_*.pkl`: `DataFrame` de pozos normalizado y `DataFrame` de geometría de polígonos.
- `pozos_tipo_*.pkl`: curvas y parámetros consolidados de Pozos Tipo.
- `tecnicos/agrupa_pozos_*.pkl`: base consolidada y diagnósticos de archivos técnicos por marco.
- `visual_payloads/pt_fig_cache__*.pkl`: resultados/figuras visuales de Pozos Tipo ya calculados.

Por defecto los cachés se guardan en `.cache_mapa_inventario` dentro del clon, ignorada por Git. `MAPEO_CACHE_DIR` permite configurar una ruta absoluta distinta, por ejemplo una carpeta local escribible por la cuenta de un servicio. `MAPEO_DATA_DIR` configura por separado la ubicación de los Excel/KMZ. Los nombres de caché incluyen una firma metadata-only de sus fuentes (nombres, tamaños y `mtime_ns`); si cambia, se crea otra entrada. Una sustitución que preserve exactamente tamaño y timestamp no se detecta sin leer el contenido completo. La app conserva los Excel originales como fuentes de verdad; borrar estos `.pkl` no borra los Excel y provoca que la parte correspondiente se genere otra vez.

Como cualquier archivo pickle, debe tratarse como un archivo local de confianza: la app espera sus propios cachés, no archivos `.pkl` recibidos de terceros.

## 4. Flujo de datos general

1. **Selección de fuentes:** se usan las carpetas `ACTUAL` o, si se activa el selector avanzado, una fuente histórica de Inventario, Agrupa Pozos y/o RES-REC.
2. **Marco:** el usuario elige SEC o PRMS. El marco determina qué columnas de categorías se usan para el inventario y cuál carpeta RES-REC/Técnica se consulta.
3. **Lectura y normalización del inventario:** `src/loaders/inventario_loader.py` reconoce la hoja `Inventario-Crono` y también el formato legado `DATOS`. Completa columnas faltantes, obtiene datos de la hoja `Inicio` y del nombre del archivo, normaliza texto, números y fechas, calcula `CambioFlag`/`CambioDetalle` y prepara el grosor por nivel. El normalizador descarta filas sin `Pozo DBU` o sin coordenadas de Boca, LP y EP.
4. **Vista activa:** se deriva `Categoria_Activa` desde la categoría nueva o previa y desde el marco SEC/PRMS. Se determina el grupo de color y la etiqueta seleccionada.
5. **Enriquecimiento:** se cruza el inventario con la fuente pivot `01_Hub y AdR.xlsx`; otros módulos leen `00_GOR_PoTi.xlsx`, archivos KMZ y PA.
6. **Filtros comunes:** se aplican criterios del sidebar al inventario. Las listas incluyen HUB, tipo de área, AdR, área, fluido, archivo fuente, tipo de inventario, UMR ID, trimestre, nivel, PoTi, categoría, PAD, pozo, año, zona y tipo de cambio. Los filtros se aplican mediante el formulario **Aplicar filtros**; también existe **Limpiar filtros** y el criterio de solo cambios.
7. **Salidas:** las pestañas consumen la selección filtrada para sus indicadores, visualizaciones, tablas y exportaciones.

### Fuentes principales

| Fuente | Uso funcional observado |
|---|---|
| `01-Inventarios/` | Base de pozos y atributos/categorías del inventario; contiene ACTUAL e históricos. |
| `00-Archivos_Pivot/01_Hub y AdR.xlsx` | Enriquecimiento y clasificación HUB/AdR/tipo de área. |
| `00-Archivos_Pivot/00_GOR_PoTi.xlsx` | Asociación de GOR a PoTi para la vista de mapa GOR PoTi. |
| `02-Agrupa Pozos/` | Curvas de Pozos Tipo y bases/perfiles técnicos; separa SEC y PRMS. |
| `03-RES-REC/` | Volúmenes de Reservas y Recursos, por SEC o PRMS, incluyendo formatos `.xlsx`, `.xlsm` y `.xlsb`. |
| `04-Poligonos KMZ/` | Áreas, fluidos y zonas de incertidumbre representadas como geometrías/capas. |
| `05-PA/DATOS PA.xlsx` | Posiciones/pozos PA, fecha PEM y claves para relacionar con el inventario. |

## 5. Navegación y comportamiento funcional

### Selector global y filtros

- **Marco SEC/PRMS:** determina las columnas de categoría vigentes para la vista.
- **Ver categoría NUEVA/PREVIA:** cambia la categoría usada para análisis y visualización.
- **Color por:** categoría, landing/nivel, área, PoTi o año.
- **Etiqueta por:** PAD, pozo o ninguna.
- **Versiones:** por defecto se usa ACTUAL. El selector avanzado permite escoger de forma independiente una versión histórica para Inventario, Agrupa Pozos y RES-REC. La pantalla avisa cuando alguna fuente no es ACTUAL.
- Los filtros globales se comparten entre las secciones que trabajan sobre el inventario.

### 5.1 Mapeo de Inventario

Contiene las subpestañas **Mapa**, **Gun Barrel**, **Mapa de EUR** y **Datos**.

- **Mapa:** representa pozos como trayectorias con coordenadas de Boca, LP y EP; puede agregar polígonos, leyendas, etiquetas y capas KMZ. Incluye localizador por uno o varios pozos/PAD, opción de acercamiento y controles QA/QC. El color se aplica según la variable global y se pueden resaltar cambios entre categorías previa/nueva.
- **Indicadores:** muestra pozos, PAD, landings y longitud promedio ponderada. Para este KPI, primero consolida las repeticiones de un Pozo DBU mediante la mediana de su longitud y luego promedia los pozos considerados. La lógica del mapa/KPI excluye categoría UPS y la variante `Oil | UPS`/`Gas | UPS`.
- **Balance y actividad:** incluye el balance por categorías, gráficos/tablas de actividad y controles de QA/QC relacionados con coordenadas, geometría y cambios.
- **Gun Barrel:** representa los pozos por bandas de landing con `Coord_E-O_LP` en el eje X. El orden predeterminado de bandas es BerrS, COC, COC_2 y OS1. Color, etiqueta y resaltado de cambios dependen de la selección activa.
- **Mapa de EUR:** usa `EUR_OIL` y/o `EUR_FASB`, calcula indicadores sobre valores positivos de la selección filtrada y permite elegir variable y sistema métrico/imperial. En imperial aplica el factor de conversión implementado en el código; la vista también admite controles y detalle asociados a la selección.
- **Datos:** muestra la tabla correspondiente a los datos filtrados o completos disponibles en la vista y permite descargar datos en formatos tabulares/Excel.
- **RESERVAS vs PA:** aparece como sección desplegable en el contexto del mapeo. Lee la hoja `PA` de `05-PA/DATOS PA.xlsx`, calcula año/mes/trimestre y días al PEM; clasifica estados PEM. Para relacionar PA con inventario primero usa `UMR ID + Pozo DBU`; como respaldo usa Pozo DBU solo si identifica un único pozo en el inventario. Muestra resumen, mapa, evolución temporal, detalle y controles QA/QC, además de conclusiones ejecutivas.

### 5.2 Pozos Tipo

Contiene **Datos y Curvas PoTi**, **Mapa GOR PoTi** y **Mapa EUR PoTi**.

- El consolidador [src/pozos_tipo_consolidador.py](../src/pozos_tipo_consolidador.py) busca recursivamente archivos Excel de la fuente seleccionada y hojas cuyo nombre corresponde a Pozos Tipo.
- En cada hoja localiza el periodo y pares de columnas Gas/Oil por curva. El periodo debe ser numérico y al menos una de las tasas de Gas/Oil debe tener un valor numérico. Extrae también `P Tipo` y parámetros como `Incr_P50/P90`, `Factor Fasb/BdP`, `Factor NGL/BdP` y `Factor Gasol/BdP`.
- **Datos y Curvas PoTi:** presenta resumen por Pozo Tipo, curvas y detalles. Ofrece escenario P90/P50 y sistema métrico/imperial. Para P50 el código escala tasas con `1 + Incr_P50/P90`; convierte tasas en EUR multiplicando por 30,4167 días promedio por mes y dividiendo por 1000. También calcula representaciones imperiales y métricas derivadas.
- **Mapa GOR PoTi:** toma el dato `GOR_PoTi` enlazado a PoTi desde el archivo pivot y lo representa sobre los pozos del inventario filtrado. Informa si la fuente no se cargó o hay PoTi con valores GOR conflictivos.
- **Mapa EUR PoTi:** toma el resumen de EUR producido por las curvas y lo relaciona con filas del inventario mediante `P Tipo`. Permite seleccionar unidades, escenario, variable, paleta y estilo de mapa (color por EUR o burbujas).

### 5.3 Volúmenes RES-REC

- Elige carpeta SEC o PRMS y carga los Excel compatibles. Busca de manera flexible la hoja equivalente a `Reservas y Recursos`, detecta encabezados y nombres de columnas variantes.
- Filtra la base por los `UMR ID` presentes en el inventario filtrado, y adjunta atributos de contexto del inventario.
- Presenta por separado **GROSS** y **NET**. En cada bloque se puede elegir el alcance Ambos/Res/Rec y el tipo de volumen disponible: métrico, imperial o BOE.
- Calcula totales/KPI por fluido y agrega volúmenes por AdR/área, Res/Rec, categoría RES y producto/fluido. Los gráficos se muestran bajo demanda.
- Puede mostrar y exportar la base RES-REC filtrada. Si la lectura consolidada no produce filas, muestra un diagnóstico por archivo.

### 5.4 Volúmenes TÉCNICOS

- Selecciona la fuente SEC o PRMS de `02-Agrupa Pozos`.
- Por archivo busca la hoja `Salida_Inventario`, detecta la fila de encabezado encontrando `UMR ID` en las primeras 40 filas, normaliza la clave y descarta filas sin UMR válida.
- Filtra la base técnica por las UMR presentes en el inventario actual y agrega contexto como AdR, área, fluido principal y fecha de fin de concesión.
- Permite elegir unidades **Volumen Métrico**, **Volumen Imperial** o **Volumen BOE**, y horizonte **FIN DE VIDA UTIL** o **FIN DE CONCESION**. Cuando se elige fin de concesión, separa filas posteriores a esa fecha del conjunto principal.
- Incluye filtros de Pozo/Perfil y `Cat_Actual`, rango mensual con botón para aplicar fechas, resúmenes, perfiles y opciones de descarga TXT/Excel. La vista expone advertencias y diagnósticos de lectura/preparación cuando corresponde.

## 6. Arquitectura técnica observada

- **Interfaz/ejecución:** Streamlit; cada interacción puede ejecutar nuevamente el script de la aplicación. Se usa `st.session_state` para selecciones y cachés asociados a la sesión.
- **Datos:** pandas para lectura, limpieza, normalización, uniones, agrupamientos y filtros; NumPy para cálculos vectorizados.
- **Gráficos:** Plotly. Los módulos `src/plots/map_plot.py` y `src/plots/gun_barrel_plot.py` construyen las figuras de mapas y Gun Barrel. El mapa agrupa varios pozos en trazas por grupo/color en lugar de crear una traza separada para cada segmento.
- **Excel:** `openpyxl` para los formatos Excel OOXML, `pyxlsb` para `.xlsb` en RES-REC y `xlrd` donde el lector técnico acepta `.xls`.
- **Geometría:** KMZ se procesa como contenedor ZIP/KML y se usan coordenadas; `pyproj` permite transformar coordenadas cuando se solicita. El código del mapa indica que no necesita `geopandas` ni `shapely`.
- **Exportaciones:** construye archivos en memoria con `BytesIO`, pandas y `openpyxl`; no persiste esos archivos salvo que el usuario los descargue.
- **Puntos de entrada auxiliares:** `app_gun_barrel.py` y `perfiles_debug.py` son scripts adicionales. La navegación principal vive en `app.py`.

## 7. Rendimiento y ejecución local observada

- La primera ejecución local procesó las fuentes y dejó cachés en `.cache_mapa_inventario`; se observaron cinco archivos persistentes entre los grupos de inventario, Pozos Tipo, bases técnicas SEC/PRMS y figuras de Pozos Tipo.
- En la validación funcional se observó el mapa con métricas (por ejemplo, pozos, PAD y landings), además de filtros y subpestañas. La carga no mostró un error bloqueante.
- Se registraron `FutureWarning` de pandas relacionados con `fillna`/conversión de tipos y parseo de fechas. No bloquearon la carga; no se modificó su lógica como parte de este relevamiento.
- El proceso local fue configurado explícitamente para escuchar en `127.0.0.1:8502`, responde en `http://localhost:8502` y quedó ejecutándose en esta PC. No está configurado como servicio permanente ni accesible desde otras computadoras de la red.

## 8. Posibles líneas de mejora para investigar

Estas son hipótesis iniciales surgidas del código y de la primera ejecución local. **No son decisiones ni recomendaciones definitivas.** Antes de implementar algo habría que medir el problema, validar el impacto funcional y confirmar las prioridades con el usuario y el referente de Reservas.

| Tema | Observación que motiva investigarlo | Qué validar antes de decidir |
|---|---|---|
| Tiempo de arranque | Se cargan inventario y Pozos Tipo, se preparan filtros y el código precarga bases técnicas SEC y PRMS. Las pestañas no son diferidas. | Medir carga fría y caliente por etapa con el diagnóstico existente; distinguir demora de lectura, procesamiento, render y recuperación de caché. Evaluar el equilibrio entre arranque largo y demora al abrir por primera vez cada sección. |
| Uso y ciclo de vida de cachés | Hay varios niveles de caché en memoria y `.pkl` persistentes, incluidos objetos de datos y resultados visuales. | Medir tamaño, tiempo de lectura/deserialización, invalidación y crecimiento en distintos cambios de fuente. Comparar alternativas solo si los números muestran una necesidad; no asumir que SQLite reemplaza automáticamente esta función. |
| Validez de caché ante cambios de fuentes | Las firmas de algunas fuentes usan nombre, tamaño y fecha de modificación para decidir si reutilizan el resultado. | Comprobar cómo se comporta OneDrive al sincronizar/reemplazar archivos y definir qué garantía de detección de cambios necesitan los usuarios. |
| Mantenibilidad | La mayor parte de la navegación, reglas y renderizado está concentrada en `app.py`. | Identificar límites funcionales y dependencias entre secciones; evaluar una separación gradual acompañada por pruebas, sin refactorizar antes de conocer el comportamiento esperado. |
| Diagnóstico de errores de lectura | Hay lectores que registran diagnósticos por archivo, y otros caminos de lectura/caché que devuelven valores vacíos o ignoran excepciones. | Distinguir archivo opcional ausente, archivo inválido y falla de lectura; acordar qué información funcional debe ver el usuario y qué debe quedar en logs. |
| Advertencias de pandas | En la primera carga aparecieron `FutureWarning` sobre conversión con `fillna` y fechas. | Confirmar si alteran resultados con las versiones de pandas elegidas y crear casos de prueba para conservar el resultado esperado antes de cambiar esas transformaciones. |
| Validación de reglas de negocio | Hay reglas de clasificación, filtros SEC/PRMS, conversión de unidades, escenario P50/P90, horizonte FVU/FC y cruces por UMR/Pozo DBU. | Revisar fórmulas, unidades, excepciones y ejemplos representativos con el referente funcional. No cambiar cálculos basándose solo en nombres de columnas o en la implementación actual. |
| Acceso compartido | La ejecución local actual está restringida a `127.0.0.1`; no es un servicio multiusuario. | Si se quisiera acceso LAN/productivo, primero acordar usuarios/roles, autenticación, datos permitidos, disponibilidad, plataforma y aprobación de TI. Cambiar el bind o abrir firewall no resuelve por sí solo esos requisitos. |

## 9. Límites del relevamiento

Este documento describe el comportamiento presente, no certifica la definición funcional de negocio, los cálculos contra una norma oficial, la calidad de cada archivo ni el resultado esperado por el área de Reservas. Las líneas anteriores son temas para investigar y no implican que se deban implementar. La prioridad y las decisiones quedan pendientes de evidencia, pruebas y validación con los referentes.

## 10. Seguimiento de las líneas de mejora

Las hipótesis de la sección 8 se incorporaron al plan de trabajo del PBI 357083 para investigarlas con mediciones y pruebas, sin convertirlas automáticamente en cambios de código. El [plan de mejoras técnicas](Seguimiento_Epica_356065/plan-mejoras-tecnicas-357083.md) y su [bitácora](Seguimiento_Epica_356065/bitacora-mejoras-tecnicas-357083.md) registran el alcance, los cambios verificados y las preguntas pendientes de validación funcional/infraestructura.
