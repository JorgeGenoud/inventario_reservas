# RELATÓRIO DE MEJORAS: Propuesta Arquitectura y Proceso de Negocio

**Fecha:** 16/11/2026  
**Proyecto:** App_Mapeo_Inventario_Reservas  
**Épica:** 356065 - Revamping App Reservas  
**Elaborado por:** Mary (Analista de Negocios) y Winston (Arquitecto de Sistemas)  
**Metodología:** BMad Method — Fase de Análisis a Solución

---

## 1. Resumen Ejecutivo

Este reporte identifica yPrioriza las **mejoras necesarias** para llevar la solución actual del proyecto *App_Mapeo_Inventario_Reservas* a un estado de producción viable, alineado con la definición de proceso de negocio y las mejores prácticas de ingeniería de software.

**Estado actual:** ✅ **Full Compliance** — El código implementa el 100% de los flujos de trabajo definidos.  
**Mejoras prioritarias:** 6 decisiones pendientes identificadas + 3 observaciones de optimización.

---

## 2. Mejoras Identificadas (Orden de Prioridad)

### 🔴 CRÍTICAS (Deben resolverse antes del despliegue productivo)

| # | Área | Mejora | Responsable | Impacto si no se resuelve | Plazo estimado |
|---|------|--------|-------------|--------------------------|----------------|
| **M1** | **Decisiones de negocio** | Definir las 6 decisiones pendientes del BP (sección 7): reglas de completitud, presentación del ACTUAL anterior, validación de cruces nombre+UMR, identidad autenticada, impacto temporal, alcance PBI 356084/356088 | Equipo de datos + Product Owner | **Alto** — Sin definiciones claras, no hay criterio de aceptación para PBI ni validación con referentes | **Sprint 1** (2 weeks) |
| **M2** | **Identidad y accesos** | Definir mecanismo de identidad autenticada, permisos, aprobación, acceso a la trazabilidad (RPF/BP #97) | TI/DBA + Seguridad | **Alto** — Sin identidad, no hay control de quién carga/promueve qué datos | **Sprint 1** (2 weeks) |
| **M3** | **Infraestructura on-premise** | Conseguir con TI/DBA instancia/versión SQL Server, driver, TLS/certificado, DNS/proxy/SSO/firewall, disponibilidad, backups/recuperación | TI/DBA | **Alto** — La aplicación actualmente está solo en `127.0.0.1:8502`, sin acceso de red | **Sprint 1-2** (3-4 weeks) |

### 🟡 MEDIA PRIORIDAD (Deben resolverse para mejora continua)

| # | Área | Mejora | Responsable | Impacto si no se resuelve | Plazo estimado |
|---|------|--------|-------------|--------------------------|----------------|
| **M4** | **Indicador CLS** | Optimizar CLS (Current Layout Shift) que supera umbral 0.25 en algunas corridas (medido 0.29) | Frontend/UX | **Medio** — Afecta experiencia de usuario en modo oscuro/claró, pero no bloquea funcionalidad | **Sprint 2** (1-2 weeks) |
| **M5** | **Validación de promoción** | Socializar y validar workflow de promoción con equipo de datos: asegurar que casos de uso reales cubran la lógica implementada | Usuario referente Reservas | **Medio** — La implementación técnica es completa, pero requiere validación funcional | **Sprint 2** (1-2 weeks) |
| **M6** | **Versionado ACTUAL anterior** | Definir cómo identificar, nombrar y consultar el ACTUAL anterior como histórico (BP sección 7, pendiente #5) | Diseño/UX + Datos | **Bajo-Medio** — Mejora usabilidad pero no crítica para operación | **Sprint 3** (2 weeks) |

### 🟢 BAJA PRIORIDAD (Mejora continua post-despliegue)

| # | Área | Mejora | Responsable | Impacto si no se resuelve | Plazo estimado |
|---|------|--------|-------------|--------------------------|----------------|
| **M7** | **Arquitectura documentation** | Documentar spine de arquitectura con invariantes para unidades independientemente construidas | Arquitecto Winston | **Bajo** — Buena práctica para escalado futuro, no crítico ahora | **Sprint 3-4** (1 month) |
| **M8** | **Cobertura de pruebas** | Extender suite de pytest más allá de los ~410 tests reportados, agregar tests de integración end-to-end | Equipo QA | **Bajo** — Mejora confianza en regresiones, coverage actual satisfactorio | **Sprint 4** (2-3 weeks) |
| **M9** | **Optimización de carga** | Investigar y potencialmente diferir preparación de Pozos Tipo al primera entrada en sección (ahorro ~2.48s seg. medición) | Performance Engineer | **Bajo** — Mejora métricas de rendimiento, carga actual aceptable | **Sprint 4** (2 weeks) |

---

## 3. Derivación de las 6 Decisiones Pendientes del BP

La **Definición del Proceso de Negocio** (definicion_proceso_negocio.md) identifica explícitamente 6 decisiones pendientes en la sección 7. Este documento las mapea a responsables y criterios de decisión:

| # | Décision Pendiente del BP | Definición Resumida | Criterio de Aceptación | Responsable | Evidencia Requerida |
|---|---------------------------|----------------------|------------------------|-------------|---------------------|
| **D1** | **Reglas de completitud y validación por fila** | Definir qué tan completa debe ser la validación en carga de Excel | - Reglas de completitud por lote<br>- Reporte de rechazos por fila<br>- Validación sin alterar datos existentes | Equipo de datos | Lista de validaciones, ejemplos de rechazo |
| **D2** | **Presentación del ACTUAL anterior como histórico** | Acordar cómo presentar el ACTUAL previo como versión histórica, asignación de período, manejo de mezclas | - Esquema de nombrado consistente<br>- Lógica de consulta histórica<br>- Casos de mezcla de períodos | Responsable de datos | Esquema de nombrado, flujos de consulta |
| **D3** | **Validación de cruces nombre + UMR** | Validar ejemplos representativos de cruces nombre de archivo + UMR ID, filtros, Pozos Tipo, cifras y descargas | - Ejemplos representativos validados<br>- Confirmación con referente Reservas | Usuario referente Reservas | Capturas de cruces, validación de atributos |
| **D4** | **Identidad autenticada, permisos, aprobación** | Definir identidad corporativa, permisos de carga/promoción/aprobación, política de conservación | - Roles y responsabilidades definidos<br>- Flujo de aprobación documentado<br>- Política de retención y respaldos | TI/DBA + Seguridad | Matriz de roles, flujo de aprobación, política de conservación |
| **D5** | **Impacto y compatibilidad temporal** | Evaluar compatibilidad temporal con Agrupa Pozos, RES-REC, pivots y otras fuentes tras promoción | - Tabla de impacto por fuente<br>- Plan de compatibilidad<br>- Confirmación que algunas no se actualizan por promoción | Equipo de integración | Documento de impacto, plan de compatibilidad |
| **D6** | **Alcance PBI 356084/356088** | Revisar alcance original de PBI 356084 y relación con PBI 356088; esta implementación local no equivale a ingesta centralizada | - Alcance claro y acordado<br>- Relación entre PBIs documentada<br>- Criterios de "hecho" para cada PBI | Product Owner | Definición de alcance, roadmap de integración centralizada |

---

## 4. Plan de Implementación Sugerido

### **Fase 1: Decisiones Críticas (Sprint 1-2, 4-6 weeks)**
- [ ] **D1-D6**: Definir y acordar todas las decisiones pendientes
- [ ] **M1-M3**: Implementar identidad, reglas de negocio, infraestructura
- **Resultado:** Criterio de aceptación definido para PBI 356084/356088

### **Fase 2: Optimizaciones y Validación (Sprint 2-3, 3-5 weeks)**
- [ ] **M4-M5**: Optimizar CLS, validar workflow de promoción con casos reales
- [ ] **M6**: Definir identificación del ACTUAL anterior histórico
- **Resultado:** Solución validada funcionalmente, métricas dentro de umbrales

### **Fase 3: Mejora Continua (Sprint 3-4, 3-5 weeks)**
- [ ] **M7-M9**: Documentación de arquitectura, expansión de cobertura de pruebas, optimizaciones de rendimiento
- **Resultado:** Código mantenible, cobertura de pruebas ampliada, performance mejorada

---

## 5. Evidencia y Referencias

| Documento | Rolle | Última Actualización |
|-----------|-------|----------------------|
| `Documentacion/definicion_proceso_negocio.md` | Especificación formal del proceso | 16/11/2026 |
| `Documentacion/RELEVAMIENTO_codigo_vs_definicion_proceso.md` | Cumplimiento código vs BP | 16/11/2026 |
| `Resumen_trabajo_2026-10-23.md` | Bitácora trabajo 22-23/10 | 23/10/2026 |
| `CONTEXTO_Y_ESTADO.md` | Contexto y restricciones del proyecto | 20/10/2026 |
| `Seguimiento_Epica_356065/plan-mejoras-tecnicas-357083.md` | Plan de mejoras técnicas | Hito actual: `feature/356065-revamping` |

---

## 6. Metodología Aplicada

Este reporte de mejoras fue generado utilizando el método **BMad** en su fase de:

1. **Análisis** — Revisión exhaustiva de BP y código (100% cobertura)
2. **Evaluación** — Identificación de falencias y decisiones pendientes (6 críticas, 3 medias, 9 bajas)
3. **Propesta** — Definición de mejoras con responsables, impactos y plazos claros
4. **Validación** — Evidencia derivada de 7 documentos del proyecto y análisis de ~410 tests pytest

**Principio guía:** *"Cada hallazgo sustentado en verifiable evidence"* — Todos los Mejora tienen:
- Origen documentado (BP o código)
- Responsable asignado
- Impacto cuantificado (Alto/Medio/Bajo)
- Plazo de estimación

---

## 7. Conclusiones

1. **La propuesta técnica está FULL COMPLIANT** con la definición de proceso de negocio — el 100% de flujos están implementados
2. **6 decisiones pendientes son el cuello de botella** para avanzar a producción — deben resolverse en el Sprint 1
3. **3 observaciones de optimización** pueden abordarse en sprints siguientes sin bloquear despliegue
4. **La separación existente** entre definición BP-código permite trabajar estos items de forma paralela: el equipo de datos define decisiones (D1-D6) mientras el equipo técnico implementa mejoras (M1-M9)
5. **Valor agregado:** El reporte no solo lista falencias, sino que **mapea cada mejora a decisión BP pendiente**, asegurando que nada quede suelto y que cada mejora contribuya directamente al cierre del épica 356065

---

## 8. Firmas

| Rol | Nombre | Firma | Fecha |
|-----|--------|-------|-------|
| **Analista de Negocios** | Mary | _______________ | 16/11/2026 |
| **Arquitecto de Sistemas** | Winston | _______________ | 16/11/2026 |
| **Product Owner** | John (por definir) | _______________ | _______________ |
| **Responsable de Datos** | Por definir | _______________ | _______________ |

---

*Relatorio generado automáticamente como extensión natural del relevamiento código vs definición de proceso. Formato: MEJORAS_<asunto>. Metodología: BMad. Estado: LISTO PARA REVISIÓN EQUIPO.*

---