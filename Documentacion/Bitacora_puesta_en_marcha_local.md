# Bitácora de puesta en marcha local

**Fecha:** 20/10/2026
**Repositorio:** `App_Mapeo_Inventario_Reservas`
**Rama:** `feature/356065-revamping`

## Actualización vigente: fuentes dentro del checkout

Las carpetas `01-Inventarios`, `02-Agrupa Pozos`, `03-RES-REC`, `04-Poligonos KMZ` y `05-PA` ahora están bajo la raíz del repositorio. `AppSettings` ya usa esa raíz por defecto; `iniciar_preliminar.ps1` también la selecciona cuando no se especifica `-DataRoot`. La opción `MAPEO_DATA_DIR` queda como override explícito, no como requisito de inicio.

`.gitignore` excluye los datos de `01-Inventarios`, `02-Agrupa Pozos` y las cachés. Se verificó que algunos archivos de soporte de `03-RES-REC`, `04-Poligonos KMZ` y `05-PA` ya están versionados; este cambio no modifica ese tracking. No se deben agregar datos nuevos sin revisión. Los pasos y ubicaciones descritos abajo reflejan la puesta en marcha original del 20/10/2026 y se conservan como historial, no como configuración vigente.

## Prueba local aislada de gestión de Inventario — 10/11/2026

En la rama `feature/356084-ingesta-excel-etl` se preparó una raíz y una caché de prueba separadas de las fuentes operativas. El usuario inició Streamlit desde su terminal y probó con un libro ficticio la carga del histórico `2099/Q4-2099` y su promoción a ACTUAL; observó la confirmación y un pozo ficticio en el mapa. El aviso de HUB/AdR es esperable para un nombre ficticio sin correspondencia; no certifica el resto de los resultados.

El ACTUAL anterior quedó respaldado, pero ese respaldo no se incluye automáticamente en el selector histórico. Queda por acordar cómo identificar y consultar el anterior, y cómo revertir una promoción completada. La prueba visual no cubrió todos los casos ni constituye aceptación productiva. El sandbox impidió iniciar Streamlit al bloquear el acceso a la configuración personal de Streamlit; la ejecución manual fue externa al sandbox. Los últimos mensajes explicativos sobre «Actualizar» se validaron con pruebas focalizadas, no mediante una nueva operación visual.

Detalle, limitaciones y resultados: [Gestión de Inventario](gestion_inventario_carga_y_promocion.md). Las pruebas automatizadas usaron datos ficticios; no modificaron fuentes reales. La promoción no altera el piloto Parquet/DuckDB.

## Objetivo

Ejecutar localmente la aplicación preliminar con los archivos originales de OneDrive, sin copiarlos al repositorio. Esta bitácora registra el diagnóstico, instalación, inicio y validación realizados en esta etapa.

## Paso 1: estado del clon

- Rama actual: `feature/356065-revamping`, siguiendo a `origin/feature/356065-revamping`.
- La rama `backup/pre-revamping-2026-10-20` existe; no se cambió de rama.
- Ya había cambios locales al comenzar: modificaciones en `.gitignore`, `app.py` e `iniciar_preliminar.ps1`, y elementos sin seguimiento en `.github/`, `.vscode/`, `Documentacion/` y `prompt_inicial.md`.
- Se conservaron esos cambios. No se hizo commit ni push.
- El launcher existente recibe la carpeta de datos por `-DataRoot`, la valida y la entrega al proceso mediante `MAPEO_DATA_DIR`.

## Paso 2: datos, runtime y dependencias

- La carpeta configurada existe: `C:\Users\RY45363\OneDrive - YPF\Documentos\Gestor Documental Reservas\MAPEO PRELIMINAR\MAPEO PRELIMINAR`.
- Se comprobaron allí las carpetas `00-Archivos_Pivot`, `01-Inventarios`, `02-Agrupa Pozos`, `03-RES-REC`, `04-Poligonos KMZ` y `05-PA`.
- En el equipo está disponible Python 3.14.7; no se encontró otro runtime en el launcher de Python. La documentación del proyecto señala que Python 3.11 no está instalado.
- No hay `.venv` en este clon ni manifiesto `requirements.txt`, `pyproject.toml`, `setup.py` o `setup.cfg`.
- Las dependencias de ejecución identificadas por imports y lectores son Streamlit, NumPy, pandas y Plotly.
- Los lectores/escritores Excel observados necesitan `openpyxl` para `.xlsx`/`.xlsm`, `pyxlsb` para `.xlsb` y `xlrd` para `.xls`. Los `.xlsb` están presentes en la carpeta `03-RES-REC`; el código también contempla `.xls`.
- `pyproj` se usa para transformaciones de coordenadas y el launcher lo valida. Implica comprobar compatibilidad del paquete y sus componentes nativos (PROJ) con la versión de Python elegida.
- No se detectaron usos de `shapely` ni `geopandas`; el código procesa KMZ/KML con módulos estándar de Python.
- Se consultó únicamente la disponibilidad local: ninguno de los paquetes anteriores está instalado en el Python global.
- No es posible recomendar ni fijar versiones reproducibles de paquetes todavía: primero se debe confirmar el Python permitido por YPF y entonces validar versiones compatibles para esa combinación. No se instaló software ni paquetes.
- El usuario confirmó que Python 3.14 ya está instalado y autorizó la instalación del runtime elegido si fuera necesaria. Falta confirmar que Python 3.14 está aprobado por YPF para este proyecto y que la autorización incluye instalar dependencias en un `.venv` local.

## Acceso a los datos y caché

El comando solicitado para iniciar la app es:

```powershell
.\iniciar_preliminar.ps1 -DataRoot "C:\Users\RY45363\OneDrive - YPF\Documentos\Gestor Documental Reservas\MAPEO PRELIMINAR\MAPEO PRELIMINAR"
```

El launcher valida esa carpeta y exporta `MAPEO_DATA_DIR` solo al proceso iniciado. No copia los Excel al clon. Las cachés de la app se guardan bajo `.cache_mapa_inventario` en la raíz del clon, ruta excluida de Git.

## Acceso desde otras computadoras

El launcher originalmente ejecutaba `streamlit run app.py --server.port 8502`, sin definir `--server.address`. En la primera prueba con Streamlit 1.66.0, el servidor escuchó en `:::8502` y anunció tanto `http://localhost:8502` como una URL de red. Por lo tanto, esa configuración sí escuchaba en todas las interfaces y podía aceptar conexiones de la red si el firewall y la red lo permitían. No se comprobó el acceso desde otra computadora.

El usuario eligió acceso solo desde esta PC. El launcher ahora define explícitamente `--server.address 127.0.0.1`; la prueba posterior confirmó que el listener está en `127.0.0.1:8502`, sin escucha en la interfaz de red. Esto no convierte la PC en un servidor permanente: la app solo está disponible mientras este proceso corre y la PC permanece encendida. No se configuró un servicio ni acceso de red.

## Estado al cierre de esta etapa

- Python 3.14.7 fue confirmado como aprobado y se autorizó instalar dependencias en un entorno aislado. Se creó `.venv` dentro del clon.
- `requirements.txt` fija las dependencias resueltas en esta instalación: Streamlit 1.66.0, NumPy 2.5.4, pandas 2.3.3, Plotly 7.1.0, pyproj 3.8.0 (PROJ 9.8.1), openpyxl 3.1.5, pyxlsb 1.0.10 y xlrd 2.0.2, además de sus dependencias transitivas. Imports, `pip check`, instalación en seco desde el manifiesto y compilación de `app.py`, `app_gun_barrel.py`, `perfiles_debug.py` y `src/` pasaron.
- La ruta local de datos está presente y el launcher recibió exactamente la ruta solicitada. El launcher verificó dependencias y sintaxis. Se añadió el bind explícito a loopback y se comprobó HTTP 200 en `http://127.0.0.1:8502`.
- Se hizo un intento inicial que quedó bloqueado por la política de ejecución de PowerShell; no se alteró esa política. El segundo intento usó `Bypass` solo en el proceso hijo y respondió con línea vacía al prompt de primer inicio de Streamlit (sin ingresar correo).
- La primera ejecución detectó que Streamlit escuchaba en todas las interfaces; se detuvo y el launcher se ajustó a la opción local elegida por el usuario.
- La carga inicial de los datos terminó y la interfaz se validó en el navegador: mostró el mapa de inventario, sus filtros, métricas y pestañas, sin error visible. Se observaron `FutureWarning` de pandas en la consolidación de `Fin de Concesión` y en el parseo de fechas; no bloquearon la carga y no se ocultaron ni modificaron.
- La caché local generada quedó bajo `.cache_mapa_inventario` en este clon; al cierre de la validación ocupaba aproximadamente 476 MB. No se modificó la caché de OneDrive.
- La instancia final se dejó como proceso independiente, PID 16156. Se verificó nuevamente el listener `127.0.0.1:8502` y una respuesta HTTP 200; al reconectar, la interfaz volvió a mostrar el mapa y los indicadores sin mensajes de carga.
- No se publicaron cambios en Azure.

## Advertencias de inicialización de widgets al iniciar el piloto — 06/11/2026

Al iniciar el piloto Parquet en `127.0.0.1:8503`, Streamlit anunció correctamente que el servidor estaba disponible. Durante el primer rerun registró una advertencia indicando que un widget se creaba con un valor predeterminado y, a la vez, recibía ese valor mediante `st.session_state`.

La causa era duplicar el origen del valor: `_init_state()` ya inicializa varias claves con `st.session_state.setdefault(...)`, mientras los widgets respectivos también recibían `value=...` y `key=...`. Se quitaron esos argumentos `value` redundantes para `area_polygons_max_points`, `area_polygons_line_width`, `area_polygons_target_epsg`, `map_group_label_offset`, `calcular_gun_barrel` y `datos_ver_tabla_completa`. Los defaults siguen en `_init_state()` y las claves de sesión mantienen los valores seleccionados.

La sintaxis de `app.py` pasó `py_compile` y una revisión AST confirmó que no quedan widgets con `key` inicializada por `_init_state()` que además reciban un `value` derivado de `session_state`. El endpoint del piloto siguió respondiendo `ok`. El AppTest puntual de widgets no terminó dentro de esta sesión, por lo que queda pendiente confirmar la ausencia del warning en una nueva sesión interactiva.

El `ConnectionResetError` de asyncio observado junto con `Stopping...` corresponde a una conexión de navegador cerrada cuando el servidor se detiene; no es el diagnóstico de un snapshot faltante. Un snapshot inválido se informa explícitamente en la sección de Volúmenes Técnicos y el modo piloto no cae silenciosamente a pandas.
