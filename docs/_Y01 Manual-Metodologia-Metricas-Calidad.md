# Manual Divulgativo — Metodología, Fundamentos y Bases de las Métricas de Calidad

**Sistema evaluado:** `Declinador` (YPF)  
**Fecha:** 2026-12-01  
**Audiencia:** Dirección, PMO, Líderes de Reservorios/Desarrollo y Equipos de Ingeniería/IT.

---

## 1. ¿Para qué sirve esta metodología?

Evaluar la calidad de un software diciendo *"funciona bien"* o *"tiene deuda técnica"* es subjetivo y no permite priorizar presupuesto ni decidir si un sistema está listo para escalar.

Esta metodología traduce la **evidencia técnica real del código fuente** (archivos, consultas SQL, configuraciones, reglas de negocio y pruebas) en un **Índice Global de Calidad de 0 a 100** transparente, auditable y repetible. Su objetivo es responder tres preguntas ejecutivas:

1. **¿Dónde estamos parados hoy?** (*Línea base As-Is: `66,4 / 100 · Grado C+`*).
2. **¿Cuáles son los riesgos reales antes de escalar?** (ej. pasar a 10 usuarios concurrentes).
3. **¿Dónde conviene invertir las primeras horas para obtener el mayor impacto?** (*ROI de Calidad*).

---

## 2. Fundamentos y Estándares Internacionales

El modelo no es arbitrario: combina cuatro marcos de referencia reconocidos en la industria, adaptados al tamaño y naturaleza de `Declinador`:

| Marco / Estándar | Qué aporta a la medición | Cómo se refleja en `Declinador` |
|---|---|---|
| **ISO/IEC 25010** | Define las características objetivas de calidad de un producto de software. | Estructura las **7 dimensiones** del Scorecard (Funcionalidad, Seguridad, Concurrencia, Mantenibilidad, Confiabilidad, Operabilidad y Testabilidad). |
| **OWASP Top 10 & ASVS 4.0** | Estándar mundial de seguridad en aplicaciones web. | Evalúa autenticación (Windows Auth), control de acceso en backend (`SEC-01`), cifrado SQL (`SEC-03`), CSRF (`SEC-05`), XSS y headers HTTP (`SEC-04`). |
| **Principios SOLID & Métricas Estáticas** | Miden cuán fácil, barato y seguro es modificar el código sin romperlo. | Detecta *God Files* (`DeclinoV2.aspx` 8.279 líneas), mezcla de SQL en pantallas UI (88 `SqlCommand`) y tipado débil (`OptionStrict=Off`). |
| **PMI / Scrum (Factor de Foco 75%)** | Estándar de gestión de proyectos y estimación realista de esfuerzo. | Permite calcular las **horas reales** de cada mejora y medir el **retorno (puntos ganados por hora invertida)** en olas `P0`, `P1` y `P2`. |

**Regla de Oro (*Zero-Hallucination*):** Toda penalización o puntaje surge exclusivamente de hallazgos verificados en el repositorio (línea de código, configuración real o ausencia comprobada de un control).

---

## 3. Las 7 Dimensiones y su Ponderación

No todas las dimensiones pesan lo mismo. Se asignaron pesos que suman **100%** según el impacto directo sobre el negocio de YPF:

$$\text{Índice Global} = \sum_{i=1}^{7} (\text{Puntaje}_i \times \text{Peso}_i)$$

| Dimensión | Peso | ¿Por qué tiene este peso? | Qué se mide concretamente |
|---|---:|---|---|
| **1. Adecuación Funcional** | **20%** | Sin valor de negocio correcto, el resto no importa. | Cumplimiento de la spec DATAGMA, reglas SBVR, cobertura petróleo/gas y precisión matemática. |
| **2. Seguridad** | **20%** | Un fallo de acceso o exposición de datos frena cualquier pase a producción corporativa. | Control de acceso en servidor, cifrado en tránsito/reposo, CSRF, XSS y hardening `Web.config`. |
| **3. Concurrencia y Rendimiento** | **15%** | Clave para operar con 10 usuarios en paralelo sin congelamientos ni caídas. | Locks de sesión (`EnableSession`), `RCSI` en SQL, staging en RAM, `AddWithValue` y `ROWVERSION`. |
| **4. Mantenibilidad y SOLID** | **15%** | Determina cuánto cuesta evolucionar el sistema en los próximos años. | Tamaño de archivos/métodos, separación de capas, duplicación y `Option Strict`. |
| **5. Confiabilidad e Integridad** | **15%** | Protege los datos de reservas ante cortes de red, reintentos o errores inesperados. | Idempotencia de lotes, no destructividad, manejo de errores `Global.asax` y configuración regional (`culture`). |
| **6. Operabilidad y Despliegue** | **10%** | Mide cuán seguro y rápido es desplegar, diagnosticar y recuperar el sistema. | Compilación `Release`, rollback automático, retención de logs y reproducibilidad del repositorio. |
| **7. Testabilidad y Documentación** | **5%** | Asegura que el conocimiento no dependa de una sola persona (*bus factor*). | Cobertura de pruebas automatizadas (`DcaTest`) y documentación SDD (PRD, DER, ADRs, SPECs). |

---

## 4. Cómo se Puntúa y Qué Significa Cada Grado

### Mecánica de Puntuación (0 a 100 por Dimensión)
Cada dimensión parte de un techo teórico de **100 puntos** (práctica empresarial óptima) y descuenta puntos según la severidad y cantidad de brechas reales encontradas:
- **Hallazgo Crítico / Alto (`🔴`):** descuenta entre **6 y 14 puntos** en su dimensión (ej. un bypass de permisos en backend o ausencia de `RCSI` bajo concurrencia).
- **Hallazgo Medio (`🟠`):** descuenta entre **4 y 8 puntos** (ej. 166 `AddWithValue` o lotes sin idempotencia).
- **Hallazgo Bajo / Higiene (`🟡`):** descuenta entre **2 y 3 puntos** (ej. ajuste de permisos en `Diagnostico.aspx` o inventario SBOM).

Al remediar una brecha (tildándola en el **Simulador ROI** del Scorecard HTML), la dimensión recupera exactamente esos puntos (con tope en 100).

### Escala de Interpretación Ejecutiva

| Puntaje Global | Grado | Lectura Ejecutiva | Decisión Recomendada |
|---:|:---:|---|---|
| **90 – 100** | **`A`** | **Nivel Empresarial Robusto** | Listo para escalar y evolucionar con bajo costo de mantenimiento. |
| **75 – 89** | **`B+` / `A-`** | **Madurez Productiva Alta** | Apto para operar con **10+ usuarios concurrentes** con riesgo bajo. |
| **65 – 74** | **`C+` / `B`** | **Operativo con Riesgo Controlado** | *(Estado actual: `66,4`)* Funciona bien para uso acotado; cerrar **Ola P0** antes de escalar. |
| **< 65** | **`C` / `D`** | **Riesgo Operativo Elevado** | Requiere remediación prioritaria antes de ampliar usuarios o módulos. |

**Compuerta "Apto 10 Usuarios Concurrentes":** Se activa automáticamente cuando **Seguridad ≥ 75** y **Concurrencia ≥ 75** (independientemente de cuán alta sea la funcionalidad, un 92 en Funcionalidad nunca puede "tapar" una brecha crítica de Seguridad o Concurrencia).

---

## 5. El Concepto de ROI de Calidad (Por qué Empezar por `P0`)

El valor práctico de esta metodología está en comparar **horas invertidas vs. puntos ganados**:

| Ola de Remediación | Esfuerzo | Suba en Índice Global | ROI (Puntos por cada 10 hs) | Lectura Estratégica |
|---|---:|---:|---:|---|
| **Ola P0 (Inmediato)** | `11 hs` | `+13,6 pts` (`66,4 → 80,0`) | **`+12,4 pts / 10 hs`** | **Máximo retorno:** en menos de 2 días de trabajo el sistema pasa de `C+` a `B+` y queda apto para 10 usuarios. |
| **Ola P1 (Corto Plazo)** | `+43 hs` | `+8,3 pts` (`80,0 → 88,3`) | `+1,9 pts / 10 hs` | Consolida seguridad avanzada (CSRF/TLS/PBKDF2) y elimina contención de sesión/RAM. |
| **Ola P2 (Estructural)** | `+94 hs` | `+9,7 pts` (`88,3 → 98,0`) | `+1,0 pt / 10 hs` | Inversión a mediano plazo en SOLID, modularización frontend y tests CI para reducir costo de mantenimiento futuro. |

---

## 6. Ciclo de Gobierno Recomendado

1. **Línea Base:** congelar el puntaje inicial (`66,4 / 100`) como referencia del punto de partida.
2. **Re-evaluación por Hito:** al cerrar cada Ola (`P0`, `P1`, `P2`), verificar en código cada criterio de aceptación y actualizar el Scorecard.
3. **Regla de No Regresión:** ningún nuevo módulo o release debería bajar el puntaje de Seguridad o Concurrencia por debajo de `75`.
