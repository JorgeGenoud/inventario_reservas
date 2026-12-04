# Cambios de la versión cliente y preparación local

Este documento separa lo recibido en `MAPEO FINAL.zip` de los ajustes que se hicieron después en la rama `version-cliente-2026-11`, comparada con `backup/pre-revamping-2026-10-20`.

## Cambios funcionales recibidos del cliente

### Gun Barrel

- Usa `Coord_E-O_LP` como coordenada horizontal.
- Presenta bandas fijas por landing, en este orden: `BerrS`, `COC`, `COC_2`, `OS1`.
- Los valores asignados son:

  | Orden | Landing | Banda |
  | ---: | --- | ---: |
  | 1 | BerrS | 15 |
  | 2 | COC | 45 |
  | 3 | COC_2 | 75 |
  | 4 | OS1 | 105 |

  La regla informada en el README de la entrega es `banda = orden * 15 + 15 * (orden - 1)`.

### Tabla de datos

La vista **Datos** presenta una tabla y permite elegir entre datos filtrados y los datos completos (`DATOS`).

### Modularización

La estructura de módulos bajo `src/` ya existía en la rama base. No se considera una incorporación nueva de esta entrega.

## Ajustes realizados después de recibir el ZIP

### Carga diferida de vistas pesadas

En `app.py` se cambió la navegación principal a pestañas dinámicas de Streamlit. Ahora se renderiza el contenido de la pestaña seleccionada:

- La interfaz y los gráficos de **Mapeo de Inventario** se renderizan cuando se selecciona esa pestaña; el inventario base todavía se lee para alimentar el tablero.
- **Pozos Tipo** difiere la lectura y preparación de sus libros hasta que se abre esa vista.
- **Volúmenes RES-REC** difiere la carga de esa fuente hasta que se abre la vista.
- **Volúmenes Técnicos** dejó de precargar SEC y PRMS en segundo plano al iniciar; carga solo el marco activo cuando se abre esa vista.

Esto evita cargar todas las vistas costosas al entrar al tablero y reduce el trabajo inicial. No elimina el costo de la primera carga cuando se selecciona una vista. En particular, la primera lectura de Agrupa Pozos puede tardar; si termina, la aplicación guarda una caché local para usos posteriores.

### Entorno Python e instalación

La entrega ya incluía `python_version.txt` (Python 3.11), `requirements.txt`, `instalar_entorno.ps1` y `preparar_paquetes_offline.ps1`; estos dos scripts se conservaron sin cambios respecto del ZIP.

- `instalar_entorno.ps1` busca la versión de Python requerida, crea `.venv` e instala dependencias desde `wheels/` sin Internet cuando están disponibles. Si no hay wheels, puede instalar online. Si ya hay `.venv`, la renombra como respaldo antes de crear otra.
- `preparar_paquetes_offline.ps1` exporta los paquetes del entorno a `requirements.txt`, registra la versión de Python y descarga las wheels. Sobrescribe `requirements.txt` y `python_version.txt` al ejecutarse.
- En esta PC se creó `.venv` con Python 3.11.9 y se instalaron los paquetes desde las wheels; `pip check` terminó sin conflictos.
- No se encontró una dependencia de `.env`: `.venv` es el entorno virtual y cumple otro propósito.

### Launcher de inicio

`iniciar_final.ps1` venía en el ZIP, pero se ajustó para que:

- Use exclusivamente el `.venv` de la aplicación y compruebe que corresponde a Python 3.11.
- Verifique dependencias y compile los archivos Python antes de iniciar.
- Acepte un puerto con `-Port` (por defecto, 8502).
- Si el puerto está ocupado, informe los PID y salga sin detener el proceso existente.
- Enlace Streamlit a `127.0.0.1`, por lo que este launcher es para una prueba local; no configura DNS, certificado TLS, acceso de red ni un servicio NSSM.

La política de PowerShell de esta PC bloqueó la ejecución del script durante la prueba. No se cambió ni se eludió esa política: la app se inició directamente con el Python de `.venv`.

### Cachés PKL y datos excluidos

Por pedido del usuario, se publicaron tres cachés que ya estaban disponibles en la copia de trabajo:

- `.cache_mapa_inventario/inventory_v2_umr_id_6fdffd9f3d5c_da00997d19e00ff67dc054177dc49cef.pkl` (14,7 MiB).
- `.cache_mapa_inventario/pozos_tipo_6fdffd9f3d5c_da00997d19e00ff67dc054177dc49cef.pkl` (57,7 MiB).
- `.cache_mapa_inventario/visual_payloads/pt_fig_cache__c8aab4f5c98795acff4b407e22420a5b.pkl` (0,7 MiB).

Las cachés técnicas SEC y PRMS no estaban generadas al cerrar la prueba. Para los archivos fuente de esta copia, los nombres esperados eran:

- SEC: `.cache_mapa_inventario/tecnicos/agrupa_pozos_SEC_d068705d3419f947.pkl`.
- PRMS: `.cache_mapa_inventario/tecnicos/agrupa_pozos_PRMS_167a49cf04986fd8.pkl`.

Los nombres dependen de la firma de los Excel fuente; cambiar o copiar esos archivos puede producir otro nombre de caché. Los PKL no sustituyen los Excel. `.venv`, `wheels/`, otras cachés y datasets grandes siguen excluidos de Git; los Excel locales no se incluyeron en el commit.

## Verificaciones y límites

- `pip check` correcto con Python 3.11.9; compilación Python (`py_compile`) correcta.
- Se inició Streamlit manualmente y respondieron con HTTP 200 el endpoint de salud y la página local.
- Se visualizaron 15.473 pozos en Mapeo y datos de Pozos Tipo (216 tipos, 253 perfiles y 13.829 pozos asociados).
- No se confirmó una carga completa de Volúmenes Técnicos: el primer procesamiento seguía activo y no había creado sus cachés cuando se cerró la prueba. La carga completa de RES-REC tampoco quedó verificada.
- La instancia de prueba se cerró; este documento no implica que la aplicación esté corriendo actualmente.

## Publicación

Los cambios de código y documentación se publicaron en Azure DevOps en la rama `version-cliente-2026-11`. Los Excel de trabajo y datasets grandes se mantuvieron fuera de esos commits.
