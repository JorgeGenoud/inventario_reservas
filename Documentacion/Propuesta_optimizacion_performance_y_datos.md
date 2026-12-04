# Propuesta de optimización de performance y evolución de datos

**Fecha:** 26 de octubre de 2026

**Ámbito:** App Mapeo Inventario Reservas

**Relacionada con:** [PBI 357083](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/357083), [Task 357087](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/357087), [Task 357089](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/357089), [plan de mejoras técnicas](./Seguimiento_Epica_356065/plan-mejoras-tecnicas-357083.md) y [plan de modularización](./Inventario_y_plan_modularizacion_app.md).

## 1. Decisión propuesta

Se propone una evolución en tres etapas, sin asumir que una tecnología sustituye automáticamente a otra:

1. **Optimizar y medir el flujo actual** de Excel, `.pkl`, cachés de Streamlit y cálculos de cada sección.
2. **Realizar un piloto aislado** de Parquet + DuckDB sobre una fuente y consultas representativas, comparado contra el flujo vigente con los mismos datos.
3. **Decidir la arquitectura central** después del piloto y de las definiciones de TI/DBA. SQL Server se evalúa como persistencia compartida y fuente de verdad futura; no como reemplazo automático de toda caché local.

La recomendación de mediano plazo es **ETL separado + Parquet + DuckDB para consultas analíticas**, si el piloto demuestra la ganancia y se mantiene el perfil actual de lecturas analíticas con actualizaciones periódicas. Varios usuarios de solo lectura no obligan por sí solos a usar SQL Server: hay que medir sesiones, recursos y operación. Si se necesitan escrituras concurrentes, auditoría central, integración con otros consumidores o reglas de integridad administradas, debe evaluarse **SQL Server corporativo**, con Parquet y/o caché como capas de aceleración. La elección corresponde al equipo responsable del producto y la operación, con la evidencia técnica, funcional y de infraestructura disponible.

No se propone migrar datos ni cambiar la fuente oficial en esta etapa.

## 2. Punto de partida real de la aplicación

La propuesta genérica analizada es útil como dirección, pero debe adaptarse a los hechos observados:

| Tema | Situación actual comprobada | Consecuencia para la propuesta |
|---|---|---|
| Fuentes | La aplicación consume varias carpetas y libros Excel: Inventario, Pozos Tipo, Agrupa Pozos/Volúmenes Técnicos, RES-REC, PA y KMZ. | No existe un único Excel ni una sola tabla que pueda migrarse sin modelar dependencias y reglas por fuente. |
| Caché persistente | Inventario y Pozos Tipo usan `.pkl` derivados, con firma de metadatos, escritura atómica y directorio configurable mediante `MAPEO_CACHE_DIR`. | La caché actual ya evita parte de la lectura de Excel; antes de sustituirla debe medirse su costo real de lectura, memoria e invalidación. |
| Caché en proceso y sesión | Existen funciones `st.cache_data`; además, Inventario y Pozos Tipo se mantienen en `st.session_state` durante la sesión, sin copiar el dataframe en cada rerun. | No corresponde aplicar mecánicamente `st.cache_resource` para compartir dataframes mutables entre sesiones: aumentaría el riesgo de contaminación entre usuarios. |
| Carga diferida | La navegación principal y varias subpestañas ya se renderizan bajo demanda. | La mejora evita trabajo de secciones ocultas, pero traslada el costo a la primera apertura; no se debe declarar ahorro total sin benchmark comparable. |
| Principal costo medido | En tres recargas cálidas comparables, Mapeo tomó 7,681 a 8,852 s; QA/QC tomó 4,176 a 5,051 s. Generar texto de categorías por pozo tomó 3,962 a 4,757 s cuando se aisló. | El primer candidato de optimización no es el formato de archivo: es caracterizar y, si se valida funcionalmente, optimizar o diferir el cálculo QA/QC. |
| Operación objetivo | Se considera Windows Server 2022 con acceso desde la red YPF. Aún faltan identidad, TLS, firewall/proxy/SSO, driver SQL Server, operación, backup y responsables. | Ninguna decisión de base con servidor ni publicación en red puede considerarse aprobada hasta cerrar esas definiciones con TI/DBA. |

**Tamaño observado de la caché local:** 513,1 MB en seis archivos de aplicación al 26/10/2026. Los dos más grandes son `agrupa_pozos_SEC` (218,0 MB) y `agrupa_pozos_PRMS` (219,4 MB); corresponden a preparaciones técnicas separadas para cada clasificación, no a una copia accidental del mismo archivo. Las dos generaciones de Inventario y Pozos Tipo acumuladas ocupan 75,7 MB. Esta evidencia justifica medir retención y comparar Parquet, pero no demuestra por sí sola que la lectura de estos archivos sea el principal hot path.

**Perfil técnico puntual (26/10/2026):** se comprobó que los `.pkl` medidos corresponden a las firmas vigentes de las carpetas fuente SEC/PRMS (20 Excel cada una) y del Inventario. SEC contiene 1.726.600 filas y 20 columnas: 218,0 MB en disco, 1.087,7 MB de memoria profunda del dataframe y 7,529 s en una lectura directa del pickle. PRMS contiene 1.727.405 filas y 20 columnas: 219,4 MB en disco, 1.096,0 MB de memoria profunda y 3,099 s en una lectura directa. Son lecturas puntuales, no una serie controlada frío/caliente ni una comparación con Parquet.

Al abrir Volúmenes Técnicos con el backend predeterminado pandas, `_preload_tecnicos_sources()` precarga ambos marcos en el estado de la sesión; el piloto DuckDB omite esa precarga. Solo los dos dataframes base suman aproximadamente 2,18 GB de memoria profunda; no incluye la caché interna serializada de Streamlit, copias canónicas/variantes, intermedios, gráficos ni el resto del proceso. La memoria residente total aún debe medirse; el costo bajo concurrencia no se conoce y no se hará una prueba multiusuario. El inventario disponible tiene 49 UMR distintas; al filtrar las dos bases técnicas por todas ellas queda más del 99,98 % de sus filas. Por tanto, empujar únicamente esa selección completa de UMR a DuckDB no sería selectivo; deben evaluarse filtros de usuario, columnas proyectadas y agregaciones de resumen/perfiles.

### 2.1 Límites de los `.pkl`

Los `.pkl` actuales son **cachés locales regenerables**, no una base de datos ni la fuente de negocio. Son apropiados como acelerador temporal cuando la aplicación produce y consume el archivo en un entorno confiable, pero tienen límites:

- se recuperan completos, sin selección de columnas o filas;
- dependen del ecosistema Python/pandas y no son un formato de intercambio;
- no representan por sí mismos versionado de negocio, permisos, auditoría ni concurrencia;
- el archivo debe tratarse como confiable: cargar un pickle de procedencia desconocida es inseguro;
- las firmas actuales son de metadatos; un reemplazo que conserve exactamente tamaño y timestamp puede no detectarse.

Esto no vuelve incorrecta la caché actual. Define por qué debe conservarse como capa de rendimiento y no convertirse en la arquitectura de persistencia compartida.

## 3. Flujo actual y oportunidades

### 3.1 Flujo de datos actual

```mermaid
flowchart TD
    U[Usuario interactúa con la app] --> R[Streamlit ejecuta el script]
    R --> S{¿Datos ya en memoria para este usuario?}
    S -- Sí --> V[Usa la tabla ya cargada]
    S -- No --> F{¿Los archivos no cambiaron y existe caché válida?}
    F -- Sí --> P[Recupera tabla preparada desde .pkl]
    F -- No --> X[Lee y prepara los Excel]
    X --> W[Guarda caché .pkl de forma segura]
    P --> V
    W --> V
    V --> Q[Aplica filtros y prepara sección]
    Q --> M[QA/QC, agregaciones, figuras y UI]
    M --> U
```

Lectura rápida:

1. La app primero intenta reutilizar la tabla ya cargada para el usuario actual.
2. Si todavía no la tiene, intenta recuperar una copia preparada desde caché local.
3. Solo si no existe una copia válida, o los Excel cambiaron, vuelve a leer y preparar las fuentes.
4. Con los datos disponibles, aplica filtros, cálculos y gráficos de la sección elegida.

El punto crítico es que una interacción puede disparar un rerun. El flujo ya evita varias lecturas de Excel, pero los cálculos posteriores a cargar la tabla siguen siendo relevantes.

### 3.2 Secuencia de un rerun representativo

```mermaid
sequenceDiagram
    actor Usuario
    participant ST as Streamlit
    participant SS as session_state
    participant PC as Caché .pkl
    participant XL as Fuentes Excel
    participant CAL as Filtros y cálculos

    Usuario->>ST: Cambia sección o filtro
    ST->>SS: ¿Inventario de esta sesión cargado?
    alt Datos presentes
        SS-->>ST: Referencia a dataframe
    else Primera carga o recarga
        ST->>PC: Verifica firma y lee caché
        alt Caché válida
            PC-->>ST: Dataframes normalizados
        else Caché ausente o inválida
            ST->>XL: Lee y normaliza Excel
            XL-->>ST: Datos de fuente
            ST->>PC: Escribe .pkl atómico
        end
        ST->>SS: Guarda dataframes de la sesión
    end
    ST->>CAL: Filtra, agrega y construye vista
    CAL-->>Usuario: Renderiza resultado
```

La secuencia muestra dos líneas de trabajo independientes:

- reducir el costo de carga y preparación de fuentes;
- reducir el costo de cálculos y render que se ejecutan después de cargar.

Una migración de formato puede ayudar principalmente a la primera. No elimina automáticamente groupby, conversiones, textos QA/QC, figuras Plotly ni reruns.

## 4. Evaluación de las alternativas

| Alternativa | Aplicación al proyecto | Ventajas | Límites o condiciones |
|---|---|---|---|
| Mantener Excel + `.pkl` | Válida como situación transitoria y para fuentes de negocio actuales. | Ya está operativa; evita repetir cargas completas de Excel; no requiere infraestructura nueva. | Sin lectura parcial, sin gobierno compartido y con cachés que requieren retención/invalidez controladas. |
| Parquet | Candidato para la salida del ETL y para datasets preparados. | Columnar, portable, comprimido, permite leer columnas/particiones; `pyarrow` ya figura en dependencias. | Requiere definir esquema, validaciones, versionado y compatibilidad con las reglas de cada fuente. No reemplaza por sí solo las consultas/transformaciones. |
| DuckDB + Parquet | Candidato preferido para el piloto analítico local o de un único servidor con muchas lecturas y actualizaciones periódicas. | SQL analítico, agregaciones y lectura selectiva; sin servicio de base separado; puede consultar Parquet y preagregados. | Agrega dependencia y una disciplina de conexiones/concurrencia; no es la fuente de verdad corporativa para escritura concurrente multiaplicación. Debe validarse en Windows Server 2022. |
| SQLite | Útil, eventualmente, para metadatos operativos: registro de cargas, estado de ETL o configuración técnica. | Incluido en Python; transaccional y sencillo. | No es la opción propuesta para grandes agregaciones analíticas ni para reemplazar el modelo de negocio compartido. |
| SQL Server corporativo | Alternativa objetivo si la organización requiere una fuente central, controles, auditoría y consumo multiusuario/multiaplicación. | Seguridad, permisos, operaciones, backup, concurrencia e integración corporativa. | Requiere modelo de datos, esquema, ETL, infraestructura, credenciales administradas, driver, TLS y aprobación DBA. Está fuera del diagnóstico actual. |
| Conexión al origen corporativo | Debe investigarse antes de diseñar otra réplica. | Podría eliminar la dependencia del Excel exportado. | Falta confirmar si los Excel son exportaciones de un sistema disponible y apto para consulta. |

### 4.1 Decisión condicional

```mermaid
flowchart TD
    A[Mediciones comparables del flujo actual] --> B{La carga/preparación de fuentes explica un costo relevante?}
    B -- No --> C[Priorizar QA/QC, filtros, figuras y reruns]
    B -- Sí --> D[Piloto Parquet + DuckDB]
    D --> E{El piloto preserva resultados y mejora las consultas objetivo?}
    E -- No --> C
    E -- Sí --> F{Se requiere escritura concurrente, auditoría, otros consumidores o seguridad central?}
    F -- No --> G[Adoptar Parquet + DuckDB como capa analítica local/servidor]
    F -- Sí --> H[Diseñar modelo y ETL para SQL Server con DBA]
    H --> I[Usar Parquet/caché solo como aceleración si corresponde]
```

## 5. Arquitectura objetivo por etapas

### 5.1 Etapa A: consolidar el rendimiento actual

No cambia la fuente oficial ni agrega una base de datos.

1. Medir por separado: firma, lectura `.pkl`, lectura Excel, copias de dataframes, filtros, QA/QC, preparación de Pozos Tipo, figuras y render.
2. Establecer escenarios repetibles: arranque frío, primer acceso a cada sección y recargas cálidas; mismos datos, filtros, versión y condiciones de caché.
3. Medir memoria del proceso y tamaño/retención de cachés.
4. Optimizar solo hot paths confirmados y con pruebas de equivalencia.
5. Evaluar `st.form`, `st.fragment` o el diferimiento adicional únicamente cuando el control no deba actualizar otras partes de la pantalla en cada cambio.

**No recomendado en esta etapa:** cambiar a `st.cache_resource` los dataframes compartidos como solución general. La aplicación hoy conserva dataframes por sesión y varios flujos pueden crear o modificar columnas derivadas. Compartir la misma instancia entre sesiones exige una garantía estricta de inmutabilidad que todavía no está demostrada.

**Matiz para el dataset técnico:** en el flujo revisado, `df_tecnicos_all` se usa como base de lectura y el filtro por UMR crea una copia antes de las transformaciones posteriores. No se encontró una mutación in-place de ese dataframe en el recorrido de Volúmenes Técnicos inspeccionado. Por su tamaño y precarga en cada sesión, una caché compartida de solo lectura con `st.cache_resource` también es una alternativa de menor cambio que merece compararse. Antes de adoptarla habría que completar la búsqueda de mutaciones, probar aislamiento/concurrencia y medir memoria por sesión y del proceso. No se descarta por principio ni se adopta sin esa validación.

### 5.2 Etapa B: piloto de datos analíticos

El piloto debe abarcar una fuente representativa y consultas reales; se propone comenzar por la que tenga alto volumen y consultas repetidas, luego de medir cuánto aporta su carga al tiempo total. No es necesario trasladar todas las transformaciones de Python a SQL de antemano ni guardar solamente resultados preagregados.

Para comparar las alternativas, se muestra primero el flujo actual y luego la arquitectura propuesta para el piloto.

```mermaid
flowchart LR
    U[Usuario interactúa con Streamlit] --> S[Streamlit ejecuta el script]
    S --> F[Calcula firma liviana de los Excel]
    F --> M{¿Datos de esa firma en memoria?}
    M -- Sí --> D[Usa la tabla en memoria]
    M -- No --> C{¿Caché .pkl válida para esa firma?}
    C -- Sí --> P[Lee tabla preparada del .pkl]
    C -- No --> X[Lee y prepara los Excel]
    X --> W[Guarda caché .pkl]
    P --> D
    W --> D
    D --> Q[Aplica filtros y prepara la sección]
    Q --> G[QA/QC, agregaciones, figuras y UI]
    G --> U
```

La firma se calcula con metadatos de los archivos (nombre, tamaño y fecha de modificación); no requiere cargar su contenido completo. Si la firma coincide y el `.pkl` existe y contiene un payload válido, se reutiliza la caché. Si no hay una caché válida para esa firma, recién entonces se leen y preparan los Excel. Por lo tanto, no es necesario cargar primero los Excel completos para decidir si la caché puede usarse.

#### Arquitectura propuesta para el piloto

```mermaid
flowchart LR
    subgraph Fuentes["Fuentes de negocio"]
        EX[Excel autorizados]
    end
    subgraph ETL["ETL separado de Streamlit"]
        E1[Leer hojas y validar estructura] --> E2[Normalización técnica mínima]
        E2 --> E3[Publicar Parquet base versionado]
    end
    subgraph Analitica["Capa analítica piloto"]
        PQ[(Parquet versionado)]
        DD[(DuckDB)]
    end
    subgraph App["App Streamlit"]
        Q[Consulta según sección y filtros]
        PY[Reglas particulares o preparación visual en Python]
        UI[UI y gráficos]
    end

    EX --> E1
    E3 -->|publicación atómica| PQ
    Q --> DD
    DD --> PQ
    DD -->|resultado reducido a dataframe| PY
    PY --> UI
```

La opción a probar es guardar en Parquet una **capa base técnicamente ordenada, pero no necesariamente preagregada**. “Técnicamente ordenada” significa, como mínimo, identificar las hojas y encabezados correctos, asignar tipos de columna consistentes y conservar período y procedencia. Los Excel continúan como fuentes originales; Parquet es una representación tabular de lectura.

Luego, DuckDB puede ejecutar filtros, selección de columnas, uniones y agregaciones para cada vista y entregar el resultado como dataframe a la app. Las reglas de negocio complejas o sensibles pueden permanecer inicialmente en Python. La elección se hace operación por operación, verificando resultados y tiempos; no se reescribe toda la lógica a SQL como requisito del piloto.

Antes de implementar, se releva el recorrido de las vistas priorizadas: qué fuente leen, qué funciones la transforman, qué filtros/agrupaciones/uniones aplican, cuántas filas y columnas usan y qué resultado debe conservarse. No es necesario inventariar cada función de la aplicación en la primera iteración: se empieza por las secciones prioritarias y los hot paths medidos.

**Importante:** para aprovechar lectura selectiva, la app debe enviar los filtros/columnas a DuckDB antes de traer los datos a pandas. Si primero lee todo Parquet a un dataframe y luego aplica los mismos filtros en Python, se conserva gran parte del costo actual. Si cada pantalla necesita toda la tabla, Parquet aún podría ahorrar disco, pero el beneficio en tiempo y memoria debe medirse.

El ETL no debe importar Streamlit. Puede ejecutarse manualmente, mediante una tarea programada o, más adelante, desde una interfaz administrativa autorizada. La aplicación de consulta solo lee una versión publicada y consistente.

### 5.3 Etapa C: centralización de persistencia

Si se aprueba SQL Server, la arquitectura objetivo debe separar ingestión, persistencia, consulta y presentación:

```mermaid
flowchart TD
    O[Fuentes Excel u origen corporativo] --> E[Proceso ETL controlado]
    E --> V[Validación y trazabilidad de carga]
    V --> DB[(SQL Server corporativo)]
    DB --> Q[Consultas parametrizadas y vistas/preagregados]
    Q --> ST[App Streamlit]
    DB --> BI[Otros consumidores autorizados]
    ID[Identidad corporativa, TLS, red y permisos] --> E
    ID --> ST
    ID --> DB
```

Esta etapa requiere el modelo de datos del feature de persistencia, validación de datos actuales/históricos, responsabilidades de operación y aprobación de TI/DBA. No se resuelve reemplazando llamadas a `read_pickle`.

## 6. Flujo de actualización de datos

La actualización debe producir una nueva versión válida antes de que la aplicación la consuma.

```mermaid
sequenceDiagram
    actor R as Responsable autorizado
    participant ETL as Proceso ETL
    participant V as Validador
    participant S as Almacén versionado
    participant A as App Streamlit

    R->>ETL: Solicita procesar fuente
    ETL->>V: Lee, tipa y valida estructura/reglas
    alt Validación falla
        V-->>R: Reporta errores y detiene la publicación
    else Validación correcta
        V->>S: Escribe versión temporal
        S->>S: Verifica y publica atómicamente
        S-->>ETL: Registra versión, fecha y métricas
        ETL-->>R: Confirma carga publicada
        A->>S: Detecta versión nueva en próxima consulta
        S-->>A: Dataset consistente
    end
```

El registro de carga debería contener, como mínimo: fuente, período/corte, firma o versión, cantidad de registros, resultado de validaciones, fecha/hora, responsable técnico y mensajes de error. Este flujo no implica exponer una página de carga a usuarios finales ni guardar contraseñas en Streamlit.

## 7. Plan de ejecución propuesto

| Fase | Entregable | Validación de salida | Dependencias |
|---|---|---|---|
| 0. Alinear objetivos | Definir vistas y consultas prioritarias, presupuesto de tiempo y memoria, y número esperado de usuarios. | Casos de medición acordados. | Responsables funcionales. |
| 1. Línea de base reproducible | Benchmark de arranque, navegación y recarga; perfil de lectura/cálculo/memoria; inventario de cachés y tamaños. | Resultados comparables por escenario, sin sumar métricas de harness diferentes. | Fuentes autorizadas y entorno estable. |
| 2. Optimización focalizada | Cambios mínimos sobre hot paths confirmados: QA/QC, Pozos Tipo diferido, cachés o reruns. | Pruebas de equivalencia y mejora medida antes/después. | Validación funcional. |
| 3. Diseño del piloto | Mapa de fuentes → funciones → transformaciones → resultados para las vistas priorizadas; esquema técnico mínimo de la fuente, consultas objetivo y estrategia de versiones. | Diseño acotado y casos de referencia para validar resultados. | Dueños de datos y responsables funcionales. |
| 4. Piloto Parquet + DuckDB | ETL independiente que publique una base Parquet técnicamente limpia; consultas SQL para las operaciones adecuadas y lógica Python donde convenga. Preagregados solo si las mediciones los justifican. | Igualdad de resultados y métricas de tiempo/RAM/disco contra el flujo actual. | Entorno de prueba, fuente autorizada y dependencias acordadas. |
| 5. Decisión de arquitectura | Matriz técnica, funcional, operativa y de costo. | Decisión explícita: mantener, adoptar DuckDB/Parquet o diseñar SQL Server. | TI, DBA y arquitectura. |
| 6. Implementación aprobada | Migración por fuente/sección, operación y observabilidad. | Pruebas de regresión, recuperación, concurrencia y seguridad. | PBI/Tasks de implementación separados. |

## 8. Métricas y criterios de aceptación

No se recomienda fijar un objetivo de segundos sin conocer la línea de base repetible. Se deben registrar, como mínimo:

| Dimensión | Métrica |
|---|---|
| Tiempo | Mediana y percentiles de arranque frío, primera apertura de sección, rerun de filtros y recarga cálida. |
| Carga | Tiempo separado de firma, lectura de Excel, lectura de `.pkl` o Parquet, normalización, caché y consultas. |
| Cálculo | Tiempo por filtros, QA/QC, agregaciones, preparación de Pozos Tipo y figuras. |
| Recursos | RAM pico del proceso, CPU y tamaño de cachés/datasets publicados. |
| Calidad | Igualdad de conteos, categorías, totales, unidades, gráficos y exportaciones contra casos de referencia. |
| Operación | Tiempo de ETL, fallas de validación, restauración de versión previa y trazabilidad de carga. |

Se considerará exitoso un cambio solo si:

1. preserva reglas y resultados de negocio comprobados;
2. mejora una métrica objetivo en el mismo escenario de comparación;
3. no incrementa de forma inaceptable RAM, tamaño de almacenamiento ni complejidad operativa;
4. tiene recuperación explícita ante fallas de carga o publicación;
5. no incorpora datos corporativos ni secretos al repositorio.

### Resultado del piloto reversible de SEC — 26/10/2026

Se ejecutó una prueba aislada sobre la caché SEC vigente, sin modificar la aplicación, los Excel ni los `.pkl`. El Parquet se creó en una carpeta temporal fuera del repositorio y se eliminó al terminar.

| Medición | Resultado |
|---|---:|
| Base SEC | 1.726.600 filas × 20 columnas |
| Memoria profunda del dataframe pandas | 1.087,7 MB; no equivale al RSS del proceso |
| Caché `.pkl` | 218,0 MB |
| Parquet temporal ZSTD | 19,6 MB; 91,0 % menos que el `.pkl` |
| Consulta representativa | Área ADCH_VM, 58.646 filas (3,3966 % de la base), con 13 columnas técnicas proyectadas |
| Carga del `.pkl` en esta corrida local | 1,276 s |
| Filtro y preparación canónica pandas en memoria | Mediana de 0,1374 s (3 repeticiones) |
| Filtro/proyección DuckDB sobre Parquet y la misma preparación canónica | Mediana de 0,1566 s (3 repeticiones) |
| Normalización y escritura del Parquet temporal | 1,691 s + 2,187 s, respectivamente; costo de preparación de una versión, no incluido en la consulta |

Para este escenario, sumar carga del `.pkl` y filtro/preparación arroja aproximadamente 1,41 s frente a 0,16 s para la consulta DuckDB, cerca de 9 veces menos. Esa comparación representa la selección inicial cuando todavía habría que cargar la base completa. Si el dataframe ya está disponible en memoria, el filtro pandas medido fue aproximadamente 14 % más rápido que la consulta DuckDB; por lo tanto, el resultado no justifica reemplazar los filtros pandas en todas las interacciones.

La igualdad se comprobó en los campos de negocio de la base canónica usada por la vista: clave UMR, fecha, Documento, Cat_Actual, contexto de inventario, seis métricas de fluidos, conversiones de unidades y banderas FVU/FC. Para ello se aplicó al Parquet la normalización que ya hace la app (parseo de fecha y conversión numérica de fluidos). La comparación fue exacta en valores y posiciones nulas. No se validaron todavía todas las figuras, exportaciones, filtros de extremo a extremo, PRMS ni el RSS pico del proceso.

### Repetición con PRMS — 26/10/2026

| Medición | Resultado |
|---|---:|
| Base PRMS | 1.727.405 filas × 20 columnas |
| Caché `.pkl` y memoria profunda | 219,4 MiB en disco; 1.096,0 MiB de memoria profunda |
| Lectura local del `.pkl` | 1,363 s en esta corrida con caché del sistema operativo caliente |
| Consulta representativa | Área ADCH_VM, una UMR, 58.646 filas (3,3950 % de la base) |
| Parquet temporal ZSTD | 26,7 MiB; 87,8 % menos que el `.pkl` |
| Normalización y escritura del snapshot | 4,708 s, una vez por versión de datos; no incluido en las consultas |
| Pandas: filtro y preparación canónica con la base en memoria | Mediana de 0,2245 s (3 repeticiones) |
| DuckDB: consulta/proyección | Mediana de 0,2704 s (3 repeticiones) |
| DuckDB: preparación canónica / tiempo total consulta + preparación | Mediana de 0,4529 s / 0,7232 s |
| RSS pico del proceso aislado, ruta pandas / consulta DuckDB | 744,9 MiB / 286,6 MiB |

La consulta proyectó 13 columnas técnicas de negocio y una columna auxiliar de orden, usada solo para comparar las filas en el mismo orden. La salida coincidió exactamente en 38 campos canónicos relevantes, incluidos valores nulos, fecha, Documento, Cat_Actual, contexto de inventario, seis métricas, conversiones y banderas FVU/FC. Se utilizaron los helpers actuales de preparación de `app.py`.

En esta muestra, DuckDB con un Parquet ya disponible completó consulta y preparación en 0,7232 s, frente a aproximadamente 1,588 s para cargar el `.pkl` y luego aplicar la mediana pandas. Sin embargo, con la base ya residente en memoria, pandas fue unas 3,2 veces más rápido que DuckDB en el flujo medido. Crear el snapshot durante la misma interacción costaría 4,708 s adicionales, por lo que el posible beneficio depende de generarlo y versionarlo fuera del camino interactivo. El menor RSS observado corresponde a procesos aislados; no mide el RSS total de Streamlit ni la concurrencia.

### Segunda selección PRMS: SCH_VM — 26/10/2026

| Medición | Resultado |
|---|---:|
| Selección | SCH_VM, 3 UMR: 054SCHA001, 054SCHA009 y 054SCHA010 |
| Filas seleccionadas | 195.054 (11,2917 % de 1.727.405) |
| Caché `.pkl` | 219,41 MiB |
| Parquet temporal ZSTD | 26,94 MiB; 87,72 % menos que el `.pkl` |
| Lectura local del `.pkl` | 1,1105 s; sistema de archivos caliente, no es una prueba fría |
| Normalización y escritura del snapshot | 2,1576 s; costo por versión, no incluido en las consultas |
| Pandas: filtro + preparación canónica, base residente | Mediana de 0,5471 s (3 repeticiones) |
| DuckDB: consulta/proyección | Mediana de 0,1349 s (3 repeticiones) |
| DuckDB: preparación canónica / total consulta + preparación | Mediana de 0,6134 s / 0,7476 s |
| Pico del proceso combinado del benchmark | 1.037,8 MiB; incluye carga, snapshot y ambas rutas, no es RSS de Streamlit |

La salida coincidió exactamente, en orden, valores y posiciones nulas, para 38 campos canónicos: clave UMR, datos identificadores y de período, fecha, contexto de inventario, seis métricas, conversiones y banderas FVU/FC. No hubo advertencias de preparación. El Parquet temporal se eliminó al finalizar.

Con el dataframe ya residente, pandas fue aproximadamente 1,37 veces más rápido que la consulta DuckDB más la preparación canónica (0,5471 s frente a 0,7476 s). En cambio, si se compara la primera selección incluyendo la lectura caliente del `.pkl`, el flujo pandas suma aproximadamente 1,658 s; con un Parquet ya generado, DuckDB más preparación tardó 0,748 s, unas 2,2 veces menos. Crear el snapshot durante esa misma interacción agregaría 2,158 s y anularía esa ventaja. El resultado favorece evaluar una generación/versionado previo del Parquet, no generarlo en cada rerun.

**Conclusión provisional:** las muestras SEC y PRMS, con selecciones de distinta selectividad, muestran el mismo patrón: pandas es competitivo o más rápido cuando la base ya está cargada; DuckDB consulta rápido el Parquet, pero la preparación canónica posterior también cuenta. Un snapshot existente puede reducir el costo de cargar la base para una selección inicial. Las mediciones fueron locales y calientes; no se midió una lectura realmente fría ni se validaron todas las figuras, exportaciones, filtros de extremo a extremo o concurrencia. En una prueba manual posterior, el usuario confirmó la carga y navegación básicas, y que los filtros de UMR y marco respondieron rápidamente; esta observación no reemplaza las mediciones ni la validación funcional completa. Se conservan los `.pkl` y la ruta actual como referencia y fallback; esto no decide una migración.

## 9. Riesgos y controles

| Riesgo | Control propuesto |
|---|---|
| Atribuir toda demora al Excel o al `.pkl` | Medir carga, cálculo y render de manera separada; hoy QA/QC es un costo confirmado. |
| Cambiar resultados al migrar datos | Fixtures sintéticos, casos representativos autorizados y comparación de salidas antes/después. |
| Publicar datos parciales | ETL con validación previa, escritura temporal, publicación atómica, versión anterior recuperable. |
| Crecimiento de cachés | Política explícita de retención, tamaño máximo, monitoreo y limpieza controlada. |
| Compartir dataframes mutables entre sesiones | Mantener datos de sesión o introducir una capa de consulta; no usar `st.cache_resource` para dataframes sin contrato de inmutabilidad. |
| Tratar DuckDB como base multiusuario corporativa | Limitar el piloto a lectura analítica y un escritor controlado; evaluar SQL Server si se necesita concurrencia/gobierno. |
| Dependencia de infraestructura no confirmada | Gate de TI/DBA antes de instalar motor, abrir red, conectar SQL o publicar servicio. |
| Exposición de credenciales | Usar mecanismos corporativos aprobados y secretos fuera de Git; consultas parametrizadas. |

## 10. Trabajo relacionado en Azure Boards

| Necesidad | Work item actual | Acción propuesta |
|---|---|---|
| Medir rendimiento y hot paths | [357087](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/357087) y [356098](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356098) | Completar línea de base y registrar optimizaciones solo después de validar equivalencia. |
| Evaluar `.pkl`, operación y alternativas | [357089](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/357089) | Usar la evidencia del piloto reversible para comparar alternativas; no asumir una decisión de arquitectura ni una migración permanente. |
| Modelo y persistencia central | [356080](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356080), [356084](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356084) y [356088](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356088) | Usar los resultados del piloto y las definiciones de modelo para planificar implementación. |
| Optimizar visualizaciones | [356097](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356097) y [356099](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356099) | La Task 356099, “Optimizar consultas y preparación de datos”, es el encaje elegido para el piloto acotado de Volúmenes Técnicos. El 26/10/2026 se actualizó su descripción con el alcance reversible, los resultados SEC y los criterios pendientes; también se agregó un comentario de seguimiento. |
| Persistencia/ingesta de largo plazo | [Feature 356079](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356079), en especial [356080](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356080), [356084](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356084) y [356088](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356088) | No crear otro Feature ahora. Si el piloto se convierte en una capa permanente de ingesta, modelo y versionado, primero revisar el alcance de estos PBIs; crear un PBI nuevo bajo 356079 solo si el trabajo no queda cubierto. |

Esta distribución preserva el límite actual: [357083](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/357083) es diagnóstico y sus Tasks [357087](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/357087)/[357089](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/357089) no deben absorber una implementación. La línea de base visual continúa en [356098](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356098). La recomendación fue **ajustar 356099**, no crear ahora otro Feature/PBI. El 26/10/2026, con autorización del usuario, la Task se puso **In Progress** y se actualizaron su descripción y comentarios. El PBI padre 356097 y los demás work items no se modificaron.

## 11. Próximo paso recomendado

Se implementó una ruta piloto reversible en `app.py`, controlada por `MAPEO_TECNICOS_BACKEND`: `pandas` continúa siendo el valor predeterminado y `duckdb` consulta snapshots Parquet versionados por la firma de las fuentes. En esa ruta se omite la precarga completa SEC/PRMS, se proyectan las columnas utilizadas por la vista y se consultan solo las UMR seleccionadas. La generación del snapshot es un comando separado, con publicación atómica; los `.pkl` y Excel originales no se reemplazan.

La capa nueva tiene pruebas sintéticas para orden, filtro UMR, normalización, digest y snapshot ausente. Los datos fuente están en la raíz del checkout y sus firmas coinciden con las cachés `.pkl`. Se generaron snapshots aislados en `.cache_mapa_inventario\duckdb_piloto`: SEC, 1.726.600 filas y 28,13 MiB; PRMS, 1.727.405 filas y 26,69 MiB. La consulta real de las tres UMR SCH_VM devolvió 194.436 filas SEC y 195.054 PRMS, coincidiendo este último conteo con el benchmark. La instancia piloto se inició en `127.0.0.1:8503` y respondió HTTP 200. En una prueba manual posterior desde una sesión incógnita, el usuario reportó que el Mapa de Inventario cargó en unos segundos, que el primer acceso a Volúmenes Técnicos tomó aproximadamente 15 segundos y que luego los filtros de UMR y marco respondieron rápidamente; la navegación probada funcionó. Son observaciones cualitativas, no mediciones instrumentadas, y no identifican la causa del tiempo inicial. Restan medir el RSS del proceso Streamlit completo y completar pruebas controladas frío/caliente, así como validar resúmenes, perfiles, filtros por Documento/Cat_Actual/fecha, horizontes FVU/FC y descargas. La Task 356099 permanece **In Progress**; cualquier ingesta/versionado permanente requiere una decisión separada bajo la Feature 356079.

**Actualización del 28/10/2026:** se ejercitaron resumen, perfiles, filtros, FVU/FC y descargas en la interfaz para PRMS/SCH_VM; el usuario confirmó que las descargas coinciden con los valores esperados. Esto acota y actualiza el pendiente funcional descrito en el párrafo anterior; no acredita el resto de escenarios ni valida el rendimiento multiusuario. La recomendación vigente y los pendientes se detallan en [recomendacion-piloto-parquet-duckdb.md](./Seguimiento_Epica_356065/recomendacion-piloto-parquet-duckdb.md).

## 12. Operación centralizada y usuarios simultáneos

**Carácter de este apartado:** análisis teórico y plan de medición de una sesión, no una prueba de carga ni una aprobación de puesta en producción. Por decisión del usuario no se realizarán pruebas multiusuario en este contexto. No se ha medido la concurrencia de esta aplicación ni se conoce su capacidad para un número concreto de usuarios.

### 12.1 Qué significa centralizar la aplicación

En un esquema centralizado, la aplicación se ejecuta en uno o más servidores administrados y los usuarios autorizados acceden desde sus navegadores por una dirección de red. El procesamiento de Python, la lectura de datos y la preparación de gráficos ocurren principalmente en el servidor; el navegador recibe y muestra el resultado. Una instalación en un servidor ya es centralizada aunque haya un solo usuario; **multiusuario** describe que varias personas pueden acceder, y **concurrencia** que realizan acciones cuyos trabajos se superponen en el tiempo.

```mermaid
flowchart LR
    U1[Usuario A<br/>navegador y sesión A]
    U2[Usuario B<br/>navegador y sesión B]
    U3[Usuario C<br/>navegador y sesión C]
    RED[Red corporativa y acceso autorizado<br/>identidad, TLS y proxy según TI]
    subgraph SERV[Servidor de aplicación: escenario conceptual]
        APP[Proceso Streamlit]
        GLOBAL[Cachés del proceso<br/>posible reutilización entre sesiones]
        SES_A[Estado y resultados<br/>de la sesión A]
        SES_B[Estado y resultados<br/>de la sesión B]
        SES_C[Estado y resultados<br/>de la sesión C]
        APP <--> GLOBAL
        APP <--> SES_A
        APP <--> SES_B
        APP <--> SES_C
    end
    DATOS[(Archivos en disco<br/>Excel, PKL o Parquet)]
    U1 --> RED
    U2 --> RED
    U3 --> RED
    RED --> APP
    APP --> DATOS
```

El diagrama es una arquitectura **propuesta**, no una descripción de una instalación ya habilitada. La prueba local usó `127.0.0.1`, accesible desde la propia máquina; eso no demuestra acceso de otros equipos. Antes de abrir cualquier servicio a la red deben acordarse identidad, permisos, TLS, acceso a archivos, política de red, operación, monitoreo y respaldo con los equipos responsables. No se recomienda exponer el proceso directamente a la red solo por cambiar el bind.

### 12.2 Comportamiento funcional esperado

Para una aplicación aprobada para uso compartido, el comportamiento esperado sería:

- Cada pestaña o sesión mantiene sus propias selecciones, navegación, marco, filtros y descargas. Si A elige PRMS y B elige SEC, los controles de A no deberían cambiar los de B. Dos pestañas del mismo usuario también pueden ser sesiones distintas.
- Ante la misma versión de datos, permisos y filtros, los resultados y descargas deben ser equivalentes a los casos de referencia; distintas selecciones o versiones pueden dar resultados diferentes.
- Cada usuario debe ver solo lo que está autorizado a consultar. **Aislar el estado de sesión no es autenticación ni autorización**; las restricciones de acceso a la app y a los datos requieren una solución aprobada.
- Un cambio de filtro puede provocar un rerun de la sesión que lo realizó; no debe cambiar la selección de otra. Otros usuarios sí pueden notar más demora si ambos compiten por CPU, memoria o disco.
- Ante reinicio del proceso o interrupción de la conexión, no debe suponerse que se conservan los filtros de la sesión. La app debe informar fallos y volver a un estado válido; la recuperación y persistencia de preferencias, si se necesitan, requieren diseño y prueba.
- La publicación de una nueva versión de datos debe evitar lecturas parciales y definir cuándo cada sesión adopta la nueva versión. No se puede asumir que todas las sesiones abiertas cambian de versión al mismo tiempo; verificar invalidación, recarga y política de consistencia.

```text
Usuario A ── filtros PRMS ──► Servidor ──► resultado A
Usuario B ── filtros SEC  ──► Servidor ──► resultado B
                                │
                     CPU, RAM y disco compartidos
                     Selecciones por sesión aisladas
```

El diagrama se presenta como texto para evitar la incompatibilidad de renderizado observada con el diagrama de secuencia. Las acciones pueden superponerse, pero esto no garantiza que todas sus etapas se ejecuten simultáneamente ni que cada usuario reciba una porción fija de CPU.

### 12.3 Qué se comparte en la implementación actual

| Elemento | Comportamiento observado o previsto | Consecuencia |
|---|---|---|
| `st.session_state` | La aplicación guarda controles y varias bases/cachés técnicas por sesión; una sesión se asocia a una conexión de navegador. | El estado de una sesión no debe confundirse con una copia compartida entre usuarios ni con almacenamiento permanente. |
| `st.cache_data` | En la versión local instalada, la caché global puede reutilizar entradas entre sesiones del mismo proceso; cada llamada recibe una copia deserializada. Hay funciones de la app que la usan. | Reutilizar cálculo no implica que todos compartan sin costo un único dataframe; la memoria y serialización/deserialización deben medirse. No convertir datos mutables sin análisis en un recurso global. |
| Cachés `.pkl` y Parquet | Son archivos derivados en disco y no se crean por sesión por diseño. Distintas sesiones pueden leer un mismo archivo en la ruta y versión correspondiente. La escritura atómica ayuda a evitar archivos parciales. | Un archivo compartido no implica una sola copia en RAM y tampoco garantiza por sí solo invalidación, coordinación entre escritores o coherencia de versión. |
| Técnicos con pandas | El camino actual guarda las bases SEC/PRMS en caché de sesión al abrir la sección. | Varias sesiones activas pueden retener bases y resultados grandes; cuantificar con el proceso real y las acciones de cada sesión. |
| Técnicos con DuckDB piloto | Para la selección de UMR se consulta Parquet; el resultado se materializa en pandas y se cachea por sesión. La consulta crea y cierra su propia conexión en memoria. | Varias lecturas selectivas son posibles en principio, pero siguen compartiendo recursos del servidor y no hay capacidad multiusuario medida. DuckDB es opcional, no el backend predeterminado. |

Estas observaciones corresponden al código y entorno local revisados, no a una garantía de que dos sesiones nunca compartan datos mutables. En especial, `st.cache_resource` compartiría el objeto global si se usara con ese alcance: su uso para dataframes o conexiones requiere un contrato de concurrencia y seguridad explícito. Si se despliegan varios procesos o réplicas, no debe asumirse que comparten memoria, caché en proceso o estado de sesión; el enrutamiento y almacenamiento compartido requieren diseño adicional.

**Ejemplo de disco y memoria:** A y B pueden leer el mismo `.pkl` persistente. Al deserializarlo se crean objetos Python/pandas en RAM, que la aplicación puede conservar en el estado de cada sesión junto con selecciones y resultados. Esto no significa que todas las estructuras se dupliquen exactamente ni que todo se comparta: depende de la ruta de carga y de los objetos retenidos. La caché global de `st.cache_data`, cuando se usa con ese alcance, puede reutilizar entradas entre sesiones del proceso, pero entrega copias deserializadas a las llamadas; esas copias y la caché también pueden consumir memoria.

### 12.4 Comportamiento de performance esperado

Más usuarios conectados no implican necesariamente trabajo simultáneo: una pestaña abierta e inactiva no equivale a una consulta pesada en ejecución. Cuando varias personas cargan datos, aplican filtros, generan gráficos o descargan a la vez, puede aumentar la contención:

| Recurso o etapa | Qué podría ocurrir al aumentar concurrencia |
|---|---|
| CPU | Los cálculos de filtros, QA/QC, agregaciones y preparación compiten; las acciones pueden tardar más. No asumir escalado lineal por sumar núcleos. |
| RAM | Cada sesión puede retener objetos y copias; además existen cachés y resultados temporales. Si falta memoria, puede aparecer paginación, degradación severa o terminación del proceso. |
| Disco y red de datos | Lecturas simultáneas de Excel, `.pkl` o Parquet pueden competir, especialmente si las fuentes están en una ruta remota. La ubicación y el rendimiento reales aún deben confirmarse. |
| Navegador y red | Tablas, gráficos y descargas grandes consumen serialización, transferencia y memoria del navegador; medir el tiempo percibido además del tiempo Python. |
| Datos y cachés | Distintas selecciones o versiones pueden producir más entradas en caché; el costo de regenerar datos y el crecimiento sostenido necesitan límites y monitoreo. |

**Ejemplo orientativo, no estimación de capacidad:** en la medición local, las bases pandas SEC y PRMS sumaron aproximadamente 2,18 GB de memoria profunda por conjunto de dataframes. Si hipotéticamente tres sesiones retuvieran cada una un conjunto independiente completo, serían aproximadamente 6,54 GB solo en esos conjuntos; cinco serían unos 10,9 GB. No se incluyen el proceso, el sistema operativo, otras secciones, cachés, copias o picos. Memoria profunda no es RSS: las implementaciones pueden compartir o duplicar estructuras y el consumo real debe medirse; **no se deduce de este cálculo cuántos usuarios soportará un servidor**.

De modo similar, los **83,8 MiB** medidos para el dataframe PRMS/SCH_VM de DuckDB corresponden a un resultado aislado de 195.054 filas y 13 columnas, no a la memoria total de cada sesión ni a una garantía de consumo bajo concurrencia. Selecciones más amplias, conversiones, gráficos y exportaciones pueden cambiar el resultado.

**Consecuencias para el servidor:** si la RAM disponible disminuye demasiado, el sistema puede recurrir a paginación en disco y aumentar considerablemente las demoras. La competencia por CPU y disco también puede afectar otros servicios. En un caso extremo pueden fallar asignaciones de memoria, terminarse o reiniciarse el proceso y perderse las sesiones activas. Ninguna de estas consecuencias implica que vaya a ocurrir con la carga habitual: depende de la máquina, la actividad y los datos reales.

**Working set y RSS:** el *working set* de Windows indica la memoria virtual de un proceso que reside actualmente en RAM física. RSS es una medida de memoria residente utilizada habitualmente en sistemas tipo Unix; son conceptos comparables, no idénticos en todas las plataformas ni en el tratamiento de páginas compartidas. Un pico es el máximo observado durante el período de muestreo. Ninguno equivale al tamaño del `.pkl`, a la memoria profunda de un dataframe ni necesariamente a la memoria privada comprometida del proceso. Para interpretar los resultados conviene registrar la serie y el pico del proceso junto con la RAM física disponible y, si hace falta, la memoria privada comprometida, sin sumar métricas superpuestas.

### 12.5 Mediciones realistas de una sesión

Se descarta la prueba multiusuario por no ser realista para el contexto. Esto no bloquea la investigación ni las mejoras, pero una medición de una sesión o el monitoreo de uso habitual **no demuestran la capacidad concurrente** ni permiten garantizar un número de usuarios.

| Escenario | Qué se mide | Pregunta que responde |
|---|---|---|
| Proceso recién iniciado | Arranque y primera apertura de Mapeo y Volúmenes Técnicos con cachés y snapshots existentes. | Costo inicial; no es necesariamente una lectura de disco completamente fría. |
| Sesión caliente | Repetir filtros y cambios de vista en la misma sesión. | Costo que queda después de la carga inicial. |
| Acciones representativas | Resumen, perfiles, tabla y descargas con las mismas selecciones de referencia. | Dónde se concentra el tiempo y si los resultados se mantienen equivalentes. |
| Operación habitual, si se autoriza | Monitoreo del proceso y recursos del servidor sin generar carga artificial. | Detectar tendencias y problemas observados, sin inferir un límite de concurrencia. |

Para la comparación pandas/DuckDB, usar el mismo equipo, versión de fuentes, selecciones, acciones y condiciones de caché; alternar el orden de los recorridos y registrar cuándo hay procesos nuevos o sesiones calientes. No eliminar `.pkl`, snapshots ni caché del sistema operativo para forzar un escenario frío. Registrar al menos tres repeticiones por escenario y, para percentiles de latencia como p95, reunir suficientes acciones independientes: tres observaciones no dan un p95 representativo.

**Mediciones para cada recorrido:**

- Tiempo percibido desde la acción hasta que la vista o descarga esté lista; mediana, cantidad de observaciones y máximo. Calcular p95 solo con suficientes observaciones independientes.
- Errores, desconexiones o resultados incorrectos; comparar conteos, totales y descargas con la referencia.
- Working set/RSS pico del proceso y memoria física disponible, CPU, actividad de disco y red, además de tiempos de lectura, preparación, consulta y render cuando estén instrumentados. Registrar también el consumo del navegador si limita la experiencia.
- Versión de datos, backend, selección, número de filas, escenario de caché y duración. No sumar etapas temporizadas anidadas.

**Seguridad de la medición:** acordar previamente con TI un límite de memoria libre y afectación del equipo; detener el recorrido ante inestabilidad o al cruzar el límite. Ejecutar solo en un entorno autorizado y con datos permitidos. Considerar márgenes para sistema operativo, otros servicios, picos y crecimiento, sin presentar esta medición como dimensionamiento de concurrencia.

### 12.6 Alternativas si el rendimiento no es aceptable

Son líneas de investigación condicionadas por el cuello de botella observado, no cambios aprobados ni promesas de mejora. Toda modificación debe conservar las reglas de negocio y contrastar resultados y descargas con los casos de referencia.

| Si predomina... | Opciones en código y datos | Precaución |
|---|---|---|
| Cálculo o QA/QC | Perfilar las etapas; revisar la agregación de categorías por pozo, agrupar una sola vez, vectorizar donde corresponda o diferir cálculos no solicitados. Reutilizar resultados acotados y versionados. | Verificar equivalencia, especialmente categorías y totales, antes de adoptar cambios. |
| Consumo de RAM | Evaluar cargar solo el marco requerido en lugar de precargar ambos, reducir copias pandas y conservar solo filas y columnas necesarias; revisar la retención de resultados, figuras y exportaciones. | No eliminar datos necesarios ni cambiar silenciosamente la experiencia. No compartir dataframes mutables globalmente sin garantías de aislamiento y concurrencia. |
| Lectura o primera apertura | Conservar el `.pkl` como referencia y comparar el piloto Parquet + DuckDB. Evaluar proyección y filtros antes de materializar datos y preparar snapshots por versión fuera del rerun. | Medir también las consultas calientes y conservar el fallback pandas mientras se valida; el piloto aún no demuestra una mejora general. |
| Tablas, gráficos o descargas | Diferir contenido pesado, reducir trabajo de serialización o estudiar generación por partes y agregaciones equivalentes. | No truncar resultados ni descargas silenciosamente; cualquier límite funcional debe acordarse. |

**Arquitectura de datos:** evaluar un proceso separado de extracción y preparación que valide, versione y publique atómicamente cada conjunto de datos para evitar lecturas parciales y trabajo repetido. SQL Server puede evaluarse por gobierno, integridad, escritura concurrente o integración; no es obligatorio por tener varios lectores y su rendimiento depende del modelo, consultas e índices. Revisar acceso seguro, recuperación y monitoreo con TI antes de adoptar una arquitectura.

**Herramientas y recursos:** usar tiempos instrumentados con `time.perf_counter`, perfilado con `cProfile`, métricas de proceso disponibles en Windows o `psutil` si ya está instalado, y herramientas del navegador para distinguir preparación, transferencia y renderizado. Una ampliación de RAM o CPU puede ser parte de la solución, pero no sustituye identificar el problema ni garantiza por sí sola el resultado.

### 12.7 Decisiones y dependencias

1. **Ahora:** conservar el piloto reversible y la ruta pandas; completar la comparación de una sesión y la línea de base de Mapeo de 356098. La Task 356099 sigue abierta hasta resolver sus pendientes y alcance.
2. **Luego:** priorizar mejoras según el cuello de botella, comprobar equivalencia y volver a medir con una sesión. Confirmar con TI las condiciones del servidor y, si se autoriza, monitorear la operación habitual. El análisis de operación on-premise corresponde a 357089.
3. **Antes de adoptar una arquitectura:** revisar identidad, autorización, versionado, publicación de datos, restauración, monitoreo y requisitos de escritura/concurrencia. SQL Server puede ser adecuado si esos requisitos lo justifican; no es una consecuencia automática de tener varios lectores. No se planifica una prueba multiusuario.

Referencias técnicas: [carga técnica y estado de sesión](../app.py), [consulta piloto Parquet](../src/cache/tecnicos_parquet.py), [resolución del directorio de caché](../src/cache/paths.py), [recomendación del piloto](./Seguimiento_Epica_356065/recomendacion-piloto-parquet-duckdb.md) y [bitácora de mediciones](./Seguimiento_Epica_356065/bitacora-mejoras-tecnicas-357083.md).
