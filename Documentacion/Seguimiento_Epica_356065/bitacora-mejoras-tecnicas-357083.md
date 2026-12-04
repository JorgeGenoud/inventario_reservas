# Bitácora de mejoras técnicas — PBI 357083

**PBI:** [357083 — Evaluar mejoras técnicas y alternativas para la operación centralizada](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/357083)  
**Tasks:** [357087 — Calidad técnica, mantenibilidad y rendimiento](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/357087) · [357089 — Operación on-premise y persistencia](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/357089)  
**Estado:** trabajo en curso. Los estados se gestionan en Azure Boards; al 26/10/2026, la Task 356099 está **In Progress** para continuar el piloto.

## Alcance y decisiones

- Se aplicarán cambios puntuales justificados por pruebas y mediciones, sin cambiar reglas de negocio ni reescribir toda la aplicación.
- Se conservarán los Excel como fuentes de negocio y los `.pkl` como caché local derivada temporal.
- Para el servidor se recomienda separar el checkout Git, los datos Excel/KMZ y el directorio de caché. `MAPEO_DATA_DIR` ya permite configurar las fuentes y ahora `MAPEO_CACHE_DIR` permite ubicar las cachés fuera del checkout, en una ruta local escribible por la cuenta del servicio.
- Al inicio de esta iteración, el usuario confirmó que la captura clara era más legible y el workspace fijaba el tema claro. El 23/10 pidió recuperar el selector nativo; se habilitaron ambos modos, conservando el acento claro y mejorando el contraste del oscuro. La corrección de los títulos de expansores se registra al final de esta bitácora.
- SQL Server se evaluará como opción de persistencia compartida cuando el modelo del PBI correspondiente esté definido.
- En el alcance original se comparó SQLite como alternativa local sin usarlo como fuente oficial. El 10/11 se incorporó SQLite **solo para coordinación y trazabilidad local de la nueva gestión de Inventario**; no es la fuente oficial de datos ni una persistencia corporativa.
- El benchmark usa localmente la carpeta corporativa autorizada. No se copian archivos de negocio al repositorio; las pruebas automatizadas usan fixtures sintéticos.
- Se mantiene el bind local a `127.0.0.1`; este trabajo no habilita acceso por red.

## Línea de base

- Runtime local: Python 3.14.7; dependencias del entorno verificadas con `pip check` (`No broken requirements found`).
- `compileall` pasó sobre `app.py`, los entrypoints auxiliares y `src`.
- No había suite pytest ni pytest instalado en `.venv`. Se añadió `requirements-dev.txt` con pytest 9.1.1 separado del manifiesto de ejecución y una configuración mínima en `pytest.ini`.
- Ruff tampoco está instalado ni hay configuración de lint existente; no se agregó un linter en esta iteración.
- Una ejecución base de `AppTest` contra las fuentes locales tardó 23,97 s en el primer rerun y 14,65 s en el segundo rerun de la misma sesión, sin excepciones. Una corrida aislada previa tardó 25,54 s. Son medidas del harness AppTest, no equivalen exactamente al tiempo percibido en un navegador.
- El CSV local preexistente `performance/2026-10-20T17-59_export.csv` registró 10,635 s en preparación de Volúmenes Técnicos, 8,143 s en el mapa completo y 31,76 s en tiempo no medido/otras secciones. Las mediciones futuras deben compararse bajo iguales condiciones y separar lo no medido.
- El origen autorizado estuvo disponible localmente. No se registran nombres ni contenidos de los libros en esta bitácora.
- La firma metadata-only de las fuentes tarda mediana de 32,0 ms para el inventario (86 archivos), 8,4–9,0 ms por marco técnico (20 archivos) y 1,1 ms por marco RES-REC (1 archivo). Las medidas se hicieron leyendo metadatos del filesystem, no los contenidos.
- Feedback visual del usuario (22/10): Volúmenes Técnicos tarda perceptiblemente, aunque no hay comparación subjetiva concluyente con la versión anterior; los desplegables sí tienen opciones. Las capturas muestran resumen, perfiles, gráficos y diagnóstico. Una medición del navegador marcó 15,16 s totales y 14,898 s sin instrumentar; en esa versión los filtros/cache marcaron 0,153 s y preparación 0,040 s, así que esa captura no identificaba dónde iba el resto.

## Hallazgos técnicos confirmados

### Perfil de caché y memoria de Volúmenes Técnicos — 26/10/2026

- Se verificó que las cachés usadas coinciden con las firmas vigentes de las fuentes locales: 20 Excel en cada carpeta SEC/PRMS y la carpeta actual de Inventarios.
- La caché SEC contiene 1.726.600 filas y 20 columnas: 218,0 MiB en disco y 1.087,7 MiB de memoria profunda del dataframe. Una lectura directa del pickle tardó 7,529 s.
- La caché PRMS contiene 1.727.405 filas y 20 columnas: 219,4 MiB en disco y 1.096,0 MiB de memoria profunda. Una lectura exploratoria previa tardó 3,099 s; en el benchmark posterior, con el sistema de archivos caliente, tardó 1,363 s.
- Los tiempos son una lectura puntual de cada archivo, sin repetición controlada ni separación frío/caliente; sirven como indicio inicial, no como benchmark comparativo.
- El código precarga SEC y PRMS al entrar en Volúmenes Técnicos y guarda ambas bases en `st.session_state`. Los dataframes base suman aproximadamente 2,18 GB de memoria profunda, antes de considerar cachés internas de Streamlit, copias canónicas/variantes, objetos transitorios, gráficos y otras sesiones. No se midió el RSS total del proceso ni el efecto de concurrencia.
- El inventario vigente tiene 49 UMR distintas. Filtrar las bases técnicas por todas ellas deja más del 99,98 % de las filas, por lo que esa operación por sí sola no ofrece una reducción sustancial. Para un piloto se deben medir selecciones reales de área/pozo, proyección de columnas y agregaciones.
- El recorrido inspeccionado lee el dataframe técnico base y crea copias para las transformaciones posteriores; no se observó una modificación in-place de `df_tecnicos_all` en el flujo de Volúmenes Técnicos revisado. Una caché compartida de solo lectura con `st.cache_resource` queda como comparador posible, condicionada a confirmar inmutabilidad y concurrencia.

### Piloto reversible Parquet + DuckDB sobre Volúmenes Técnicos SEC — 26/10/2026

- Se utilizó la caché SEC local cuya firma completa coincide con los 20 Excel vigentes. Durante el ensayo no se cambiaron `app.py`, los Excel ni las cachés `.pkl` existentes. El Parquet generado con ZSTD vivió en una carpeta temporal fuera del repositorio y se eliminó al finalizar. Después del ensayo, el 26/10/2026, se actualizó la Task 356099 en Azure Boards con el alcance, resultados y criterios pendientes.
- Base: 1.726.600 filas × 20 columnas; `.pkl` de 218,0 MB; memoria profunda pandas de 1.087,7 MB. El Parquet temporal ocupó 19,6 MB (reducción de 91,0 % frente al `.pkl`).
- Consulta: selección de una UMR de un área con una sola UMR (ADCH_VM), 58.646 filas (3,3966 % de la base) y proyección de 13 columnas técnicas necesarias para la preparación de la vista.
- Se normalizaron en el snapshot Parquet la fecha y las seis columnas de fluidos con las mismas reglas de la app (`_parse_tecnicos_fecha_series` y `pd.to_numeric(..., errors="coerce")`). En una prueba previa sin esa normalización, DuckDB representó algunos valores mixtos como texto y los valores numéricos tuvieron diferencias de coma flotante de último bit; la salida canónica normalizada del ensayo final sí coincidió exactamente, incluidas las posiciones nulas.
- Mediana de tres repeticiones: filtro pandas + preparación canónica en memoria, 0,1374 s; filtro/proyección DuckDB desde Parquet + la misma preparación, 0,1566 s. DuckDB fue aproximadamente 14 % más lento cuando la base pandas ya estaba cargada en memoria.
- En la misma corrida, la lectura local del `.pkl` tardó 1,276 s. Sumada al filtro/preparación pandas da aproximadamente 1,41 s para la primera selección, frente a 0,16 s para la consulta DuckDB. La normalización del snapshot tardó 1,691 s y su escritura 2,187 s; estos costos son por versión de datos y no forman parte de cada consulta.
- Interpretación acotada: el resultado favorece investigar DuckDB para evitar cargar el dataframe completo en la primera selección; no demuestra una mejora en reruns con dataframe ya residente, ni en toda la aplicación. La corrida SEC fue local y caliente; en ese ensayo no se midió RSS pico ni concurrencia y no se incluyeron gráficos o exportaciones. PRMS y el RSS de los procesos aislados se midieron en el apartado siguiente. No se reemplazan los `.pkl` ni se integra el piloto a producción.
- Próximos pasos: medir escenarios fríos/calientes controlados y el RSS del proceso Streamlit completo; comprobar resumen, perfiles y descarga en la aplicación; conservar la implementación actual como fallback hasta cerrar equivalencia funcional. Las selecciones de distinta selectividad aún no reemplazan la validación end-to-end. La Task 356099 quedó **In Progress**; no se modificaron el PBI padre 356097 ni otros work items.

### Piloto reversible Parquet + DuckDB sobre Volúmenes Técnicos PRMS — 26/10/2026

- Se utilizó la caché PRMS local vigente: 1.727.405 filas × 20 columnas; `.pkl` de 219,4 MiB y memoria profunda pandas de 1.096,0 MiB. La carga tomó 1,329 s durante la generación del snapshot y 1,363 s en el benchmark pandas; ambas fueron lecturas locales con el sistema de archivos caliente, no pruebas frías controladas.
- Se reutilizó la selección del área ADCH_VM para mantener comparabilidad con SEC. El área contiene una UMR y devuelve 58.646 filas, el 3,3950 % de la base.
- El snapshot temporal proyectó 13 columnas técnicas de negocio y agregó una columna auxiliar de orden solo para validar equivalencia fila por fila. Se normalizaron FECHA y los seis fluidos con las reglas actuales; la escritura se hizo por grupos de 100.000 filas para limitar memoria transitoria. El Parquet ZSTD ocupó 26,7 MiB frente a 219,4 MiB del `.pkl` (reducción del 87,8 %). Normalización y escritura tardaron 4,708 s.
- Mediana de tres repeticiones: filtro y preparación canónica pandas con la base en memoria, 0,2245 s; consulta DuckDB, 0,2704 s; preparación canónica posterior en pandas, 0,4529 s; total DuckDB consulta + preparación, 0,7232 s. Se cronometró la materialización del resultado DuckDB; la conexión ya estaba abierta.
- La consulta DuckDB con el snapshot ya disponible fue unas 2,2 veces más rápida que la carga caliente del `.pkl` más filtro/preparación pandas (0,723 s frente a aproximadamente 1,588 s). Si pandas ya tiene la base en memoria, su flujo fue unas 3,2 veces más rápido que consulta DuckDB más preparación. La creación del snapshot tarda más que una interacción individual, por lo que debe considerarse un proceso por versión de datos, no una tarea en cada rerun.
- La salida canónica coincidió exactamente en 38 campos comparados, incluidos valores nulos, clave UMR, fecha, Documento, Cat_Actual, contexto de inventario, métricas, conversiones y banderas FVU/FC; no hubo advertencias de preparación.
- El pico de working set de los procesos aislados fue 765,0 MiB al cargar el pickle y generar Parquet, 744,9 MiB en la ruta pandas y 286,6 MiB en consulta DuckDB + preparación. Este último valor es 61,5 % menor que el pico de la ruta pandas en este ensayo, pero no representa el RSS total de la aplicación Streamlit ni la concurrencia. No se midió un escenario realmente frío.

#### Segunda selección PRMS: SCH_VM — 26/10/2026

- Se reutilizó la selección del área SCH_VM: tres UMR (054SCHA001, 054SCHA009 y 054SCHA010), con 195.054 filas (11,2917 % de la base). Se proyectaron 13 columnas técnicas de negocio y una columna auxiliar de orden para mantener la comparación fila por fila.
- El Parquet temporal ZSTD ocupó 26,94 MiB frente a 219,41 MiB del `.pkl` (reducción de 87,72 %). La normalización de FECHA y los seis fluidos, junto con la escritura en grupos de 100.000 filas, tardó 2,1576 s; el costo no se incluyó en las consultas. La lectura local del `.pkl` tardó 1,1105 s con el sistema de archivos caliente.
- Mediana de tres repeticiones: filtro y preparación canónica pandas con la base en memoria, 0,5471 s; consulta DuckDB, 0,1349 s; preparación canónica posterior, 0,6134 s; total consulta + preparación, 0,7476 s. La conexión DuckDB ya estaba abierta y se cronometró la materialización del resultado.
- La salida coincidió exactamente en valores, orden y posiciones nulas para 38 campos canónicos, incluidos clave UMR, Documento, Cat_Actual, contexto de inventario, seis métricas, conversiones y banderas FVU/FC; no hubo advertencias de preparación.
- Con la base residente, pandas fue aproximadamente 1,37 veces más rápido que DuckDB más la preparación canónica. Frente a la lectura caliente del `.pkl` más filtro/preparación pandas (aprox. 1,658 s), DuckDB con un Parquet ya disponible tardó 0,748 s (aprox. 2,2 veces menos). Generar el snapshot en la misma interacción agregaría 2,158 s, por lo que debe tratarse como preparación por versión de datos, no como trabajo de cada rerun.
- El pico de working set del proceso aislado que ejecutó carga, snapshot, ambas rutas y comparación fue 1.037,8 MiB. Es una medición combinada, no el pico aislado de cada ruta ni el RSS del proceso Streamlit. El Parquet temporal se eliminó al finalizar; no se modificaron `app.py`, los Excel ni los `.pkl`.

- La firma del caché de inventario usaba `int(st_mtime)`, con precisión de segundos; la firma de RES-REC también usaba segundos. Esto podía no invalidar el caché ante cambios de igual tamaño dentro del mismo segundo.
- Las escrituras persistentes de caché escribían directamente sobre el archivo destino, por lo que una interrupción podía dejar un `.pkl` incompleto.
- Varias lecturas/escrituras de caché y creación de carpetas descartaban excepciones sin diagnóstico.
- La carga real emitió `FutureWarning` de pandas en `src/loaders/inventario_loader.py` al completar `Fin de Concesión` con metadatos antes de convertir la columna a fecha.
- Las pruebas de filtros, loader, Gun Barrel y caché están pasando: **19 passed**; `pip check` y `compileall` también pasan.

## Cambios implementados en esta etapa

La tabla registra cada cambio de esta iteración, el motivo y cómo se verificó:

| Cambio | Motivo/impacto esperado | Verificación |
|---|---|---|
| Firma común de fuentes en `src/cache/source_signatures.py`; inventario y RES-REC pasan a `mtime_ns` y BLAKE2; firma técnica conserva su digest/orden previos, pero reporta fallas de metadatos | Invalidar fuentes modificadas con igual tamaño dentro del mismo segundo sin reserializar más de 750 MB en cada rerun ni descartar cachés SEC/PRMS existentes | Tests de archivos individuales y directorios: mismo tamaño/cambio dentro del mismo segundo invalida; errores de metadatos se muestran; AppTest inicial finaliza sin excepción |
| Escritura pickle atómica en `src/cache/pickle_store.py` | Evitar que una interrupción deje un `.pkl` parcial y corrupto en la ruta activa | Round-trip; serialización fallida conserva el archivo anterior y limpia el temporal; lectura corrupta falla explícitamente |
| Logs en accesos/escrituras de caché y al limpiar cachés/firmas | Dar diagnóstico en lugar de ocultar excepciones, manteniendo fallback controlado porque las cachés son regenerables | AppTest sobre carpeta autorizada, `pip check`, `compileall` y suite pytest |
| `MAPEO_CACHE_DIR` opcional en `src/cache/paths.py` | Poder colocar caché en directorio local escribible por la cuenta del servicio, separado del checkout | Tests para default, ruta absoluta y rechazo de ruta relativa; AppTest default funciona |
| Normalización de `Fin de Concesión` | Evitar el `FutureWarning` de pandas al rellenar fecha metadata, preservando el valor existente | Test de regresión comprueba dtype/valor y ausencia de FutureWarning; AppTest ya no registra ese warning |
| Marcas de tiempo en filtros, resumen, perfiles y datos completos de Volúmenes Técnicos | Desglosar el tiempo de 15,16 s que antes aparecía casi todo como “no medido”; así evitamos optimizar el selector equivocado | Implementado; la siguiente captura del Diagnóstico performance debe confirmar los nuevos tiempos en el navegador |
| Marcas de tiempo en filtros, resumen, perfiles y datos completos de Volúmenes Técnicos | Desglosar el tiempo de 15,16 s que antes aparecía casi todo como “no medido”; así evitamos optimizar el selector equivocado | Implementado; falta obtener una nueva captura de Diagnóstico performance desde la vista Volúmenes Técnicos para comparar las etapas |
| Carga diferida de pestañas principales, subpestañas Mapeo/Pozos Tipo, tabs PA y detalle de categoría; precarga SEC/PRMS solo al abrir Volúmenes Técnicos | Mostrar Mapeo de Inventario primero y evitar ejecutar UI/cómputos ocultos; el costo de primera entrada se traslada a la sección al abrirla, como eligió el usuario | AppTest sin datos midió solo el tab inicial y tuvo excepción de fuente; ese intento es inválido. Con `MAPEO_DATA_DIR` válido y etiqueta Unicode correcta, AppTest seleccionó Técnicos, tuvo 0 excepciones y registró 22,667 s de sección (14,343 s preparación, 7,203 s filtros, 0,959 s resumen, <0,01 s perfiles/datos). Es medida del harness, no del navegador |
| Tema claro en `.streamlit/config.toml` | El usuario indicó que el texto del tema oscuro era difícil de distinguir y confirmó que la vista clara se leía mejor | El usuario confirmó la preferencia; se vio el dashboard en Chrome local con contraste legible |
| Migración de 107 argumentos `use_container_width` a `width="stretch"`/`"content"` | Eliminar el uso de una opción de API obsoleta sin cambiar anchos solicitados | `rg` no encuentra usos remanentes; `compileall` y AppTest pasan |
| Migración de 10 `components.v1.html` estáticos a helper con `st.html` sanitizado, altura explícita, scroll y `aria-label` descriptivo | Las leyendas/tablas son HTML de la propia app sin JavaScript, por lo que CCv2 no aporta comportamiento interactivo; eliminar API v1 obsoleta, reducir iframes y mejorar nombres accesibles | `rg` no encuentra `components.v1`/`components.html`; AppTest recorre secciones sin excepciones; las capturas del usuario muestran el resumen y perfiles. Validación visual de tamaño/scroll final pendiente |
| Navegación principal con `st.segmented_control` | Los intentos de ajustar el padding de los tabs nativos con CSS no cambiaron el espaciado percibido por el usuario. Se reemplazó solo la navegación principal por el control segmentado nativo de Streamlit; las subpestañas internas siguen usando `st.tabs` | AppTest recorrió Mapeo, Pozos Tipo, RES-REC, Volúmenes Técnicos y regresó a Mapeo sin excepciones. La selección de Pozos Tipo quedó activa y tampoco produjo excepciones. La comprobación visual del espaciado queda pendiente; no se usaron conectores de navegador |
| Extracción de estilos globales a `assets/app.css` y carga con `st.html`; `primaryColor = "#156082"` en `.streamlit/config.toml` | El CSS estaba mezclado con `app.py`, dificultando su mantenimiento. El color primario explícito evita que `st.segmented_control` use el rojo predeterminado; también centraliza estilos de botones, subpestañas, encabezados y estado de rerun para que puedan ajustarse en un solo archivo | `pytest -q`: 19 passed, 1 skipped (AppTest de navegación requiere `MAPEO_DATA_DIR`); `compileall` y `git diff --check` pasan. La confirmación visual del nuevo color/espaciado requiere una nueva captura manual; no se usarán conectores de navegador |
| Ajuste de padding de subpestañas a `10px`, estado seleccionado verde petróleo oscuro y línea inferior roja | La captura del DevTools y `html.html` muestran que la versión actual de Streamlit usa `role="tab"`, `data-testid="stTab"` y React Aria; el selector anterior apuntaba a `data-baseweb`, que no aparece en el DOM. Se evita la clase generada `st-emotion-cache-*`, se da espacio al texto y se recupera el aspecto seleccionado solicitado | Los selectores se contrastaron con el DOM capturado. La aplicación todavía requiere una recarga y captura posterior al cambio para confirmar el resultado visual |
| Relevamiento del contenido anterior visible durante cambios de sección | La captura muestra el estado de rerun de Streamlit mientras se selecciona otra sección. `st.segmented_control` cambia el estado y provoca una ejecución completa; la carga/preparación sincrónica ocurre antes de renderizar el cuerpo de la sección. Con los antiguos `st.tabs`, el cliente podía mostrar contenido ya renderizado sin esperar otro rerun. La permanencia temporal de contenido anterior está asociada al rerun y a la carga diferida, no a que se mezclen datos al terminar | Confirmado por el flujo en `app.py` y la captura con “Cargando bases técnicas SEC y PRMS...”. Cambiarlo requiere elegir entre conservar carga diferida con una transición explícita o volver a renderizar todas las secciones por adelantado, con mayor costo inicial |
| Indicador de transición al cambiar sección principal | Se conserva carga diferida para no preparar las cuatro secciones al inicio. La primera propuesta usó una capa fija de pantalla completa; el usuario indicó que era invasiva. Se reemplazó por un indicador compacto debajo de `st.segmented_control`, ocultando durante esa transición los contenedores `data-stale="true"` de Streamlit. El encabezado y la barra de navegación quedan visibles; el mapa y los controles anteriores desaparecen mientras carga. Los reruns de filtros u otros controles no muestran este indicador | `pytest -q`: 19 passed, 1 skipped; `compileall`, `git diff --check` y AppTest de humo del placeholder HTML pasan. Los atributos `data-stale`/`data-stale="false"` y `data-test-script-state` se contrastaron con el DOM compartido; la regla se activa al coexistir estado `running` e indicador (`:has()`). La comprobación visual de la nueva disposición queda pendiente |
| Bloqueo temporal de otras opciones en navegación principal | Evitar que clics o teclas de navegación durante una carga disparen cambios consecutivos de sección. DevTools reveló que el primer script corría antes de que Streamlit montara `role="radiogroup"` y salía con error, por lo que nunca instalaba los eventos. Se agregó un `MutationObserver` de montaje; además, las escrituras de atributos ahora comparan el valor antes de modificarlo para evitar observarse a sí mismas en un ciclo. La opción solicitada queda habilitada y las otras se deshabilitan hasta que finaliza el rerun | Verificado en Chrome DevTools en `127.0.0.1:8502`: tras seleccionar “Volúmenes TÉCNICOS”, las demás opciones recibieron `disabled=true`; al intentar seleccionar Mapeo durante la carga, la selección no cambió; al concluir, las cuatro opciones volvieron a habilitarse. También pasan `node --check`, simulación Node del bloqueo/restauración, AppTest de `st.html`, `pytest -q` (19 passed, 1 skipped), `compileall` y `git diff --check` |
| Retiro del texto global “Actualizando tablero...” | El texto era agregado por `.stStatusWidget::after`; por eso aparecía en cada rerun de Streamlit (cualquier widget puede provocarlo) y podía dar la impresión de que todos los datos se vuelven a cargar siempre. El indicador no inicia recargas por sí mismo. Se conserva el estado nativo de ejecución; los loaders específicos de sección informan cargas reales | `rg` confirma que el texto ya no está en CSS. La app ejecuta un rerun al interactuar; funciones cacheadas pueden reutilizar resultados, aunque el resto del script se vuelve a evaluar. Validación visual pendiente |
| Guardas de subpestañas de Pozos Tipo | Al definir esas subpestañas solo dentro de la sección activa, los bloques posteriores podían evaluar variables aún no creadas y generar `NameError` desde otra sección. Se añadió primero la condición `main_section == "Pozos Tipo"` para que el cortocircuito evite acceder a ellas cuando el padre no está activo | La prueba de navegación AppTest recorre las cuatro secciones y vuelve a Mapeo; valida la selección y que no haya excepciones |

- Se extrajeron helpers testeables de firma de fuentes y lectura/escritura pickle a `src/cache/`.
- Se añadió `MAPEO_CACHE_DIR` como configuración opcional de ruta absoluta; si no está definida, se conserva `APP_DIR/.cache_mapa_inventario`. El test completo de AppTest con el valor por defecto terminó sin excepciones después del cambio.
- Las firmas de inventario y RES-REC usan `mtime_ns`; los tests verifican reemplazos de igual tamaño dentro del mismo segundo. La firma de técnicos conserva el digest previo para reutilizar las cachés existentes (ya empleaba `mtime_ns`) y ahora reporta errores de metadatos en vez de usar valores `0`.
- La firma sigue siendo metadata-only: un reemplazo que preserve exactamente tamaño y timestamp no se detecta. Leer/hash de 750 MB de fuentes en cada rerun tendría un costo alto; no se adopta sin un mecanismo de sincronización/invalidación mejor definido.
- Las escrituras persistentes de inventario, Pozos Tipo, figuras y base técnica usan reemplazo atómico; un fallo de serialización deja intacta la caché anterior.
- Las cachés corruptas o con errores de lectura/escritura registran diagnóstico en logs y se degradan a carga/regeneración de fuente, que es el fallback previsto para cachés derivadas.
- `Fin de Concesión` ahora se tipa como fecha antes de completar metadatos. La prueba de regresión confirma el resultado y que no se emita el `FutureWarning` de downcasting.
- AppTest contra los datos locales finalizó sin excepciones: primer run 35,04 s y segundo run 18,14 s. En el diagnóstico embebido, `Mapeo - tab Mapa completo` midió 18,064 s, `Preparacion Volumenes Tecnicos` 4,451 s y `Tiempo no medido / otras secciones` 13,4 s. Estas medidas del harness no se comparan directamente con la exportación histórica de ejecución interactiva.
- Las firmas metadata-only se midieron con medianas de 5 llamadas: 32,0 ms para Inventario, 8,4 ms para Técnicos SEC, 9,0 ms para Técnicos PRMS y 1,1 ms por marco RES-REC. Las firmas no leen el contenido de los Excel.
- La primera prueba fría con el nuevo digest de inventario superó 5 min mientras reconstruía las cachés de inventario/Pozos Tipo. Se interrumpió con procesos PID específicos; los cachés nuevos quedaron locales y los anteriores no se borraron. Antes de repetir, se conservó el digest técnico anterior (que ya incluía `mtime_ns`) para evitar invalidar además las cachés SEC/PRMS, de unos 458 MB combinados. Se verificó que ambos archivos técnicos existentes siguen reutilizables.
- La carpeta local `.cache_mapa_inventario` quedó con 9 archivos y ~514,3 MB; incluye generaciones anterior y nueva de algunas cachés. No se borraron archivos y la carpeta está ignorada por Git. Falta acordar una política de retención antes de eliminar automáticamente versiones viejas.
- La salida de AppTest ya no muestra `FutureWarning` de pandas; permanece el warning de `ScriptRunContext` propio del harness de pruebas en modo bare, sin excepción de aplicación.
- El `git diff` de `app.py` incluye muchas líneas de indentación por los nuevos guards de tabs; ignorando whitespace, el cambio es de unos pocos cientos de líneas entre lógica/configuración, no una reescritura funcional del archivo. Se revisa el diff y no se normalizan/reviertan cambios funcionales.

## Evaluación preliminar de datos y operación on-premise

| Alternativa | Uso adecuado observado | Límites/riesgos para este caso |
|---|---|---|
| Excel + `.pkl` | Opción transitoria actual: Excel es la fuente de negocio; `.pkl` acelera la reconstrucción local de DataFrames/figuras. | La caché no ofrece consultas, transacciones ni coordinación multiusuario. Debe tratarse como local/derivada y regenerable; no es almacenamiento compartido. |
| SQLite | Pruebas o prototipo local descartable, cuando el acceso sea de una sola instancia y el objetivo esté acotado. | Un archivo local no brinda por sí solo operación central multiusuario; concurrencia, locks, permisos, backups y diferencias de dialecto complican “migrar” a SQL Server. No se implementa en esta etapa. |
| SQL Server | Candidato para persistencia compartida en el entorno on-premise, una vez definido el modelo y el flujo de ingesta en los PBIs correspondientes. | Requiere confirmar instancia/versión, drivers, identidad y permisos, TLS, disponibilidad, backups, esquema y reglas de vigencia. No es un reemplazo directo para cachés de figuras/DataFrames. |

### Contexto nuevo reportado el 22/10

- Hoy los Excel están en una carpeta corporativa de OneDrive del equipo local. El destino confirmado es Windows Server 2022 de desarrollo con recursos limitados; allí estarán la app y los datos y se requiere acceso desde la red de YPF.
- El equipo será responsable de definir el esquema de SQL Server; aún no se conocen su versión/instancia, controlador aprobado, autenticación, TLS, red/firewall ni permisos.
- El usuario confirmó que las fuentes estarán en una carpeta separada del checkout Git, pero en el mismo servidor. `MAPEO_DATA_DIR` configura esa carpeta y `MAPEO_CACHE_DIR` la caché.
- El usuario indica que contenedores se podrían instalar, pero todavía no se sabe qué runtime operaría TI. Se compararán servicio Windows nativo y contenedor compatible con Windows Server 2022 antes de decidir.
- El acceso de usuarios debe pasar por el mecanismo corporativo aprobado (identidad/autenticación, TLS y proxy/red). No se debe publicar Streamlit directamente ni abrir firewall por cuenta propia.
- La inspección de Git confirma que ya hay archivos de fuentes bajo control de versiones: 2 en `00-Archivos_Pivot`, 6 en `03-RES-REC`, 11 en `04-Poligonos KMZ` y 1 en `05-PA` (además del marcador de `01-Inventarios`). No se revisaron sus contenidos en esta comprobación. Antes de alojar nuevos Excel en el servidor, conviene mantenerlos fuera del checkout y revisar con el dueño si los archivos actualmente versionados deben seguirlo.
- Para el servicio del servidor se recomienda una cuenta dedicada con permiso de lectura sobre la carpeta de fuentes y escritura únicamente en una carpeta de caché separada. No dar al proceso permisos generales de escritura sobre el checkout.

### Revisión de `app declinador`

Se inspeccionó de solo lectura el branch `master` y el branch `conexion_teradata_fede` del [repositorio app declinador](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_git/app%20declinador). No se copiaron valores de credenciales:

- `master` usa SQLAlchemy y `pandas.read_sql_query` en `main.py`, y `oracledb.connect` en `massive_dca.py`; las variables de conexión incluyen valores literales asociados a usuario/contraseña/host. No se transcriben; se tratarán como posible exposición hasta que el propietario confirme si son placeholders o siguen vigentes. No se reutilizan; si son reales, corresponde rotarlos con el DBA y mover la configuración a un mecanismo secreto aprobado.
- El `environment.yml` observado lista `oracledb`, pero no declara explícitamente SQLAlchemy aunque `main.py` lo importa.
- `conexion_teradata_fede` tiene una conexión distinta con `teradatasql`; usuario y contraseña llegan desde campos de la interfaz, mientras otros parámetros de conexión están definidos en el módulo. No es una implementación de SQL Server y esa rama no presenta un manifiesto de dependencias.
- Ninguna de estas ramas documenta cómo conectarse a la red YPF, cómo desplegar la aplicación en Windows Server, ni cómo mantener un servicio/contendor. Por lo tanto, no sirve como evidencia de que la app actual ya tenga una conexión SQL Server reutilizable.

La captura de conexión de VS Code corresponde al perfil de una herramienta cliente, no a código de la aplicación. El usuario indica que esa es la autenticación prevista; en la captura se observan SQL Login, contraseña guardada y **Trust server certificate** habilitado. Antes de usarlo desde el servicio, DBA/seguridad debe confirmar que SQL Login y la validación de certificado sean aceptables. No se copiaron valores a esta bitácora ni se incluyó la captura en un commit.

Fuentes oficiales consultadas para la decisión de hosting: [Streamlit: Docker deployment](https://docs.streamlit.io/deploy/tutorials/docker), [Microsoft: Windows containers](https://learn.microsoft.com/en-us/virtualization/windowscontainers/about/) y [compatibilidad de versiones de Windows containers](https://learn.microsoft.com/en-us/virtualization/windowscontainers/deploy-containers/version-compatibility). El ejemplo de Streamlit parte de un contenedor Linux; Microsoft documenta compatibilidad de imágenes de Windows condicionada por la versión del host. Hace falta confirmar la versión/runtime del servidor antes de elegir.

## Revisión de buenas prácticas de Streamlit

- Se leyó la skill local `developing-with-streamlit` y sus referencias de rendimiento, pruebas y componentes. La guía distingue pruebas puras con pytest y pruebas UI headless con AppTest; ambas se usaron en esta iteración.
- También se consultó la referencia [Theming en Custom Components V2](https://docs.streamlit.io/develop/concepts/custom-components/components-v2/theming): expone variables CSS `--st-*` dentro del wrapper de un componente V2. Esta app no tiene componentes V2 propios y los tabs son controles nativos, por lo que esa guía no aplica para corregir su padding; se mantiene tema claro y color primario vía `.streamlit/config.toml`.
- El DOM compartido por el usuario confirma que las subpestañas nativas de esta versión están construidas con React Aria (`role="tab"`, `data-testid="stTab"` y `.react-aria-SelectionIndicator`); no debe usarse la clase dinámica `st-emotion-cache-*` ni el selector BaseWeb obsoleto para estas reglas.
- La navegación principal usa `st.segmented_control` y muestra una sección por selección; las subpestañas de Mapeo/Pozos Tipo, subsecciones PA y detalle de categoría conservan `st.tabs` con `on_change="rerun"` y render condicional mediante `.open`. La precarga SEC/PRMS se ejecuta al abrir Volúmenes Técnicos. Parte de la preparación compartida previa a algunas subtabs (por ejemplo, datasets/indicadores PA) todavía se ejecuta al abrir la sección padre y queda para medir.
- Se encontraron y migraron 107 usos de `use_container_width` en `app.py` y entrypoints auxiliares a `width="stretch"`/`"content"`; `rg` confirma que no quedan usos.
- Las 10 llamadas `components.html` eran leyendas/tablas HTML estáticas; no se encontraron scripts ni eventos JS, ni llamadas `st.components.v2.component`. Se migraron a `st.html` sanitizado en un helper con altura, overflow y `aria-label`. CCv2 no se introdujo porque esos elementos no requieren interacción JS.
- `.streamlit/config.toml` conserva `theme.base = "light"` y ahora define `[theme.light]` con `primaryColor = "#156082"` y `[theme.dark]` con `primaryColor = "#52B6D0"` para mantener disponible el selector nativo. La corrección de legibilidad de expansores está en `assets/app.css`.
- Los estilos globales estáticos residen en `assets/app.css` y se cargan con `st.html`; las modificaciones visuales comunes se pueden ajustar allí sin editar la lógica de `app.py`. El HTML dependiente de datos sigue generándose en Python, no en plantillas `.html` estáticas. La nueva fase transversal del plan relevará los builders de HTML/CSS por sección —incluida la leyenda `_build_activity_cat_res_legend_html`— después de estabilizar las extracciones funcionales; se preferirán controles nativos cuando cubran el caso.
- Se ampliaron marcas de performance en Volúmenes Técnicos para separar la creación de opciones/filtros, resumen agregado, perfiles y la sección Datos completos. La evidencia anterior dejaba casi todo como “no medido”; los nuevos tiempos quedan pendientes de confirmación con una nueva captura de Diagnóstico performance.

## Modularización gradual iniciada (23/10)

- `src/config/settings.py` centraliza la resolución tipada de `MAPEO_DATA_DIR`, `MAPEO_CACHE_DIR` y las rutas de datos, preservando los valores predeterminados y la validación visible del punto de entrada. `.streamlit/config.toml` continúa reservado para el tema y otras opciones propias de Streamlit.
- La búsqueda de archivos Excel y el ordenamiento/listado de versiones históricas se trasladaron a `src/loaders/source_versions.py`, sin dependencias de Streamlit. El componente visual que conserva el selector de origen y las claves existentes de widgets/`st.session_state` quedó en `src/ui/components/source_version_selector.py`.
- La preparación de categorías válidas, las etiquetas ordenadas y el conteo de categorías distintas por pozo se extrajeron a `src/qa_qc/well_categories.py`. Se mantuvieron las operaciones y columnas de salida; `app.py` conserva los cronómetros diagnósticos alrededor de cada etapa, sin cambiar la UI, las reglas ni los datos.
- Se añadieron pruebas con datos sintéticos para categorías duplicadas, valores vacíos/sentinela, orden alfabético y el caso sin categorías válidas. Esta extracción organiza el hot path medido; no es una optimización ni demuestra una reducción de tiempo.
- El bloque de convenciones de categorías, paletas de colores, normalización de fluidos y equivalencias de niveles se movió desde `app.py` a `src/visualization/classifications.py` (616 líneas en el módulo). La reducción neta de `app.py` es de 607 líneas frente al `HEAD` de esta rama, incluyendo también la extracción QA/QC anterior. Se mantuvieron los nombres importados por el entrypoint y las paletas compartidas con los módulos de gráficos; la configuración de página de Streamlit permanece en `app.py`.
- La aplicación actualiza las paletas mediante una inicialización explícita del entrypoint; importar el módulo de clasificaciones ya no modifica por sí solo los defaults compartidos de Gun Barrel o mapas. Esto evita efectos colaterales en pruebas y otros consumidores.
- Las pruebas de caracterización verifican orden CAT_RES, composición de claves por fluido, colores, alias de Nivel, orden de Gun Barrel y la transformación de equivalencias. El cambio reduce el tamaño del entrypoint, pero no modifica ni optimiza cálculos.
- Se mantuvo `st.segmented_control` y no se cambió ninguna regla de negocio ni política de caché. El `README.md` refleja la estructura añadida.
- Verificación: `28 passed, 1 skipped`; `compileall` y `git diff --check` pasaron. El test omitido depende de fuentes externas en `MAPEO_DATA_DIR`. Además, la prueba de navegación de todas las secciones pasó en AppTest con un libro sintético de una fila y carpetas opcionales vacías (77,75 s); no es una medición de rendimiento ni una validación de datos corporativos.
- Alcance: esto inicia la separación por responsabilidades; `app.py` sigue siendo un módulo grande. Los próximos movimientos deberán conservar las variables de widget en `st.session_state`, pasar dependencias explícitamente y ejecutarse por incrementos para facilitar comparación y revisión.
- Se completó la extracción de la UI del resumen SEC/PRMS a `src/ui/sections/classification_summary.py` y del Balance Previa/Nueva a `src/ui/sections/category_balance.py`, con sus cálculos en `src/visualization/category_balance.py`. `app.py` conserva navegación, mediciones y claves de estado. La regresión combinada de estas secciones aprobó 38 pruebas; AppTest con las fuentes configuradas activó el balance sin excepciones.
- Se extrajo a `src/pa/analysis.py` la transformación del universo PA compartida por el tablero y el mapa. `app.py` conserva la carga, caché, filtrado del contexto y wrapper `_build_pa_universe`; no se movió todavía el renderer. `tests/test_pa_analysis.py` caracteriza marcos SEC/PRMS, años, duplicados, UPS, registros no encontrados, entradas vacías y no mutación.
- La regresión seleccionada de PA, resumen y balance aprobó **54 pruebas**. `AppTest` con fuentes configuradas y el tablero PA y overlay habilitados terminó con 0 excepciones (5 gráficos y 4 dataframes); `compileall`, `git diff --check` y el health endpoint local también pasaron. El corte AST actual registra **28.199 líneas físicas** y **345 definiciones de funciones** en `app.py`. La tabla original del inventario sigue siendo la línea de base histórica.
- Se completó la extracción de RESERVAS vs PA: UI en `src/ui/sections/pa_analysis.py`, figuras y helpers compartidos del overlay en `src/visualization/pa_dashboard.py`. `app.py` conserva el acceso al contexto y al universo común, e inyecta explícitamente el builder, la ruta de datos y el renderer de KPI. Las claves de sesión y la carga bajo demanda se mantuvieron.
- La cobertura nueva incluye el estado inicial de la sección, render con datos sintéticos, propagación de años y toggle del mapa; también caracteriza conteos de leyenda, atenuación y utilidades de color/exportación. La regresión PA enfocada aprobó **23 pruebas**; la regresión visual/UI adyacente, **38 pruebas**. `compileall` y `git diff --check` pasaron.
- `AppTest` con `MAPEO_DATA_DIR` apuntando al directorio externo real, con análisis PA y overlay habilitados, terminó con **0 excepciones, 5 gráficos y 4 dataframes**. Los Excel pesados permanecen fuera del repositorio. Se observó el warning preexistente de `area_polygons_max_points`; no causó excepciones.
- Próximo paso: continuar con el siguiente candidato funcional del inventario. La fase de HTML/CSS dinámico sigue transversal y posterior a las extracciones de secciones. El detalle está en el [inventario y plan de modularización](../Inventario_y_plan_modularizacion_app.md).

## Priorización provisional

1. **Confiabilidad de caché — alta:** invalidación de inventario/RES-REC por `mtime_ns`; reemplazo atómico y logs en cachés derivadas. Se implementó sin cambiar datos de negocio.
2. **Compatibilidad de pandas — media:** eliminar el `FutureWarning` de `Fin de Concesión` manteniendo el valor de metadatos esperado; se agregó prueba de regresión.
3. **Rendimiento — instrumentado, optimización pendiente:** se difirió la ejecución de tabs no seleccionados. En Chrome local, Mapeo estuvo en 8,5–8,9 s en tres recargas comparables; la generación del texto de categorías por pozo dentro de QA/QC tomó 4,0–4,8 s y es el hot path más claro medido hasta ahora. AppTest con fuentes autorizadas indica ~22,7 s para Volúmenes Técnicos, principalmente en preparación (~14,3 s) y filtros (~7,2 s); esa medición del harness es independiente de las recargas en Chrome. No se cambia lógica hasta validar resultado esperado y el alcance.
4. **Persistencia central — decisión pendiente de arquitectura/datos:** evaluar SQL Server con modelo y requisitos del servidor confirmados. SQLite no se implementa como puente automático.

## Próximas verificaciones

- Pedir nueva evidencia desde Volúmenes Técnicos con Diagnóstico performance abierto para observar las nuevas métricas de filtros, resumen, perfiles y datos completos; comparar contra la captura previa de 15,16 s totales/14,898 s no medidos. AppTest indica 22,667 s de sección en el harness; no comparar ambas cifras como equivalentes.
- Repetir AppTest y benchmarks comparables tras cambios adicionales en carga/caché; preservar exactamente la etiqueta Unicode `Volumenes TÉCNICOS` al automatizar su selección.
- `.\.venv\Scripts\python.exe -m pytest -q` pasa; también pasan `pip check` y `compileall`. La prueba de navegación AppTest requiere `MAPEO_DATA_DIR` apuntando a las fuentes externas autorizadas y se omite cuando no está configurado; se ejecuta con esas fuentes en la validación local.
- Evaluar con una captura del navegador si el tiempo no medido sigue alto; los nuevos tiempos separados de técnicos pueden orientar la próxima optimización.
- Definir una política de retención de cachés derivadas antes de automatizar la limpieza de versiones antiguas.
- Confirmar versión de Windows Server, recursos y runtime administrado para decidir servicio nativo o contenedor.
- Relevar con TI/DBA dirección de acceso corporativa, proxy/SSO/TLS/firewall, identidad de servicio, permisos de datos, SQL Server/driver y operación/backup.
- Solicitar ejemplos funcionales esperados para conversiones/unidades, P50/P90, FVU/FC y cruces UMR/Pozo DBU antes de cambiar esas reglas.
- Las capturas previas del usuario muestran tablas, perfiles, gráficos y diagnóstico en el tema claro. El usuario confirmó que el ajuste CSS del espaciado de los tabs no se notaba; luego se reemplazó la navegación principal por `st.segmented_control`. Falta validar visualmente el resultado final; si hace falta, solicitar al usuario una captura manual, sin reintentar los conectores de navegador que fallaron.
- Tras actualizar el archivo, el usuario reportó que tardó en cargar (sin saber si más que antes) y confirmó que los selectores tienen opciones; se instrumentaron las etapas antes de pedir otra medición.
- Repetir AppTest con `MAPEO_DATA_DIR` definido; un intento sin esa variable falló porque el proceso buscó `01-Inventarios` dentro del checkout. Esa ejecución es inválida para medir y se excluye de resultados.

## Auditoría de rendimiento en navegador

**Condiciones:** Chrome DevTools contra `http://127.0.0.1:8502/`, CPU 1x y sin throttling de red. Estas mediciones describen el entorno local; no representan todavía la latencia ni los recursos del servidor corporativo.

| Medición | Resultado | Lectura |
|---|---:|---|
| Traza de navegación con caché ignorada | LCP 9,361 ms; TTFB 7,519 ms; demora de render 1,841 ms; CLS 0,29 | El TTFB alto apareció en una sola medición fría. No se atribuye a red/servidor sin repetirla en condiciones controladas. |
| Traza de navegación cálida | LCP 1,458 ms; TTFB 15 ms; demora de render 1,443 ms; CLS 0,2908 | La respuesta HTTP local fue rápida. El LCP mide cuándo aparece el elemento más grande, no cuándo termina el cálculo de Python ni cuándo queda listo todo el tablero. |
| Diagnóstico de Python en Mapeo | 37,67 s total; 32,308 s en “Mapeo - tab Mapa completo”; 14.985 registros filtrados; 53 trazas Plotly | El bloque de Mapeo representa aproximadamente el 86 % del tiempo total de este rerun y es la prioridad para investigar. Una medición anterior registró 53,141 s en ese bloque; la variación muestra que todavía no hay un benchmark repetible. |
| Etapas visibles del mismo diagnóstico | `st.plotly_chart mapa`: 1,076 s; base Pozos Tipo: 2,003 s; carga Pozos Tipo: 0,480 s; carga inventario: 0,494 s; filtros: 0,394 s | El render Python de Plotly es una fracción pequeña del bloque de Mapeo; no demuestra que el gráfico del navegador sea irrelevante, pero sí que no explica por sí solo los 32,308 s. |
| Tamaño reportado por la app | Fuente seleccionada: 749,8 MB; dataframe base: 31,5 MB | Es el tamaño agregado informado por el diagnóstico, no el tamaño de un único libro Excel. |

### Desglose de subetapas de Mapeo

Se añadieron cronómetros de diagnóstico en `app.py` para separar preparación de datos, consulta de caché, construcción de figura, overlays, localizador, Plan Anual, mapa/leyenda, actividad/resúmenes y secciones QA/QC. Se separan también las etapas de consistencia de pozos. No cambian los cálculos ni el comportamiento funcional. Los agregados y sus métricas hijas permanecen visibles, pero se excluyen del total medido cuando se superponen para no contabilizar dos veces el mismo tiempo.

**Condiciones:** tres recargas sucesivas de la app local en Chrome, con los mismos 14.985 registros filtrados. La aplicación y cachés locales ya estaban en ejecución; no se considera una prueba de arranque frío ni una medición del servidor corporativo.

| Recarga | Python total | Tab Mapa | Contenido QA/QC | Consistencia de pozos | Texto categorías por pozo | Actividad por año | Figura base | Mapa y leyenda |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 10,45 s | 7,681 s | 4,176 s | 4,089 s | no separada en esta recarga | 1,475 s | 0,685 s | 0,615 s |
| 2 | 13,38 s | 8,852 s | 5,051 s | 4,973 s | 4,757 s | 1,639 s | 0,779 s | 0,596 s |
| 3 | 11,02 s | 8,506 s | 4,201 s | 4,127 s | 3,962 s | 2,017 s | 0,793 s | 0,640 s |

En una primera ejecución posterior a la instrumentación se observaron 45,45 s de Python y 34,594 s en la pestaña Mapa; no se toma como una cuarta recarga comparable porque fue la primera ejecución con el código instrumentado y las condiciones de caché/arranque no quedaron controladas.

### Interpretación y próximos pasos

- En las tres recargas comparables, “Mapeo - tab Mapa completo” estuvo entre 7,681 y 8,852 s. El armado de la figura base fue 0,685–0,793 s y mapa/leyenda 0,596–0,640 s; estos costos no explican el total histórico de 32–53 s por sí solos. `st.plotly_chart` fue 0,388–0,422 s en las dos recargas con esa subetapa visible.
- QA/QC consumió 4,176–5,051 s. La subetapa de consistencia de pozos fue 4,089–4,973 s; dentro de ella, agrupar y generar el texto de categorías por pozo tomó 3,962–4,757 s. El cronómetro cubre el `groupby(...).apply(...)` que genera, para cada pozo, la lista ordenada de categorías; es la oportunidad más concreta observada. La sección construye este detalle incluso con el expander cerrado y con el cálculo de anomalías detalladas desactivado.
- “Actividad por año” consumió 1,475–2,017 s. El balance de categorías y la sección RESERVAS vs PA fueron de costo muy bajo en esas mismas recargas. La medición permite priorizar la consistencia QA/QC, pero no demuestra todavía qué cambio sería seguro para preservar el resultado funcional.
- El primer diagnóstico (32,308 s en Mapeo) y las ejecuciones de seguimiento no son directamente comparables: las recargas recientes fueron con la app/cachés ya inicializadas, y el tiempo varió entre ejecuciones. Se conserva el primer valor como antecedente, no como baseline estable.
- La aplicación prepara `_get_loaded_pozos_tipo()` y `_get_pozos_tipo_base_preparada()` antes de seleccionar la sección, aunque esos datos se usan en Pozos Tipo. En el diagnóstico actual suman aproximadamente 2,48 s; diferirlos podría reducir ese costo de la carga de Mapeo, pero no resolvería el bloque principal de hasta 32,308 s.
- El CLS de 0,2908 supera el umbral de 0,25 que Chrome clasifica como malo. La traza atribuye el desplazamiento principal al contenedor general de la aplicación, iniciado a los 1,413 s, pero no identifica una causa raíz. No se modifica CSS basándose solo en esa atribución; hace falta una traza que relacione el desplazamiento con los componentes que aparecen en ese momento.
- Chrome registró un evento de actualización de layout de 106 ms y no estimó ahorro de LCP para recursos bloqueantes. Con esta evidencia, el peso de los bundles/DOM no es la primera prioridad frente al tiempo de Python del mapa.
- **Decisión:** se implementó instrumentación diagnóstica en `app.py`, sin modificar reglas de negocio ni aplicar optimizaciones. Antes de optimizar la agregación por pozo, validar la lógica esperada y registrar ese trabajo en una task de implementación o ampliar formalmente el alcance, porque la aceptación actual de la task 357087 es diagnóstica. Mantener aparte la evaluación de carga diferida de Pozos Tipo.

## Selector de apariencia y legibilidad en modo oscuro

- Se habilitó el selector nativo claro/oscuro de Streamlit mediante las secciones `[theme.light]` y `[theme.dark]`, manteniendo `base = "light"` y el acento de marca actual en tema claro. El tema oscuro usa una variante más luminosa del mismo azul petróleo para mejorar el contraste.
- Se corrigió en `assets/app.css` el color fijo de los títulos de expansores: ahora heredan el color del tema y dejan de quedar oscuros sobre el fondo oscuro.
- **Validación en navegador local:** el menú muestra las opciones de apariencia; con Dark seleccionado, el fondo de la aplicación es `#0E1117`, el texto del expansor hereda `#FAFAFA` y el control seleccionado usa el nuevo acento `#52B6D0`. No se modificó la lógica de datos.

## Integración reversible del piloto Parquet + DuckDB

- Se agregó `src/cache/tecnicos_parquet.py` para generar snapshots ZSTD por marco y `source_digest`, publicarlos atómicamente y consultar en orden de origen solo las UMR seleccionadas. La proyección conserva UMR, fecha, documento, categoría, fluidos y metadatos de origen usados por la vista; el import de DuckDB ocurre únicamente al ejecutar una consulta no vacía.
- `MAPEO_TECNICOS_BACKEND` acepta `pandas` o `duckdb`; si no se define, la aplicación mantiene la ruta pandas/.pkl. En modo DuckDB se omite la precarga de ambas bases completas y se muestra una indicación visible en Volúmenes Técnicos. `MAPEO_CACHE_DIR` permite aislar los snapshots de la caché habitual. La herramienta `python -m src.cache.build_tecnicos_parquet` los genera fuera del flujo interactivo.
- **Validación técnica:** 8 pruebas sintéticas pasan, incluyendo orden estable, filtro de UMR, conversión de fechas/fluidos, digest incompatible, snapshot faltante y selección del backend; también compilan `app.py` y los módulos nuevos. Las 120 pruebas de la suite pasan y una prueba de navegación se omite si no se configura explícitamente `MAPEO_DATA_DIR`.
- **Snapshots construidos desde cachés `.pkl` vigentes:** SEC, 1.726.600 filas y 28,13 MiB; PRMS, 1.727.405 filas y 26,69 MiB. Se verificó una consulta real con las tres UMR SCH_VM: 194.436 filas SEC y 195.054 PRMS, en orden de origen y con 13 columnas. La firma de los Excel de la raíz coincide con la versión de cada caché.
- **Validación inicial de servidor:** la instancia piloto queda en `127.0.0.1:8503`, ligada a loopback; se comprobó que escucha allí y devuelve HTTP 200. Esto valida el arranque/respuesta HTTP, pero no acredita por sí solo los flujos funcionales.
- **Validación manual reportada por el usuario:** en una sesión incógnita, el Mapa de Inventario cargó en unos segundos; el primer acceso a Volúmenes Técnicos tomó aproximadamente 15 segundos. Después de esa carga, los filtros de UMR y marco respondieron rápidamente y la navegación probada funcionó. Son observaciones cualitativas, no tiempos instrumentados; no permiten atribuir los 15 segundos a una etapa específica.
- **Pendiente:** medir el RSS del proceso Streamlit completo y completar pruebas controladas frío/caliente, además de revisar los resultados de resúmenes, perfiles, filtros por Documento/Cat_Actual/fecha, horizontes FVU/FC y descargas. La Task 356099 continúa **In Progress**. No se alteraron Excel ni cachés `.pkl`.

## Medición exploratoria de Mapeo — 27/10/2026

Se abrió una sesión de navegador de prueba contra la instancia que ya estaba activa en `127.0.0.1:8503`, sin reiniciar ni detener el servidor. En la vista predeterminada de Mapeo, con 14.985 registros filtrados, el diagnóstico de Streamlit registró:

| Corrida | Tiempo total Python | Mapeo — mapa completo | Contenido QA/QC | Categorías por pozo |
|---|---:|---:|---:|---:|
| Primera carga de la sesión de navegador | 14,21 s | 11,243 s | 5,649 s | 5,256 s |
| Aplicar filtros sin cambiar la selección | 25,85 s | 24,428 s | 19,054 s | 16,634 s |
| Repetición con la misma selección | 14,34 s | 12,943 s | 6,066 s | 5,564 s |

Las tres corridas informaron 53 trazas Plotly, 749,8 MB de archivos Excel y 31,5 MB de memoria profunda del dataframe. La segunda corrida fue un valor atípico: con solo tres observaciones y sin controlar el estado de las cachés, la carga del equipo ni el arranque del proceso, estos tiempos son evidencia exploratoria y no una línea de base fría/caliente aceptada. El proceso de Streamlit ya estaba activo; por tanto, no se midió un arranque frío de la aplicación.

Al tomar la muestra, Windows reportó unos 722 MiB de memoria física libre y el proceso Python mostraba 374 MiB de working set y 6.106 MiB de memoria privada comprometida. La memoria privada no equivale a RAM residente. Durante estas corridas no se abrió Volúmenes Técnicos; su primera apertura separada en el piloto DuckDB queda registrada a continuación.

**Siguiente paso:** repetir la línea de base en condiciones controladas, diferenciando arranque frío de recargas cálidas y registrando escenario y backend. El único recorrido técnico de abajo es exploratorio; no repetirlo hasta que la memoria vuelva a un nivel seguro. La instancia `8503` quedó en ejecución; no se modificaron fuentes, cachés, configuración ni código.

### Primera apertura de Volúmenes Técnicos en el piloto DuckDB — 27/10/2026

Con la confirmación del usuario de que `8503` es la instancia piloto y de que había liberado memoria, se abrió Volúmenes Técnicos en una sesión de navegador separada. La interfaz confirmó que DuckDB consultaba el snapshot Parquet SEC y que solo cargaba las UMR seleccionadas. La instancia del servidor ya estaba activa, por lo que esta medición no representa un arranque frío.

| Métrica del diagnóstico Streamlit | Resultado |
|---|---:|
| Tiempo total Python del rerun | 76,80 s |
| Sección Volúmenes Técnicos completa | 60,877 s |
| Carga base DuckDB + Parquet | 25,141 s |
| Filtros Volúmenes Técnicos | 15,310 s |
| Preparación Volúmenes Técnicos | 14,436 s |
| Resumen Volúmenes Técnicos | 4,791 s |

Es una sola corrida y no se cambió ningún filtro. El resultado no es comparable directamente con la observación manual anterior de aproximadamente 15 s, porque se midió todo el rerun de Python en un proceso ya iniciado. Debe repetirse bajo condiciones controladas antes de atribuir la demora al backend o considerarlo representativo.

Al finalizar y cerrar la pestaña de prueba, el proceso Streamlit siguió activo. Windows reportó 3.356 MiB de working set, 7.809 MiB de memoria privada comprometida y 977 MiB de memoria física libre. No se inició otra instancia ni se detuvo el proceso; se suspenden nuevas cargas técnicas hasta que vuelva a haber memoria suficiente.

### Línea de base Mapeo en 8504 — 27/10/2026

Se intentó iniciar una instancia independiente en `127.0.0.1:8504`, con `MAPEO_TECNICOS_BACKEND=pandas` y la sección predeterminada Mapeo. El primer arranque comenzó con 2.666 MiB libres. Aunque no se seleccionó Pozos Tipo, la aplicación ejecutó la precarga global de esa base (`_get_loaded_pozos_tipo`, llamada durante el arranque antes del enrutamiento de secciones). La página permaneció en “Cargando curvas de Pozos Tipo...” mientras la memoria libre descendió a 1.630 MiB; se detuvo únicamente el PID de esa instancia para evitar presión adicional.

Ese primer intento creó las cachés persistentes habituales: inventario (10,7 MiB) y Pozos Tipo (27,1 MiB). No se modificaron los Excel. Se conservaron las cachés para no forzar otra lectura y consolidación de las fuentes.

Con esas cachés disponibles se inició un proceso nuevo en el mismo puerto. Esta corrida es **proceso frío con caché persistente de disco caliente**, no un arranque frío sin cachés. Mapeo terminó de renderizar y el diagnóstico registró:

| Métrica | Resultado |
|---|---:|
| Tiempo total Python | 29,41 s |
| Mapeo — tab Mapa completo | 24,090 s |
| Mapeo — contenido QA/QC | 14,622 s |
| QA/QC — consistencia de pozos | 14,468 s |
| QA/QC — consistencia agrupaciones | 14,115 s |
| QA/QC — categorías por pozo | 14,025 s |
| Mapeo — actividad por año | 3,450 s |
| Mapeo — construcción figura base | 2,917 s |
| Tiempo no medido / otras secciones | 2,368 s |
| Base Pozos Tipo preparada | 1,427 s |
| Mapeo — render de mapa y leyenda | 1,351 s |
| `st.plotly_chart` mapa | 0,893 s |
| Aplicación de filtros | 0,837 s |
| QA/QC — consistencia detalle y merges | 0,346 s |

El diagnóstico reportó 14.985 registros filtrados, 53 trazas Plotly, 749,8 MB de Excel y 31,5 MB de memoria profunda del dataframe. Al completar la vista, el proceso tenía 435 MiB de working set y 1.080 MiB de memoria privada; Windows reportó 1.670 MiB libres. Se detuvo `8504` tras capturar el diagnóstico; el puerto quedó libre y la memoria libre volvió a 1.964 MiB. No se abrió Volúmenes Técnicos ni se obtuvo una recarga caliente controlada.

**Conclusión y estrategia:** la medición confirma que se puede completar Mapeo con la memoria disponible si se reutilizan las cachés de disco, pero la primera carga sin ellas consumió tiempo y memoria en la precarga global de Pozos Tipo antes de completar el diagnóstico. Mantener el resultado de 29,41 s separado de las recargas cálidas previas y no presentarlo como línea de base fría sin caché. Para reducir el requisito de memoria habría que evaluar por separado una carga diferida de Pozos Tipo; eso cambia cuándo se paga ese costo y no debe mezclarse con la medición del comportamiento actual. La línea de base completa de 356098 y la aceptación funcional end-to-end de 356099 siguen abiertas.

## Carga diferida de Pozos Tipo y recarga caliente (27/10/2026)

**Qué significa en este cambio:** carga diferida es cargar los datos de una sección cuando el usuario entra a ella, en lugar de precargarlos durante el arranque aunque no se vayan a usar. No significa leer el Excel por bloques ni paginar filas. El cambio es acotado a Pozos Tipo: al seleccionar esa sección se carga y prepara el conjunto completo mediante los helpers existentes; al permanecer en Mapeo, esa carga ya no se ejecuta. Se mantienen los Excel como fuente y los `.pkl` como caché local derivada.

**Implementación y validación**

- Se movieron la carga y preparación de Pozos Tipo bajo la condición `main_section == "Pozos Tipo"` en `app.py`. También se añadió la importación faltante de `FALLBACK_COLORS`, necesaria para evitar el `NameError` observado durante las pruebas.
- No se modificaron los Excel, no se incorporó DuckDB al flujo de la aplicación y no se cambió la lógica de negocio.
- `python -m py_compile app.py` pasó. Las pruebas focalizadas `tests/test_classifications.py` y `tests/test_tecnicos_parquet.py` finalizaron con **14 passed**.
- La vista Mapeo se ejecutó sin abrir Pozos Tipo ni Volúmenes Técnicos; no se validó todavía el tiempo de la primera entrada a Pozos Tipo tras diferir su carga.

**Resultados instrumentados de Mapeo**

Las ejecuciones usaron el backend pandas, 14.985 registros filtrados y las cachés `.pkl` locales ya generadas. Por eso la primera ejecución del nuevo comportamiento es un proceso frío con caché de disco caliente, no una prueba fría sin cachés.

| Corrida | Tiempo total Python | Mapeo — mapa completo | Trazas Plotly |
|---|---:|---:|---:|
| Primera ejecución con carga diferida | 25,96 s | No conservado como resultado final de esa corrida | 53 |
| Recarga caliente tras «Aplicar filtros» | 21,75 s | 21,193 s | 53 |

En la recarga caliente, QA/QC de Mapeo tomó 15,147 s; dentro de ese proceso, consistencia de pozos tomó 14,942 s, consistencia de agrupaciones 14,585 s y categorías por pozo 14,466 s. Estos tiempos son etapas anidadas/instrumentadas y no deben sumarse como si fueran independientes.

Como referencia no controlada, la ejecución previa con precarga global reportó 29,41 s totales y 1,427 s en preparar Pozos Tipo. Las diferencias entre 29,41 s, 25,96 s y 21,75 s son señales de corridas individuales, no una estimación causal del ahorro: varían el estado del proceso y las cachés, y no hubo varias repeticiones por escenario. La lectura de memoria disponible se tomó mucho después de la recarga, con el proceso ocioso y el working set recortado por Windows; no representa el pico RSS durante el cálculo. No se obtuvo una línea de base completa sin cachés ni de todas las secciones.

Al recuperar la sesión el 28/10, se capturó la tabla de la recarga caliente pendiente y se detuvo únicamente el servidor de prueba PID 31448. El puerto 8504 quedó libre. Se conservaron los `.pkl`; no se borraron ni modificaron archivos de datos.

**Estado:** la carga diferida se implementó y validó con pruebas focalizadas. 356098 continúa abierta hasta establecer una línea de base fría/caliente repetible y medir el RSS pico del proceso completo. 356099 continúa abierta: falta la aceptación funcional end-to-end del piloto Parquet + DuckDB; esta mejora de Mapeo no valida por sí sola el piloto ni implica cambiar su backend.

## Próximo paso acordado para el piloto — 28/10/2026

Al revisar la evidencia ya documentada antes de iniciar otra corrida, se confirmó que la comparación de distinta selectividad ya está cubierta:

- SEC, ADCH_VM: 1 UMR y 58.646 filas (3,3966 %), con comparación exacta de 38 campos canónicos.
- PRMS, ADCH_VM: 1 UMR y 58.646 filas (3,3950 %), con comparación exacta de 38 campos canónicos.
- PRMS, SCH_VM: 3 UMR y 195.054 filas (11,2917 %), con comparación exacta de 38 campos canónicos, incluyendo orden y posiciones nulas.

En cada escenario se realizaron tres repeticiones para las medianas. Por tanto, no hace falta volver a medir un segundo patrón de selectividad ni pedir al usuario otra selección para ese objetivo. Los snapshots SEC y PRMS ya existen en `.cache_mapa_inventario/duckdb_piloto/tecnicos/parquet`; no regenerarlos para repetir evidencia ya obtenida.

**Siguiente trabajo pendiente de 356099:** completar la validación funcional end-to-end de la vista piloto: resúmenes, perfiles y descargas; filtros por Documento, Cat_Actual y fecha; y horizontes FVU/FC. La navegación básica y los filtros de UMR/marco ya fueron reportados como satisfactorios, pero no sustituyen esa lista. Mantener el backend pandas como fallback y no cambiar el predeterminado.

**Restricción para la ejecución:** la última lectura tras detener el servidor 8504 mostró aproximadamente 833 MiB libres. No iniciar ahora la aplicación completa ni Volúmenes Técnicos; esperar a que haya margen de memoria suficiente. No se requieren nuevos archivos ni datos del usuario para preparar la prueba. Para la aceptación visual final sí hará falta revisar que los resultados esperados de negocio y las descargas sean correctos.

**356098 sigue siendo un trabajo separado:** cuando haya memoria suficiente, repetir Mapeo con filtros fijos, cachés conservadas y varias corridas, registrando mediana y RSS pico. No intentar todavía una línea de base fría sin `.pkl`, porque el intento anterior no completó el diagnóstico.

## Intento acotado de validación del piloto — 28/10/2026

Se intentó iniciar la instancia en `127.0.0.1:8503` con `MAPEO_TECNICOS_BACKEND=duckdb` y la caché piloto existente. Antes del inicio se observaron 983 MiB libres. El servidor respondió HTTP 200 en `/_stcore/health`; antes de abrir una sesión de navegador, la lectura del sistema marcó 460 MiB libres. El proceso del servidor registraba 95 MiB de working set y 79 MiB de memoria privada. No se abrió la interfaz ni se consultó Volúmenes Técnicos; por lo tanto, el HTTP 200 solo confirma que el servidor arrancó, no que la aplicación ni el flujo piloto se hayan aceptado.

Se detuvo únicamente el proceso de prueba PID 26444; el puerto 8503 quedó libre. La lectura posterior mostró 797 MiB libres, lo que confirma que la disponibilidad varía y no debe atribuirse todo el cambio al servidor. Para avanzar sin cargar Excel ni levantar la interfaz, se ejecutó `tests/test_tecnicos_parquet.py` con fixtures sintéticos: **8 passed en 3,60 s**. Esto verifica el módulo de snapshots/consultas en aislamiento; no sustituye la aceptación funcional con datos reales.

**Decisión:** conservar el resultado de SCH_VM ya medido y no repetir la comparación. Reintentar la prueba visual end-to-end solo cuando exista margen de memoria sostenido; usar los snapshots existentes, abrir una única instancia, seleccionar PRMS/SCH_VM antes de entrar a Volúmenes Técnicos y detener la prueba si la memoria cae. No regenerar snapshots ni modificar `.pkl` o Excel.

### Consulta real aislada de PRMS–SCH_VM — 28/10/2026

Para avanzar sin Streamlit ni cargar la caché `.pkl`, se consultó una vez el snapshot PRMS existente con las tres UMR del patrón SCH_VM. La consulta DuckDB devolvió **195.054 filas × 13 columnas**, con **3 claves UMR**; el dataframe de resultado ocupó **83,8 MiB** según `memory_usage(deep=True)`. El helper validó el snapshot y el digest antes de consultar. No se generaron ni modificaron Excel, `.pkl` o snapshots.

Esta ejecución confirma que la ruta de consulta real puede ejercitarse de forma aislada y con un resultado de tamaño acotado, pero no es un benchmark repetido, no mide el RSS pico del proceso y no valida la UI, las figuras, resúmenes ni descargas. Después de la consulta quedaron aproximadamente 749 MiB libres; los puertos 8503 y 8504 permanecieron libres. La aceptación visual sigue pendiente por memoria.

## Aceptación funcional de interfaz del piloto PRMS–SCH_VM — 28/10/2026

Con más memoria disponible se reanudó la prueba visual en una sola instancia local, `127.0.0.1:8503`, PID 29460, con `MAPEO_TECNICOS_BACKEND=duckdb` y los snapshots Parquet existentes. Antes de aplicar filtros había aproximadamente 1.340 MiB libres. No se regeneraron snapshots ni se modificaron Excel, `.pkl` o datos fuente.

En Mapeo se seleccionó PRMS y las tres UMR del patrón ya medido: `054SCHA001`, `054SCHA009` y `054SCHA010`. Tras pulsar **Aplicar filtros**, el mapa mostró 869 pozos, 227 pads y 5 landings. Al abrir Volúmenes Técnicos, la interfaz confirmó el modo piloto DuckDB y presentó el escenario PRMS, horizonte FVU, unidades métricas y el rango Ene-2026 a Dic-2076. El resumen de Sierra Chata mostró 299,79 Km³ de condensado, 4,80 Km³ de gasolina y 364.375,96 Mm³ de gas libre; Primaria y Gas Disuelto aparecieron sin valores positivos.

Se habilitaron los perfiles mensuales de petróleo/gas: el gráfico de Gas Libre se renderizó y la interfaz informó que Primaria no tenía valores mayores que cero para el contexto seleccionado. También se cambió a Producción diaria y apareció el perfil con esa magnitud. La consola del navegador no registró errores ni advertencias.

Al activar **MOSTRAR DATOS TÉCNICOS COMPLETOS**, la tabla indicó **195.054 registros disponibles**. Durante el render, una lectura puntual mostró 691 MiB libres, con 1.578 MiB de working set y 2.350 MiB de memoria privada en el proceso. Aproximadamente 15 segundos después, la memoria libre había vuelto a 1.995 MiB y el proceso estaba en 720 MiB de working set y 1.474 MiB de memoria privada. Son muestras puntuales, no una captura continua del pico; la vista terminó de renderizar sin detener la aplicación.

Se probaron filtros combinados: el control visual **Pozo/Perfil** filtra la columna Documento; se seleccionaron `SCh.x-1004(h)` y Cat_Actual `CDEP`, se aplicó Ene-2026 a Dic-2027 y se cambió el horizonte a **FIN DE CONCESIÓN (FC)**. El encabezado y el resumen cambiaron al escenario FC, y la tabla filtrada indicó **24 registros**. Al cambiar el contexto de filtros, el rango mensual volvió a los extremos disponibles (Ene-2026 a Jun-2055); luego se seleccionó y aplicó nuevamente el rango Ene-2026 a Dic-2027. Este reinicio corresponde al comportamiento de `_sync_tecnicos_month_state` cuando cambia el contexto.

**Descargas verificadas en la interfaz:**

- **TXT tabulado**, para el contexto completo de las tres UMR: 33.184.770 bytes y 195.055 líneas, es decir, encabezado más 195.054 registros. Se verificó el encabezado con los campos técnicos exportados.
- **Excel**, para el contexto filtrado por Documento, CDEP, FC y Ene-2026 a Dic-2027: archivo XLSX válido; la primera hoja contenía 25 filas, encabezado más los 24 registros indicados por la tabla.

Los dos archivos de descarga se eliminaron de `Downloads` después de verificar su contenido, para no dejar copias de prueba. En el log del servidor apareció una advertencia de Streamlit sobre el widget `area_polygons_max_points` (valor predeterminado y valor asignado también por Session State, `app.py:15650`); no impidió el recorrido y no se observó en la consola del navegador.

Al terminar, se detuvo únicamente el PID 29460 y se confirmó que el puerto 8503 quedó libre. La aceptación de interfaz quedó comprobada para este patrón PRMS/SCH_VM, incluidos resumen, perfiles, filtros, tabla y descargas. Esto no es un benchmark, no valida todo el conjunto de datos ni sustituye la comparación de valores contra el criterio de negocio del usuario. Mantener 356099 **In Progress** hasta esa confirmación; 356098 sigue siendo la línea de base fría/caliente independiente.

## Confirmación de negocio de las descargas PRMS/SCH_VM — 28/10/2026

El usuario confirmó que las descargas de PRMS/SCH_VM coinciden con los valores esperados. Queda cerrada la confirmación de negocio para esos archivos de salida; no se conservaron copias locales de prueba.

La Task 356099 continúa **In Progress**: la confirmación cubre las descargas, pero no cierra por sí sola los demás criterios pendientes de la tarea, en particular las mediciones frías/calientes controladas del proceso Streamlit completo y la recomendación final sobre el piloto. La línea de base asignada a 356098 permanece separada. No se cambiaron estado ni esfuerzo.

La recomendación de continuar el piloto de forma acotada y reversible, sin cambiar el backend predeterminado, quedó desarrollada en [recomendacion-piloto-parquet-duckdb.md](./recomendacion-piloto-parquet-duckdb.md).

## Insumos locales para evaluar servidores — 28/10/2026

El usuario indicó que las capturas locales de `Documentacion\Servidor y DB\` contienen información de los servidores y deben utilizarse como insumo para el trabajo futuro de operación centralizada. Las imágenes permanecen fuera del seguimiento de Git y no se adjuntan a Azure Boards. Consultarlas localmente al retomar la Task 357089; no asumir que la información histórica confirma acceso, disponibilidad o configuración actual.

## Primera línea de base controlada de Mapeo — 28/10/2026

Se ejecutó una instancia de Streamlit en `127.0.0.1:8503`, con una sola sesión y backend pandas. La aplicación usó la configuración local efectiva: `MAPEO_DATA_DIR` no estaba definido, por lo que la raíz de datos fue el checkout; `MAPEO_CACHE_DIR` tampoco estaba definido, por lo que se usó `.cache_mapa_inventario`. Las cachés persistentes existentes se conservaron. Este ensayo no representa una lectura fría desde Excel ni el entorno del servidor destino.

El escenario fue Mapeo de Inventario con la selección inicial SEC y los filtros predeterminados, con **14.985 registros filtrados y 53 trazas Plotly**. Tras la primera carga del proceso, se volvió a pulsar **Aplicar filtros** tres veces sin cambiar la selección:

| Corrida | Tiempo total Python |
|---|---:|
| Primera carga del proceso, cachés persistentes disponibles | 25,90 s |
| Repetición caliente 1 | 19,82 s |
| Repetición caliente 2 | 20,06 s |
| Repetición caliente 3 | 17,17 s |

La mediana de las tres repeticiones calientes fue **19,82 s** (rango: 17,17–20,06 s). El diagnóstico informó **749,8 MB** para el tamaño Excel, **31,5 MB** para el dataframe medido y mantuvo 14.985 registros y 53 trazas en las repeticiones. El tiempo total Python mide el rerun de Streamlit; no equivale por sí solo al tiempo percibido de principio a fin en el navegador.

Durante un muestreo de recursos de aproximadamente 100 segundos que cubrió las repeticiones calientes, el proceso alcanzó **494 MiB de working set** y **1.138,9 MiB de memoria privada**; la memoria física disponible mínima observada fue **1,61 GiB**. Son máximos/mínimos observados por muestreo, no garantías de pico absoluto ni una medida atribuible solo a la app. Tras detener el proceso, el puerto 8503 quedó libre. No se midió concurrencia.

**Límites de interpretación:** las cachés persistentes ya estaban disponibles, las repeticiones reutilizaron el mismo proceso y no se cambió código entre corridas. La lectura anterior no se debe comparar como prueba de mejora con observaciones previas no controladas. Tampoco se obtuvo una medida fiable del tiempo acción-a-vista-lista en el navegador; el tiempo Python no incluye todo el render del cliente.

### Rectificación de disponibilidad de fuentes para Volúmenes Técnicos

La inspección inicial contó archivos solamente en la raíz `02-Agrupa Pozos` y dio cero; eso fue insuficiente y llevó a una conclusión equivocada. La captura del usuario mostró el árbol organizado por subcarpetas. Revisando el nivel que realmente consume la aplicación (`02-Agrupa Pozos\PRMS` y `02-Agrupa Pozos\SEC`), se encontraron **20 archivos `.xlsm` en cada marco**. El conteo recursivo de toda la carpeta fue 97 archivos Excel, incluidos históricos que la firma actual de la app no toma desde las subcarpetas de archivo.

`MAPEO_DATA_DIR` no estaba definido, por lo que la app ya usaba como raíz el checkout, padre de `02-Agrupa Pozos`; no era necesario cambiarlo para esta prueba local. Las firmas calculadas a partir de nombre, tamaño y fecha de las fuentes coinciden con los nombres de las cachés pandas existentes. Los snapshots Parquet también están disponibles en `.cache_mapa_inventario\duckdb_piloto\tecnicos\parquet`, junto con cachés de inventario/Pozos Tipo para esa configuración. El directorio de caché debe elegirse explícitamente en cada backend: el predeterminado `.cache_mapa_inventario` contiene los `.pkl` técnicos, mientras que el piloto DuckDB está bajo `.cache_mapa_inventario\duckdb_piloto`. La validación interna del snapshot sigue siendo necesaria al ejecutar la consulta.

**Corrección importante:** la inspección inicial no encontró las fuentes porque contó solo la raíz, pero estas sí estaban disponibles en las subcarpetas consumidas por la aplicación. La comparación de Volúmenes Técnicos se completó el 29/10 con los archivos locales y las cachés existentes, sin copiar datos al repositorio ni regenerar cachés. El backend pandas precarga SEC y PRMS, cuyos dataframes suman aproximadamente 2,18 GB de memoria profunda; por eso se supervisó la RAM durante la prueba. La aceptación funcional de las descargas PRMS/SCH_VM ya confirmada por el usuario no se repitió.

## Comparación de Volúmenes Técnicos en la interfaz: pandas vs. DuckDB — 29/10/2026

Se ejecutó una instancia de Streamlit por vez en `127.0.0.1:8503`, con una sola sesión y la misma versión local de fuentes. Pandas usó su caché persistente `.cache_mapa_inventario`; DuckDB usó el snapshot existente en `.cache_mapa_inventario\duckdb_piloto`. Son primeras entradas a la sección en procesos nuevos, pero **no** lecturas frías desde Excel ni desde la generación del snapshot. Se mantuvieron los datos y cachés locales.

El recorrido equivalente fue PRMS, UMR `054SCHA001`, `054SCHA009` y `054SCHA010`, horizonte FVU, unidades métricas y rango Ene-2026 a Dic-2076. En ambos backends el mapa mostró **869 pozos, 227 pads y 5 landings**. El resumen técnico coincidió: **299,79 Km³** de condensado, **4,80 Km³** de gasolina y **364.375,96 Mm³** de gas libre. La tabla de datos completos informó **195.054 registros disponibles**. Se activaron los perfiles mensual y diario en pandas; la interfaz avisó que Primaria no tenía valores positivos para ese contexto.

| Etapa medida por el diagnóstico Python | pandas | DuckDB | Diferencia observada |
|---|---:|---:|---:|
| Primera entrada a Volúmenes Técnicos | 13,56 s | 5,06 s | pandas: +8,50 s (2,68×) |
| Rerun al mostrar el perfil mensual — pandas | 2,59 s | No registrado en forma comparable | — |
| Rerun al cambiar a producción diaria — pandas | 2,23 s | No registrado en forma comparable | — |
| Datos completos: tabla y preparación de descargas TXT/XLSX | 109,402 s | 93,359 s | pandas: +16,043 s (+17,2 %) |
| Sección completa en ese rerun | 111,464 s | 95,028 s | pandas: +16,436 s (+17,3 %) |

La etapa **Datos completos** incluye preparar la tabla y los payloads TXT y XLSX de los botones de descarga; no es una medición aislada del render de la tabla ni del clic de descarga. En pandas, el diagnóstico también registró 1,434 s para filtros, 0,317 s para perfiles y 0,262 s para el resumen. Las etapas están anidadas en partes y no deben sumarse como independientes. Las mediciones son tiempo Python de la aplicación, no latencia completa acción-a-vista-lista del navegador.

Durante el muestreo de 120 segundos que cubrió el render de datos completos con pandas, se observaron máximos de **2.932,8 MiB de working set** y **3.622,5 MiB de memoria privada**, y un mínimo de **1,08 GiB de RAM libre**. En el recorrido DuckDB se habían registrado **1.821,3 MiB de working set**, **2.496,6 MiB de memoria privada** y un mínimo de **2,03 GiB libres**. Son máximos y mínimos observados, no garantías ni atribuciones exclusivas a la app; el estado del sistema y la duración de los muestreos no fueron idénticos. Después de guardar las mediciones, se detuvo el PID de pandas y se confirmó que el puerto 8503 quedó libre.

**Conclusión acotada:** en este recorrido local, DuckDB registró menos tiempo en la primera entrada y en la preparación de datos completos, además de menores valores de memoria observados. La salida agregada coincidió entre backends. La comparación tuvo una ejecución por backend, con cachés persistentes disponibles; no basta para atribuir una mejora universal ni justificar cambiar el backend predeterminado. No se ejecutó una prueba multiusuario: queda fuera del alcance acordado por no representar el uso esperado.

## Prueba aislada de actualización de fuentes y snapshot Parquet — 30/10/2026

Se probó el flujo de actualización con copias temporales independientes de las fuentes y cachés. En la copia del Excel `Plantilla_agrupa pozos MSC_AdCh_Q3_26_Cierre_PRMS.xlsm`, hoja `Salida_Inventario`, celda J4 (`Gas Libre`) para la UMR `054ACHA002`, se cambió el valor de `0` a `0,123456`. El hash del Excel original permaneció igual al registrado antes del ensayo; solo cambió el hash de la copia.

- La firma PRMS cambió de `ff8e664fee20d8d4ef1e355775bb6296` a `9d732d306f70dbaf69f705cfd151e582`.
- Con AppTest se abrió Volúmenes Técnicos usando pandas y la copia de fuentes. La carga leyó **1.727.405 filas × 20 columnas**, encontró el valor `0,123456` en la fila modificada y creó el `.pkl` correspondiente a la firma nueva (**219,4 MiB**). El `.pkl` de la firma anterior se conservó.
- Antes de publicar el Parquet nuevo, la consulta para la firma nueva fue rechazada por snapshot faltante; no se usó silenciosamente la versión anterior.
- Se ejecutó el constructor sobre el `.pkl` recién creado. El snapshot versionado resultante contiene **1.727.405 filas** y ocupa **26,69 MiB**.
- La consulta directa del snapshot para la UMR afectada devolvió filas de una sola clave UMR. Al comparar la fila del Excel editado, la versión anterior tenía `0` y la nueva `0,123456`: el incremento fue exactamente `0,123456`. La selección de esa UMR incluyó **58.646 filas técnicas**, no solo la celda cambiada.
- Las **8 pruebas** de `tests/test_tecnicos_parquet.py` pasaron.

El AppTest se limitó al marco PRMS para controlar el consumo de memoria; no se probó la precarga conjunta SEC+PRMS ni se recorrió la interfaz con DuckDB como backend. El constructor y la consulta del snapshot sí se probaron con el `.pkl` completo. Todo el ensayo usó copias temporales; no se modificaron las fuentes ni las cachés reales. La publicación automatizada y la retención productiva de snapshots siguen fuera de esta prueba.

## Ajuste de ancho mínimo del sidebar de Mapeo — 06/11/2026

Se corrigió la compresión de los controles del selector cuando el sidebar se estrechaba: el diseño usa dos columnas y los rótulos llegaban a partirse en espacios demasiado angostos.

- En `assets/app.css`, el sidebar expandido tiene ahora un ancho mínimo de `22rem` (352 px); el selector mantiene sus columnas y el sidebar puede seguir colapsándose.
- Se elevó el mínimo de `20rem` a `22rem` tras reportarse una deformación leve al probar el zoom del navegador al 50–60 %.
- `git diff --check` pasó y el endpoint local de Streamlit respondió `ok` en el puerto 8503. Falta confirmar visualmente el resultado con el zoom al 50–60 %.

## Gestión local de Inventario y separación de cachés — 10/11/2026

Se agregó una pantalla principal para cargar lotes históricos, revisar la promoción a ACTUAL y consultar la traza local. La promoción conserva los libros históricos, registra el mapeo, respalda ACTUAL e intenta recuperarlo ante fallos; no implica publicación oficial centralizada. Se separó el recorrido de Pozos Tipo ACTUAL de `HISTORICO` y se ajustó su firma para considerar los libros efectivamente recorridos. La detección normal sigue basada en metadatos; la promoción comprueba SHA-256 durante la revisión y publicación.

La coordinación de la app principal usa un bloqueo SQLite en la raíz de datos y requiere escritura; no protege cambios manuales ni scripts externos. El historial y los respaldos requieren sus propios permisos y copias de seguridad. Un respaldo de ACTUAL anterior no es automáticamente una versión histórica seleccionable ni hay reversión guiada para una promoción completada.

Pasaron 87 pruebas focalizadas con libros ficticios y, después de ajustar los mensajes de actualización, otras 16 pruebas focalizadas; se verificaron sintaxis y formato. El usuario probó una carga y promoción ficticias en su equipo; no se validaron integralmente los resultados de negocio ni se modificaron fuentes reales en las pruebas automatizadas. Detalle y decisiones pendientes: [Gestión de Inventario](../gestion_inventario_carga_y_promocion.md). El piloto Parquet/DuckDB permaneció fuera de esta etapa.
