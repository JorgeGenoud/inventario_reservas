# Jerarquía de la épica 356065

**Consulta de Azure Boards:** jerarquía base consultada el 20/10/2026; PBI 357083 y sus Tasks consultados el 22/10/2026. Los estados y horas son instantáneas de esas fechas.

## Épica

### [356065 — Revamping App Reservas](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356065)

- **Tipo/estado:** Epic — `In Progress`; razón `Implementation started`.
- **Columna Kanban:** `Stand by`.
- **Objetivo:** evolucionar la app actual, hoy ejecutada desde una PC, hacia una solución centralizada, accesible, persistente y mantenible, conservando capacidades de análisis y habilitando escenarios preliminares controlados.
- **Dato a confirmar:** la columna Kanban aparece como `Stand by` mientras que `System.State` es `In Progress`.

## Features, PBIs y Tasks
### Feature [356066 — Centralización y despliegue productivo de App Reservas](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356066)

- **Estado:** `New`.
- **Alcance:** eliminar dependencia de una PC personal y disponer de solución accesible a usuarios autorizados. Plataforma de hosting aún pendiente.

#### PBI [356067 — Relevar la solución actual y sus dependencias](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356067) — `In Progress`

Documentar componentes, configuración, librerías, fuentes y secuencia de ejecución; identificar adecuaciones para operar fuera del equipo local.

- **Aceptación resumida:** el relevamiento identifica componentes, dependencias, secuencia de ejecución, fuentes y puntos a adecuar para salir del entorno local.
- [356068 — Inventariar módulos, librerías y configuraciones](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356068) — `To Do`, 8 h restantes.
- [356069 — Documentar secuencia de ejecución y dependencias locales](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356069) — `To Do`, 8 h restantes.
- [356070 — Validar el relevamiento técnico con la versión vigente](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356070) — `To Do`, 6 h restantes.

#### PBI [357083 — Evaluar mejoras técnicas y alternativas para la operación centralizada](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/357083) — `New`

**Esfuerzo:** 28 h.

Analizar la solución Python vigente para identificar mejoras y adecuaciones necesarias antes de operar fuera del equipo local. El relevamiento cubre calidad técnica, mantenibilidad, versiones y dependencias, comportamiento funcional y rendimiento; además, evalúa la operación on-premise tomando como referencia el servidor donde corre actualmente y las alternativas de caché/persistencia, incluida SQL corporativa.

El alcance es diagnóstico y recomendación: no incluye modificar o refactorizar la aplicación, desplegarla, migrar datos ni definir el modelo de datos (cubierto por otro PBI). Se deben explicitar supuestos, riesgos, decisiones pendientes y validaciones necesarias con infraestructura y responsables de la base.

- **Aceptación resumida:** quedan documentados y priorizados los hallazgos de calidad técnica y rendimiento, junto con una evaluación de viabilidad para la operación on-premise y la estrategia de caché/persistencia. Se explicitan supuestos, riesgos, decisiones pendientes y validaciones necesarias; no se modifica código, no se despliega la aplicación, no se migran datos ni se define el modelo de datos.
- [357087 — Analizar calidad técnica, mantenibilidad y rendimiento de la aplicación](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/357087) — `To Do`, 12 h restantes.
- [357089 — Evaluar operación on-premise, acceso a datos y estrategia de caché/persistencia](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/357089) — `To Do`, 16 h restantes.

#### PBI [356071 — Preparar el entorno centralizado de ejecución](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356071) — `New`

Preparar un entorno autorizado y centralizado, independiente de los recursos exclusivos de la PC del usuario.

- **Aceptación resumida:** la app inicia en el entorno central, sus dependencias están declaradas y no depende de recursos alojados solamente en la PC del usuario.
- [356072 — Definir configuración reproducible del entorno](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356072) — `To Do`, 12 h restantes.
- [356073 — Desplegar una instancia técnica de la aplicación](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356073) — `To Do`, 16 h restantes.
- [356074 — Ejecutar pruebas de disponibilidad y reinicio](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356074) — `To Do`, 8 h restantes.

#### PBI [356075 — Publicar una versión accesible para usuarios autorizados](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356075) — `New`

Publicar con dirección estable y control de acceso, disponible sin que la PC original esté encendida.

- **Aceptación resumida:** el usuario autorizado entra por una dirección estable, el no autorizado no accede y el servicio no depende de la PC original.
- [356076 — Configurar publicación y parámetros de acceso](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356076) — `To Do`, 12 h restantes.
- [356077 — Validar acceso desde la red corporativa](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356077) — `To Do`, 8 h restantes.
- [356078 — Documentar operación, reinicio y recuperación](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356078) — `To Do`, 8 h restantes.

### Feature [356079 — Ingesta centralizada y persistencia de inventarios de Reservas](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356079)

- **Estado:** `New`.
- **Alcance:** recibir, validar, procesar y persistir Excel actuales e históricos. Quedan por definir repositorio, motor de datos y reglas completas de homologación.

#### PBI [356080 — Definir el modelo de datos para inventarios y catálogos](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356080) — `New`

Modelar inventarios, pozos, áreas, categorías, Pozos Tipo, perfiles e identificadores, conservando trazabilidad de origen.

- **Aceptación resumida:** el modelo representa los datos requeridos, conserva origen y distingue vigente, histórico y preliminar.
- [356081 — Analizar estructuras representativas de archivos Excel](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356081) — `To Do`, 12 h restantes.
- [356082 — Diseñar entidades, relaciones y reglas de identificación](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356082) — `To Do`, 16 h restantes.
- [356083 — Validar el modelo con casos actuales e históricos](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356083) — `To Do`, 8 h restantes.

#### PBI [356084 — Implementar la carga y validación de archivos Excel](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356084) — `New`

Validar estructura, campos requeridos y consistencia antes de persistir.

- **Aceptación resumida:** una carga válida se procesa con trazabilidad; una inválida se rechaza sin alterar datos existentes y reporta sus validaciones.
- [356085 — Implementar lectura y normalización de archivos](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356085) — `To Do`, 16 h restantes.
- [356086 — Implementar validaciones y reporte de errores](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356086) — `To Do`, 12 h restantes.
- [356087 — Probar cargas válidas, inválidas y repetidas](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356087) — `To Do`, 12 h restantes.

#### PBI [356088 — Gestionar vigencia e histórico de inventarios](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356088) — `New`

Versionar inventarios por cierre e identificar la versión oficial vigente sin eliminar el histórico.

- **Aceptación resumida:** cada carga tiene período y origen; se identifica la versión oficial, se preservan anteriores y se recuperan consultas históricas.
- [356089 — Implementar versionado por período y fuente](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356089) — `To Do`, 12 h restantes.
- [356090 — Implementar marca de versión oficial vigente](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356090) — `To Do`, 8 h restantes.
- [356091 — Validar recuperación de inventarios históricos](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356091) — `To Do`, 8 h restantes.

### Feature [356092 — Visualización consolidada y consulta de información de Reservas](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356092)

- **Estado:** `New`.
- **Alcance:** preservar visualizaciones, filtros, comparaciones, pozos tipo, perfiles, volúmenes técnicos, mapas y exportaciones. La prioridad de vistas sigue pendiente.

#### PBI [356093 — Restituir las consultas y filtros actuales sobre datos centralizados](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356093) — `New`

Adaptar las vistas y filtros existentes a datos centralizados sin eliminar capacidades.

- **Aceptación resumida:** filtros y consultas priorizados reproducen resultados esperados con datos centralizados y navegación por áreas/períodos sin acceso a archivos locales.
- [356094 — Inventariar vistas, filtros y métricas vigentes](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356094) — `To Do`, 8 h restantes.
- [356095 — Adaptar consultas al repositorio centralizado](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356095) — `To Do`, 16 h restantes.
- [356096 — Comparar resultados contra casos de referencia](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356096) — `To Do`, 12 h restantes.

#### PBI [356097 — Optimizar mapas, perfiles y visualizaciones analíticas](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356097) — `New`

Mejorar respuesta de mapas, perfiles y volúmenes sin alterar la interpretación funcional.

- **Aceptación resumida:** las vistas priorizadas representan datos, categorías y escalas correctamente y funcionan con conjuntos de distintas áreas.
- [356098 — Perfilar tiempos de carga de visualizaciones](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356098) — `To Do`, 8 h restantes.
- [356099 — Optimizar consultas y preparación de datos](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356099) — `To Do`, 16 h restantes.
- [356100 — Validar mapas, perfiles y gráficos con usuarios](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356100) — `To Do`, 12 h restantes.

#### PBI [356101 — Exportar información consolidada y reportes](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356101) — `New`

Exportar selecciones filtradas con trazabilidad de período y fuente.

- **Aceptación resumida:** exportación identificable y completa; período/origen se conservan y los valores coinciden con la vista.
- [356102 — Definir datasets y formatos de exportación](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356102) — `To Do`, 6 h restantes.
- [356103 — Implementar exportación según filtros activos](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356103) — `To Do`, 12 h restantes.
- [356104 — Validar integridad de archivos exportados](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356104) — `To Do`, 8 h restantes.
### Feature [356105 — Gestión y comparación de escenarios preliminares](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356105)

- **Estado:** `New`.
- **Alcance:** cargar y comparar datos preliminares sin alterar ni confundir la versión oficial. La versión oficial debe seguir siendo la predeterminada; quedan por definir persistencia, vigencia, permisos y aprobación.

#### PBI [356106 — Cargar escenarios preliminares sin alterar el inventario oficial](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356106) — `New`

Permitir carga autorizada, validación y consulta separada de una versión preliminar. No debe reemplazar datos oficiales.

- **Aceptación resumida:** la carga queda marcada como preliminar, se consulta separadamente y no sustituye la versión oficial por defecto.
- [356107 — Extender el modelo para escenarios preliminares](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356107) — `To Do`, 8 h restantes.
- [356108 — Implementar carga aislada de escenarios](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356108) — `To Do`, 12 h restantes.
- [356109 — Probar separación entre preliminar y oficial](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356109) — `To Do`, 8 h restantes.

#### PBI [356110 — Comparar visualmente un escenario contra la versión oficial](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356110) — `New`

Seleccionar un escenario y contrastarlo visualmente con la versión oficial, distinguiendo claramente cada origen.

- **Aceptación resumida:** se puede seleccionar y comparar sin modificar ninguna versión; la procedencia de la información se distingue sin ambigüedad.
- [356111 — Diseñar interacción de selección y comparación](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356111) — `To Do`, 8 h restantes.
- [356112 — Implementar superposición y filtros por versión](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356112) — `To Do`, 16 h restantes.
- [356113 — Validar comparación con escenarios representativos](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356113) — `To Do`, 12 h restantes.

#### PBI [356114 — Administrar el ciclo de vida de escenarios preliminares](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356114) — `New`

Identificar origen, conservar o retirar escenarios y exigir una acción explícita y trazable para cambiar su condición.

- **Aceptación resumida:** cada escenario tiene identificación y origen; se puede retirar sin afectar datos oficiales; los cambios de condición son explícitos y trazables.
- [356115 — Definir estados y metadatos del escenario](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356115) — `To Do`, 6 h restantes.
- [356116 — Implementar retiro y conservación controlada](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356116) — `To Do`, 8 h restantes.
- [356117 — Registrar trazabilidad de cambios de condición](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356117) — `To Do`, 8 h restantes.

### Feature [356118 — Gobierno de acceso y evolución colaborativa de la aplicación](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356118)

- **Estado:** `New`.
- **Alcance:** controles de acceso, trazabilidad y trabajo colaborativo. Quedan pendientes la identidad corporativa, matriz de roles y responsables de aprobación.

#### PBI [356119 — Implementar autenticación y autorización por roles](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356119) — `New`

Identificar usuarios y restringir consulta, carga, administración y operación según permisos.

- **Aceptación resumida:** todo acceso requiere identificación; cada acción restringida se limita al rol autorizado y se prueba con usuarios representativos.
- [356120 — Definir matriz funcional de roles y permisos](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356120) — `To Do`, 8 h restantes.
- [356121 — Integrar autenticación en la aplicación](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356121) — `To Do`, 16 h restantes.
- [356122 — Implementar y probar controles de autorización](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356122) — `To Do`, 12 h restantes.

#### PBI [356123 — Establecer repositorio y flujo controlado de cambios](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356123) — `New`

Organizar código con ramas y revisión antes de promover cambios a producción.

- **Aceptación resumida:** cambios aislados, revisables e integrables con historial y trazabilidad.
- [356124 — Estructurar repositorio y estrategia de ramas](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356124) — `To Do`, 8 h restantes.
- [356125 — Definir revisión e integración de cambios](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356125) — `To Do`, 8 h restantes.
- [356126 — Documentar promoción hacia el entorno productivo](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356126) — `To Do`, 8 h restantes.

#### PBI [356127 — Incorporar observabilidad, documentación y transferencia](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356127) — `New`

Registrar información operativa y documentar arquitectura, operación, ingesta y evolución, evitando datos sensibles en logs.

- **Aceptación resumida:** registros operativos utilizables, documentación vigente y guía suficiente para que el equipo autorizado opere y evolucione la solución.
- [356128 — Implementar registros operativos y manejo de errores](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356128) — `To Do`, 12 h restantes.
- [356129 — Documentar arquitectura y procedimientos de operación](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356129) — `To Do`, 12 h restantes.
- [356130 — Realizar transferencia técnica y registrar pendientes](https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_workitems/edit/356130) — `To Do`, 8 h restantes.
