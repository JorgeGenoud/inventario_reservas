# Relevamiento técnico de la solución vigente — PBI 356067

**Work item:** [356067 — Relevar la solución actual y sus dependencias](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356067)  
**Tasks relacionadas:** [356068](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356068), [356069](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356069) y [356070](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356070).  
**Relevamiento local:** 20/10/2026  
**Versión inspeccionada:** rama `feature/356065-revamping`, commit `b4db6b7` (`Prepare local Reservas app startup`).  
**Estado observado en Azure al consultar:** PBI `In Progress`, columna `Iniciando`; Tasks 356068/356069/356070 `To Do`, con 8/8/6 horas restantes informadas.

## 1. Objetivo y alcance

El PBI solicita documentar componentes, módulos, configuración, librerías, fuentes, secuencia de ejecución y adecuaciones necesarias para operar fuera del equipo local. El criterio de aceptación registrado en Azure pide identificar esos elementos y los puntos que requieren adecuación para salir del entorno local.

Este informe consolida la inspección del código, el setup local y la ejecución de la versión vigente. No cambia la lógica de negocio ni actualiza estados de Azure Boards.

**Restricción del PBI:** “no modificar la solución durante el relevamiento”. En este ciclo de inspección no se modificó código. Se documentan aparte los cambios de preparación local que ya existían en el commit indicado, para que la comparación sea transparente.

## 2. Resultado frente al criterio de aceptación

| Criterio | Evidencia localizada | Resultado |
|---|---|---|
| Componentes de la solución | Punto de entrada Streamlit, módulos `src`, scripts auxiliares y launcher identificados en §3. | Documentado |
| Dependencias | Importaciones estáticas, motores Excel dinámicos, dependencias fijadas y versiones del `.venv` en §4. | Documentado para el entorno local inspeccionado |
| Secuencia de ejecución | Validaciones del launcher y flujo desde Streamlit hasta las cargas en §5. | Documentado y contrastado con ejecución local |
| Fuentes utilizadas | Raíz de datos, carpetas, archivos auxiliares y formatos en §6. | Documentado; el acceso/configuración productiva aún no está definido |
| Adecuaciones para salir del equipo local | Brechas de rutas, almacenamiento, ejecución, caché, acceso y operación en §8. | Identificadas; no implementadas por este PBI de relevamiento |

## 3. Componentes y responsabilidades

| Componente | Responsabilidad observada |
|---|---|
| [`app.py`](../../app.py) | Aplicación Streamlit principal. Contiene selección de fuentes, estado de sesión, cargas y cachés, filtros, transformación de datos, mapas/gráficos, vistas y exportaciones. Es un script monolítico grande (30.738 líneas en el checkout inspeccionado). |
| [`src/loaders/inventario_loader.py`](../../src/loaders/inventario_loader.py) | Lectura de inventario `.xlsx`/`.xlsm`, extracción de metadatos de hojas, normalización, filtrado de registros incompletos y construcción de dataframe para la aplicación. |
| [`src/pozos_tipo_consolidador.py`](../../src/pozos_tipo_consolidador.py) | Búsqueda recursiva de Excel y hojas tipo Pozos Tipo; consolida curvas de gas/petróleo y parámetros. |
| [`src/filters/inventory_filters.py`](../../src/filters/inventory_filters.py) | Aplica filtros sobre los datos del inventario. |
| [`src/plots/map_plot.py`](../../src/plots/map_plot.py) | Construye el mapa Plotly de pozos y geometrías. |
| [`src/plots/gun_barrel_plot.py`](../../src/plots/gun_barrel_plot.py) | Construye la visualización Gun Barrel. |
| [`src/utils/export_helpers.py`](../../src/utils/export_helpers.py) | Conversión de una figura Plotly a PNG. |
| [`src/utils/text_helpers.py`](../../src/utils/text_helpers.py) | Construcción de títulos dinámicos. |
| [`app_gun_barrel.py`](../../app_gun_barrel.py) | Aplicación Streamlit auxiliar para visualizar datos de Gun Barrel; no es el punto de entrada usado por el launcher principal. |
| [`perfiles_debug.py`](../../perfiles_debug.py) | Herramienta Streamlit de diagnóstico/análisis de perfiles; no es el punto de entrada usado por el launcher principal. |
| [`iniciar_preliminar.ps1`](../../iniciar_preliminar.ps1) | Launcher Windows de la instancia local preliminar. Valida entorno, ruta de datos, dependencias críticas y sintaxis antes de lanzar Streamlit. |
| [`requirements.txt`](../../requirements.txt) | Fija 42 paquetes Python para reproducir el entorno local inspeccionado. |

`app.py` también incorpora funciones de lectura y procesamiento de RES-REC, volúmenes técnicos, PA y KMZ; esos flujos no están extraídos todos a módulos `src`.

## 4. Librerías, entorno y configuración

### Entorno comprobado

- Sistema operativo del relevamiento: Windows.
- Python del entorno virtual: `3.14.7`.
- Paquetes de ejecución instalados y fijados en `requirements.txt`: entre ellos Streamlit `1.66.0`, NumPy `2.5.4`, pandas `2.3.3`, Plotly `7.1.0`, pyproj `3.8.0`, openpyxl `3.1.5`, pyxlsb `1.0.10` y xlrd `2.0.2`.
- El archivo de dependencias incluye también versiones exactas de dependencias transitivas; no es solamente una lista de imports directos.
- El análisis de imports del workspace encontró resueltos los módulos principales y ningún import sin resolver en el intérprete seleccionado.

### Módulos y motores de lectura observados

- Imports principales del workspace: `streamlit`, `pandas`, `numpy`, `plotly`, `pyproj` y `openpyxl`; además de biblioteca estándar y módulos propios `src`.
- `openpyxl` se usa para `.xlsx`/`.xlsm`.
- `pyxlsb` se selecciona dinámicamente para `.xlsb` en lectura RES-REC.
- `xlrd` se selecciona dinámicamente para `.xls` en lectura de volúmenes técnicos.
- `pyproj.Transformer` se importa bajo demanda para reproyectar geometrías KMZ cuando hay EPSG de destino.
- Por ser motores pasados como cadenas a pandas y por la importación condicional de pyproj, una búsqueda estática de imports no basta por sí sola para inventariar las dependencias. Se contrastaron con los lectores y con `requirements.txt`.

### Configuración del launcher actual

- `-DataRoot` acepta la ruta de la carpeta de negocio; si no se pasa, toma `MAPEO_DATA_DIR` del entorno.
- Requiere `.venv\Scripts\python.exe` en el clon y que exista `app.py`.
- Rechaza una ruta de datos vacía, relativa o inexistente; normaliza la ruta y la expone al proceso como `MAPEO_DATA_DIR`.
- Verifica que se puedan importar Streamlit y pyproj e imprime sus versiones.
- Ejecuta `py_compile` sobre `app.py`.
- Inicia `python -m streamlit run app.py` en puerto `8502`, limitado a `127.0.0.1`.
- Las verificaciones del launcher son acotadas: por sí solas no validan cada dependencia, subcarpeta, libro Excel, permiso de acceso ni contenido esperado.

### Configuración efectiva dentro de `app.py`

- `APP_DIR` es la carpeta del clon.
- Si `MAPEO_DATA_DIR` tiene valor, `DATA_DIR` resuelve esa carpeta; si no, el código conserva `APP_DIR` como raíz de datos por compatibilidad.
- Si se definió `MAPEO_DATA_DIR` pero no corresponde a una carpeta existente, la aplicación muestra error y detiene la ejecución.
- Desde `DATA_DIR` se derivan `00-Archivos_Pivot`, `01-Inventarios`, `02-Agrupa Pozos`, `03-RES-REC` y `04-Poligonos KMZ`. El archivo `05-PA/DATOS PA.xlsx` también se busca bajo `DATA_DIR`.
- Por defecto, las cachés persistentes se guardan bajo `APP_DIR/.cache_mapa_inventario`; `MAPEO_CACHE_DIR` permite indicar una carpeta absoluta separada para la cuenta del servicio. Las cachés siguen siendo derivadas y no son fuente de verdad.

## 5. Secuencia de ejecución y carga

1. El usuario inicia `iniciar_preliminar.ps1` con `-DataRoot` o con `MAPEO_DATA_DIR` ya definido.
2. El script localiza el `.venv` y `app.py`, valida la ruta absoluta existente, configura `MAPEO_DATA_DIR`, muestra los valores activos y comprueba Streamlit/pyproj.
3. El launcher compila `app.py`; ante errores de sintaxis o dependencias críticas no inicia el servidor.
4. Streamlit inicia `app.py` en `127.0.0.1:8502`. La aplicación establece el título/layout y crea el estado de sesión y los selectores de versión.
5. Para Inventario, Agrupa Pozos y RES-REC, la interfaz ofrece `ACTUAL`/`HISTORICO` cuando encuentra carpetas históricas con Excel válidos. Si una selección histórica deja de existir o no tiene archivos válidos, el código vuelve a la fuente actual.
6. El flujo superior carga/cachea el inventario, precarga Pozos Tipo desde la ruta de inventario seleccionada, prepara sus datos, arma el dataframe de vista y vincula información auxiliar HUB/AdR.
7. Se crean las pestañas principales: **Mapeo de Inventario**, **Pozos Tipo**, **Volúmenes RES-REC** y **Volúmenes Técnicos**. En el script se indica que las secciones se renderizan al inicio; cambiar de pestaña no equivale necesariamente a diferir toda la carga.
8. RES-REC se carga desde la carpeta de la versión/marco activo, se filtra por UMR ID y se cachea. PA se lee bajo demanda desde `05-PA/DATOS PA.xlsx`. KMZ/KML se abre y transforma para las capas cartográficas.
9. Streamlit reejecuta el script ante interacciones. Se combinan estado de sesión, `st.cache_data` y cachés persistentes en disco.

### Observación sobre la demora de arranque

La primera lectura de Excel y la preparación de varias secciones pueden ser costosas; la versión inspeccionada precarga Inventario y Pozos Tipo antes de que el usuario elija pestaña. Luego se reutilizan cachés, si las firmas de origen siguen coincidiendo. En la bitácora de puesta en marcha se registró una primera carga larga y aproximadamente 476 MB de caché generada. Es una observación del entorno/dataset de esa corrida, no una medición de rendimiento reproducible ni un SLA.

## 6. Fuentes de datos

| Carpeta/archivo | Uso observado |
|---|---|
| `00-Archivos_Pivot/00_GOR_PoTi.xlsx` | Tabla auxiliar GOR/Pozos Tipo. |
| `00-Archivos_Pivot/01_Hub y AdR.xlsx` | Lookup de HUB/AdR. |
| `01-Inventarios/` | Inventario actual e histórico; lectura de hojas `Inventario-Crono` o `DATOS`, más metadatos opcionales de `Inicio`. |
| `02-Agrupa Pozos/` | Fuentes de agrupación usadas por visualizaciones/volúmenes técnicos. |
| `03-RES-REC/` | Archivos de reservas/recursos, incluidos Excel `.xlsx`, `.xlsm` y `.xlsb`; búsqueda de hoja “Reservas y Recursos” y cruce por UMR ID. |
| `04-Poligonos KMZ/` | Capas `AREAS.kmz`, `FLUIDOS_Jul-26.kmz` y capas de incertidumbre para los mapas. |
| `05-PA/DATOS PA.xlsx` | Datos PA, leídos de la hoja `PA`, para la sección RESERVAS vs PA. |

La ubicación concreta puede ser externa al clon y se configura con `MAPEO_DATA_DIR`. El relevamiento identifica rutas y reglas de lectura a partir del código y de la puesta en marcha local; no certifica permisos, propietario, periodicidad ni proceso upstream de cada Excel.

### Normalización principal del Inventario

El loader revisado:

- intenta leer `Inventario-Crono` y contempla el esquema legado `DATOS`;
- obtiene metadatos opcionales desde `Inicio` y del nombre del archivo;
- garantiza un conjunto de columnas requeridas/opcionales, convierte campos numéricos/fechas y calcula atributos derivados como `Grosor`, `CambioFlag` y `CambioDetalle`;
- elimina filas sin `Pozo DBU` o sin coordenadas requeridas;
- soporta `.xlsx` y `.xlsm` en este loader.

Las reglas de normalización existentes son evidencia de la solución vigente; no equivalen a un contrato de ingesta validado para el futuro repositorio central.

## 7. Comparación con los cambios locales ya realizados

La comparación se hace entre el padre del commit y `b4db6b7`. Son cambios de preparación para ejecutar la versión local, no una modernización funcional ni una migración de datos.

| Área | Antes del commit | Versión inspeccionada | Efecto y límite |
|---|---|---|---|
| Raíz de datos en `app.py` | Las carpetas de negocio se resolvían bajo la carpeta de `app.py`. | `MAPEO_DATA_DIR` permite una raíz externa; sin variable, se conserva el comportamiento anterior. Se extendió el cambio al archivo PA. | Desacopla las rutas de datos del clon para la instancia local. No crea un almacén central ni mueve Excel. |
| Inicio de la aplicación | Launcher sin argumento para raíz de datos y sin bind explícito. | `-DataRoot`, validación de carpeta, `.venv`, comprobaciones, sintaxis y bind `127.0.0.1:8502`. | Facilita ejecución reproducible y restringe esta instancia al equipo local; no configura acceso corporativo. |
| Dependencias | No había manifiesto fijado en el clon inicial de esta puesta en marcha. | `requirements.txt` fija los paquetes del entorno validado. | Reproduce el entorno local probado; no constituye aprobación del runtime/plataforma productiva. |
| Versionado accidental de datos/cache | Sin las exclusiones locales añadidas en este cambio. | `.gitignore` excluye datos/cache locales específicos. | Reduce riesgo de subir datos o artefactos locales; no resuelve permisos/retención central. |
| Lógica de negocio | Lectura, cálculos y pantallas existentes. | Se conservan; el cambio del commit en `app.py` es principalmente de resolución de rutas. | No se implementaron autenticación, persistencia centralizada, carga controlada, despliegue ni optimización. |

La preparación de esa versión está registrada en el commit `b4db6b7`, que ya fue publicado en `origin/feature/356065-revamping`. El relevamiento actual no agregó nuevos cambios Python.

## 8. Puntos que requieren adecuación fuera del equipo local

1. **Configuración de rutas:** hoy el launcher recibe una ruta Windows y `app.py` usa carpetas con nombres y estructura locales. Para operar centralmente se necesita definir el mecanismo aprobado de configuración/acceso a los datos.
2. **Identidad y permisos:** la instancia actual se limita a loopback y no implementa autenticación ni roles. No es una publicación para usuarios de red.
3. **Persistencia y concurrencia:** los datos se leen de Excel; los `.pkl` y demás cachés son locales al clon y no son una base de datos ni un mecanismo compartido entre instancias.
4. **Runtime y servicio:** el `.venv`, el launcher PowerShell, puerto local y proceso de consola son de desarrollo. No hay despliegue, disponibilidad, reinicio ni recuperación central configurados.
5. **Gestión de configuración:** las rutas y nombres de archivos están en código y/o como variable de entorno local. Hay que acordar configuración de entorno, servicio y secretos/permisos con los responsables de plataforma.
6. **Dependencias:** las versiones se probaron en Python 3.14.7 localmente; antes de un despliegue objetivo hay que validar compatibilidad en el runtime permitido por la plataforma elegida.
7. **Cobertura de inicio:** el launcher solo comprueba imports críticos y sintaxis de `app.py`; hace falta definir validación del conjunto completo de dependencias y de las fuentes requeridas.
8. **Observabilidad y operación:** se observan diagnósticos en consola/interfaz, pero no se identificó un servicio de logs, alertas, monitoreo o procedimiento operativo central.
9. **Scripts auxiliares:** `app_gun_barrel.py` y `perfiles_debug.py` son entrypoints separados y no pasan por el launcher principal; si se necesitan centralmente, habrá que revisar sus rutas/configuración y decidir si forman parte del producto.

Estos puntos describen dependencias y brechas observadas; la arquitectura objetivo y sus decisiones quedan fuera del alcance de estas Tasks.

## 9. Evidencia y validaciones realizadas

- Pylance analizó imports del workspace: módulos principales resueltos, sin imports sin resolver para el intérprete seleccionado.
- Se inspeccionó el entorno `.venv`: Python `3.14.7`; `pip check` informó `No broken requirements found`.
- `compileall` terminó correctamente sobre `app.py`, `app_gun_barrel.py`, `perfiles_debug.py` y `src`.
- La instancia actual escucha en `127.0.0.1:8502`; una solicitud local respondió HTTP 200.
- El navegador mostró el título **Mapa de Inventario (SEC)**, las cuatro pestañas principales y métricas del inventario cargado. La puesta en marcha previa y sus observaciones se registran también en [Bitácora de puesta en marcha](../Bitacora_puesta_en_marcha_local.md).

La validación confirma que la versión vigente arranca en este equipo con el conjunto de datos disponible. No es prueba de despliegue central, validación de reglas de negocio por usuarios, cobertura exhaustiva de todas las vistas ni aceptación formal del PBI.

## 10. Seguimiento propuesto para las Tasks

| Task | Estado Azure observado | Evidencia que aporta este informe | Cierre pendiente |
|---|---|---|---|
| 356068 — Inventariar módulos, librerías y configuraciones | `To Do`, 8 h restantes | Componentes, módulos, dependencias, versiones y configuración local en §§3–4. | Adjuntar/relacionar la evidencia en Boards y acordar si el nivel de detalle satisface el equipo. |
| 356069 — Documentar secuencia de ejecución y dependencias locales | `To Do`, 8 h restantes | Secuencia, fuentes, carga, cachés y dependencias locales en §§5–6. | Adjuntar/relacionar la evidencia en Boards y confirmar el flujo con el responsable técnico. |
| 356070 — Validar el relevamiento técnico con la versión vigente | `To Do`, 6 h restantes | Checkout identificado, import/dependency check, compilación, listener HTTP y snapshot funcional en §9. | Registrar la evidencia en Boards y obtener conformidad del responsable; Azure mantiene `To Do` hasta esa decisión. |

**Conclusión:** el contenido técnico solicitado para el relevamiento está consolidado en este documento y la versión local fue comprobada. El PBI no debe darse por aceptado solo por la existencia del Markdown: falta asociar la evidencia a Boards y confirmar formalmente su aceptación. No se cambiaron estados ni se subió un adjunto a Azure en esta etapa.
