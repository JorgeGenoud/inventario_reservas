# Recomendación: piloto Parquet + DuckDB para Volúmenes Técnicos

**Fecha original:** 28/10/2026

**Actualización:** 29/10/2026

**Iniciativa:** PBI 356097 — Optimizar mapas, perfiles y visualizaciones analíticas

**Trabajo relacionado:** [Task 356099 — Optimizar consultas y preparación de datos](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356099)

**Evidencia detallada:** [Bitácora de mejoras técnicas](./bitacora-mejoras-tecnicas-357083.md)

## Recomendación ejecutiva

**Continuar el piloto Parquet + DuckDB en forma controlada y reversible para Volúmenes Técnicos, sin convertirlo todavía en el backend predeterminado ni retirar la ruta pandas/`.pkl`.**

La prueba de interfaz de una sesión completada el 29/10 observó que DuckDB tardó menos que pandas en la primera entrada a Volúmenes Técnicos (5,06 s frente a 13,56 s) y en el rerun que preparó la tabla completa y los payloads de descarga (95,028 s para la sección frente a 111,464 s). También se observaron menores working set y memoria privada con DuckDB. Los resultados agregados coincidieron, y el usuario ya había confirmado la conformidad de las descargas PRMS/SCH_VM. Esta es una comparación local de una ejecución por backend, con cachés persistentes disponibles; no es una prueba fría ni evidencia suficiente para cambiar el backend predeterminado o afirmar una mejora general. La recomendación sigue siendo mantener el piloto reversible y pandas/`.pkl` como camino predeterminado.

## Evidencia que respalda la recomendación

| Aspecto | Resultado observado | Alcance de la evidencia |
|---|---|---|
| Tamaño de snapshots | Los Parquet ZSTD ocuparon entre 19,6 y 26,94 MiB para bases cuyos `.pkl` ocupan entre 218 y 219,4 MiB: reducción aproximada de 87,7–91 %. | Tamaño en disco; no equivale por sí solo al ahorro de RAM de la aplicación. |
| Equivalencia de datos | SEC–ADCH_VM, PRMS–ADCH_VM y PRMS–SCH_VM coincidieron exactamente en los 38 campos canónicos comparados, incluidos orden y posiciones nulas. Cada patrón se repitió tres veces en la comparación registrada. | Consultas y preparación canónica; no cubre todos los datos ni todos los posibles filtros. |
| Selectividad de SCH_VM | PRMS–SCH_VM devolvió 195.054 filas de una base de 1.727.405 (11,2917 %). | Escenario real con tres UMR. |
| Tiempo de consulta | Para PRMS–SCH_VM, la mediana de DuckDB más preparación canónica fue 0,7476 s con snapshot disponible, frente a 0,5471 s de pandas con la base ya residente. En cambio, la lectura caliente del `.pkl` más filtro y preparación pandas fue aproximadamente 1,658 s. | La conexión DuckDB ya estaba abierta. La comparación no incluye creación del snapshot ni representa un arranque frío de máquina. |
| Memoria en procesos aislados | En PRMS–ADCH_VM, el pico registrado fue 286,6 MiB para consulta DuckDB más preparación y 744,9 MiB para la ruta pandas; la carga del `.pkl` y construcción del snapshot llegó a 765,0 MiB. | Ensayo aislado; no es el RSS del proceso Streamlit ni incluye concurrencia. |
| Interfaz y aceptación funcional | En la interfaz piloto PRMS/SCH_VM se probaron resumen, perfiles mensual y diario, filtros, horizontes FVU/FC, tabla y descargas. La tabla completa mostró 195.054 registros; el escenario filtrado, 24. El usuario confirmó que las descargas coinciden con los valores esperados. | Aceptación funcional del escenario probado, no de todo el universo de datos. |
| Memoria en la interfaz | Durante el render de la tabla completa se observó una lectura puntual de 691 MiB libres; unos 15 s después había 1.995 MiB libres y la vista seguía estable. | Muestras puntuales, no captura continua del máximo ni garantía para otra carga o concurrencia. |
| Primera entrada a Volúmenes Técnicos en una sesión | En el recorrido PRMS/FVU con tres UMR, pandas registró 13,56 s y DuckDB 5,06 s. | Una ejecución por backend, con cachés persistentes disponibles; no es lectura fría desde Excel. |
| Datos completos en la interfaz | Para 195.054 registros, pandas registró 109,402 s en la etapa de tabla y preparación de payloads TXT/XLSX, y 111,464 s para la sección; DuckDB registró 93,359 s y 95,028 s, respectivamente. | En este recorrido DuckDB fue 17,2 % más rápido en la etapa de datos completos y 17,3 % en la sección; una ejecución por backend. La etapa incluye la preparación de descargas, no solo el render o el clic. |
| Recursos del proceso en la interfaz | En el muestreo pandas: máximo 2.932,8 MiB de working set y 3.622,5 MiB de memoria privada, con mínimo de 1,08 GiB libres. En DuckDB: 1.821,3 MiB, 2.496,6 MiB y mínimo de 2,03 GiB libres. | Máximos/mínimos observados; los muestreos y el estado del sistema no fueron idénticos, así que no prueban por sí solos ahorro atribuible al backend. |

## Límites y riesgos pendientes

1. **La comparación de interfaz es indicativa, no concluyente.** Se midió una ejecución por backend con cachés persistentes; faltan repeticiones equivalentes para estimar variabilidad. No representa lectura fría ni el servidor destino.
2. **La ventaja depende del estado de carga.** DuckDB resulta favorable frente a leer el `.pkl` para una selección con snapshot listo; pandas gana cuando el dataframe ya está residente. No se debe anunciar una mejora universal de velocidad.
3. **La ruta de punta a punta también materializa resultados en pandas.** La consulta de SCH_VM devolvió 195.054 filas y 83,8 MiB de memoria profunda antes de las copias y visualizaciones posteriores. El beneficio de no cargar la base completa no elimina el costo de renderizar un resultado grande.
4. **Hay un costo de preparación y operación por versión.** Los snapshots deben generarse, validarse, invalidarse y conservarse de manera coherente con las fuentes. Su generación no debe ocurrir en cada rerun interactivo.
5. **No se evaluó operación productiva.** La prueba local no define una estrategia operativa para publicación/retención de snapshots. Las pruebas multiusuario quedan fuera del alcance acordado porque no representan el uso esperado.

## Decisión propuesta

- **Sí:** mantener DuckDB como backend opcional del piloto, seleccionado explícitamente mediante `MAPEO_TECNICOS_BACKEND=duckdb`, en un entorno controlado y con snapshots validados existentes.
- **Sí:** conservar Excel como fuente de negocio y mantener pandas/`.pkl` como camino predeterminado y fallback.
- **No por ahora:** cambiar el backend predeterminado, retirar `.pkl`, automatizar una migración productiva o presentar DuckDB como solución de rendimiento ya demostrada para toda la aplicación.
- **No:** regenerar snapshots dentro de cada interacción de usuario; la actualización del snapshot debe seguir siendo un proceso separado por versión de fuentes.

## Próximos pasos y condición para reconsiderar la adopción

1. Mantener registrada la aceptación funcional de PRMS/SCH_VM y no repetir las descargas ni comparaciones de equivalencia ya cubiertas.
2. La comparación inicial de interfaz está registrada en la bitácora. Si se necesita más evidencia antes de reconsiderar el backend, repetir en el mismo equipo, con la misma versión de fuentes, patrón de filtros y snapshots ya existentes. Separar explícitamente:
   - proceso Streamlit recién iniciado con cachés persistentes/snapshot disponibles;
   - primera entrada a Volúmenes Técnicos;
   - recargas calientes posteriores en la misma sesión.
3. Medir al menos tres repeticiones por escenario y registrar mediana, tiempo de cada etapa, working set/RSS pico del proceso y memoria física libre. No borrar cachés compartidas ni intentar vaciar a la fuerza la caché del sistema operativo; describir con precisión qué se considera “frío”.
4. Acordar antes de medir el margen de memoria y la tolerancia de tiempo aceptables en el equipo destino. No inferir aceptación de producción a partir de una prueba de una sola sesión. No planificar pruebas multiusuario para este caso de uso.
5. Reconsiderar el cambio de backend solo cuando la salida funcional siga siendo exacta y la medición de la aplicación completa demuestre una mejora útil sin exceder esos límites. Hasta entonces, mantener el piloto reversible.

La medición de línea de base fría/caliente de Mapeo asignada a 356098 permanece separada. Esta recomendación no la reemplaza ni presenta sus resultados como mediciones del piloto DuckDB.

## Estado de 356099

La validación de interfaz, la conformidad de las descargas PRMS/SCH_VM, una comparación inicial de rendimiento y la prueba aislada de actualización PRMS están documentadas. En esta última se verificó el cambio de firma, la creación del `.pkl` nuevo desde Excel, la generación manual del Parquet y la consulta del valor actualizado; no se automatizó la publicación. La adopción general no se recomienda todavía: el backend DuckDB sigue como piloto opcional y pandas continúa predeterminado. Antes de cerrar 356099, revisar el alcance y las horas restantes en Azure Boards; no cambiar el estado ni el esfuerzo de la task sin esa decisión.
