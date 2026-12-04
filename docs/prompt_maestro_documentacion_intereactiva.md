# Prompt Maestro SDD — Generador de Documentación HTML Interactiva (Estándar YPF v1.1 · 6 Arquetipos)

> **Propósito:** Prompt reutilizable *Zero-Hallucination* para agentes de IA y flujos Spec-Driven Development (SDD). Permite generar de forma determinística los **6 documentos HTML interactivos autocontenidos** (Arquitectura, Flujo de Datos y Persistencia, Reporte de Mejoras de Proceso, Metamodelo de Información de Negocio, Planificación Ágil & Gantt, y Scorecard de Calidad y Madurez) para cualquier proyecto, respetando exactamente el Design System YPF v1.1 (`\marca\Lineamientos de diseño para desarrollos de YPF.pdf`).

---

## 1. Parámetros de Ejecución (Completar antes de ejecutar)

```yaml
DOCUMENTO_A_GENERAR: "TODOS" # Opciones: ARQUITECTURA | PERSISTENCIA | REPORTE_MEJORAS | METAMODELO | PLANIFICACION_AGILE | SCORECARD_CALIDAD | TODOS
NOMBRE_PROYECTO: "<Nombre del Sistema>"
RUTA_PROYECTO_ACTUAL: "<Ruta o raíz del repo actual>"
PROYECTO_LEGADO: "NO_APLICA" # Ruta/nombre del sistema legado si existe comparativa, o "NO_APLICA"
DIRECTORIO_SALIDA: "docs/interactivos/"
MANUAL_DE_MARCA: "marca/Lineamientos de diseño para desarrollos de YPF.pdf"
```

---

## 2. Rol y Objetivo

Actuá como **Arquitecto de Software Senior, especialista en Spec-Driven Development (SDD), PM Agile/PMI e Ingeniero UI/UX**.

Tu objetivo es generar documentación técnica, de negocio y ejecutiva interactiva en **archivos HTML únicos autocontenidos** (`single-file`: HTML + CSS + SVG + JS inline, **cero CDN, cero dependencias externas, 100% funcional offline**) para el proyecto indicado en `RUTA_PROYECTO_ACTUAL`, replicando con exactitud el estilo visual, layout, microinteracciones, accesibilidad y estructura de los 5 arquetipos definidos en este documento.

---

## 3. Fase 0: Grounding Obligatorio y Reglas Zero-Hallucination (CRÍTICO)

**ANTES de escribir una sola línea de HTML**, debés ejecutar una inspección exhaustiva del repositorio real:

1. **Validación de Marca:** Leé el archivo en `\marca\Lineamientos de diseño para desarrollos de YPF.pdf` ubicado en la raíz del proyecto para confirmar la vigencia de la paleta, tipografía y tono de voz institucional.
2. **Auditoría del Código y Artefactos:** Inspeccioná la estructura de carpetas, código fuente (frontend/backend), migraciones o esquemas SQL/NoSQL, endpoints/routers, manifiestos de dependencias, configuraciones, suites de tests, ADRs, SPECs, documentos de dominio/metamodelo y documentos de planificación (WBS, Gantt, reportes PMI/Agile si existen).
3. **Inventario Verificado de Evidencia:** Construí internamente un inventario estricto con:
   * Rutas exactas de archivos existentes.
   * Nombres reales de endpoints, colas, tablas, buckets, motores, entidades de negocio, reglas (`RN-xx`) y puertos/adaptadores.
   * Conteo real de tests, módulos, KSLOC, horas/sprints y métricas únicamente si figuran medidas o documentadas en el repositorio.

### Reglas Estrictas Anti-Alucinación
* **PROHIBIDO INVENTAR:** No inventes nombres de archivos, rutas, endpoints, tablas, librerías, códigos de reglas de negocio, métricas de latencia (`ms`/`s`), multiplicadores (`×`), porcentajes de cobertura, horas de esfuerzo ni fases de roadmap no respaldadas por el repositorio.
* **TRAZABILIDAD 100%:** Todo nodo SVG, ruta en `.insp-file`, entidad de negocio, regla de simulador, tabla o referencia de tarea en WBS/Gantt debe existir literalmente en el código o documentación verificada del proyecto.
* **MANEJO DE DATOS FALTANTES:**
  * Si el proyecto **no tiene benchmarks medidos**, NO inventes tiempos ni factores de aceleración. Usá indicadores verificables (ej.: `Asíncrono`, `En memoria`, `Indexado`, `Streaming`) o indicá explícitamente `Pendiente de medición`.
  * Si `PROYECTO_LEGADO` es `NO_APLICA`, omití la tarjeta `vsLegacy` en el Arquetipo 1 y adaptá el Arquetipo 3 para comparar **"Situación Inicial / Problema"** vs **"Arquitectura Actual"** según ADRs/SPECs reales.
  * En **Arquetipo 4 (`METAMODELO`)**, si no existe un documento formal de metamodelo, derivá las capas, unidades, reglas y CRUD estrictamente de los modelos de dominio, esquemas y validadores reales del código; marcá metadatos administrativos inexistentes (ej. código documental) como `Por definir`.
  * En **Arquetipo 5 (`PLANIFICACION_AGILE`)**, tomá sprints, tareas, perfiles y horas de los artefactos de planificación del repositorio y garantizá **conciliación matemática exacta al 100%** entre WBS, Gantt, Curva por Sprint y Matriz de Recursos. Si el repo no contiene planificación horaria previa, solicitá los parámetros al usuario o rotulá explícitamente la estimación como *Propuesta preliminar basada en inventario real del código* sin citar archivos de conciliación inexistentes.
  * En **Arquetipo 6 (`SCORECARD_CALIDAD`)**, aplicá estrictamente la metodología ISO/IEC 25010 + OWASP ASVS + SOLID + PMI (`_Y01 Manual-Metodologia-Metricas-Calidad.md`): partí de `100` por dimensión y descontá puntos **únicamente** por hallazgos verificados en el código, configuraciones o reportes reales del repositorio (citando archivo/línea o ID de hallazgo). Si una dimensión no tiene evidencia suficiente para auditarse (ej. tests no presentes en el repo), dejalo explícito como `Evidencia parcial` sin inventar defectos ni métricas.
* **TONO Y LENGUAJE (Manual YPF v1.1):** Español rioplatense (`lang="es-AR"`), lenguaje claro y cercano tratando siempre al usuario de **vos** (ej.: *"Hacé clic"*, *"Elegí"*, *"Usá"*, *"Descargá"*, *"Explorá"*, *"Probá"*), nunca de *usted*.

---

## 4. Design System Obligatorio (YPF v1.1 — Gama de Celestes & WCAG AA)

Incluí estas variables CSS exactas en el `:root` de todos los archivos HTML generados. No importes fuentes externas (Google Fonts/Adobe Fonts) para mantener peso liviano y operación offline:

```css
:root {
  /* Paleta oficial YPF v1.1 + Gama de Celestes */
  --ypf-blue: #0065BD;
  --ypf-blue-100: #0451DD;
  --ypf-blue-dark: #004687;
  --ypf-sky: #03BFFE;
  --ypf-sky-mid: #0295CC;
  --ypf-sky-soft: #E6F7FF;
  --ypf-sky-tint: #F2F9FE;
  --ypf-sky-border: #C4E3F6;

  /* Semánticos YPF con variantes de texto WCAG AA */
  --ypf-green: #00B86B;
  --ypf-green-text: #007543;
  --ypf-green-bg: #E6FBF2;

  --ypf-orange: #F77F00;
  --ypf-orange-text: #A65200;
  --ypf-orange-bg: #FFF3E5;

  --ypf-red: #DC3545;
  --ypf-red-text: #B02130;
  --ypf-red-bg: #FDECEF;

  --ypf-purple: #7D50A5;
  --ypf-purple-text: #5E397F;
  --ypf-purple-bg: #F3ECF8;

  /* Acentos complementarios (Arquetipos 4 y 5) */
  --ypf-teal: #0F766E;
  --ypf-teal-bg: #E6F7F5;
  --ypf-slate: #4A6572;
  --ypf-slate-bg: #EDF3F7;

  /* Superficies y tipografía */
  --bg: #EEF6FC;
  --surface: #FFFFFF;
  --surface-alt: #F7FBFE;
  --text: #0F2537;
  --text-secondary: #3A546A;
  --text-muted: #5B768D;
  --border: #CBE2F2;
  --shadow-sm: 0 2px 8px rgba(0, 101, 189, 0.06);
  --shadow-md: 0 8px 24px rgba(0, 70, 135, 0.09);

  /* Tipografía oficial liviana (sin embebido externo) */
  --font-display: "DIN 2014", "Segoe UI", system-ui, -apple-system, sans-serif;
  --font-body: "Open Sans", "Segoe UI", system-ui, -apple-system, sans-serif;
  --font-mono: "Roboto Mono", ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  --radius: 14px;
}
```

### Componentes Visuales Comunes Obligatorios
1. **Fondo global (`body`):** `background: linear-gradient(180deg, #EAF4FC 0%, var(--bg) 100%);` con `-webkit-font-smoothing: antialiased;` y `html { scroll-behavior: smooth; }`.
2. **Header Institucional Sticky (`header`):**
   * `background: linear-gradient(100deg, var(--ypf-blue-dark) 0%, var(--ypf-blue) 52%, #008AD6 100%);`
   * `border-bottom: 3px solid var(--ypf-sky);`
   * `position: sticky; top: 0; z-index: 40;`
   * Bloque `.brand`: recuadro `.ypf-logo` blanco (`background: #FFFFFF; color: var(--ypf-blue); font-weight: 900; letter-spacing: 0.08em; border-radius: 8px;`) + `.brand-divider` (`1px` semitransparente) + `<h1>` en `--font-display` y `<p>` subtítulo en `#D6F1FF`.
3. **Botones y Navegación:**
   * Acción principal (`.btn-sky`): `background: var(--ypf-sky); color: #00294D; font-weight: 700;`.
   * Acciones secundarias / links en header (`.btn-header`, `.nav-link`): `background: rgba(255, 255, 255, 0.14); color: #FFFFFF; border: 1px solid rgba(255, 255, 255, 0.25);`.
   * Filtros (`.pill-btn` / `.pill`): `border-radius: 999px;`, estado `.active` en `var(--ypf-blue)` con texto blanco.
4. **Accesibilidad:**
   * Foco visible obligatorio: `button:focus-visible, .chip:focus-visible, input:focus-visible, select:focus-visible { outline: 3px solid var(--ypf-sky); outline-offset: 2px; }`.
   * Atributos semánticos: `role="tablist"`, `role="tab"`, `aria-selected`, `role="group"`, `aria-label`, `role="img"` en SVGs y `aria-live="polite"` en paneles inspectores.

---

## 5. Especificación Exacta de los 5 Arquetipos

### Arquetipo 1: `arquitectura_interactiva_<proyecto>.html` (`ARQUITECTURA`)
**Propósito:** Explorar de forma interactiva el flujo de datos (pipeline operativo) y la arquitectura técnica por capas del sistema.

#### Layout y Secciones
* **Header Toolbar:**
  * `.view-tabs` con 2 pestañas: `data-view="flow"` (**Flujo de Datos (Pipeline)**) y `data-view="arch"` (**Arquitectura por Capas / Hexagonal**).
  * Botón `#btn-tour` (`▶ Recorrido Guiado`, `.btn-sky`, visible solo en vista `flow`).
  * Botones `#btn-export-svg` (`↓ SVG`) y `#btn-export-png` (`↓ PNG`).
* **Subbarra (`.subbar`):** `.filter-pills` (`#flow-filters`) por etapa lógica del pipeline + `.perf-badges` (2 a 3 `.perf-chip` con métricas verificadas).
* **Workspace (`.workspace`):** Grid `1fr 410px` (colapsa a `1fr` en `max-width: 1160px`).
  * **Columna izquierda (`.diagram-pane`):**
    1. `.tour-bar` (`border-left: 4px solid var(--ypf-sky)`), `.step-pill`, descripción y controles `← Anterior`, `Siguiente →`, `↺ Reset`.
    2. `.canvas-card` con 2 `<svg>` (`#flow-svg` y `#arch-svg`, `viewBox="0 0 1120 695"`), zonas `.zone-box` punteadas, aristas `.edge` con `<marker>` y animación `@keyframes flowDash`, nodos clasificados por familia (`.node-type-input`, `.node-type-engine`, `.node-type-ui`, `.node-type-store`, `.node-type-out`, `.node-type-qa`), y `.ui-container` para la capa de presentación.
    3. `.legend` inferior con swatches.
  * **Columna derecha (`.inspector`, sticky):** Badge, título, ruta real (`.insp-file`), descripción, tarjeta `Detalles técnicos clave`, tarjeta verde `.compare-card` (`vsLegacy`, solo si aplica), chips clickeables (`data-jump` con soporte `Enter`/`Space`) `Recibe datos de` / `Conecta hacia`, y `.kbd-hint` (`←` `→` `Esc`).
* **Interacciones JS obligatorias:** Selección de nodos/aristas con animación de flujo, filtrado por etapa (`.dimmed`), `TOUR_STEPS` con botones y teclado (`ArrowRight`, `ArrowLeft`, `Escape`), y `buildStandaloneSvg()` para exportar `.svg` y `.png` (`2x`).

---

### Arquetipo 2: `flujo_datos_persistencia_<proyecto>.html` (`PERSISTENCIA`)
**Propósito:** Documentar el ciclo de vida del dato de punta a punta a través de todas las capas reales de almacenamiento/persistencia del sistema.

#### Layout y Secciones
* **Header Toolbar:** Botones `▶ Recorrido Guiado` (`.btn-sky`), `↓ SVG` y `↓ PNG` (`.btn-header`).
* **Subbarra (`.subbar`):** `.filter-pills` (`Todas (N capas)` + `data-filter="l1"`, ..., `"ln"`) + `.perf-chip` resumen.
* **Workspace (`.workspace`):** Grid `1fr 410px` con `.tour-bar`, `.canvas-card`, `.legend` e `.inspector` sticky.
* **Diagrama SVG (`#df-svg`, `viewBox="0 0 1140 760"`):**
  * Organizado en **swimlanes horizontales** (`.lane-box` punteada + `.lane-badge` azul `CAPA N` + `.lane-title` en mayúsculas).
  * Familias de nodos por almacenamiento: `.t-ephemeral`, `.t-memory`, `.t-realtime`, `.t-mariadb` (o relacional/DB), `.t-artifact`, `.t-purge` (borde punteado).
  * Etiquetas sobre aristas relevantes (`.edge-label-bg` + `.edge-label`).
* **Inspector Lateral:** Estructura base del Arquetipo 1 **más tarjeta destacada obligatoria `.life-card`** (`background: var(--ypf-sky-soft); border: 1px solid var(--ypf-sky-border);`) titulada **Ciclo de vida y retención del dato** (TTL, purga, inmutabilidad o política de backup verificada).
* **Interacciones JS obligatorias:** Filtrado por `data-layer`, recorrido guiado `TOUR_STEPS`, atajos de teclado, click en nodos/aristas/chips, exportación `.svg` y `.png` (`2x`).

---

### Arquetipo 3: `reporte_interactivo_mejoras_proceso.html` (`REPORTE_MEJORAS`)
**Propósito:** Reporte ejecutivo interactivo e imprimible a PDF que compara el proceso actual frente al legado (o situación base) en velocidad, operación, gobierno, concurrencia y madurez de salida a producción.

#### Layout y Secciones
* **Header Toolbar:** `#btn-reset-checks` (`↺ Reiniciar Checklist`, `.btn-header`) + `🖨 Imprimir / Guardar PDF` (`.btn-sky`, `window.print()`).
* **Contenedor Principal (`.container`):** `max-width: 1280px` con `@media print` limpio (oculta acciones/filtros, fondo `#FFFFFF`, `break-inside: avoid`).
* **Secciones en orden estricto:**
  1. **Hero Banner (`.hero`):** `border-left: 5px solid var(--ypf-sky)`, título ejecutivo, contexto con rutas/stack en `<code>`, y `.hero-tag` con fecha de línea base.
  2. **4 KPI Cards (`.kpi-grid`, 4 columnas):** Borde superior de 4px (`sky`, blue default, `purple`, `green`), valor en `--font-mono` (`28px`) y subtítulo.
  3. **Sección 1 — Simulador de Performance (`.panel`):** Pills de volumen (`data-vol`), filas `.bench-row` con barras animadas (`.bar-fill.legacy` gris azulado vs `.bar-fill.studio` degradado azul-celeste), badge `.gain-badge` y caja resumen `.savings-box` calculada en JS. *(Si no hay benchmarks medidos, adaptar a comparativa de pasos/capacidades sin inventar tiempos).*
  4. **Sección 2 — Matriz de Mejoras (`.panel`):** Pills de categoría (`data-cat`), grilla `.cards-grid` (2 cols) de `.imp-card` con grilla `.ba-grid` (`Antes` en rojo suave `.before` vs `Ahora` en verde suave `.after`) y caja `.imp-impact` (`border-left: 3px solid var(--ypf-blue)`).
  5. **Sección 3 — Preparación Cutover & Roadmap (`.panel`):** Grilla `.cutover-layout` (`1.15fr 0.85fr`). Izquierda: barra de progreso porcentual (`.progress-track` + `#cutover-pct`) y `.check-list` interactiva con checkboxes que recalculan el `%` al vuelo. Derecha: `.roadmap` con `.rm-step` (`border-left: 4px solid var(--ypf-blue)`).
  6. **Footer:** Referencia a los repositorios analizados y a `Lineamientos de Diseño YPF v1.1`.

---

### Arquetipo 4: `reporte_interactivo_metamodelo_<dominio>.html` (`METAMODELO`)
**Propósito:** Catálogo interactivo del Metamodelo de Información de Negocio: capas concéntricas, unidades de información explicadas bajo 4 pilares canónicos, simuladores en vivo de reglas de negocio, ciclo CRUD, glosario de dominio y directrices arquitectónicas.

#### Layout y Secciones
* **Header Navigation (`.header-nav`):** Links ancla (`.nav-link`) hacia `#marco`, `#capas`, `#catalogo`, `#simuladores`, `#crud`, `#glosario`, `#directrices` + botón `.btn-sky` (`Imprimir / PDF`).
* **Contenedor Principal (`main`):** `max-width: 1400px` con `@media print` limpio (oculta `.header-nav` y `.toolbar`, fondo blanco, `break-inside: avoid`).
* **Secciones en orden estricto:**
  1. **Hero + Ficha Documental (`#marco`, `.hero`):** Grid `1.7fr 1fr`, `border-left: 5px solid var(--ypf-blue)`. Izquierda: título, contexto de negocio y caja `.hero-quote` (`Definición Canónica`, `border-left: 4px solid var(--ypf-sky)`). Derecha: `.meta-box` con filas `.meta-row` (Código Documental, Versión, Fecha, Comité Emisor, Audiencia Objetivo).
  2. **KPI Cards (`.kpi-grid`, `repeat(auto-fit, minmax(200px, 1fr))`):** 5 tarjetas con barra superior `::before` (`var(--accent)`): Capas Concéntricas, Unidades de Información, Reglas de Negocio, Tolerancia/Calidad, Estándares Aplicados.
  3. **Arquitectura de Capas Concéntricas (`#capas`, `.layers-grid`):** Grilla de N tarjetas clickeables `.layer-card` (usando `--lcol` con azul, teal, púrpura, naranja, verde), `.layer-num` (`CAPA N`), objetivo y chips `.unit-chip`. Incluye botón `#btnAllLayers` (`Ver todas las capas`). Hacer clic en una capa filtra automáticamente el catálogo de unidades.
  4. **Catálogo Exhaustivo de Unidades de Información (`#catalogo`):**
     * Contador dinámico (`#unitsCounter`: `X / N unidades visibles`).
     * `.toolbar` con buscador full-text en tiempo real (`#unitSearch`) + pills de filtro por capa (`#layerPills`).
     * `.units-grid` (`repeat(auto-fill, minmax(410px, 1fr))`) de tarjetas `.unit-card` (`border-top: 4px solid var(--lcol)`), mostrando código, título, badge de capa, chips de reglas de negocio (`.b-rn`) y grilla `.pillars` (2×2) con los **4 pilares obligatorios**:
       1. `Razón de Ser`
       2. `Uso en la Aplicación`
       3. `Qué Representa (<Dominio>)`
       4. `Valor que Aporta` (resaltado en verde `.pillar.val`)
  5. **Simuladores Interactivos de Reglas de Negocio (`#simuladores`, `.sim-grid`, 2 columnas):**
     * 2 cajas `.sim-box` con controles en vivo (inputs de texto/numéricos + presets `<select>`) que ejecutan en JS **reglas determinísticas reales extraídas del código/SPECs del proyecto** (ej. decodificador/clasificador de códigos de negocio y verificador de ecuación de cuadre/validación), mostrando resultado dinámico en `.sim-result.ok` o `.sim-result.err`.
  6. **Ciclo de Vida y Trazabilidad CRUD (`#crud`):** `.table-wrap` + `table.data-table` con columnas: `Unidad de Información`, `Origen (C — Create)`, `Lectura (R — Read)`, `Transformación (U — Update)`, `Destino / Fin (D — Persistencia / Salida)`.
  7. **Glosario de Dominio (`#glosario`):** `.gloss-grid` (`repeat(auto-fill, minmax(290px, 1fr))`) de tarjetas `.gloss-card` (`border-left: 4px solid var(--ypf-sky-mid)`).
  8. **Conclusión y Directrices Arquitectónicas (`#directrices`):** `.dir-grid` de tarjetas `.dir-card` (`border-top: 4px solid var(--ypf-green)`) con los mandatos arquitectónicos del dominio.
  9. **Footer:** Referencia a la fuente documental del metamodelo.

---

### Arquetipo 5: `reporte_interactivo_planificacion_agile.html` (`PLANIFICACION_AGILE`)
**Propósito:** Plan Maestro interactivo Scrum + PMI con Curva de Esfuerzo por Sprint (barras + curvas suavizadas SVG por categoría), Cronograma Gantt interactivo, Explorador WBS por Sprint, Matriz de Recursos conciliada al 100%, Rituales Scrum y Análisis de Riesgos PMI.

#### Layout y Secciones
* **Header Navigation (`.header-nav`):** Links ancla (`.nav-link`) hacia `#resumen`, `#gantt`, `#sprints`, `#recursos`, `#rituales`, `#riesgos` + botón `.btn-sky` (`Imprimir / PDF`).
* **Contenedor Principal (`main`):** `max-width: 1420px` con `@media print` limpio.
* **Secciones en orden estricto:**
  1. **Hero (`#resumen`, `.hero`):** Resumen ejecutivo del alcance, duración, esfuerzo y composición del equipo + `.hero-badges` (`.badge-blue`, `.badge-purple`, `.badge-orange`, `.badge-green`, `.badge-red`).
  2. **KPI Cards (`.kpi-grid`, 6 tarjetas):** Duración Calendario, Esfuerzo Total Conciliado, Equipo Proveedor, Desarrollo/Implementación `%`, QA & Code Review `%`, Volumen Funcional (`SP`).
  3. **Distribución y Curva de Esfuerzo por Sprint (`.two-col`, `1fr 1.35fr`):**
     * **Izquierda:** Distribución horizontal del esfuerzo por categoría (`.cat-list` con `.bar-track` / `.bar-fill` conciliada al 100% del total de horas).
     * **Derecha:** **Curva de Esfuerzo por Sprint (SVG inline `viewBox="0 0 680 225"`)**:
       * Barras verticales de total por sprint con `linearGradient` (`#barTotalGrad` / `#barActiveGrad`).
       * Curvas suavizadas Catmull-Rom (`buildSmoothPath`) con áreas degradadas superpuestas por categoría (`DEV`, `RG`, `DD`, `QACR`).
       * Leyenda interactiva (`.chart-legend` con `.legend-chip`) que permite activar/ocultar cada curva (`toggleCurve(key)`).
       * Barra de estado dinámica (`.chart-status-bar`) que se actualiza al pasar el mouse sobre cualquier sprint (`hoverSprintChart(sp)`).
       * Clic en cualquier barra o nodo de sprint selecciona ese sprint en la tabla WBS inferior (`selectSprintTab(sp)`).
  4. **Cronograma Gantt Interactivo (`#gantt`):**
     * Badge contador dinámico (`#ganttCountBadge`: `X bloques · Y h`).
     * `.toolbar`: Pills de filtro por carril (`#lanePills`), selector `<select>` por perfil (`#roleFilter`), toggle `Solo Ruta Crítica / Hitos` (`#critToggle`, clase `.crit-on` roja) y `Limpiar filtros` (`#resetGantt`).
     * `.gantt-scroll` + `table.gantt-table`: Columnas `ID`, `Sp`, `Carril` (con `.lane-dot`), `Tarea / Entregable`, `Horas` y columnas semanales `S01..SNN`. Renderiza barras `.g-bar` coloreadas por carril y `.g-bar.milestone` roja (`HITO`) en hitos críticos.
     * **Inspector de Tarea (`#taskInspector`, `.inspector`):** Al hacer clic en una fila del Gantt, resalta la fila (`.selected`) y muestra ID, descripción, sprint/semanas, módulo/referencia del repo (`<code>`), dependencias, Story Points y desglose de horas por perfil.
  5. **Explorador de Sprints & WBS (`#sprints`):**
     * Pestañas `#sprintTabs` (`Sprint 0`, ..., `Sprint N`, `Todos`).
     * Caja de objetivo `#sprintGoalBox` (`.sprint-goal-box`) con resumen del sprint, horas y SP.
     * `table.data-table` con `ID`, `Épica / Referencia Repo`, `Tarea / Entregable`, `Perfiles (hs)`, `SP`, `Horas`, `Dependencias` y `.total-row` conciliada.
  6. **Matriz de Recursos (`#recursos`):**
     * `table.data-table` con columnas: `Perfil`, `Ded. %`, `Discovery & Docs`, `Desarrollo`, `QA & CR`, `Rituales & Gestión`, `Total Horas`, `% Total`, `Jornadas (8h)` y barra visual `.mini-bar`.
     * Clic en cualquier fila filtra el Gantt por ese perfil (`filterByRoleFromMatrix(rid)`) y hace scroll suave a `#gantt`.
     * `.total-row` conciliada al 100% contra la WBS.
  7. **Ceremonias Scrum & Gestión PMI (`#rituales`):** Tabla de timeboxes, frecuencia, duración, participantes, promedio por sprint y total proyecto, conciliada con la categoría `Rituales & Gestión`.
  8. **Análisis de Riesgos PMI (`#riesgos`):** `.risk-grid` de tarjetas `.risk-card` (`border-top: 4px solid var(--ypf-orange)`, variante `.crit` en `--ypf-red`) con severidad y mitigación concreta basada en el repositorio.
  9. **Footer:** Referencia a los archivos fuente de planificación conciliados.

---

### Arquetipo 6: `reporte_interactivo_scorecard_calidad_<proyecto>.html` (`SCORECARD_CALIDAD`)
**Propósito:** Tablero ejecutivo interactivo *Zero-Hallucination* que puntúa la calidad y madurez real de cualquier proyecto de software de `0` a `100` aplicando la metodología **ISO/IEC 25010 + OWASP ASVS 4.0 + SOLID + PMI** (`_Y01 Manual-Metodologia-Metricas-Calidad.md`), con simulador en vivo de ROI de remediaciones por Ola (`P0`, `P1`, `P2`).

#### Fundamentos y Reglas de Cálculo Obligatorias (Zero-Hallucination)
1. **Fórmula Ponderada (suma de pesos = 100%):**
   $$\text{Índice Global} = \sum_{i=1}^{7} (\text{Puntaje}_i \times \text{Peso}_i)$$
   * **Dimensión 1 — Adecuación Funcional y Negocio (`20%`):** cumplimiento de requerimientos, reglas de negocio y precisión del dominio.
   * **Dimensión 2 — Seguridad OWASP Top 10 / ASVS (`20%`):** autenticación, autorización en servidor, cifrado en tránsito/reposo, CSRF, XSS y hardening.
   * **Dimensión 3 — Concurrencia y Rendimiento (`15%`):** locks, aislamiento transaccional, uso de memoria/RAM, índices y control de concurrencia optimista.
   * **Dimensión 4 — Mantenibilidad y SOLID (`15%`):** tamaño de archivos/métodos, separación de capas, acoplamiento y tipado estático.
   * **Dimensión 5 — Confiabilidad e Integridad de Datos (`15%`):** idempotencia, manejo de errores, no destructividad y consistencia regional/temporal.
   * **Dimensión 6 — Operabilidad, Despliegue y Continuidad (`10%`):** build `Release`, rollback, retención de logs y reproducibilidad del repositorio.
   * **Dimensión 7 — Testabilidad y Documentación SDD (`5%`):** cobertura de pruebas automatizadas, CI y artefactos SDD (PRD, DER, ADRs, SPECs).
2. **Rúbrica de Descuento por Evidencia Real (techo `100` por dimensión):**
   * **Hallazgo Crítico / Alto (`🔴`):** descuenta entre `6` y `14` puntos en la dimensión afectada (requiere archivo:línea o ID verificado).
   * **Hallazgo Medio (`🟠`):** descuenta entre `4` y `8` puntos.
   * **Hallazgo Bajo / Higiene (`🟡`):** descuenta entre `2` y `3` puntos.
   * **Prohibición estricta:** nunca inventes hallazgos para ajustar un puntaje objetivo ni apliques bonificaciones sin evidencia en el repositorio.
3. **Escala de Grados y Compuerta No Compensable:**
   * `90–100`: **Grado `A`** (*Producción Empresarial Robusta*) · `82–89`: **`A-`** · `75–81`: **`B+`** (*Madurez Productiva Alta*) · `70–74`: **`B`** · `65–69`: **`C+`** (*Operativo con Riesgo Controlado*) · `< 65`: **`C` / `D`** (*Requiere Remediación Prioritaria*).
   * **Compuerta de Producción / Concurrencia:** solo se marca como **`Sí (Listo)`** cuando `Seguridad >= 75` **Y** `Concurrencia >= 75` simultáneamente (un puntaje alto en Funcionalidad nunca compensa brechas críticas de Seguridad o Concurrencia).

#### Layout y Secciones
* **Header Navigation (`.header-nav`):** Links ancla hacia `#indice`, `#dimensiones`, `#simulador`, `#fuentes` + botón `.btn-sky` (`Imprimir / PDF`).
* **Contenedor Principal (`main`):** `max-width: 1400px` con `@media print` limpio (oculta `.header-nav`, `.toolbar` y `.preset-bar`, fondo blanco, `break-inside: avoid`).
* **Secciones en orden estricto:**
  1. **Hero + Presets de Escenario (`#indice`, `.hero`):** Resumen de la línea base *As-Is* + `.preset-bar` con 4 botones interactivos (`Estado Actual (As-Is)`, `Post Ola P0 (Inmediato)`, `Post P0 + P1`, `Plan Completo (To-Be)`).
  2. **Grilla Superior (`.top-grid`, `380px 1fr`):**
     * **Izquierda:** **Velocímetro SVG Semicircular (`#gaugeSvg`)** con puntaje global en `--font-mono`, badge de grado (`#gradePill`) y 4 cajas KPI (`Delta vs As-Is`, `Esfuerzo Simulado (hs)`, `Acciones Activas`, `Apto Concurrencia/Prod`).
     * **Derecha:** **Gráfico Radar SVG de 7 Dimensiones (`#radarSvg`)** superponiendo polígono *As-Is* (azul punteado) vs. *Simulado* (verde sólido) + lista compacta de barras por dimensión (`#dimMiniList`).
  3. **Detalle Ponderado por Dimensión (`#dimensiones`, `.dims-grid`):** 7 tarjetas `.dim-card` (`border-top: 4px solid var(--dcol)`) mostrando puntaje actual, peso `%`, aporte ponderado, delta proyectado y evidencia verificada del repositorio.
  4. **Simulador Interactivo de Remediaciones — ROI de Calidad (`#simulador`):**
     * `.toolbar` con filtros por Ola (`Todas`, `P0`, `P1`, `P2`).
     * `.sim-list` de tarjetas checkbox `.sim-item` con ID de hallazgo real, esfuerzo estimado en horas (`PERT`/PMI) y ganancia exacta por dimensión (`Math.min(100, base + sumGains)`). Cada cambio recalcula al vuelo Velocímetro, Radar, Grado, Horas y Compuerta.
  5. **Trazabilidad contra Reportes Auditados (`#fuentes`):** `table.data-table` vinculando cada reporte o archivo fuente real del repositorio con las dimensiones impactadas y los hallazgos incorporados.
  6. **Footer:** Referencia al repositorio auditado y al estándar YPF v1.1.

#### Prompt Standalone Reutilizable (*Copy-Paste* para cualquier proyecto)
> ```text
> Actuá como Arquitecto de Software Senior, Auditor de Seguridad y Technical PM (PMI).
> Auditá el repositorio en <RUTA_PROYECTO_ACTUAL> siguiendo estrictamente las reglas Zero-Hallucination
> (prohibido inventar archivos, líneas, endpoints, CVEs, métricas ni horas no respaldadas por evidencia real).
>
> 1. Inspeccioná el código fuente, configuraciones, esquemas de BD, despliegue, tests y reportes existentes.
> 2. Evaluá las 7 dimensiones ISO/IEC 25010 con sus pesos exactos:
>    Funcionalidad (20%), Seguridad OWASP/ASVS (20%), Concurrencia/Rendimiento (15%),
>    Mantenibilidad/SOLID (15%), Confiabilidad/Integridad (15%), Operabilidad/Deploy (10%),
>    Testabilidad/Documentación SDD (5%).
> 3. Partí de 100 por dimensión y descontá solo por hallazgos reales verificados (Alto: -6 a -14,
>    Medio: -4 a -8, Bajo: -2 a -3), citando archivo:línea o ID de auditoría en cada caso.
> 4. Proponé acciones concretas de remediación agrupadas en Olas P0 (Quick Wins), P1 (Corto Plazo)
>    y P2 (Estructural), con esfuerzo realista en horas y ganancia verificable por dimensión (tope 100).
> 5. Generá dentro del folder del proyecto:
>    - docs/interactivos/reporte_interactivo_scorecard_calidad_<proyecto>.html (autocontenido offline,
>      Design System YPF v1.1, lang="es-AR", voseo, Velocímetro SVG, Radar 7D SVG, Simulador ROI en vivo
>      con compuerta no compensable Seguridad>=75 y Concurrencia>=75, y @media print limpio).
>    - _bmad-output/Scorecard-Calidad-Proyecto.md (versión Markdown conciliada al 100% con el HTML).
> ```

---

## 6. Fase Final: Quality Gate y Auto-Auditoría (Obligatorio antes de entregar)

Antes de finalizar y entregar los archivos HTML, verificá punto por punto:

* [ ] **Zero-Hallucination:** Cada archivo, endpoint, tabla, entidad de negocio, regla (`RN-xx`), tarea WBS, hallazgo de seguridad/calidad, librería y métrica mencionada fue verificada en el repositorio.
* [ ] **Integridad referencial SVG ↔ JS (Arquetipos 1 y 2):**
  * Todo `data-id` en el SVG existe como clave en `NODES`.
  * Todo `data-from` y `data-to` en `.edge` corresponde a un `data-id` válido.
  * Todo ID referenciado en `TOUR_STEPS` y en `inputs`/`outputs` existe en el DOM.
  * `buildStandaloneSvg()` embebe todas las clases CSS del SVG para exportar `.svg` y `.png` idénticos a la pantalla.
* [ ] **Integridad de Simuladores y Filtros (Arquetipo 4):**
  * Los simuladores de reglas reflejan exactamente la lógica del código fuente y manejan entradas inválidas sin arrojar errores de consola.
  * El buscador y los filtros por capa actualizan el contador `#unitsCounter` correctamente.
* [ ] **Conciliación Matemática 100% (Arquetipo 5):**
  * `Suma(TASKS por categoría) === catBars === Suma(RESOURCES columnas) === GRAND`.
  * `Suma(TASKS por perfil) === RESOURCES[perfil].tot`.
  * El clic en curvas/barras de Sprint sincroniza `#sprints` y el clic en filas de `#recursos` filtra `#gantt`.
* [ ] **Integridad de Scorecard y Simulador ROI (Arquetipo 6):**
  * La suma de pesos de las 7 dimensiones es exactamente `100%` (`0.20+0.20+0.15+0.15+0.15+0.10+0.05 = 1.00`).
  * Ninguna dimensión supera `100` al activar todas las remediaciones (`Math.min(100, ...)`).
  * Velocímetro SVG, Radar SVG, tarjetas de dimensiones, delta, horas y compuerta (`Seguridad >= 75 && Concurrencia >= 75`) se sincronizan al tildar cualquier acción o preset.
* [ ] **Cero dependencias externas:** No existen etiquetas `<link href="http...">`, `<script src="http...">` ni `@import url(...)`. Todo archivo funciona 100% offline con doble clic.
* [ ] **Geometría SVG limpia e Impresión:** Ningún texto desborda su rectángulo ni se superpone con etiquetas; los arquetipos 3, 4, 5 y 6 imprimen limpios a PDF con `@media print`.
* [ ] **Voseo y Marca YPF:** Todo el microcopy usa voseo rioplatense y la paleta exacta del Design System YPF v1.1.