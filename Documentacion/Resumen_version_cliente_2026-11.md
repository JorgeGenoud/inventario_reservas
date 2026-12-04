# Resumen de la versión recibida del cliente

## Base y alcance

La rama local `version-cliente-2026-11` parte de `backup/pre-revamping-2026-10-20`. La entrega se recibió como `MAPEO FINAL.zip` y se comparó con esa base antes de incorporarla.

El ZIP incluía un entorno virtual y cachés generados. No se copió `.venv` porque no es portable entre computadoras. Más adelante, a pedido del usuario, se publicaron tres cachés PKL disponibles en la copia de trabajo; sus nombres y tamaños están en [Cambios de la versión cliente y preparación local](Cambios_version_cliente_y_preparacion.md). La entrega extraída para revisión permanece en `C:\Users\RY45363\source\repos\Entrega_cliente_MAPEO_FINAL`.

## Cambios de aplicación identificados

El `README.md` de la entrega describe dos ajustes funcionales:

- **Gun Barrel:** usa `Coord_E-O_LP` como eje X, bandas fijas por landing y el orden `BerrS`, `COC`, `COC_2`, `OS1`.
- **Datos:** presenta siempre una tabla, con los datos filtrados o completos.

También se actualizaron `app.py`, `app_gun_barrel.py`, `perfiles_debug.py` y módulos de `src/`; se agregó `map_enhancements.py`.

### Modularización

La entrega ya usa módulos bajo `src/` para filtros, carga de inventarios, gráficos, exportación y utilidades. El backup también tenía esta estructura. Por eso se conservaron los módulos de la entrega, en vez de intentar volver a aplicar o mezclar por separado la modularización previa.

## Preparación local y modo offline

La entrega especifica Python 3.11 en `python_version.txt` y proporciona `requirements.txt` con versiones fijadas, 61 wheels para Windows de 64 bits y scripts para instalar, iniciar y preparar paquetes offline.

Se creó un `.venv` local con Python 3.11.9 y se instalaron sus dependencias **sin Internet**, desde `wheels/`. `pip check` no encontró conflictos. El `.venv` y `wheels/` están excluidos por `.gitignore`; no se suben al repositorio.

No se encontró uso de un archivo `.env` ni de variables de entorno en el código recibido. Por ahora no hace falta crear uno; `.env` no es lo mismo que `.venv`.

El lanzador `iniciar_final.ps1` incorpora validaciones del `iniciar_preliminar.ps1`: exige el `.venv` de la aplicación, comprueba dependencias y sintaxis, y liga Streamlit a `127.0.0.1`. Además permite elegir puerto con `-Port` y, ante un conflicto, informa el PID y falla sin detener otro proceso.

## Datos y archivos recibidos

- Se actualizaron archivos pequeños ya versionados, incluidos los libros de pivote y PA.
- Se incorporaron los archivos ResRec del Q3 de 2026. Los dos archivos Q2 existentes se movieron a Histórico después de verificar que sus contenidos son idénticos a los de la entrega.
- La entrega trae 139 archivos de Inventarios y 146 de Agrupa Pozos, aproximadamente 2,86 GiB en total. Se copiaron a la carpeta de la rama **solo para la prueba local**; las reglas de `.gitignore` los excluyen de Git, junto con las cachés. El `01-Inventarios/README.md` indica que los inventarios se obtienen desde una ubicación corporativa autorizada, y el repositorio tampoco versionaba los datos de Agrupa Pozos.
- Para ejecutar la aplicación con esos datos en otro equipo, hay que obtenerlos desde la ubicación corporativa autorizada; no están incluidos en el repositorio.
- `05-PA/DATOS PA_Prueba.xlsx` llegó en el ZIP. Se conserva localmente para revisión; no se considera un insumo productivo confirmado.

## Verificaciones realizadas

- Dependencias instaladas desde las wheels locales con Python 3.11.9 de 64 bits; `pip check` correcto.
- Sintaxis Python compilada correctamente y sintaxis PowerShell validada.
- El lanzador `iniciar_final.ps1` no se pudo ejecutar porque la política de PowerShell del equipo bloquea scripts. No se modificó ni se eludió esa política; la aplicación se inició directamente con el Python del `.venv`.
- Streamlit responde HTTP 200 en salud y página en `127.0.0.1:8502`. Se verificó el tablero Mapeo de Inventario con 15.473 pozos.
- Para evitar que el primer acceso al mapa espere por todas las vistas, las pestañas principales ahora se calculan al seleccionarlas. Pozos Tipo, RES-REC y Volúmenes Técnicos dejan sus cargas pesadas para cuando el usuario abre esas pestañas; la primera carga de datos técnicos aún puede tardar y luego aprovecha las cachés locales.
- La primera consolidación de Pozos Tipo generó una caché local de aproximadamente 60 MB. Se publicaron solo tres PKL a pedido del usuario; las demás cachés siguen excluidas de Git.
- Durante la prueba se inició Streamlit en `127.0.0.1:8502`; el usuario cerró la instancia al finalizar. No se asume que la aplicación esté corriendo actualmente.

## Estado de Git

Los cambios de código y documentación se publicaron en Azure DevOps en la rama `version-cliente-2026-11`. Las modificaciones locales de Excel/datos que aparecen en la carpeta de trabajo no se incluyeron en esos commits. La rama de backup y la carpeta de trabajo original se mantienen separadas.
