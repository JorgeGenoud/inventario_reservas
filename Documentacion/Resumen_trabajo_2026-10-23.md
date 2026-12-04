# Resumen ampliado — 22 y 23 de octubre de 2026

**Alcance:** síntesis del trabajo local y las mediciones de referencia del 20 al 23 de octubre, con foco en el PBI 357083 y sus Tasks 357087/357089, más la modularización de la épica 356065. La bitácora es el registro técnico detallado; este documento reúne lo necesario para presentar el avance. Los estados indicados de Azure Boards son una instantánea del 22/10/2026, no una actualización actual.

## Resumen ejecutivo

- Se relevó el comportamiento de carga y se midió en Chrome DevTools y en el diagnóstico Python de la app. Se identificó un costo concreto en QA/QC, pero todavía no se aplicó una optimización de esa lógica ni se declaró una mejora de rendimiento comprobada.
- Se ajustó la navegación para diferir contenido pesado, mostrar una transición menos invasiva y bloquear temporalmente otras opciones mientras corre un rerun. El bloqueo evita cambios de sección encadenados; su apariencia y el espaciado de pestañas aún requieren una comprobación visual final.
- Se robustecieron rutas, firmas y escrituras de caché; los Excel siguen siendo la fuente de negocio y los `.pkl` la caché local regenerable. Los libros corporativos pesados usados en la validación no se copiaron al repositorio; la bitácora también detectó archivos de datos preexistentes bajo control de versiones que requieren revisión con sus dueños.
- Se modularizaron secciones y cálculos de la aplicación, preservando `app.py` como punto de entrada y las claves de estado existentes. Ese cambio está publicado en `c9727c9`.
- Se restauró el selector nativo claro/oscuro solicitado por el usuario y se corrigió el texto oscuro de los expansores. La aplicación respondió correctamente con las fuentes externas configuradas.

## PBI 357083 y sus Tasks

| Work item | Alcance | Evidencia y límite |
|---|---|---|
| PBI 357083 — Evaluar mejoras técnicas y alternativas para la operación centralizada | Revisión de calidad técnica, mantenibilidad, rendimiento, datos y operación centralizada. | La instantánea consultada el 22/10 lo mostraba `New`. El trabajo local aporta evidencia, pero no actualiza ni cierra el item en Azure Boards. |
| Task 357087 — Analizar calidad técnica, mantenibilidad y rendimiento | Instrumentación, pruebas, experiencia de carga y diagnóstico con DevTools. | En la instantánea del 22/10 figuraba `To Do`, con 12 h restantes. Hay trabajo y resultados registrados; la optimización del hot path y la aceptación formal siguen pendientes. |
| Task 357089 — Evaluar operación on-premise, acceso a datos y estrategia de caché/persistencia | Alternativas de hosting, rutas, permisos, Excel/PKL, SQLite y SQL Server. | En la instantánea del 22/10 figuraba `To Do`, con 16 h restantes. Se hizo evaluación; no hubo despliegue, conexión a base ni migración de datos. |
| Épica 356065 — Revamping App Reservas | Modularización incremental de la aplicación. | El hito actual se publicó en `feature/356065-revamping`, commit `c9727c9`. |

## Trabajo realizado

### 1. Interfaz, navegación y carga diferida

- Se reemplazaron 107 usos de `use_container_width` por `width="stretch"` o `"content"` para dejar de depender de un parámetro obsoleto y conservar explícitamente el ancho esperado.
- Se migraron 10 renderizados estáticos de `components.v1.html` a `st.html` sanitizado, con altura, scroll y `aria-label`. Como eran leyendas y tablas sin JavaScript ni interacción, no necesitaban iframes; la migración elimina el uso de la API antigua y mejora el tamaño y la identificación accesible de esos elementos.
- Ante el texto de pestañas demasiado pegado, se probaron reglas de padding para tabs nativos. El selector CSS anterior no coincidía con el DOM de la versión de Streamlit, así que se pasó la navegación principal a `st.segmented_control`, manteniendo las subpestañas en `st.tabs` y ajustando su padding a 10 px. El cambio busca hacer más legibles las etiquetas sin reemplazar controles internos que siguen funcionando. **El espaciado final debe confirmarse visualmente en la app.**
- Se difirió el render de secciones y subpestañas no seleccionadas para evitar preparar contenido oculto en cada rerun y priorizar la vista elegida. El costo se mueve a la primera entrada en cada sección; por eso este cambio reduce trabajo innecesario al inicio, pero no demuestra por sí solo una mejora del tiempo total.
- Durante el cambio de sección, el contenido anterior podía permanecer visible mientras se ejecutaba el rerun. Para hacerlo evidente sin tapar toda la pantalla, se reemplazó el overlay completo —que el usuario encontró invasivo— por un indicador compacto bajo la navegación y se oculta el contenido marcado como stale. Los reruns de filtros no muestran ese indicador porque no cambian de sección.
- Se añadió un observador de montaje que deshabilita temporalmente las otras opciones mientras corre el rerun. El motivo es evitar selecciones encadenadas antes de que la nueva sección termine de cargar. En Chrome DevTools se comprobó que el bloqueo opera durante la carga y que las cuatro opciones vuelven a habilitarse al finalizar. La opacidad produce el efecto grisado como señal de bloqueo; es una protección de interacción, **no una optimización del cálculo**.
- Se retiró el texto global “Actualizando tablero...” porque aparecía también en reruns de filtros y podía dar a entender que se recargaban todos los datos. Se conservaron los estados nativos de Streamlit y los indicadores específicos para comunicar solo la carga pertinente.
- Se contrastaron `stale`, el indicador y el bloqueo con el DOM y se probaron con AppTest, comprobación de JavaScript y simulación Node porque dependen del orden de montaje y del estado del cliente. La disposición y el contraste completos durante una carga todavía requieren revisión visual final.

### 2. Task 357087 — calidad técnica y rendimiento

Se añadieron marcas de tiempo para separar filtros, resumen, perfiles, datos completos de Volúmenes Técnicos, construcción de figuras y etapas de Mapeo/QA-QC. Las submediciones superpuestas se excluyen de los totales para evitar doble conteo. Las mediciones locales son diagnósticas; no representan latencia del futuro servidor corporativo.

**Chrome DevTools, app local en `127.0.0.1:8502`, CPU 1x y sin throttling de red:**

| Escenario | Resultado | Interpretación |
|---|---|---|
| Referencias históricas (20–22/10) | AppTest: 23,97 s primer rerun y 14,65 s segundo; otra corrida aislada 25,54 s. CSV anterior: Volúmenes Técnicos 10,635 s, mapa 8,143 s y 31,76 s “no medidos”. Una captura de navegador: 15,16 s total y 14,898 s sin instrumentar. | Harnesses, cachés y versiones distintos; son señales que motivaron instrumentación, no una comparación antes/después válida. |
| Navegación fría, caché HTTP ignorada | LCP 9.361 ms; TTFB 7.519 ms; demora de render 1.841 ms; CLS 0,29 | Una sola corrida; el TTFB alto no se atribuye todavía a red o servidor. |
| Navegación cálida | LCP 1.458 ms; TTFB 15 ms; demora de render 1.443 ms; CLS 0,2908 | La respuesta local fue rápida, pero el CLS supera el umbral 0,25. |
| Otras señales del navegador | Layout shift principal del contenedor general a los 1,413 s; evento de actualización de layout de 106 ms | La traza no identifica la causa raíz del desplazamiento ni estima ahorro de LCP por recursos bloqueantes. No se cambió CSS basándose solo en esa evidencia. |

**Diagnóstico de Python y recargas comparables:**

| Medición | Resultado |
|---|---|
| Ejecución inicial instrumentada de Mapeo | 37,67 s total; 32,308 s en “Mapeo - tab Mapa completo” (aprox. 86 %); 14.985 filas filtradas y 53 trazas Plotly. Una lectura anterior del bloque Mapeo fue 53,141 s; por variación de caché/arranque no es una línea de base estable. |
| Otras corridas de AppTest con fuentes reales | Se registraron corridas de 35,04 s y 18,14 s; una tuvo Mapeo 18,064 s, preparación de Volúmenes Técnicos 4,451 s y 13,4 s sin medir. Una primera corrida instrumentada distinta registró 45,45 s total y 34,594 s en Mapeo. Son ejecuciones con distinto estado de caché/arranque y no se comparan entre sí ni con Chrome. |
| Tres recargas con la app y cachés ya iniciadas | Python total: 10,45 / 13,38 / 11,02 s. Mapeo: 7,681 / 8,852 / 8,506 s. QA/QC: 4,176 / 5,051 / 4,201 s. |
| Detalle de las recargas | La consistencia de pozos tomó 4,089–4,973 s; generar el texto de categorías por pozo, 3,962–4,757 s en las corridas donde se separó. Actividad por año: 1,475–2,017 s. Figura base: 0,685–0,793 s; mapa/leyenda: 0,596–0,640 s. |
| Otras medidas | `st.plotly_chart` del mapa: 0,388–0,422 s en dos corridas. Preparar Pozos Tipo antes de elegir esa sección suma cerca de 2,48 s. La fuente seleccionada reportó 749,8 MB agregados y el dataframe base 31,5 MB. |
| AppTest de Volúmenes Técnicos | 22,667 s en el harness: 14,343 s preparación, 7,203 s filtros y 0,959 s resumen. No es comparable directamente con Chrome. |
| Firma de fuentes | Mediana metadata-only: Inventario 32,0 ms (86 archivos), Técnicos 8,4–9,0 ms por marco (20 archivos) y RES-REC 1,1 ms por marco (1 archivo). | Se midieron metadatos, no se leyeron ni hashearon los contenidos grandes. |

**Lectura y decisión:** el cálculo más claro para investigar es la agregación de categorías por pozo dentro de QA/QC, incluso cuando el detalle está cerrado. Diferir la preparación de Pozos Tipo también puede ahorrar trabajo al cargar Mapeo. Antes de modificar cualquiera de esos hot paths se debe acordar el resultado funcional esperado, probar equivalencia y medir con las mismas condiciones. El CLS requiere otra traza que identifique qué componente provoca el desplazamiento. La carga diferida implementada cambia cuándo se ejecuta el trabajo; no prueba que el tiempo total haya bajado.

### 3. Task 357089 — operación on-premise y persistencia

- El destino considerado es Windows Server 2022 de desarrollo, con recursos limitados; se requiere acceso desde la red YPF. Los Excel pueden residir en ese servidor, pero fuera del checkout Git. El proceso debería tener lectura de fuentes y escritura solo en una carpeta de caché separada.
- Excel sigue siendo la fuente oficial y `.pkl` la caché local derivada. SQLite se considera solo para pruebas/prototipos locales acotados; no resuelve por sí mismo la concurrencia multiusuario. SQL Server es candidato para persistencia compartida cuando el modelo y la ingesta estén definidos por el equipo responsable.
- `MAPEO_DATA_DIR` y `MAPEO_CACHE_DIR` permiten separar datos y cachés del checkout. Se mantiene el bind local `127.0.0.1`; no se habilitó acceso por red ni se abrió firewall.
- El error de búsqueda de `01-Inventarios` dentro del checkout se explicó por iniciar Python sin el launcher, que es quien configura `MAPEO_DATA_DIR`; con el launcher y la ruta externa correcta, la app cargó las fuentes.
- La revisión del checkout encontró algunos archivos de fuentes ya versionados en carpetas Pivot, RES-REC, KMZ y PA. No se añadieron datos corporativos en este trabajo; antes de alojar o versionar más, se debe revisar con los dueños qué archivos deben permanecer en Git.
- Quedan por confirmar con TI/DBA: instancia/versión y driver SQL Server, identidad/permisos del servicio, TLS/certificado, DNS/proxy/SSO/firewall, disponibilidad, backups/recuperación y runtime administrado. Se compararán servicio Windows nativo y contenedor solo después de confirmar compatibilidad y operación.
- La inspección de referencia de `app declinador` no encontró una implementación reutilizable de SQL Server ni una guía de despliegue on-premise. Se registraron parámetros de conexión literales como riesgo potencial, sin copiar ni reutilizar valores; si fueran credenciales reales, corresponde validarlas y rotarlas con el dueño/DBA.

### 4. Modularización de responsabilidades

Se trasladaron responsabilidades desde `app.py` a módulos enfocados, preservando los puntos de integración, las claves de estado y la presentación:

- **Caché persistente de inventarios:** operaciones de almacenamiento para Inventario y Pozos Tipo en [`src/cache/inventory_cache.py`](../src/cache/inventory_cache.py). La app conserva en `app.py` la integración con Streamlit, los loaders y el estado de sesión.
- **Clasificación y QA/QC:** reglas de clasificación, colores y preparación de resúmenes SEC/PRMS separadas de sus renderers; las comprobaciones de categorías por pozo quedaron en [`src/qa_qc/well_categories.py`](../src/qa_qc/well_categories.py).
- **Balance de categorías:** cálculo, conciliación, detalle y figura de Previa vs Nueva en [`src/visualization/category_balance.py`](../src/visualization/category_balance.py); su interfaz quedó en [`src/ui/sections/category_balance.py`](../src/ui/sections/category_balance.py).
- **Resumen SEC/PRMS:** preparación de datos y visualización separadas de la interfaz en [`src/visualization/classification_summary.py`](../src/visualization/classification_summary.py) y [`src/ui/sections/classification_summary.py`](../src/ui/sections/classification_summary.py).
- **Reservas vs PA:** cruce PA–Inventario y construcción del universo compartido en [`src/pa/matching.py`](../src/pa/matching.py) y [`src/pa/analysis.py`](../src/pa/analysis.py). La UI y las figuras se organizaron en [`src/ui/sections/pa_analysis.py`](../src/ui/sections/pa_analysis.py) y [`src/visualization/pa_dashboard.py`](../src/visualization/pa_dashboard.py). El mismo universo continúa siendo consumido por el overlay del mapa.
- **Otras piezas visuales reutilizables:** asociación espacial de etiquetas, paletas de color y helpers de exportación quedaron en módulos dedicados (`src/visualization/spatial_labels.py`, `src/visualization/colors.py` y `src/utils/export_helpers.py`).

El cambio de modularización se publicó en la rama `feature/356065-revamping`, en el commit `c9727c9` (“Modularize app sections and PA dashboard”). En la comparación física de `app.py` antes y después de ese commit, el archivo pasó de 25.992 a 22.982 líneas; las responsabilidades extraídas quedaron en módulos y pruebas. El inventario inicial de arquitectura, que reflejaba un corte anterior, registraba 30.171 líneas y debe leerse como una fotografía histórica.

### 5. Datos, rutas y caché

- Se confirmó que los libros Excel de trabajo permanecen en una ubicación externa de OneDrive y se cargan mediante `MAPEO_DATA_DIR`; no se copiaron al repositorio.
- Para iniciar la app con esa configuración se utiliza el launcher del proyecto. Ejecutar Python directamente puede omitir la variable de entorno y buscar los datos dentro del checkout.
- Los archivos `.pkl` son una caché local serializada derivada de las fuentes; **no son una base de datos como SQLite ni reemplazan a los Excel**. Su propósito es evitar repetir parte de la carga/preparación. La fuente de verdad sigue siendo Excel.
- Las firmas de fuentes usan metadatos de archivo; inventario y RES-REC contemplan `mtime_ns` y digest BLAKE2. No se hashean cientos de megabytes en cada rerun; un reemplazo que conserve exactamente tamaño y timestamp puede no detectarse.
- Las escrituras de `.pkl` son atómicas para evitar dejar archivos parciales; los accesos y errores quedan registrados y las cachés regenerables tienen un fallback explícito. `MAPEO_CACHE_DIR` permite ubicar el almacenamiento fuera del checkout.
- Se corrigió el orden de conversión de `Fin de Concesión` para eliminar el `FutureWarning` de pandas preservando el valor esperado.
- La carpeta local de caché observada quedó con nueve archivos y unos 514,3 MB, incluidas generaciones anteriores y nuevas. No se borraron archivos; antes de automatizar limpieza falta acordar retención.
- La primera reconstrucción fría tras cambiar la firma de inventario superó cinco minutos; se interrumpió la corrida y se preservaron las cachés anteriores. Se mantuvo la firma técnica previa para evitar reconstruir además unos 458 MB de cachés SEC/PRMS. Esto fue un costo de regeneración excepcional, no el tiempo normal de cada rerun.
- Para la calidad de desarrollo se incorporó pytest como dependencia separada en `requirements-dev.txt` y se configuró `pytest.ini`. No había pytest en el entorno inicial; Ruff tampoco estaba instalado ni configurado, y no se añadió un linter en esta etapa.
- Con los datos configurados, la app mostró 14.846 pozos, 3.500 pads y 30 landings.

### 6. Selector claro/oscuro y legibilidad

- La configuración anterior fijaba un único tema y ocultaba el selector de apariencia de Streamlit. Se habilitaron las variantes `[theme.light]` y `[theme.dark]`.
- El modo claro conserva el acento `#156082`; el oscuro usa `#52B6D0`, una variante más luminosa de la misma gama.
- En [`assets/app.css`](../assets/app.css), los títulos de los expansores dejaron de usar un color oscuro fijo y ahora heredan el color del tema.
- Se probaron ambos modos en el navegador. En oscuro se verificaron fondo `#0E1117`, texto de expansor `#FAFAFA` y acento seleccionado `#52B6D0`; en claro se verificaron fondo blanco, texto legible y acento `#156082`.

### 7. Documentación y trazabilidad

- Se actualizó el inventario y plan de modularización: [`Inventario_y_plan_modularizacion_app.md`](./Inventario_y_plan_modularizacion_app.md).
- Se añadió a la bitácora técnica el registro del cambio de tema: [`bitacora-mejoras-tecnicas-357083.md`](./Seguimiento_Epica_356065/bitacora-mejoras-tecnicas-357083.md).
- Este documento consolida el resumen ejecutivo y los resultados verificables de la jornada.

## Verificaciones

Las pruebas se ejecutaron por etapa; sus cantidades pertenecen a conjuntos distintos y **no deben sumarse como si fueran una única suite**.

**Panorama cuantitativo:** entre los lotes de pytest citados en este resumen y en la bitácora hay aproximadamente **410 resultados `passed` reportados** (recuentos de corrida: 19, 19, 22, 31, 77, 38, 61, 28, 54, 23 y 38), además de al menos un `skipped`. Es una suma aproximada de resultados de ejecuciones sucesivas, **no 410 casos únicos**: las regresiones se repitieron y algunos conjuntos se solapan. Las pruebas de navegación AppTest, comprobaciones Node/JavaScript, `compileall`, `pip check` y las verificaciones de navegador también se hicieron, pero no se cuentan como casos pytest en esa cifra.

| Área | Resultado registrado |
|---|---|
| UI/navegación y código cliente | Chrome DevTools verificó bloqueo/restauración de secciones; `node --check`, simulación Node, AppTest del placeholder, `compileall` y pytest (19 passed, 1 skipped) pasaron en esa etapa. |
| Entorno y loader | `pip check`, `compileall` y pruebas de filtros, loader, Gun Barrel y caché (19 passed) pasaron en la línea de base. |
| Resumen SEC/PRMS, clasificación y caché | Se registraron regresiones focalizadas de 22, 31 y posteriormente 77 pruebas aprobadas en distintas etapas; no son cantidades sumables. |
| Balance de categorías | 38 pruebas combinadas aprobadas; AppTest sin excepciones con cuatro gráficos. |
| Reservas vs PA | 61 pruebas focalizadas aprobadas; AppTest con fuentes externas, tablero y overlay activos: cero excepciones, cinco gráficos y cuatro dataframes. |
| Rendimiento | Mediciones Chrome, AppTest y cronómetros Python registradas por separado; no se consideran comparables entre harness, estado frío y recargas cálidas. |
| Temas | Navegador verificó claro y oscuro: en oscuro, texto de expansor `#FAFAFA` y acento `#52B6D0`; en claro, texto legible y acento `#156082`. |
| Servicio local | `compileall` y `git diff --check` aprobados en las etapas registradas; el health endpoint respondió `200 ok`. |

En AppTest se observó una advertencia no fatal preexistente relacionada con `area_polygons_max_points`; no produjo excepciones ni forma parte de los cambios de hoy.

## Estado y próximos pasos

- La app continúa ejecutándose localmente en `127.0.0.1:8502`; no se debe cerrar el proceso si se quiere mantener disponible la interfaz.
- `app.py` sigue siendo grande y se conserva deliberadamente como entry point/orquestador; la modularización es gradual, no una reescritura completa.
- Para 357087: repetir mediciones frías/cálidas controladas, confirmar el espaciado de subpestañas y la transición/atenuación de controles, diagnosticar CLS y acordar la validación de negocio antes de optimizar la agregación QA/QC o diferir Pozos Tipo.
- Para 357089: conseguir con TI/DBA los datos pendientes de infraestructura, identidad, red, SQL Server y operación antes de elegir hosting o persistencia. No hubo despliegue ni migración.
- Quedan secciones funcionales por relevar y extraer con el mismo criterio. La encapsulación de builders HTML/CSS dinámicos está contemplada como fase posterior.
- El estado de Azure Boards debe confirmarse allí; esta evidencia local no cierra Tasks ni actualiza sus horas/estados.
- No se cambió la lógica de negocio ni se afirma una reducción de rendimiento hasta que exista una comparación válida antes/después.
