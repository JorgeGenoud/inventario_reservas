# ADR-001 — Arquitectura Hexagonal (Ports & Adapters) como Paradigma de Diseño

- **Binds:** `all` (capa de dominio, aplicación, infraestructura, frontend)
- **Prevents:** acoplamiento directo entre capas, acoplamiento a frameworks específicos, imposibilidad de cambiar adaptadores de storage/I/O sin tocar el dominio
- **Rule:** El sistema se divide estrictamente en 3 anillos concéntricos: `domain` (entidades, value objects, puertos, servicios puros, motores), `application` (casos de uso, DTOs, contenedores DI), `infrastructure` (adaptadores FastAPI, lectores de archivos, persistencia DB, caché). Todo el código de negocio vive en `domain` y `application` sin importar librerías de infraestructura. Los puertos (`Protocol`/interfaces) definen los contratos; los adaptadores los implementan. La inyección de dependencias ocurre vía `MastersDependencyContainer`.
- **Status:** [ADOPTED] — 19/11/2026, verificado en `backend/src/`

## Alternativas Consideradas

1. **Arquitectura en capas tradicional (Controller → Service → Repository):** Simpler pero acopla más fuertemente cada capa a la siguiente. Requiere más refactorización al cambiar frameworks.
2. **Monolito (app.py actual de Streamlit):** Todo mezclado en 33.200 líneas. Imposible testear aisladamente, cambiar storage, o exponer vía API sin reescribir.
3. **Microservicios:** Over-engineering para un sistema de esta escala. Añade complejidad de red, despliegue y consistencia de datos sin beneficio claro.

## Consecuencias

- **Pro:** Dominio puro y testable sin FastAPI, sin DB, sin archivos. Cambiar de MariaDB a PostgreSQL = cambiar solo los repositorios. Cambiar de openpyxl a fastexcel = cambiar solo los adaptadores de lectura.
- **Con:** Mayor boilerplate inicial (Protocol definitions, contenedores DI, DTOs). Requiere disciplina para no violar las dependencias.
- **Adopción:** 100% implementada y verificada en `C:\proyectos\new_mapeo\backend\src/`. 8 puertos de loader + 8 puertos de repository + 13 entidades + 8 servicios de dominio + 6 adaptadores de infraestructura + 19 casos de uso.
