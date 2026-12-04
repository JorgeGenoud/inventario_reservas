# language: es
@carga-maestros @frontend @ui-flujo
Característica: Carga de archivos maestros desde el panel de navegación
  Como usuario del sistema
  Quiero cargar archivos maestros seleccionando año, trimestre y tipo de maestro
  Para que el sistema procese la información y me notifique cuando termine

  Regla: El flujo de habilitación es secuencial y obligatorio
    - Primero se debe seleccionar Año (actual o anterior)
    - Luego se debe seleccionar Trimestre (Q1-Q4)
    - Luego se debe seleccionar Tipo de Maestro (6 opciones)
    - Solo entonces se abre el selector de archivo
    - Solo se permite 1 archivo a la vez
    - El envío muestra progreso de subida y luego de procesamiento
    - Al finalizar se notifica al usuario

  @flujo-completo @happy-path
  Escenario: Flujo completo de carga de un archivo maestro exitoso
    Dado que el usuario está en la aplicación
    Y el panel de navegación izquierda está visible
    Cuando el usuario cliquea la sección "Datos" en el panel de navegación
    Entonces se despliegan dos botones de selección de año
    Y el primer botón tiene como etiqueta el año actual (ej. "2026")
    Y el segundo botón tiene como etiqueta el año anterior (ej. "2025")
    Y los cuatro botones de trimestre (Q1, Q2, Q3, Q4) están deshabilitados
    Y los seis botones de tipo de maestro están ocultos o deshabilitados

    Cuando el usuario presiona el botón del año actual
    Entonces los cuatro botones de trimestre (Q1, Q2, Q3, Q4) se habilitan
    Y los botones de tipo de maestro permanecen deshabilitados

    Cuando el usuario presiona el botón "Q2"
    Entonces se despliegan seis botones de tipo de maestro con etiquetas:
      | Tipo de Maestro     |
      | Inventarios         |
      | Agrupa Pozos        |
      | RES-REC             |
      | Poligonos KMZ       |
      | PA                  |
      | Archivos_Pivot      |
    Y los botones de trimestre permanecen habilitados

    Cuando el usuario presiona el botón "Inventarios"
    Entonces se abre un popup con el componente de selección de archivo (browser)
    Y el popup permite seleccionar únicamente un archivo
    Y el botón "Enviar" del popup está deshabilitado hasta que se seleccione un archivo

    Cuando el usuario selecciona un archivo válido (ej. "inventario_Q2_2026.xlsx")
    Y el usuario presiona el botón "Enviar" en el popup
    Entonces el popup se cierra
    Y en la sección "Datos" se muestra un indicador de progreso de envío del archivo
    Y el indicador de progreso de envío avanza hasta 100%
    Y cuando termina el envío, el indicador de progreso de envío desaparece
    Y se muestra un indicador de progreso de procesamiento del archivo
    Y el indicador de progreso de procesamiento avanza según el estado del backend
    Y cuando termina el procesamiento, el indicador de progreso desaparece
    Y el usuario recibe una notificación de "Proceso completado exitosamente"

  @flujo-ano-anterior
  Escenario: Usuario selecciona el año anterior y continua el flujo
    Dado que el usuario cliqueó la sección "Datos"
    Cuando el usuario presiona el botón del año anterior (ej. "2025")
    Entonces los botones de trimestre (Q1-Q4) se habilitan
    Y el flujo continúa igual que con el año actual

  @validacion-un-solo-archivo
  Escenario: El selector de archivo solo permite un archivo a la vez
    Dado que el usuario llegó al popup de selección de archivo para "Agrupa Pozos"
    Cuando el usuario intenta seleccionar múltiples archivos
    Entonces el sistema solo acepta el último archivo seleccionado
    Y el nombre del archivo mostrado corresponde al único archivo seleccionado

  @validacion-envio-sin-archivo
  Escenario: Botón enviar deshabilitado sin archivo seleccionado
    Dado que el popup de selección de archivo está abierto
    Y no se ha seleccionado ningún archivo
    Entonces el botón "Enviar" está deshabilitado
    Cuando el usuario selecciona un archivo
    Entonces el botón "Enviar" se habilita

  @progreso-dos-etapas
  Escenario: Indicadores de progreso diferenciados para envío y procesamiento
    Dado que el usuario presionó "Enviar" con un archivo válido
    Cuando el archivo se está subiendo al servidor
    Entonces se muestra indicador: "Subiendo archivo... XX%"
    Y NO se muestra indicador de procesamiento
    Cuando la subida completó (HTTP 200/202)
    Entonces el indicador de subida desaparece
    Y se muestra indicador: "Procesando archivo... XX%"
    Y el progreso refleja etapas: Validando → Parseando → Enriqueciendo → Persistiendo → Completado

  @notificacion-final
  Escenario: Notificación al terminar el procesamiento
    Dado que el procesamiento del archivo terminó en el backend
    Cuando el frontend recibe la respuesta final (WebSocket / SSE / Polling)
    Entonces se muestra una notificación toast/banner: "Proceso completado: inventario_Q2_2026.xlsx (1,234 pozos procesados)"
    Y la notificación incluye: nombre del archivo, tipo de maestro, año, trimestre, cantidad de registros
    Y la notificación tiene acción "Ver detalles" que navega al detalle del lote creado

  @cambio-de-ano-resetea-flujo
  Escenario: Cambiar de año después de haber seleccionado trimestre resetea la selección
    Dado que el usuario seleccionó año "2026" y trimestre "Q3"
    Y se están mostrando los 6 botones de tipo de maestro
    Cuando el usuario cambia al botón de año "2025"
    Entonces la selección de trimestre se limpia (Q3 deseleccionado)
    Y los botones de tipo de maestro se ocultan/deshabilitan
    Y los botones de trimestre vuelven a estado habilitado pero sin selección

  @cambio-de-trimestre-resetea-maestro
  Escenario: Cambiar de trimestre después de haber seleccionado maestro resetea la selección
    Dado que el usuario seleccionó año "2026", trimestre "Q2" y maestro "Inventarios"
    Y el popup de archivo está abierto o cerrándose
    Cuando el usuario cambia al botón de trimestre "Q4"
    Entonces la selección de maestro se limpia ("Inventarios" deseleccionado)
    Y el popup de archivo se cierra si estaba abierto
    Y los botones de maestro permanecen visibles pero sin selección

  @estados-visuales-botones
  Escenario: Estados visuales claros para botones habilitados/deshabilitados/seleccionados
    Dado que el usuario está en la sección "Datos"
    Cuando un botón está deshabilitado (ej. Q1 antes de elegir año)
    Entonces el botón tiene estilo "disabled" (opacidad reducida, cursor not-allowed)
    Y no responde a clics
    Cuando un botón está habilitado pero no seleccionado
    Entonces el botón tiene estilo "default" (clickeable, sin resaltar)
    Cuando un botón está seleccionado (ej. año "2026" clickeado)
    Entonces el botón tiene estilo "active/selected" (resaltado, color primario)
    Y permanece seleccionado hasta que el usuario elija otro o resetee el flujo