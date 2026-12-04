# Guion para Review y Planning — App Mapeo Inventario Reservas

**Reunión:** 27 de octubre de 2026
**Propósito:** presentar el estado de avance, los riesgos y decisiones pendientes, y acordar un alcance viable para el próximo sprint.
**Base:** [Épica 356065 — Revamping App Reservas](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356065), documentación técnica y evidencia local. Este documento es un guion de conversación; no reemplaza la priorización ni la asignación formal en Azure Boards.
**Actualización de Boards:** 27/10/2026, luego del cierre de 356070 y la creación del PBI 358919 y la Task 358921.

---

## 1. Mensaje de apertura

> La aplicación ya aporta valor para explorar y analizar inventarios, reservas, recursos y perfiles técnicos, pero hoy depende de una ejecución local, archivos Excel y procesos que crecieron de forma orgánica. En este sprint avanzamos en entenderla, hacerla más mantenible y medir sus cuellos de botella antes de proponer una centralización o una migración de datos.
>
> La decisión principal no es todavía “qué tecnología usar”, sino **qué problema resolvemos primero, con qué evidencia y qué condiciones debe cumplir la futura operación centralizada**.

---

## 2. Qué hace hoy la aplicación

La aplicación es un tablero interno de Streamlit para consultar y analizar información de Reservas. Integra varias fuentes de negocio:

- inventarios de pozos;
- Reservas y Recursos;
- Pozos Tipo, EUR y perfiles;
- Volúmenes Técnicos bajo los marcos SEC y PRMS;
- datos PA;
- geometrías y polígonos KMZ.

Para el usuario, esto se expresa en mapas, filtros, controles de calidad, resúmenes de clasificación, curvas/perfiles, comparaciones y exportaciones. Es importante destacar que no es “un Excel con gráficos”: hay reglas de preparación, normalización, clasificación y cruces entre fuentes que sostienen la interpretación funcional.

### Cómo está construida

- **Interfaz y orquestación:** Streamlit, con [`app.py`](../app.py) como punto de entrada y coordinador.
- **Procesamiento:** pandas, NumPy, Plotly y módulos propios para cargas, filtros, QA/QC, geometrías, visualizaciones y exportaciones.
- **Fuente vigente:** archivos Excel/KMZ. Los Excel siguen siendo la referencia de negocio.
- **Aceleración local:** cachés `.pkl` regenerables. No son una base de datos ni reemplazan la fuente oficial.
- **Ejecución actual:** local, con rutas configurables para datos y cachés. La aplicación no está publicada como servicio corporativo ni abierta a la red.

El diseño actual responde a un uso exploratorio y local. Para evolucionar a una operación centralizada habría que resolver además identidad, permisos, servidor, red, respaldo, monitoreo, gobierno de datos e ingesta/versionado; ninguno de esos temas se debe asumir resuelto por elegir un formato de archivo o un motor de consulta.

---

## 3. Qué se avanzó en este sprint y por qué

### 3.1 Relevamiento y trazabilidad de la solución

Se documentaron fuentes, módulos, rutas, cachés, dependencias, secuencia de ejecución y riesgos de operación. Esto atiende al [PBI 356067 — Relevar la solución actual y sus dependencias](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356067).

**Por qué se empezó por aquí:** la aplicación concentra lógica de negocio y tratamiento de datos que no se puede reemplazar de forma segura sin identificar dependencias implícitas. El relevamiento evita confundir una mejora técnica con una simplificación funcional que cambie resultados.

El trabajo de relevamiento sigue abierto en Boards: la validación técnica local de la Task 356070 quedó Done, pero la Task 356068 todavía tiene pendiente actualizar y completar el inventario frente a la modularización más reciente y al entorno objetivo. Por eso el PBI 356067 aún no se propone para cierre. La implementación de modularización se separó del relevamiento en un PBI nuevo, 358919, con una primera Task estimada en 40 h (358921).

También se dejó una estructura de documentación que distingue:

- hechos medidos o validados;
- hipótesis y alternativas;
- decisiones que requieren a TI/DBA o al referente funcional;
- trabajo de diagnóstico frente a trabajo de implementación.

### 3.2 Mejoras de mantenibilidad sin reescritura

Se avanzó con modularización gradual, manteniendo [`app.py`](../app.py) como punto de entrada para no romper la integración existente. Se extrajeron responsabilidades de caché, clasificación/QA-QC, resúmenes SEC/PRMS, balance de categorías, PA, visualización y exportación a módulos específicos.

**Por qué no se reescribió la aplicación:** una reescritura ahora aumentaría el riesgo funcional y retrasaría la obtención de evidencia. La estrategia fue aislar responsabilidades y agregar pruebas alrededor de comportamientos existentes, para poder cambiar componentes con más control.

Para que el alcance quede trazable, el trabajo futuro de modularización tiene un PBI propio, [358919 — Modularizar progresivamente la aplicación de Reservas](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/358919), bajo la Feature 356066. Su Task inicial, [358921 — Ejecutar primera fase de modularización](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/358921), está estimada en 40 h; es una estimación de la primera fase, no del esfuerzo total. Ambos quedaron fuera de una iteración para decidir su prioridad en la planificación.

También se trabajó sobre experiencia de uso y compatibilidad:

- navegación y carga diferida de secciones;
- indicador de transición menos invasivo y bloqueo temporal contra selecciones encadenadas;
- recuperación del selector claro/oscuro y corrección de contraste;
- eliminación de usos de APIs obsoletas de Streamlit en componentes estáticos.

Estas mejoras reducen trabajo innecesario o mejoran la interacción, pero no se presentan como una reducción global de tiempos sin una comparación controlada.

### 3.3 Datos, rutas y cachés

Se aclaró el rol de los datos y de las cachés:

```text
Excel / KMZ de negocio  →  preparación de la app  →  caché .pkl regenerable
```

Los `.pkl` aceleran cargas locales, pero no aportan por sí mismos gobierno, auditoría, concurrencia ni integración multiusuario. Se reforzaron firmas y escrituras atómicas para evitar publicar cachés incompletas, y se mantuvo la separación entre código, datos y cachés.

Los datos voluminosos de `01-Inventarios` y `02-Agrupa Pozos`, además de cachés y entornos Python, están excluidos de Git. Esto es deliberado: el repositorio contiene código y documentación, no copias de las fuentes corporativas.

### 3.4 Medición de performance: de percepción a evidencia

Se incorporó instrumentación para separar carga, filtros, QA/QC, agregaciones, preparación de perfiles y gráficos. La conclusión relevante no es todavía una optimización definitiva:

- en recargas cálidas medidas, Mapeo tomó aproximadamente **7,7 a 8,9 s**;
- QA/QC tomó aproximadamente **4,2 a 5,1 s**;
- la generación de texto de categorías por pozo explicó aproximadamente **4,0 a 4,8 s** en los casos donde se aisló;
- preparar Pozos Tipo antes de abrir esa sección agrega trabajo evitable.

**Decisión:** antes de optimizar, hay que fijar casos funcionales de referencia, diferenciar arranque frío de recarga cálida y comprobar equivalencia de resultados. La primera oportunidad a investigar es QA/QC y la carga diferida de Pozos Tipo, no un cambio indiscriminado de formato de datos.

### 3.5 Piloto reversible Parquet + DuckDB para Volúmenes Técnicos

Se implementó y subió un piloto limitado para [Task 356099 — Optimizar consultas y preparación de datos](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356099). El commit publicado es `aea5909`.

El piloto agrega una segunda ruta, **opt-in**, para Volúmenes Técnicos:

```text
Excel → preparación actual → .pkl confiable
                                ↓
                    comando separado de snapshot
                                ↓
                     Parquet versionado por fuente
                                ↓
       filtro de Inventario → UMR seleccionadas → DuckDB → UI actual
```

**Cómo explicaría por qué estamos probando esta combinación:** “Las bases técnicas son grandes y esta vista suele necesitar solo algunas columnas y las UMR de la selección actual. Parquet guarda los datos por columnas y comprimidos; DuckDB puede consultar ese archivo directamente y devolver solo las filas/columnas requeridas, sin cargar primero todo el `.pkl` a pandas. Lo comparamos porque apunta a ese patrón analítico de lectura selectiva.”

SQLite no se descartó como tecnología inútil: resuelve bien almacenamiento relacional local y transaccional, pero para este piloto habría que importar los datos a tablas y el objetivo específico es consultar snapshots analíticos Parquet sin cargar la base completa. Si más adelante se necesita persistencia corporativa compartida, concurrencia, auditoría o escritura multiusuario, eso requiere evaluar la alternativa con TI/DBA; SQLite tampoco se adopta ni se descarta para todos los usos.

Aspectos importantes:

- `pandas` + `.pkl` sigue siendo el comportamiento predeterminado y fallback.
- DuckDB solo consulta el Parquet cuando se activa explícitamente el modo piloto.
- La app consulta solo las UMR seleccionadas y las columnas técnicas necesarias; los filtros internos posteriores siguen trabajando sobre el subconjunto en memoria.
- El snapshot Parquet se construye fuera de los reruns interactivos, se valida contra la firma de las fuentes y se publica de forma atómica.
- El piloto **no** reemplaza los Excel, no migra datos, no implementa SQL Server ni constituye aún un ETL completo e independiente.

**Hallazgo cuantitativo:** las bases SEC/PRMS tienen alrededor de 1,7 millones de filas. Sus `.pkl` ocupan cerca de 218–219 MiB, mientras que los snapshots Parquet proyectados ocupan 28,13 MiB para SEC y 26,69 MiB para PRMS. En selecciones iniciales sobre un snapshot ya generado, DuckDB evitó cargar la base técnica completa y respondió mejor que leer el `.pkl` completo; cuando pandas ya tiene la base residente en memoria, pandas puede ser más rápido. Por eso el valor potencial está en reducir carga y memoria de la primera selección, no en reemplazar todos los filtros por DuckDB.

**Validación realizada:** las pruebas automatizadas del corte dieron **120 aprobadas y 1 omitida** por requerir fuentes grandes explícitas. Se verificaron conteos y equivalencia de campos técnicos relevantes. En una prueba manual, el mapa cargó en segundos; la primera entrada a Volúmenes Técnicos tomó alrededor de 15 segundos y, luego de eso, los filtros de UMR y marco respondieron rápido.

**Qué no se debe concluir todavía:** no es una migración de arquitectura ni una promesa de performance global. Aún faltan mediciones de RSS del proceso Streamlit, escenarios frío/caliente comparables y validación de resúmenes, perfiles, filtros por documento/categoría/fecha, FVU/FC y descargas.

---

## 4. Situación en Azure Boards

| Línea de trabajo | Estado actual | Lectura para la reunión |
|---|---|---|
| [356065 — Revamping App Reservas](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356065) | In Progress | Épica activa: evolución gradual hacia una solución centralizada, accesible y mantenible. |
| [356066 — Centralización y despliegue productivo](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356066) | In Progress | Feature activa; ahora contiene un PBI específico para la modularización progresiva, separado del relevamiento. |
| [356067 — Relevar la solución actual](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356067) | In Progress | No cerrar todavía: 356068 debe completar/actualizar el inventario frente a la versión vigente y luego se debe revisar la evidencia consolidada. |
| [356068 — Inventariar módulos, librerías y configuraciones](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356068) | In Progress | Estimación original 8 h; quedan 5 h. El inventario local existe, pero falta alinear la evidencia con las extracciones de modularización y el entorno objetivo. |
| [356069 — Documentar secuencia de ejecución y dependencias locales](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356069) | Done | Cerrada; Azure registra 12 h completadas frente a 8 h estimadas. |
| [356070 — Validar el relevamiento técnico con la versión vigente](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356070) | Done | Cerrada con 5 h completadas frente a 6 h estimadas; valida el entorno local, no el despliegue central ni la aceptación funcional del negocio. |
| [358919 — Modularizar progresivamente la aplicación de Reservas](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/358919) | New | PBI nuevo bajo 356066, con criterios de aceptación; separado del relevamiento 356067 y todavía sin iteración. |
| [358921 — Ejecutar primera fase de modularización](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/358921) | To Do | Task hija de 358919, con 40 h estimadas y restantes para la primera fase; aún sin iteración asignada. |
| [357083 — Evaluar mejoras técnicas y alternativas](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/357083) | In Progress | Diagnóstico técnico y operativo; no debe absorber implementación productiva. |
| [357087 — Calidad técnica, mantenibilidad y rendimiento](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/357087) | In Progress | Hay instrumentación y hallazgos; resta cerrar la línea de base y priorizar el primer hot path. |
| [357089 — Operación on-premise, datos y caché/persistencia](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/357089) | In Progress | Hay evaluación inicial; falta información de TI/DBA para una recomendación operativa. |
| [356097 — Optimizar visualizaciones](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356097) | New | PBI que contiene la línea de performance y visualización. |
| [356098 — Perfilar tiempos de carga](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356098) | In Progress | Debe consolidar línea de base comparable, no solo mediciones aisladas. |
| [356099 — Optimizar consultas y preparación](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356099) | In Progress | Contiene el piloto reversible Parquet + DuckDB; resta validación y recomendación de continuar, ajustar o detener. |
| [356079 — Ingesta centralizada y persistencia](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356079) | New | Feature futura: modelo, importación/validación y vigencia/histórico. No iniciar una implementación completa sin decisiones funcionales y de infraestructura. |

### Propuesta explícita de cierre y continuidad

**Cierres ya registrados y siguientes decisiones:**

- **356069 — Documentar secuencia de ejecución y dependencias locales (Task):** ya está en Done. El comentario registra 12 h completadas frente a 8 h estimadas.
- **356070 — Validar el relevamiento técnico con la versión vigente (Task):** ya está en Done, con 5 h completadas frente a 6 h estimadas. La validación es local y no equivale a despliegue central ni a aceptación funcional del negocio.
- **356067 — Relevar la solución actual y sus dependencias (PBI):** mantener In Progress. No cerrarlo todavía: primero completar/actualizar 356068 frente a la modularización más reciente, revisar el informe para que su versión inspeccionada y sus módulos coincidan con el estado vigente, y obtener conformidad del relevamiento.
- **356068 — Inventariar módulos, librerías y configuraciones (Task):** mantener In Progress; Azure registra 5 h restantes de 8 h estimadas. La evidencia existente es útil, pero el inventario debe reflejar las extracciones recientes y aclarar qué corresponde al entorno local y qué falta validar para la plataforma central.
- **357087 — Analizar calidad técnica, mantenibilidad y rendimiento (Task):** el diagnóstico, las mediciones disponibles, los riesgos y las oportunidades están documentados. Es una tarea de análisis, no de implementación. Proponer cierre si se acepta la priorización de hallazgos y se deja explícito que la línea de base fría/caliente de la app completa pertenece a **356098**, y la aceptación funcional del piloto a **356099**. Azure Boards aún muestra 12 h restantes; revisar ese saldo antes de cerrar.

**Mantener abiertos / continuar:**

- **357089 — Operación on-premise, acceso y caché/persistencia (Task):** faltan confirmaciones del servidor de referencia y validaciones con TI/DBA; cerrarla solo cuando el relevamiento y la recomendación preliminar sean aceptados. Si no hay disponibilidad de esos referentes, registrar la dependencia y no prometer su resolución en el sprint corto.
- **356098 — Perfilar tiempos de carga (Task):** faltan escenarios controlados frío/caliente y RSS del proceso Streamlit completo.
- **356099 — Optimizar consultas y preparación (Task):** faltan pruebas funcionales end-to-end y la recomendación final del piloto. La validación manual favorable no cubre todos los criterios.
- **357083 — Evaluar mejoras técnicas y alternativas (PBI):** mantener abierto hasta aceptar sus entregables y resolver o replanificar las Tasks 357087/357089.

**Features:** no propongo cerrar ninguna Feature. **356065** y **356066** siguen siendo objetivos amplios; **356079**, **356092**, **356105** y **356118** continúan en backlog/estado New y no deben marcarse como terminadas.

> Respuesta corta a “¿hay algo que ya podamos completar?”: **356069 y 356070 ya están cerradas en Azure**. **356068 y 356067 deben seguir abiertas** hasta actualizar y revisar el inventario vigente. **357087** sigue siendo candidato a cierre si Tony acepta el diagnóstico y se separan sus pendientes de 356098/356099. No recomiendo cerrar 357089, 356098 ni 356099 con la evidencia actual.

### Orden propuesto

1. Mantener 356068 en curso y actualizar el inventario con la modularización vigente; después revisar el cierre de 356067 con el responsable del relevamiento.
2. Confirmar con Tony si se acepta el diagnóstico de 357087; de ser así, cerrarlo y ajustar el trabajo remanente en Boards.
3. No cerrar Features ni el PBI padre 357083 hasta aceptar el alcance correspondiente.
4. Llevar 356098 y 356099 al siguiente sprint si la capacidad lo permite, con criterios verificables y horas revisadas.
5. Decidir si la Task de modularización 358921 (40 h estimadas) entra en la planificación; de no alcanzar la capacidad, dejarla en backlog sin comprometer un cierre.
6. Mantener la Feature 356079 en backlog hasta validar necesidades de modelo, vigencia, ownership y operación con negocio/TI/DBA.

---

## 5. Riesgos y dependencias que requieren validación

| Tema | Riesgo si se asume | Validación/decisión necesaria |
|---|---|---|
| Infraestructura | Diseñar contra un servidor, red o plataforma no confirmados. | Confirmar Windows Server, acceso de red, DNS, firewall/proxy, TLS, monitoreo, backups y responsable operativo. |
| Datos y gobierno | Tratar un Excel o `.pkl` como base de datos central. | Definir fuente oficial, trazabilidad, criterio de versión vigente, histórico y retención. |
| Base de datos | Adoptar SQL Server o DuckDB solo por performance local. | Confirmar concurrencia, escritura, auditoría, integración y soporte DBA. |
| Identidad y seguridad | Exponer una app o secretos sin mecanismo corporativo. | Definir SSO/autorización, permisos de servicio y gestión aprobada de secretos. |
| Rendimiento | Optimizar un síntoma y alterar cálculos de Reservas. | Casos funcionales de referencia, métricas reproducibles y comparación antes/después. |
| Capacidad de sprint | Comprometer implementación amplia en un sprint con disponibilidad reducida. | Priorizar un objetivo principal, con un resultado verificable y trabajo opcional explícito. |

---

## 6. Propuesta de alcance para el próximo sprint corto

El próximo sprint tiene capacidad reducida por los hackatones de Agua y Frac-Hit, la preparación de un DPIA y dos feriados. Por ese motivo, la recomendación es **no planificar una migración ni una implementación de persistencia central**. El objetivo debe ser cerrar evidencia y dejar preparado el siguiente paso con bajo riesgo.

### Objetivo principal recomendado

**Completar la decisión técnica del piloto de Volúmenes Técnicos y consolidar una línea de base de performance reproducible.**

**Work items existentes a planificar explícitamente en la próxima iteración:**

- **356098 — Perfilar tiempos de carga:** medir un caso frío y uno cálido definidos, registrar RSS pico de Streamlit completo y separar carga, preparación, consulta y render.
- **356099 — Optimizar consultas y preparación:** completar el recorrido funcional acordado, resolver la estrategia de caché aislada del piloto y emitir recomendación de continuar/ajustar/detener.
- Asignar el PBI padre **356097** y sus Tasks a la iteración correcta al planificar; al momento de esta revisión, 356098/356099 figuran `In Progress`, pero su Iteration Path está en la raíz del proyecto, no en la iteración `2026.10 2`.

**Prioridad si la capacidad no alcanza para ambos:** concentrarse en 356099 para concluir el piloto con una recomendación; mantener 356098 acotado a las mediciones necesarias para respaldarla. No comprometer el cierre de ambos sin revisar las horas disponibles del sprint.

**Trabajo nuevo del backlog:** no crear otra Feature ni duplicar Tasks. El trabajo de modularización ya tiene el PBI **358919** y la Task **358921**, esta última estimada en 40 h para una primera fase; dejarla sin iteración hasta decidir explícitamente si cabe en el sprint corto o en uno posterior. Dejar **356079** y sus PBIs **356080/356084/356088** sin iniciar en este sprint corto, salvo que Tony priorice explícitamente una definición de datos y esté disponible el referente de Reservas. La Task **357089** solo debería incluirse si se agenda tiempo concreto con TI/DBA; de lo contrario, mantenerla abierta con esa dependencia registrada.

Entregables mínimos:

1. Medir la aplicación completa en escenarios frío/caliente definidos, incluyendo RSS del proceso Streamlit y separando carga, consulta y preparación.
2. Validar funcionalmente el piloto en los flujos acordados: resumen, perfiles, filtros por documento/categoría/fecha, FVU/FC y descargas.
3. Corregir la estrategia de caché del piloto para que sus snapshots técnicos no obliguen a aislar o reconstruir las demás cachés de la app.
4. Emitir una recomendación escrita: **continuar**, **ajustar** o **detener** el piloto, con evidencia y condiciones.
5. Actualizar los criterios pendientes y estimaciones en Azure Boards con el resultado real.

### Trabajo opcional, solo si el objetivo principal queda cerrado y la capacidad lo permite

- Prototipo acotado y medido para diferir el cálculo QA/QC o la preparación de Pozos Tipo, manteniendo el resultado de negocio.
- Avanzar con el checklist de TI/DBA: servidor, red, identidad, operación y opciones de persistencia.
- Iniciar 358921 solo si se acuerda reducir su alcance de 40 h a un entregable de sprint explícito; cualquier extracción debe tener pruebas y actualizar el inventario de 356068.

### Trabajo que explícitamente no recomiendo comprometer en este sprint

- Migración completa de Excel a una base de datos.
- Implementación productiva de SQL Server.
- Despliegue de Streamlit en red corporativa.
- ETL central de todas las fuentes.
- Reescritura de `app.py` o cambio masivo de arquitectura.

---

## 7. Decisiones y preguntas para Tony

1. **Prioridad funcional:** ¿qué sección o flujo representa el mayor dolor operativo y debe definir el primer caso de aceptación de performance?
2. **Criterio de éxito:** ¿qué mejora debe ser perceptible/medible para considerar útil la optimización: primera carga, filtros, memoria, simultaneidad o tiempo de actualización de datos?
3. **Datos:** ¿quién define la fuente oficial, la vigencia por cierre y las reglas de homologación de identificadores?
4. **Infraestructura:** ¿quiénes son los referentes de TI/DBA para confirmar servidor, identidad, red, SQL Server, backup y operación?
5. **Arquitectura:** ¿validamos el enfoque incremental —Excel como fuente, caché/Parquet como aceleración, SQL Server solo si el caso lo requiere— en lugar de decidir una migración ahora?
6. **Capacidad:** ¿aceptamos que el sprint corto se enfoque en evidencia, validación y decisión, dejando la implementación mayor para el siguiente ciclo?
7. **Azure Boards:** ¿qué evidencia y revisión faltan para cerrar 356068/356067? ¿Se prioriza la Task 358921 de modularización (40 h) en el sprint corto o se mantiene para un ciclo posterior? ¿Qué items deben pasar al próximo sprint?

---

## 8. Cierre sugerido

> El avance más importante no es una tecnología nueva aislada: es haber pasado de una aplicación local poco caracterizada a una base con documentación, pruebas, mediciones y una alternativa técnica controlada.
>
> El piloto muestra que hay una oportunidad concreta para reducir el costo de cargar datos técnicos selectivos, pero también confirma que no existe un reemplazo universal: pandas, Parquet, DuckDB y una futura base central cumplen roles distintos.
>
> Para el sprint corto propongo cerrar la evidencia necesaria para decidir bien, priorizar una mejora concreta de bajo riesgo y destrabar las definiciones de negocio e infraestructura que condicionan el salto a una operación centralizada.

---

## Referencias

- [Resumen ampliado del 22 y 23 de octubre](./Resumen_trabajo_2026-10-23.md)
- [Propuesta de optimización de performance y evolución de datos](./Propuesta_optimizacion_performance_y_datos.md)
- [Bitácora de mejoras técnicas](./Seguimiento_Epica_356065/bitacora-mejoras-tecnicas-357083.md)
- [Plan de mejoras técnicas](./Seguimiento_Epica_356065/plan-mejoras-tecnicas-357083.md)
- [Inventario y plan de modularización](./Inventario_y_plan_modularizacion_app.md)
- [Contexto y estado del proyecto](./CONTEXTO_Y_ESTADO.md)
