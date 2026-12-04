# Definición del Proceso de Negocio: Gestión de Inventarios y Reservas Petroleras

**Fecha:** 16/11/2026  
**Proyecto:** App_Mapeo_Inventario_Reservas  
**Épica:** 356065 - Revamping App Reservas  
**Analista:** Mary (Analista de Negocios)

---

## 1. Visión General del Proceso

El proceso de negocio abarca la gestión integral de inventarios de pozos y datos de reservas petroleras, 
desde la carga y validación inicial hasta la promoción de datos al estado "ACTUAL" y su posterior consulta 
en la aplicación de mapeo. El proceso está diseñado para mantener la integridad de los datos fuente (archivos Excel) 
mientras se habilitan operaciones de análisis, filtrado y visualización para usuarios autorizados.

**Objetivo principal:** Proporcionar una aplicación centralizada y mantenible para la exploración, análisis y consulta de inventarios de pozos y datos de reservas, sustituyendo la dependencia de una computadora personal por una solución accesible y persistente.

---

## 2. Actoress y Roles

| Actor | Rol | Descripción |
|-------|-----|-------------|
| **Usuario de Datos** | Responsable de colocar, validar y promocionar archivos Excel | Declara período y lote, valida estructura, decide qué archivos promover a ACTUAL |
| **Responsable de Datos** | Gestiona el estado ACTUAL/HISTÓRICO | Revisa mapeos, conserva o retira actuals, registra promociones |
| **Usuario Consultor** | Consulta y explora inventarios | Filtra, visualiza mapas, gráficos y datos; descarga resultados |
| **Equipo de TI/Infraestructura** | Proporciona y mantiene el entorno de ejecución | Configura rutas, permisos, seguridad y despliegue |

---

## 3. Estructura de Datos y Rutas

### 3.1 Carpetas de Origen

| Carpeta | Contenido | Estado |
|---------|-----------|--------|
| `01-Inventarios/` | Archivos Excel de inventario (`.xlsx`, `.xlsm`) | ACTUAL (fuente de verdad) |
| `01-Inventarios\HISTORICO\<año>\<versión>` | Versiones históricas de inventario | Consultas previas |
| `00-Archivos_Pivot/` | Archivos de enriquecimiento | `01_Hub y AdR.xlsx`, `00_GOR_PoTi.xlsx` |
| `02-Agrupa Pozos/` | Curvas y bases de Pozos Tipo (SEC/PRMS) | Datos técnicos |
| `03-RES-REC/` | Volúmenes de Reservas y Recursos | Datos de reservas |
| `04-Poligonos KMZ/` | Geometrías de áreas, fluidos y zonas | Capas de mapa |
| `05-PA/DATOS PA.xlsx` | Datos de Plan Anual | Cruce con inventario |

### 3.2 Variables de Entorno

- `MAPEO_DATA_DIR`: Ruta a la carpeta de datos (por defecto, ubicación externalizada)
- `MAPEO_CACHE_DIR`: Ruta a la caché derivada (.pkl files)
- `MAPEO_CACHE_DIR` permite separar caché del checkout Git

---

## 4. Flujo de Trabajo Principal

### 4.1 Cargar una Versión Histórica

1. **Usuario declara período y lote** → Accede a "Gestionar cargas de Inventario → Cargar versión"
2. **Validación estructural** → El sistema valida nombres, extensión, tipo de libro y hoja `Inventario-Crono`; rechaza nombres repetidos dentro del lote y carpetas de versión ya existentes
3. **Aceptado** → Los Excel originales se guardan en carpeta histórica nueva: `01-Inventarios\HISTORICO\<año>\<versión>`
4. **Rechazado** → Mensaje de error según etapa; no se crea el registro
5. **Consulta** → Se selecciona en "Versiones de datos → Inventario → HISTORICO" y se vuelve al tablero; se reutiliza caché válida

**Límites:** La persona declara que el lote está completo; la validación no equivale a procesar el inventario completo.

### 4.2 Convertir una Versión en ACTUAL (Promoción)

1. **Elegir año y versión histórica** → Desde "Gestionar cargas de Inventario → Convertir en ACTUAL"
2. **Seleccionar libros por emparejar** → Para cada libro histórico, elegir un libro actual que reemplazar o indicar que se agregará; cada actual puede reemplazarse como máximo una vez
3. **Decidir qué actuales conservar o retirar** → Los que no se reemplazan se conservan; los retirados se eliminan de ACTUAL. Conservarlos puede mezclar períodos.
4. **Declarar usuario y confirmar** → Revisar tabla y confirmar la operación
5. **Guardar y verificar** → Se guardan respaldos en `.mapeo_ingesta\respaldos\<identificador>`, se publican copias con nombres históricos, se registra el resultado en historial SQLite; **se verifica la firma SHA-256 del origen** - la promoción advierte cuando el nombre histórico no figura en claves válidas del pivot; es un aviso, no bloqueo
6. **Verificar estado de carga** → Revisar si existe el marcador `.carga_inventario_en_curso`; si está presente, considerar recuperación de interrupción antes de proceder

**Importante:** No es una transacción atómica nativa de varios archivos. No editar las carpetas durante la operación. La operación puede recuperarse si fue interrumpida previa al guardado del historial SQLite.

### 4.3 Flujo de Consulta y Análisis (Usuarios Consultores)

1. **Selección de fuentes** → Por defecto ACTUAL; selector avanzado permite elegir historiales para Inventario, Agrupa Pozos y RES-REC de forma independiente
2. **Elección de marco** → SEC o PRMS; determina columnas de categoría y carpetas a consultar
3. **Lectura y normalización** → Carga de inventario, pozos tipo, enriquecimiento HUB/AdR, GOR, etc.
4. **Aplicación de filtros** → Criterios globales compartidos: HUB, tipo de área, AdR, fluido, UMR ID, trimestre, nivel, PoTi, categoría, PAD, pozo, año, zona, tipo de cambio
5. **Consumo de secciones** → Cada sección (Mapeo, Pozos Tipo, Volúmenes, PA) renderiza según la selección filtrada
6. **Salidas y descargas** → Generación de reportes Excel, CSV, figuras Plotly

### 4.4 Actualización de Fuentes

- **Actualizar Inventario** → Limpia cachés persistentes y Streamlit; fuerza nueva lectura
- **Actualizar Pozos Tipo** → Elimina caché Streamlit y estado de sesión; no elimina directamente .pkl persistentes
- **Actualizar RES-REC** → Limpia caché Streamlit de RES-REC; firma de fuentes se vuelve a calcular
- **Actualizar Agrupa Pozos** → Limpia caché Streamlit, cachés persistentes técnicas y estado runtime

---

## 5. Principios y Buenas Prácticas

### 5.1 Integridad de Datos

- Los Excel fuente **nunca se modifican directamente**; se realizan copias para promoción
- Las firmas de fuentes usan metadatos (nombre, tamaño, `mtime_ns`); un reemplazo que conserve exactamente tamaño y timestamp puede no detectarse
- Se recomienda validación SHA-256 durante promoción para detectar cambios no autorizados

### 5.2 Caché y Rendimiento

- Los `.pkl` son caché local derivada, **no base de datos**; la fuente de verdad son los Excel
- Las cachés se invalidan y regeneran al cambiar fuentes o presionar botones de actualización
- Las firmas de caché incluyen digest BLAKE2 (RES-REC y Técnicos) o metadatos (Inventario)
- La primera reconstrucción fría tras cambio de firma puede tardar varios minutos; se preservan cachés técnicas previas cuando es posible

### 5.3 Trazabilidad y Registro

- Cada operación de carga/promoción se registra en `.mapeo_ingesta\historial_inventario.sqlite3`
- El historial incluye: identificadores, usuario declarado, fecha UTC, destino, estado, detalle, nombres, tamaños, huellas, mapeo y respaldo
- La traza no sustituye controles de acceso corporativos, auditoría o copias de seguridad

### 5.4 Seguridad y Restricciones

- No incluir credenciales en código ni archivos versionados
- El acceso Git a Azure Repos ya está operativo; Azure Bars se consulta independientemente
- La instalación de software y despliegue están sujetos a restricciones del equipo YPF
- No asumir que Docker, Azure Key Vault o plataformas específicas están disponibles o aprobados

### 5.5 Límites y Pendientes

- **Definir reglas de completitud y validación por fila** - Hoy la validación es básica
- **Acordar presentación del ACTUAL anterior** como histórico, asignación de período y manejo de mezclas
- **Validar cruces nombre + UMR**, filtros, Pozos Tipo, cifras y descargas con ejemplos representativos
- **Definir identidad autenticada, permisos, aprobación, acceso a la traza, respaldos y política de conservación**
- **Impacto y compatibilidad temporal** con Agrupa Pozos, RES-REC, pivots y otras fuentes
- **Alojamiento, permisos, concurrencia** en entorno de destino

---

## 6. Evidencia y Referencias

| Documento | Descripción |
|-----------|-------------|
| `gestion_inventario_carga_y_promocion.md` | Guía completa de carga, histórica y promoción |
| `analisis_manejo_archivos_excel.md` | Relevamiento del manejo de archivos Excel |
| `Relevamiento_funcional_y_tecnico.md` | Descripción funcional y técnica de la aplicación |
| `CONTEXTO_Y_ESTADO.md` | Contexto general y estado del proyecto |
| `Seguimiento_Epica_356065/plan-mejoras-tecnicas-357083.md` | Plan de mejoras técnicas |
| `bitacora-mejoras-tecnicas-357083.md` | Bitácora de mejoras técnicas |

---

## 7. Decisiones Pendientes y Próximos Pasos

| Categoría | Pendiente | Responsable |
|-----------|-----------|-------------|
| **Reglas de negocio** | Definir validación por fila, duplicados, reporte de rechazos | Equipo de datos |
| **Estratificación histórica** | Cómo presentar ACTUAL anterior como histórico, período, reversión | Responsable de datos |
| **Validación de cruces** | Ejemplos representativos de nombre + UMR, filtros, Pozos Tipo | Usuario referente Reservas |
| **Infraestructura** | Instancia SQL Server, identidad/permisos, TLS, DNS, firewall, backups | TI/DBA |
| **Operación productiva** | Alojamiento, permisos, concurrencia, política de conservación | Equipo operativo |
| **Alcance PBI 356084/356088** | Revisar alcance original y relación entre PBIs | Equipo de producto |

**Próximos pasos confirmados:**
1. Confirmar versión de Python permitida y mecanismo de instalación
2. Identificar y validar dependencias para crear `requirements.txt`
3. Definir cómo el clon accederá a los datos locales sin moverlos ni versionarlos
4. Ejecutar y comprobar la aplicación localmente con datos autorizados
5. Acordar plataforma, persistencia, identidad, permisos y proceso de despliegue antes del diseño final

---

## 8. Metodología Aplicada

Esta definición fue generada aplicando las mejores prácticas de:

- **Análisis de requisitos** a la documentación existente del proyecto
- **Mapeo de flujos** observados en el código y la aplicación
- **Principios de integridad de datos** con separación fuente/caché
- **Trazabilidad** mediante registro de operaciones
- **Seguridad** considerando restricciones organizacionales
- **Rendimiento** mediante gestión de cachés y rutas

El documento refleja el estado actual (16/11/2026) y sirve como base para decisiones futuras de diseño, implementación y validación con los referentes del área de Reservas.

---
*Definición generada por Mary, Analista de Negocios, usando el método BMad y la evidencia documentada en el proyecto App_Mapeo_Inventario_Reservas.*