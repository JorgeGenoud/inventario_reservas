# Cronómetro del Comité: Timeline Sprint Sprints

Este documento define los sprints del comité con objetivos, artefactos clave y entregables para el proyecto de migración Streamlit → FastAPI + React.

## Hoja de Resumen de Sprints

| Sprint | Duración | Épica | Objetivo | Miembro Principal | Confianza |
|--------|----------|------|--------|-----------------|----------|
| **Sprint 0** | 3 días | FUNDAMENTACIÓN HEXAGONAL | Estructurar dominios y puertos, configuración DB. | Arquitecto | ✅ TESTED |
| **Sprint 1** | 5 días | CASOS DE USO NÚCLEO | Implementar 3 casos de uso críticos. | Ingeniero Senior | ⏳ IN PROGRESS |
| **Sprint 2** | 5 días | LAYERS DEL API | Endpoints FastAPI y documentación. | Desarrollador Backend | ⏳ PENDING |
| **Sprint 3** | 5 días | INICIO DEL FRONTEND | Hooks puros y componentes UI base. | Ingeniero Frontend | ⏳ PENDING |
| **Sprint 4** | 4 días | ESPECTÁCULO INTEGRACIÓN | Integrar todo, tests E2E, iniciar despliegue. | Team Lead | ⏳ PENDING |
| **Sprint 5** | 4 días | VERSIONADO Y DESPLIEGUE | Lanzamiento, documentación final, seguimiento. | Arquitecto | ⏳ PENDING |

## Sprint por Sprint Detalles

### Sprint 0 – Fundamentación Hexagonal ✅

**Completado el: 17 de noviembre de 2026**
**Miembro del equipo:** Arquitecto 

**Objetivos:**
- [x] Definir 5 capas: dominio, puertos, adapatadores, aplicación, infraestructura.
- [x] Definir 17 entidades/value-objects para 17 reglas de negocio.
- [x] Mapear los 37 `FILTER_KEYS` a interfaces.
- [x] Configurar repositorio MariaDB y SQLAlchemy.

**Artifacts Generados:**

| Nombre del Artifacto | Ruta | Propósito |
|---------------------|------|---------|
| `src/domain/entities/` | `src/domain/entities/` | Clases básicas de entidades pure, sin imports externos. |
| `src/ports/interfaces.py` | `src/ports/interfaces.py` | Contratos como `IInventoryRepository`, `ISourceValidator`. |
| `src/infrastructure/database/` | `src/infrastructure/database/` | Conexión, `get_db` dependency, Almacenamiento en caché. |
| `src/application/use-cases/` | `src/application/use-cases/` | Case studies puros, sin conocimiento de frameworks. |
| `src/adapters/` | `src/adapters/` | Implementaciones con `repository` (SQLAlchemy), `adapters` export. |

**Enfoque de Testing**
- Unit tests para caso de uso y dominio: 100% coverage.
- Configuración de miitea base de datos SQLite para tests.

**Próximos Pasos**
- Sprint 1 – Empezar con casos de uso; comprobar que todo el wiring funciona sin lógica de negocio.

---

### Sprint 1 – Casos de Uso Núcleo

**En curso del: 18 de noviembre al 22 de noviembre, 2026**
**Miembro del equipo:** Ingeniero Senior 

**Objetivos:**
- [ ] Implementar `load_inventory_use_case`, `promote_inventory_use_case`, `export_data_use_case`, `filter_data_use_case`.
- [ ] Escribir integration tests para cada caso de uso con repositorio mock.
- [ ] Verificar que los casos de uso de la capa de negocio se comunican a través de interfaces puros.

**Artefactos por Crear:**

| Nombre del Artifacto | Ruta | Propósito |
|---------------------|------|---------|
| `src/application/use-cases/load_inventory.py` | `src/application/use-cases/` | Validar + normalizar + filtrar pipeline. |
| `src/application/use-cases/promote_inventory.py` | `src/application/use-cases/` | Construir plan + ejecución + verificación de SHA-256. |
| `src/application/use-cases/export_data.py` | `src/application/use-cases/` | Generar 14 formatos Excel + 2 TXT. |
| `src/application/use-cases/filter_data.py` | `src/application/use-cases/` | Aplicar los 37 filtros dinámicamente. |

**Características del Testing**
- Detectar cada caso de uso con el mock del repositorio apropiado.
- Comprobar el éxito del error: lanzar excepciones para entradas inválidas.
- Ejecutar cada caso de uso al menos con dos escenarios (normal y error).

**Requisitos Previos**
- Todos los casos de uso de la Capa 1: instalación y compilación exitosas.
- Arquitectura hexagonal en su lugar; un repositorio configurado (SqlAlchemy).
- Todas las tests unitarias de la capa de dominio ya pasaron en Sprint 0.

**Próximos Pasos**
- Después del Sprint 1: Validar que los casos de uso de la capa de negocio sean aislados, y separando completamente de cualquier conocimiento del framework.
- Después del Sprint 2: Integrar casos de uso con endpoints FastAPI.

---

### Sprint 2 – Capas del API

**Planificado para: 25 de noviembre al 29 de noviembre, 2026**
**Miembro del equipo:** Desarrollador Backend 

**Objetivos:**
- [ ] Implementar endpoints FastAPI que orquestran los casos de uso.
- [ ] Escribir la documentación OpenAPI y la muestra de interacción usando Swagger UI.
- [ ] Integrar la autenticación básica con JWT.

**Artefactos:**

| Nombre del Artifacto | Ruta | Propósito |
|---------------------|------|---------|
| `api/v1/endpoints/inventory.py` | `api/v1/endpoints/` | `POST /api/v1/inventory/load`. |
| `api/v1/endpoints/promotion.py` | `api/v1/endpoints/` | `POST /api/v1/promotion/plan`, `POST /api/v1/promotion/execute`. |
| `api/v1/endpoints/export.py` | `api/v1/endpoints/` | `GET /api/v1/export/excel/{format}`, `GET /api/v1/export/txt/{format}`. |
| `api/v1/endpoints/sources.py` | `api/v1/endpoints/` | `POST /api/v1/sources/validate`. |
| `api/v1/schemas/` | `api/v1/schemas/` | Todas las clases Request/Response Pydantic. |

**Características del Testing**
- Enviar peticiones al API, asegurando que la request parseada por FastAPI, el caso de uso invocado.
- Todas las tests de integración deben pasar en el test client.
- Objetivo: Mínimo 100% de coverage de endpoints.

**Requisitos Previos**
- Casos de uso completos (Sprint 1).
- Repositorio implementado (Sprint 0).
- Tabla `proyecto` apropiada con permisos (PREREQUISITO MIEDAMENTE).

**Próximos Pasos**
- Después del Sprint 2: Integrar APIs con hooks del lado del cliente React.
- Después del Sprint 3: Añadir testing end-to-end con Playwright.

---

### Sprint 3 – Inicio del Frontend

**Planificado para: 2 de diciembre al 6 de diciembre, 2026**
**Miembro del equipo:** Ingeniero Frontend 

**Objetivos:**
- [ ] Implementar hooks puros: `useFilterState`, `useNavigationState`, `usePromotionWizard`.
- [ ] Crear 3 componentes básicos: `<Nav>`, `<MetricCard>`, `<FilterPanel>`.
- [ ] Configurar state con `Zustand` con persistencia en localStorage.

**Artefactos:**

| Nombre del Artifacto | Ruta | Propósito |
|---------------------|------|---------|
| `src/react/hooks/useFilterState.ts` | `src/react/hooks/useFilterState.ts` | State para los 37 filtros. |
| `src/react/hooks/useNavigationState.ts` | `src/react/hooks/useNavigationState.ts` | State de navegación: sección + tab. |
| `src/react/hooks/usePromotionWizard.ts` | `src/react/hooks/usePromotionWizard.ts` | Wizard de 5 pasos. |
| `src/react/components/Nav.tsx` | `src/react/components/Nav.tsx` | Control de navegación. |
| `src/react/components/MetricCard.tsx` | `src/react/components/MetricCard.tsx` | Muestra de KPI. |
| `src/react/components/FilterPanel.tsx` | `src/react/components/FilterPanel.tsx` | Aplicar filtros. |

**Características del Testing**
- Unit tests para hooks: Combinar con la configuración y verificar el cambio.
- Integración de snapshot: Confirmar que renderiza un componente.
- Todas las stories de diseño en Storybook para componentes UI.

**Requisitos Previos**
- All API endpoints implementados (Sprint 2).
- Todas las validaciones listadas en los RELEVAMIENTOS están unitariamente probadas (Sprint 1).

**Próximos Pasos**
- Después del Sprint 3: Refactorizar data fetch a `useSWR` o `React Query`.
- Después del Sprint 4: Completar todas las remaining screens del backend.

---

### Sprint 4 – Integración Total y Compatibilidad

**Planificado para: 9 de diciembre al 13 de diciembre, 2026**
**Miembro del equipo:** Team Lead 

**Objetivos:**
- [ ] Integrar todos los componentes del frontend con endpoints FastAPI.
- [ ] Implementar el círculo de comentarios intermitente `StaleIndicator`.
- [ ] Completar todos los componentes restantes listados en `RELEVAMIENTO_componentes.md`.
- [ ] Escribir end-to-end tests para los 5 escenarios de benchmark.

**Artefactos:**

| Nombre del Artifacto | Ruta | Propósito |
|---------------------|------|---------|
| `tests/e2e/` | `tests/e2e/` | Escenarios de Playwright para el flujo completo. |
| `tests/performance/` | `tests/performance/` | Mediciones de LCP, FID, CLS para cada sección. |
| `Dockerfile`s | `Dockerfile` | Crear imágenes del contenedor para FastAPI + React. |
| `docker-compose.yml` | `docker-compose.yml` | Servicio con MariaDB, Nginx. |

**Características del Testing**
- End-to-end: Complete a promotion flow, data load, y export utilizando la API real.
- Performance: Validar que todas las métricas están por debajo de thresholds (<20% overhead vs Streamlit).
- Reporte de CI: Guardar el Informe de Test a GitHub como artefacto.

**Prereqs**
- El frontend y el backend están completamente implementados.
- Benchmarks de performance de referencia en todos los endpoints.
- Las matrices base de datos SQLite están en CI, respaldadas por la base de datos de producción.

**Próximos Pasos**
- Después del Sprint 4: Ejecutar el despliegue en los servicios Azure (ACI/AKS).
- Después del Sprint 5: Finalizar la documentación y cierre del epic.

---

### Sprint 5 – Versionado y Despliegue

**Planificado para: 16 de diciembre al 20 de diciembre, 2026**
**Miembro del equipo:** Arquitecto 

**Objetivos:**
- [ ] Limpiar todas las variables no utilizadas y optimización de código innecesario.
- [ ] Escaparate completo: Documentación, versión, utilidades de despliegue.
- [ ] Confirmar que la prueba inicial del despliegue escalable con CI/CD funciona.

**Artefactos:**

| Nombre del Artifacto | Ruta | Propósito |
|---------------------|------|---------|
| `CHANGELOG.md` | `CHANGELOG.md` | Registro de cambios semántico. |
| `README.md` | `README.md` | Reglas de instalación y contribución. |
| `CONTRACT_API.md` | `CONTRACT_API.md` | Descripción del esquema OpenAPI. |
| `ARCHITECTURE_DECISIONS.md` | `ARCHITECTURE_DECISIONS.md` | Decisiones arquitectónicas y decisiones técnicas. |

**Características del Testing**
- Verificar que la documentación está actualizada con el flujo actual.
- Correr los tests CI en la rama `main`.
- Garantizar que el último paso del CI sea el despliegue en staging.

**Próximos Pasos**
- Después del Sprint 5: Solo mantenimiento y operaciones.
- Propocionar el monitoreo de producción, logs y alerting para el equipo.

---

## Listo Para Entregar

**Todos los artefactos se almacenarán en el repositorio dentro de la carpeta `artifacts/`**,
**con tags de verificación de versionado y commits de commit por sprint.

**Garantía de Sprints:**

1. **Cada sprint** incluye *Entry Criteria* (requisitos previos) *and Exit Criteria* (entregables relevantes).
2. **Sin deuda técnica:** Todos los archivos verificados pasan las pruebas unitarias.
3. **Progreso continuo:** Los entregables generados en cada sprint se complementan con el siguiente Sprint.
4. **Seguimiento:** Las listas de verificación de progreso de cada sprint son auditadas por el equipo.

**Fin del Cronómetro.**