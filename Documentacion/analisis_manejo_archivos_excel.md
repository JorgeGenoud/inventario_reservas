# Relevamiento del manejo de archivos Excel

> **Actualización del 10/11/2026:** se agregó una gestión local para cargar lotes históricos de Inventario y promoverlos explícitamente a ACTUAL con revisión, respaldo y registro. El resto de este documento conserva la fotografía anterior a esta implementación; el flujo, las pruebas y sus límites actuales están en [Gestión de Inventario](gestion_inventario_carga_y_promocion.md) y el [README](../README.md#carga-de-una-versión-histórica-de-inventario).

## Alcance y conclusión

Este relevamiento describe el comportamiento visible en el código de la aplicación; no se ejecutó la app, no se abrieron ni importaron libros de negocio y no se modificaron fuentes de datos. Se revisaron la app principal y las herramientas auxiliares relacionadas con Excel.

La app principal funciona como un tablero que **lee archivos locales ya colocados en carpetas configuradas**. No se encontró un `st.file_uploader` ni un flujo que reciba un libro desde el navegador y persista sus registros. Los controles «Actualizar Inventario», «Actualizar Pozos Tipo», «Actualizar RES-REC» y «Actualizar Agrupa Pozos» invalidan distintas cachés y vuelven a leer fuentes existentes; no suben ni escriben sobre los Excel fuente.

La entrada principal es [`app.py`](../app.py#L149). `MAPEO_DATA_DIR` puede cambiar la raíz de datos y `MAPEO_CACHE_DIR` la ubicación de caché; por defecto se usan las carpetas del proyecto y `.cache_mapa_inventario` ([`settings.py`](../src/config/settings.py#L12), [`paths.py`](../src/cache/paths.py#L6)). Los resultados se enriquecen en memoria y algunas bases derivadas se serializan como `.pkl`; las descargas se generan como archivos nuevos. No se observó escritura de vuelta a los libros fuente.

## Selección de fuentes y carga

En la barra lateral, «Versiones de datos» usa ACTUAL por defecto. La selección avanzada permite elegir Inventario, Agrupa Pozos y RES-REC por año y versión bajo `HISTORICO/<año>/<versión>` ([`app.py`](../app.py#L13218), [`source_version_selector.py`](../src/ui/components/source_version_selector.py#L46)). El selector enumera versiones con búsqueda recursiva y orden natural ([`source_versions.py`](../src/loaders/source_versions.py#L17)); al cambiar la combinación de fuentes se limpia estado de sesión derivado, pero se conservan cachés persistentes ([`app.py`](../app.py#L192)).

### Inventario

La ruta es `01-Inventarios` (ACTUAL o una carpeta histórica seleccionada). El loader acepta un archivo individual o los Excel ubicados **directamente** en la carpeta; incluye `.xlsx` y `.xlsm`, ignora temporales `~$` y no busca recursivamente ([`inventario_loader.py`](../src/loaders/inventario_loader.py#L17), [`app.py`](../app.py#L14128)).

El comportamiento depende de si se pasa un archivo individual o una carpeta:

- Para un **archivo individual**, si existe `DATOS` se usa ese formato legado: columnas `A:R` para pozos y `T:U` para coordenadas de polígono. Si no existe `DATOS`, se intenta `Inventario-Crono`, con encabezado en la segunda fila (`header=1`).
- Para una **carpeta**, el flujo multiarchivo solo intenta `Inventario-Crono` en cada libro y agrega las filas válidas; no procesa libros que tengan solo `DATOS`. Esta es la ruta habitual de la app principal.
- La hoja opcional `Inicio` aporta Area, Fluido Principal, Trimestre, UMR ID, AdR y Fin de Concesión; también se extrae `Ejercicio` del nombre del archivo. En el formato legado no se pasa el UMR ID de `Inicio` al normalizador.
- El normalizador recorta encabezados y textos, crea con valor vacío columnas requeridas/opcionales que falten, completa metadatos cuando están disponibles, convierte fechas y números con errores a nulos, deriva Año desde PEM cuando falta y calcula `Grosor`, `CambioFlag` y `CambioDetalle`.
- Finalmente descarta filas sin `Pozo DBU` o sin alguna coordenada de Boca, LP o EP. En el formato legado también normaliza las coordenadas del polígono y descarta pares no numéricos.

La lógica está en [`_normalize_dataframe`](../src/loaders/inventario_loader.py#L237), [`_read_inventory_sheet`](../src/loaders/inventario_loader.py#L318), [`_read_legacy_file`](../src/loaders/inventario_loader.py#L338) y [`load_inventory_data`](../src/loaders/inventario_loader.py#L359). No se exige que todas las columnas estén presentes: las faltantes se crean vacías. La concatenación no elimina pozos repetidos entre libros.

Errores/casos inválidos: una extensión no aceptada o una ruta inexistente produce `FileNotFoundError`; un archivo sin hojas/datos compatibles o una carpeta sin libros válidos produce `ValueError`/`FileNotFoundError`. La lectura de `Inicio` y de `Inventario-Crono` captura excepciones y puede omitir metadatos o devolver `None` sin mostrar la causa original. Un error leyendo `DATOS` puede propagarse.

### Otras fuentes leídas por la app principal

| Fuente y uso | Hoja/formato y validaciones/normalización | Repetidos y fallos |
|---|---|---|
| **GOR de Pozo Tipo**: `00-Archivos_Pivot/00_GOR_PoTi.xlsx`; se une al inventario por `P Tipo` ([`app.py`](../app.py#L231), [`app.py`](../app.py#L14721)). | Lee `GOR_PoTi`. Tolera alias de columnas para PoTi y GOR; normaliza claves textuales, convierte GOR a número y elimina filas sin clave o sin valor numérico ([`app.py`](../app.py#L334), [`app.py`](../app.py#L384), [`app.py`](../app.py#L598)). | Repetidos con el mismo valor se consolidan; si un PoTi tiene varios valores, se informa el conflicto y se conserva una fila para evitar multiplicar pozos. Sin archivo, hoja o filas válidas, el GOR queda vacío y el tablero puede seguir. La caché depende de tamaño y `mtime` del archivo. |
| **HUB / AdR**: `00-Archivos_Pivot/01_Hub y AdR.xlsx`; enriquece la vista del inventario por `Archivo_Origen + UMR ID` ([`app.py`](../app.py#L318), [`app.py`](../app.py#L14166)). | Lee `AREAS`; detecta el encabezado dentro de las primeras 25 filas buscando Archivo_Origen, UMR ID, AdR y Area. Los encabezados toleran variantes; HUB, Tipo de Área y Tipo Inventario son opcionales. Normaliza nombre de archivo y UMR para el cruce ([`app.py`](../app.py#L645), [`app.py`](../app.py#L756), [`app.py`](../app.py#L876)). | Descarta claves vacías y conserva la primera fila por par archivo/UMR, registrando cantidad de duplicados. Si falta la fuente, hoja o campos requeridos, informa el problema y el cruce deja los atributos sin dato. |
| **Pozos Tipo**: se carga bajo demanda al entrar en esa sección y reutiliza la carpeta de inventario activa ([`app.py`](../app.py#L1305), [`app.py`](../app.py#L14135)). | Recorre recursivamente `*.xls*`, ignora `~$` y procesa hojas con nombres equivalentes a `PozosTipo`/`Pozos Tipo`; lee sin encabezado y espera periodos en la columna I y pares Gas/Oil desde J-K. Convierte periodos y valores a número, descarta encabezados/filas sin datos y extrae parámetros por archivo y P Tipo ([`pozos_tipo_consolidador.py`](../src/pozos_tipo_consolidador.py#L306), [`pozos_tipo_consolidador.py`](../src/pozos_tipo_consolidador.py#L380)). | Errores de apertura/lectura se imprimen y se omite el archivo/hoja. Las curvas se concatenan; los parámetros repetidos por archivo + P Tipo se reducen con `drop_duplicates`, pero no se deduplican todas las filas de curvas. |
| **Agrupa Pozos / Volúmenes Técnicos**: `02-Agrupa Pozos/<SEC|PRMS>` de la fuente ACTUAL o histórica ([`app.py`](../app.py#L9008), [`app.py`](../app.py#L25511)). | Acepta `.xlsx`, `.xlsm`, `.xls` en el nivel superior; excluye `~$`. Busca una hoja equivalente a `Salida_Inventario`, detecta `UMR ID` en las primeras 40 filas, limpia encabezados y elimina registros sin UMR. Usa `xlrd` para `.xls` y `openpyxl` para los demás ([`app.py`](../app.py#L9017), [`app.py`](../app.py#L9209)). | Cada archivo devuelve diagnóstico; si no se carga ninguno, la pantalla muestra error y tabla de diagnósticos. Concatena archivos sin deduplicar filas. Si el backend configurado es DuckDB, la sección puede consultar un snapshot Parquet en vez de leer Excel ([`app.py`](../app.py#L25546)). |
| **RES-REC / Volúmenes RES-REC**: `03-RES-REC/<SEC|PRMS>` de la fuente ACTUAL o histórica ([`app.py`](../app.py#L11612), [`app.py`](../app.py#L24977)). | Acepta `.xlsx`, `.xlsm`, `.xlsb` en el nivel superior; usa `pyxlsb` para `.xlsb`, `openpyxl` para los otros. Busca hoja equivalente a `Reservas y Recursos`, detecta encabezado en las primeras 25 filas (fallback a la fila Excel 4), limpia columnas y reconoce variantes de UMR ID. Quita filas sin UMR y añade marco/archivo origen ([`app.py`](../app.py#L11502), [`app.py`](../app.py#L11746), [`app.py`](../app.py#L11855)). | Concatena sin deduplicar. Errores de lectura y hojas/UMR no reconocidos se convierten en DataFrame vacío; si no queda base válida, la UI presenta diagnóstico por archivo ([`app.py`](../app.py#L25000)). |
| **Plan Anual (PA)**: archivo fijo `05-PA/DATOS PA.xlsx`, bajo demanda con el toggle «Cargar análisis RESERVAS vs PA» ([`app.py`](../app.py#L13880), [`app.py`](../app.py#L13674)). | Lee hoja `PA`; exige `POZO PA`, `FECHA_PEM_PA`, `UMR ID` y `Pozo DBU`. Recorta encabezados/textos, convierte fecha con `dayfirst=True` y fechas inválidas a nulo, deriva Año/Mes/Trimestre PEM, días a PEM y estado ([`app.py`](../app.py#L13360)). | El loader descarta solo filas completamente vacías en las cuatro columnas; conserva repetidos y marca los repetidos de Pozo DBU en diagnósticos. El match prioriza UMR ID + Pozo DBU y usa Pozo DBU solo si identifica un único pozo en inventario ([`matching.py`](../src/pa/matching.py#L12)). Archivo/hoja/columnas incorrectas se muestran como advertencia. |

### Herramientas auxiliares

`app_gun_barrel.py` es una pantalla Streamlit independiente: apunta a `Mapeo_Inventario_v4.2.xlsm`, lee `DATOS!A:R`, recorta encabezados, convierte Año y deriva `CambioFlag`; su caché `st.cache_data` se basa en la ruta y muestra error si el archivo no existe ([`app_gun_barrel.py`](../app_gun_barrel.py#L99)). `perfiles_debug.py` reutiliza el loader de inventario y abre el libro con `openpyxl` en modo lectura (`data_only=True`, `read_only=True`, `keep_vba=True`) para una hoja de perfiles mensual; si faltan las hojas `Inicio` o la hoja objetivo, devuelve matriz vacía ([`perfiles_debug.py`](../perfiles_debug.py#L226)).

## Cachés, actualización y efectos sobre datos

El inventario normalizado y las coordenadas de polígono tienen caché persistente `.pkl`, identificada por ruta y firma de fuente; Pozos Tipo tiene caché persistente propia. En memoria también se usan `st.cache_data` y `st.session_state` ([`inventory_cache.py`](../src/cache/inventory_cache.py#L53), [`app.py`](../app.py#L1255), [`app.py`](../app.py#L1305)). Las escrituras de caché usan un temporal y reemplazo atómico; no son escrituras a los Excel originales ([`pickle_store.py`](../src/cache/pickle_store.py#L27)).

Las firmas usan metadatos, no contenido: nombre, tamaño y `mtime_ns`; en carpetas solo consideran libros del nivel superior y excluyen temporales. Una sustitución que conserve exactamente tamaño y timestamp no se detecta ([`source_signatures.py`](../src/cache/source_signatures.py#L20)). Las cachés de GOR/HUB/PA usan argumentos de tamaño/fecha del archivo; las de Técnicos y RES-REC incluyen digest de los archivos encontrados.

Además, el loader de Inventario conserva la lista de hojas y metadatos de `Inicio` en una caché `lru_cache` indexada por ruta. Los controles de recarga examinados no la limpian: si se reemplaza un libro con la misma ruta en el mismo proceso, esa información puede seguir siendo la anterior aunque se vuelva a leer el contenido ([`inventario_loader.py`](../src/loaders/inventario_loader.py#L90), [`app.py`](../app.py#L1015)).

Los botones están en «Datos → Actualizar fuentes Excel» ([`app.py`](../app.py#L14279)):

- **Actualizar Inventario** limpia cachés persistentes de Inventario/Pozos Tipo, caché Streamlit de Inventario, estado de sesión y cachés técnicas derivadas; fuerza lectura nuevamente ([`app.py`](../app.py#L1015)).
- **Actualizar Pozos Tipo** elimina caché Streamlit y estado en sesión, pero no elimina directamente los `.pkl` persistentes ([`app.py`](../app.py#L1042)).
- **Actualizar RES-REC** limpia la caché Streamlit de RES-REC y claves `resrec_`; la firma de fuentes se vuelve a calcular ([`app.py`](../app.py#L1061)).
- **Actualizar Agrupa Pozos** limpia caché Streamlit, cachés persistentes técnicas y estado runtime ([`app.py`](../app.py#L1092)).

**Diferencias que pueden afectar la frescura de datos:** el selector de versiones valida recursivamente y considera `.xlsx/.xlsm/.xlsb/.xls`, pero algunos lectores consumen solo archivos del nivel superior y aceptan subconjuntos distintos. El loader de Inventario solo acepta `.xlsx/.xlsm`; Técnicos acepta `.xlsx/.xlsm/.xls`; RES-REC acepta `.xlsx/.xlsm/.xlsb`. Por eso un Excel que hace aparecer una versión válida en el selector puede no ser legible por el lector de esa fuente. Además, Pozos Tipo recorre recursivamente `*.xls*`, pero su firma persistente usa la firma predeterminada de Inventario (solo `.xlsx/.xlsm` de nivel superior). Cambios en libros anidados o en otras extensiones podrían no cambiar esa firma; el botón de Pozos Tipo tampoco elimina por sí mismo la caché persistente.

El cambio de fuente seleccionada limpia cachés de sesión, mientras que las fuentes se siguen considerando archivos locales; la «actualización» es invalidación/relectura, no una transacción de importación ([`app.py`](../app.py#L192), [`app.py`](../app.py#L14279)).

```mermaid
flowchart TD
    U[Usuario / responsable de datos] -->|coloca o reemplaza archivo| R[Carpeta local configurada]
    R --> S[Selector ACTUAL o HISTORICO]
    S --> I[Loader de Inventario]
    I --> F{¿Firma y caché persistente válidas?}
    F -->|sí| D[DataFrame cacheado]
    F -->|no| E[Lectura de Excel y normalización]
    E --> P[Guardar DataFrame derivado en .pkl]
    P --> D
    D --> X[Enriquecimiento HUB / GOR y filtros]
    X --> V[Secciones del tablero]
    V -->|Actualizar fuente| C[Limpiar cachés según el botón]
    C --> E
```

## Descargas

La app entrega bytes en `st.download_button`; no devuelve el libro fuente. El helper común usa `BytesIO`, `pandas.ExcelWriter(engine="openpyxl")`, exporta sin índice y limita el nombre de hoja a 31 caracteres ([`export_helpers.py`](../src/utils/export_helpers.py#L8)). Son libros nuevos `.xlsx`; no se preservan macros, fórmulas ni formato del Excel de entrada. Técnicos escribe su hoja con un writer específico. El MIME de las descargas Excel es `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`.

| Contenido | Archivo descargado | Hoja Excel |
|---|---|---|
| Cambios de categoría | `resumen_cambios.xlsx` | `Cambios` |
| Resumen QA/QC coordenada Y | `qaqc_coordenadas_y_resumen.xlsx` | `CoordsYResumen` |
| Resumen de pozos repetidos/categoría | `qaqc_pozos_repetidos_categoria_resumen.xlsx` | `ResumenConsistencia` |
| Completitud y severidad | `qaqc_completitud_resumen.xlsx`, `qaqc_completitud_severidad_resumen.xlsx` | `ResumenNulls`, `SeveridadNulls` |
| QA/QC de detalle | `qaqc_distancia_boca_landing.xlsx`, `qaqc_coordenadas_y.xlsx`, `qaqc_coordenadas_x.xlsx`, `qaqc_eur.xlsx`, `qaqc_pozos_repetidos_categoria_detalle.xlsx`, `qaqc_nulls.xlsx` | `distancia`, `coords_y`, `coords_x`, `eur`, `consistencia_pozos_categoria`, `nulls` (el helper usa `title_key`) |
| Datos filtrados | `datos_filtrados.xlsx` | `Datos` |
| Curvas de Pozos Tipo | `curvas_pozos_tipo_consolidadas.xlsx` | `PozosTipo` |
| Datos del Mapa EUR PoTi | `mapa_eur_poti_datos.xlsx` | `Mapa_EUR_PoTi` |
| Base RES-REC visible | `volumenes_res_rec_<SEC\|PRMS>.xlsx` | `Volumenes_RES_REC` |
| Detalle PA Nivel × Año × Categoría | `pa_nivel_anio_categoria.xlsx` | `PA_Nivel_Anio_Cat` |
| Datos completos de Volúmenes Técnicos | `volumenes_tecnicos_<MARCO>_<FC\|FVU>_<UNIDAD>.xlsx` | `Volumenes Tecnicos` |

Las descargas se construyen desde la tabla/vista que presenta cada sección. Para datos tabulares existen además `datos_filtrados_tabulado.txt` y el TXT de Técnicos; ambos usan tabuladores y UTF-8 con BOM. En cambio, `_to_txt` genera texto alineado de `DataFrame.to_string`, no un CSV/TSV ([`app.py`](../app.py#L1539), [`app.py`](../app.py#L1655), [`app.py`](../app.py#L11434)). Los nombres y hojas se definen en los botones de [`app.py`](../app.py#L16752), [`app.py`](../app.py#L19325), [`app.py`](../app.py#L24008), [`app.py`](../app.py#L24942), [`app.py`](../app.py#L25470), [`app.py`](../app.py#L26322) y [`pa_analysis.py`](../src/ui/sections/pa_analysis.py#L89).

```mermaid
flowchart LR
    A[DataFrame ya filtrado o resumen] --> B{Tipo de descarga}
    B -->|Excel| C[Bytes en memoria: openpyxl / .xlsx]
    B -->|TXT plano| D[DataFrame.to_string]
    B -->|TXT tabulado| E[CSV con separador TAB]
    C --> F[st.download_button: nombre + MIME Excel]
    D --> G[st.download_button: .txt]
    E --> G
    F --> H[Descarga del navegador]
    G --> H
```

## Casos a resolver antes de diseñar cambios

1. ¿La futura carga debe ser un `file_uploader` en navegador o seguirá leyendo carpetas locales/compartidas? ¿Qué formatos serán oficialmente válidos (`.xlsx`, `.xlsm`, `.xls`, `.xlsb`)?
2. ¿Qué estructura de hojas/columnas debe ser obligatoria y cuál puede mapearse por alias? ¿Un archivo con columnas faltantes se rechaza completo o se aceptan filas/columnas parciales?
3. ¿La unidad de aceptación es un libro o un lote? Ante un archivo inválido en un lote, ¿se rechaza todo el lote o solo ese libro/filas? ¿Cómo se evita una actualización parcial?
4. ¿Cómo se identifica un repetido: Pozo DBU, UMR ID, combinación UMR+Pozo, o combinación con archivo/periodo? ¿Se bloquea, se reemplaza o se conserva con diagnóstico?
5. ¿La importación reemplaza una fuente, agrega registros o crea una versión histórica? ¿Qué trazabilidad se requiere (nombre, hash, usuario/fecha de carga, versión)?
6. ¿Cuál es el destino persistente esperado y qué garantía se necesita para que un libro inválido no altere los datos previos?
7. ¿Qué debe incluir el reporte de validación y qué formato de exportación necesita el usuario (solo datos, formato Excel, macros/fórmulas, o una plantilla)?

Estas decisiones son relevantes frente al PBI 356084: su criterio de aceptación exige procesar y persistir un archivo válido y rechazar un inválido sin alterar datos existentes; el flujo observado actualmente consume fuentes locales y cachés derivadas, no implementa esa transacción de importación.
