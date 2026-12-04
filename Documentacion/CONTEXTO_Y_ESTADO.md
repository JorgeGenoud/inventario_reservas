# Contexto y estado del proyecto

**Actualizado:** 20/10/2026  
**Repositorio:** `App_Mapeo_Inventario_Reservas`  
**Épica:** [356065 - Revamping App Reservas](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356065)

## Actualización vigente de ubicación de datos

Las fuentes de trabajo se trasladaron a las carpetas de datos dentro de la raíz del checkout. `src/config/settings.py` ya usa la carpeta del proyecto por defecto, y el launcher inicia allí si no recibe `-DataRoot`. No hace falta configurar `MAPEO_DATA_DIR` para la ejecución local actual. `.gitignore` excluye los datos de `01-Inventarios`, `02-Agrupa Pozos` y las cachés; algunos archivos de soporte de otras carpetas ya están versionados.

Las menciones posteriores a OneDrive y a datos fuera del clon corresponden al relevamiento anterior del 20/10/2026 y describen el estado histórico de ese corte; no son instrucciones vigentes.

## Objetivo

La iniciativa busca evolucionar la aplicación actual de Reservas, que hoy se ejecuta desde una computadora personal, hacia una solución centralizada, accesible, persistente y mantenible. Se deben conservar las capacidades de análisis actuales y habilitar escenarios preliminares controlados, sin confundirlos con la información oficial.

La decisión de arquitectura y despliegue todavía está abierta. La aplicación existente usa Streamlit; FastAPI, Docker, Cloudera y otros componentes fueron opciones a evaluar, no decisiones aprobadas.

## Épica e hijos en Azure Boards

La épica 356065, **Revamping App Reservas**, está asignada a esta iniciativa. Los hijos consultados son:

- **356105 — Gestión y comparación de escenarios preliminares:** comparar cargas no oficiales con el inventario oficial sin alterar los datos vigentes.
- **356118 — Gobierno de acceso y evolución colaborativa de la aplicación:** controles de acceso, trazabilidad y trabajo colaborativo.
- **356079 — Ingesta centralizada y persistencia de inventarios de Reservas:** recibir, validar, procesar y persistir inventarios actuales e históricos.
- **356066 — Centralización y despliegue productivo de App Reservas:** ejecución para usuarios autorizados, sin depender de una PC personal.
- **356092 — Visualización consolidada y consulta de información de Reservas:** preservar filtros, comparación, pozos tipo, perfiles, mapas y exportaciones.

Las descripciones dejan como pendientes, entre otros temas, la plataforma de despliegue, el motor de datos, los roles y responsables, y la priorización de vistas. Deben confirmarse con Tony y el experto de Reservas antes de cerrar el diseño.

## Material previo de relevamiento

Se conservaron solo en la copia local, fuera del seguimiento de Git, los insumos preliminares de `Documentacion\Preparacion_Reunion\`: propuesta inicial, repaso conceptual de reservas petroleras con foco en Vaca Muerta y guía de preguntas. No están incluidos en el checkout actual del repositorio. No son requisitos aprobados ni una arquitectura definitiva; se prepararon antes de completar el análisis de la aplicación y de consultar los hijos actuales de la épica. Contrastar sus hipótesis con el código, los datos y el referente funcional.

Los chats y capturas fuente permanecen en la carpeta original de OneDrive; no son necesarios para ejecutar el proyecto ni se copiaron al repositorio.

## Aplicación actual

- Entrada principal: `app.py`.
- Aplicación auxiliar: `app_gun_barrel.py`.
- Inicio existente: `iniciar_preliminar.ps1`, que espera un `.venv` válido y ejecuta Streamlit en el puerto 8502.
- La interfaz y el procesamiento usan Streamlit, NumPy, pandas y Plotly, además de módulos propios en `src\` para filtros, carga de inventarios, mapas, gráficos y consolidación de pozos tipo.
- `MAPEO_DATA_DIR` permite que el clon lea los datos desde una carpeta local externa. Si la variable no está definida, la app conserva el comportamiento anterior y busca las carpetas junto a `app.py`.
- La caché persistente continúa dentro del clon (`.cache_mapa_inventario`), separada de los archivos fuente y excluida por Git.

## Carpetas locales de datos

La copia completa permanece en la carpeta original local de OneDrive, fuera del clon Git.

El inventario observado el 20/10/2026 incluye:

- `00-Archivos_Pivot`
- `01-Inventarios` (archivos Excel locales)
- `02-Agrupa Pozos` (97 archivos Excel; aproximadamente 1,1 GB)
- `03-RES-REC`
- `04-Poligonos KMZ`
- `05-PA`
- `.cache_mapa_inventario` (caché regenerable; aproximadamente 1,9 GB)

No copiar al repositorio los Excel de `01-Inventarios`, `02-Agrupa Pozos`, la caché ni el entorno virtual. Los datos de negocio deben permanecer en una ubicación autorizada. El `.gitignore` del clon excluye las rutas locales de datos indicadas y conserva el README marcador de `01-Inventarios`.

## Ubicaciones de trabajo

- **Clon Git para código:** `C:\Users\RY45363\source\repos\App_Mapeo_Inventario_Reservas`
- **Carpeta original con datos y `.venv` heredado:** `C:\Users\RY45363\OneDrive - YPF\Documentos\Gestor Documental Reservas\MAPEO PRELIMINAR\MAPEO PRELIMINAR`

La carpeta original no tiene metadatos Git. Mantenerla intacta y usarla como origen local de datos; no hace falta mover ni duplicar los Excel.

## Ramas y respaldo

En Azure Repos se verificaron estas ramas:

- `main`: rama principal.
- `backup/pre-revamping-2026-10-20`: respaldo inicial; no trabajar ni hacer commits en esta rama.
- `feature/356065-revamping`: rama de trabajo para el revamping.

Al momento de esta actualización, el respaldo y la rama `feature/356065-revamping` apuntan al commit `35c93981e7d31cda1346699c7e31dcaf2145ffc5`. La rama local de trabajo ya sigue a `origin/feature/356065-revamping`. Usar commits normales en la rama `feature`; proponer los cambios mediante Pull Request, según el proceso que confirme el equipo. No crear una rama `develop` si el equipo no la utiliza.

El respaldo contiene código y archivos de soporte aprobados; **no es una copia completa de los datos ni del entorno de ejecución**.

## Entorno Python: situación comprobada

- Python global disponible: 3.14.7.
- `py -3.11` no encuentra Python 3.11 instalado.
- El `.venv` heredado no es portable: su configuración referencia `C:\Users\ry08680\AppData\Local\anaconda3\python.exe`, ruta que no existe en este equipo.
- El repositorio todavía no tiene `requirements.txt`, `pyproject.toml` ni otro manifiesto de dependencias.

Por lo tanto, no reutilizar el `.venv` heredado ni asumir que Python 3.14 es compatible con todas las dependencias. Primero hay que acordar/obtener un runtime permitido por YPF, inventariar y validar las dependencias y generar un manifiesto reproducible. Después se crea un entorno virtual nuevo dentro del clon.

## Seguridad y restricciones

- No incluir credenciales en código, archivos versionados ni comandos compartidos.
- No se definió todavía el mecanismo corporativo de secretos para producción.
- El acceso Git a Azure Repos ya funciona. Azure Boards se pudo consultar con el servidor MCP cuando estuvo autenticado; es una conexión independiente de Git.
- La instalación de software y el despliegue están sujetos a las restricciones del equipo de YPF. No asumir que Docker, Azure Key Vault o una plataforma concreta están disponibles o aprobados.

## Próximas decisiones

1. Confirmar con el equipo la versión de Python permitida y el mecanismo de instalación.
2. Identificar y validar dependencias para crear `requirements.txt`.
3. Definir cómo el clon accederá a los datos locales sin moverlos ni versionarlos.
4. Ejecutar y comprobar la aplicación localmente con datos autorizados.
5. Acordar plataforma, persistencia, identidad, permisos y proceso de despliegue antes del diseño final.
