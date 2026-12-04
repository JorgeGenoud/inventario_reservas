# Plan de mejoras técnicas — PBI 357083

**PBI:** [357083 — Evaluar mejoras técnicas y alternativas para la operación centralizada](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/357083)  
**Tasks:** [357087 — Analizar calidad técnica, mantenibilidad y rendimiento](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/357087) · [357089 — Evaluar operación on-premise y persistencia](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/357089)

La ejecución y los resultados de este plan se registran en la [bitácora de mejoras técnicas](./bitacora-mejoras-tecnicas-357083.md). La evaluación por etapas de rendimiento y evolución de datos se consolida en la [propuesta de optimización de performance y datos](../Propuesta_optimizacion_performance_y_datos.md); es una recomendación sujeta a benchmark y aprobaciones, no una migración aprobada.

## Enfoque

Medir primero, caracterizar comportamiento con pruebas y luego corregir hallazgos concretos sin cambiar reglas de negocio. El análisis se hará de forma incremental, con foco en módulos de `src` y flujos de caché que efectivamente se modifiquen. No se reescribirá integralmente `app.py`, no se migrarán datos y no se definirá el modelo del PBI dedicado a datos.

Los puntos del apartado 8 de [Relevamiento funcional y técnico](../Relevamiento_funcional_y_tecnico.md) se consideran dentro del alcance de diagnóstico. Su inclusión no implica que cada uno deba convertirse en un cambio de código.

## Mejoras relevadas incluidas

| Tema | Plan de análisis y tratamiento |
|---|---|
| Tiempo de arranque y pestañas no diferidas | Medir carga fría/caliente, etapas, render, I/O y precargas SEC/PRMS. Evaluar carga bajo demanda solo si las mediciones y validación funcional muestran beneficio. |
| Ciclo de vida de cachés | Medir tamaño, lectura/deserialización, escritura, crecimiento e interacción entre cachés de Streamlit, sesión y `.pkl`. No asumir que SQLite los reemplaza automáticamente. |
| Validez ante cambios de fuentes | Probar reemplazos y cambios de metadatos, incluyendo OneDrive cuando sea reproducible. Corregir invalidación solo con pruebas que evidencien el riesgo. |
| Mantenibilidad de `app.py` | Identificar límites funcionales y dependencias; extraer gradualmente solo unidades intervenidas y cubiertas por tests. |
| Diagnóstico de lectura | Distinguir fuente opcional ausente, archivo inválido y error de I/O. Hacer visibles fallos relevantes sin convertir fuentes opcionales en obligatorias. |
| Advertencias pandas | Probar transformaciones asociadas a `fillna`, tipos y fechas; corregir warnings solo preservando los resultados esperados. |
| Reglas de negocio | Caracterizar SEC/PRMS, filtros, unidades, P50/P90, FVU/FC y cruces UMR/Pozo DBU. No cambiar cálculos sin resultado esperado y validación funcional. |
| Acceso compartido | Documentar identidad, roles, permisos, disponibilidad y aprobaciones para el destino on-premise. Mantener `127.0.0.1`; no abrir LAN/firewall ni publicar la app en estas Tasks. |

## Plan de trabajo

1. **Línea de base:** revisar entorno Python/dependencias, loaders, filtros, visualizaciones y cachés. Repetir localmente benchmarks comparables usando la carpeta corporativa autorizada, si está disponible. No copiar fuentes al repositorio.
2. **Pruebas:** agregar pytest como dependencia de desarrollo separada; crear pruebas deterministas con fixtures sintéticos para filtros, lectura/normalización, Gun Barrel, invalidación/persistencia de caché y fallos de lectura/escritura.
3. **Mejoras de código:** atender defectos reproducibles, fallos silenciosos y hot paths confirmados. Medir antes/después con el mismo entorno/fuentes y comprobar equivalencia funcional.
4. **Datos y on-premise:** comparar Excel + `.pkl`, SQLite como opción local y SQL Server compartido considerando concurrencia, seguridad, operación, recuperación, versionado y rendimiento. Configurar fuentes y cachés en carpetas de servicio separadas del checkout. No conectarse ni escribir en bases, migrar datos ni definir tablas/modelo.
5. **Bitácora y cierre:** registrar hallazgos, decisiones, cambios, métricas, pruebas y pendientes por Task en una bitácora separada.

## Decisión de datos acordada

- Excel continúa como fuente de negocio y `.pkl` como caché local derivada temporal.
- SQL Server es la opción a evaluar para persistencia compartida una vez definido el modelo de datos correspondiente.
- SQLite se compara como alternativa local, pero **no se implementa ni se usa como fuente oficial en este alcance**.
- Los benchmarks pueden usar la carpeta corporativa configurada solo localmente; las pruebas automatizadas usan datos sintéticos.

## Contexto operativo reportado y por confirmar

- La fuente actual está en una carpeta corporativa de OneDrive del equipo local. El destino confirmado es Windows Server 2022 de desarrollo, con recursos limitados; allí se alojarían la app y los Excel, y se necesita acceso desde la red de YPF.
- El usuario confirmó que los Excel estarán en el mismo servidor pero fuera del checkout Git. `MAPEO_DATA_DIR` configura la carpeta de datos y `MAPEO_CACHE_DIR` la caché escribible.
- Contenedores podrían instalarse si aportan valor, pero no se confirmó runtime/operación existente. Se comparará un servicio Windows nativo con un contenedor compatible y soportado; la decisión depende de recursos, dependencias, permisos, mantenimiento y redes.
- El equipo definirá el esquema SQL Server; la conexión del cliente mostrada usa SQL Login. Faltan versión/instancia, driver aprobado, autenticación del servicio, TLS y permisos.
- El acceso desde la red YPF es requisito; quedan por confirmar DNS, proxy/SSO, TLS y firewall con TI.
- La revisión de solo lectura del [repositorio app declinador](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_git/app%20declinador) encontró conexiones Oracle/SQLAlchemy en `master` y Teradata en `conexion_teradata_fede`, no una implementación SQL Server ni un procedimiento de red/despliegue reutilizable. La rama `master` tiene valores literales en variables de conexión con nombres de usuario/contraseña/host; no se reproducen ni se reutilizan.
- El checkout actual ya versiona algunos archivos de datos en carpetas Pivot, RES-REC, KMZ y PA. Se recomienda revisar su necesidad/versionado con el dueño de los datos antes de agregar más.
- Hosting: ver [Streamlit Docker deployment](https://docs.streamlit.io/deploy/tutorials/docker) y [compatibilidad Windows containers](https://learn.microsoft.com/en-us/virtualization/windowscontainers/deploy-containers/version-compatibility); no se asume que la máquina Windows Server tenga runtime, soporte ni recursos para contenedores.

## Criterios de la skill de Streamlit

- Se usó `AppTest` para una prueba de humo headless y pytest para lógica pura; Playwright queda reservado para casos que requieran DOM/JS/visual real.
- La app usa `st.tabs` en secciones costosas. La guía de Streamlit advierte que por defecto todas las pestañas se renderizan; `on_change="rerun"` y cargar solo el tab `.open` es candidato a medir, no una migración automática.
- Hay 107 usos de `use_container_width` en `app.py` y entrypoints auxiliares; la API recomienda `width="stretch"`/`"content"`. La sustitución debe hacerse de forma mecánica y validarse con AppTest/visual antes de incorporarla.
- Los usos de `components.v1.html` generan leyendas/tablas HTML estáticas (sin scripts ni manejadores JS detectados). No hay una necesidad actual de crear componentes V2; evaluar `st.html` o elementos nativos y confirmar que se preservan alto/scroll antes de migrar.
- Inicialmente, el usuario prefirió la apariencia clara por legibilidad. El 23/10 pidió recuperar el selector nativo; ahora se conservan las variantes clara y oscura, manteniendo el acento claro `#156082` y una variante oscura más luminosa `#52B6D0`. La legibilidad en las distintas secciones se sigue validando visualmente.
- El usuario eligió carga bajo demanda para pestañas no seleccionadas: priorizar el mapa inicial y mostrar espera cuando se entra por primera vez a otra sección pesada. Se mantendrán los filtros globales y se probará el estado de navegación al cambiar de tab.

## Límites y validación

- No cambiar reglas funcionales sin ejemplos esperados y validación de negocio.
- No ejecutar migraciones, crear tablas, escribir datos en SQL Server/SQLite ni incluir credenciales.
- Revisar con el dueño los archivos de datos que ya están versionados, y evitar agregar nuevas fuentes corporativas al repositorio.
- No alterar los archivos locales preexistentes ni publicar cambios de Git sin solicitud expresa.
- Validar con pytest focalizado, compilación/sintaxis, dependencias, comprobación funcional disponible y comparación de rendimiento antes/después.
