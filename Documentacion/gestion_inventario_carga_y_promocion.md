# Gestión de Inventario: carga, histórico y promoción a ACTUAL

**Corte:** 10/11/2026. **Estado:** implementación local en la rama `feature/356084-ingesta-excel-etl`; pendiente de revisión y aceptación para producción.

Esta guía complementa el [relevamiento original de Excel](analisis_manejo_archivos_excel.md), que describe la aplicación antes del cargador, y la [presentación interactiva](guia_interactiva_flujo_excel.html). No supone que las tareas de Azure estén terminadas ni que sus criterios de aceptación hayan sido satisfechos.

## 1. La idea en una página

| Concepto | Qué significa en esta implementación |
|---|---|
| **ACTUAL** | Los Excel que la app lee directamente de `01-Inventarios`. No es, por sí solo, una marca de aprobación corporativa. |
| **Histórico** | Una carpeta `01-Inventarios\HISTORICO\<año>\<versión>` con libros de un período, seleccionable para consulta. |
| **Cargar** | Guardar un lote de Excel en una **nueva** carpeta histórica; no cambia ACTUAL ni ejecuta el procesamiento de Inventario. |
| **Promover** | Revisar un mapeo y copiar libros del histórico a ACTUAL, decidiendo qué actuales conservar o retirar. |
| **Respaldo** | Copia del conjunto ACTUAL anterior, guardada aparte para recuperación; no aparece automáticamente como histórico seleccionable. |
| **Caché** | Datos derivados para acelerar consultas, por ejemplo un `.pkl`; no es el Excel original ni la aprobación de una versión. |

```mermaid
flowchart LR
    U[Usuario declara período y lote] --> V[Validación estructural]
    V -->|Aceptado| H[Histórico nuevo: Excel originales]
    V -->|Rechazado| E[Mensaje y registro según etapa]
    H --> S[Seleccionar histórico para consulta]
    H --> M[Revisar mapeo para ACTUAL]
    M --> B[Respaldar ACTUAL anterior]
    B --> P[Copiar / conservar / retirar según revisión]
    P --> A[ACTUAL nuevo]
    A --> L[Volver al tablero: leer o reutilizar caché válida]
    P --> R[Registrar promoción]
```

La carga y la promoción son acciones separadas. Un histórico reciente **no se convierte en ACTUAL automáticamente**.

## 2. Cargar una versión histórica

Desde **Gestionar cargas de Inventario → Cargar versión**, se indica usuario declarado, año y nombre de versión, se selecciona uno o varios `.xlsx` o `.xlsm` y se confirma que el lote corresponde al conjunto completo del período.

El cargador valida nombres, extensión y tipo real del libro, la hoja `Inventario-Crono` y las columnas básicas de identificación y coordenadas en la segunda fila. Rechaza nombres repetidos sin distinguir mayúsculas y archivos con igual contenido **dentro del lote**, así como una carpeta de versión ya existente. Los nombres y bytes originales se conservan; no se copian automáticamente archivos de otro período.

**Límites:** la persona declara que el lote está completo; la app no demuestra que estén todas las áreas ni valida cada fila o regla de negocio. La validación no equivale a procesar el inventario. Algunas validaciones iniciales, como usuario vacío o confirmación ausente, se informan antes de crear un registro de intento. Una carga incompleta marcada queda oculta en el selector y requiere revisión.

Para consultar esa versión, se selecciona en **Versiones de datos → Inventario → HISTORICO** y se vuelve al tablero. El lector prepara los datos o reutiliza una caché válida; no es necesario presionar **Actualizar Inventario** por el solo hecho de haber creado la versión.

## 3. Convertir una versión en ACTUAL

Desde **Gestionar cargas de Inventario → Convertir en ACTUAL**:

1. Elegir año y versión histórica.
2. Para **cada** libro histórico, elegir un libro actual que reemplazar o indicar que se agregará. Cada actual puede reemplazarse como máximo una vez.
3. Decidir qué actuales no reemplazados se conservan; los demás se retiran de ACTUAL. Conservarlos puede mezclar períodos.
4. Declarar el usuario, revisar la tabla y confirmar la operación.
5. Se guardan y verifican los respaldos, se publican las copias con **sus nombres históricos** y se registra el resultado. Los originales históricos no cambian.

Por ejemplo, si `inventario_nuevo.xlsx` reemplaza `inventario_anterior.xlsx`, el archivo publicado se llama `inventario_nuevo.xlsx`: el mapeo indica qué archivo se retira, **no renombra la copia con el nombre anterior**. Ese nombre afecta al cruce con HUB/AdR.

La promoción verifica huellas SHA-256 de las carpetas revisadas para rechazar cambios entre revisión y ejecución; vuelve a validar los libros históricos. Comprueba el resultado publicado y que la firma de caché cambie cuando el contenido final es diferente. Si hay una falla, intenta restaurar el respaldo. Ante una interrupción puede quedar un marcador que bloquea lecturas hasta intentar **Restaurar el ACTUAL anterior** o revisar manualmente el caso. Si los archivos o el respaldo cambiaron por fuera, la restauración puede detenerse para revisión.

**No es una transacción atómica nativa de varios archivos.** El bloqueo SQLite coordina las lecturas y promociones de la aplicación principal que comparten la raíz; no controla ediciones manuales, scripts auxiliares ni otras aplicaciones. No editar las carpetas durante la operación. La raíz de datos debe permitir escritura en `.mapeo_ingesta`.

### ¿Dónde quedó el ACTUAL anterior?

La copia está en `.mapeo_ingesta\respaldos\<identificador>` y su ubicación figura en el historial de promociones. La restauración guiada está orientada a una **promoción interrumpida**: no hay todavía un botón general para revertir una promoción ya completada.

El selector histórico solo enumera carpetas históricas válidas, no los respaldos. Si el ACTUAL previo ya provenía de una versión histórica que permanece allí, esa versión sigue consultable; si se colocó manualmente, puede no existir un histórico con año y nombre. **Pendiente:** acordar cómo identificar, nombrar y consultar el ACTUAL anterior, cómo tratar conjuntos mixtos y cómo restaurar o publicar versiones anteriores sin inventar su período.

## 4. HUB/AdR: por qué importa el nombre

El pivot `00-Archivos_Pivot\01_Hub y AdR.xlsx`, hoja `AREAS`, se cruza con el inventario por **nombre de archivo de origen + UMR ID**, luego de normalizar las claves. Si falta un par, la fila de Inventario puede seguir existiendo, pero quedan sin dato los atributos del pivot: AdR, Área, HUB, Tipo de Área y Tipo de Inventario. Esto puede dejar filtros, agrupaciones o resultados dependientes incompletos.

La revisión de promoción advierte cuando el nombre histórico no figura en las claves válidas del pivot. Es un **aviso**, no un bloqueo ni una validación de todos los pares UMR. Que el nombre exista tampoco demuestra que todos sus UMR coincidan. Antes de promover datos reales, revisar ambos componentes y las reglas de negocio con el responsable; no renombrar libros ni modificar el pivot sin esa validación.

En la prueba local, `inventario_historico.xlsx` era ficticio y no se esperaba que su nombre estuviera en el pivot. La captura mostró un pozo en el mapa y filtros HUB/AdR sin opciones; es compatible con el cruce sin correspondencia, no una prueba completa de resultados de negocio.

## 5. Qué ocurre con «Actualizar» y las cachés

| Acción | Efecto |
|---|---|
| Guardar histórico | Conserva libros; no cambia ACTUAL ni calcula la tabla. |
| Seleccionar histórico y volver al tablero | Lee los libros o reutiliza una caché válida para esa fuente. También pueden generarse `.pkl` propios del histórico. |
| Promover y volver al tablero | Si el refresco de sesión finaliza correctamente, la sesión vuelve a ACTUAL y carga o reutiliza los datos correspondientes. No es necesario presionar **Actualizar Inventario**. Si falla el refresco, la interfaz lo advierte. |
| Presionar **Actualizar Inventario** | Fuerza la recarga de la fuente seleccionada e invalida cachés relacionadas; no mueve Excel ni convierte una versión en ACTUAL. |
| Otra sesión abierta | Puede mostrar datos anteriores hasta su próxima interacción; entonces comprueba la firma y recarga si detecta cambios. |

Las firmas normales de fuente usan ruta, nombre, tamaño y fecha de modificación, no un hash completo del contenido; un reemplazo externo que conserve esos metadatos puede escapar a la detección. SHA-256 de la revisión de promoción tiene otra finalidad. Pozos Tipo ACTUAL excluye `HISTORICO` del recorrido; una versión histórica seleccionada usa sus propios libros y firma. No se modifican Agrupa Pozos, RES-REC, los pivots ni los snapshots del piloto Parquet/DuckDB.

## 6. Registro y evidencia

La traza local usa `.mapeo_ingesta\historial_inventario.sqlite3`, separada de las cachés. Registra cargas y promociones, identificadores, usuario **declarado**, fecha UTC, destino, estado, detalle y, según operación y etapa, nombres, tamaños, huellas, mapeo y respaldo. No verifica identidad ni sustituye controles de acceso, auditoría corporativa, retención o copias de seguridad.

**Comprobaciones realizadas:** 87 pruebas focalizadas con archivos ficticios pasaron para carga, promoción, rollback, recuperación, cachés y selección; luego pasaron 16 pruebas focalizadas tras aclarar los mensajes sobre actualización. Compilación y `git diff --check` pasaron; Git informó una advertencia de fin de línea en `app.py`. El usuario probó localmente una carga y promoción ficticias `2099/Q4-2099`, observó el mensaje de éxito y un pozo en el mapa. Esa observación no valida todos los casos ni resultados de negocio; los últimos mensajes de ayuda requieren comprobación visual en una próxima operación. No se modificaron fuentes reales durante las pruebas automatizadas.

## 7. Decisiones y validaciones pendientes

- Definir reglas de completitud, validación por fila, duplicados entre lotes y reporte de rechazos; hoy la validación es básica.
- Acordar cómo presentar el ACTUAL anterior como histórico, asignar período, manejar mezclas y permitir reversión de promociones completadas.
- Validar con ejemplos representativos los cruces nombre + UMR, filtros, Pozos Tipo, cifras y descargas.
- Definir identidad autenticada, permisos, aprobación, acceso a la traza, respaldos, restauración probada y política de conservación.
- Acordar impacto y compatibilidad temporal con Agrupa Pozos, RES-REC, pivots y otras fuentes, que no se actualizan por esta promoción.
- Resolver alojamiento, permisos, concurrencia real y operación en el entorno de destino; no dar por aceptada la solución productiva.
- Revisar con el equipo el alcance original de [PBI 356084](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356084) y la relación con [PBI 356088](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356088); esta implementación local no equivale a una ingesta centralizada.

## 8. Referencias de implementación

- [Interfaz de gestión](../src/ui/sections/inventory_management.py), [interfaz de carga](../src/ui/sections/inventory_upload.py).
- [Carga y validación](../src/loaders/inventory_upload.py), [promoción y recuperación](../src/loaders/inventory_promotion.py).
- [Selección de versiones](../src/loaders/source_versions.py), [firmas](../src/cache/source_signatures.py), [lector de Inventario](../src/loaders/inventario_loader.py).
- [Instrucciones y limitaciones operativas](../README.md#carga-de-una-versión-histórica-de-inventario).
