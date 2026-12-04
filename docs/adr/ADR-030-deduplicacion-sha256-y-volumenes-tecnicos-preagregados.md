# ADR-030 — Deduplicación Idempotente por SHA-256 y Motor de Volúmenes Técnicos con Preagregación (`v10`)

- **Estado:** `ACCEPTED / IMPLEMENTED` *(componente de deduplicación pendiente de cableado en el router principal)* — Actualizado: `2026-11-30`
- **Previene:** duplicación silenciosa de lotes cuando un usuario vuelve a subir el mismo archivo en el mismo período; escaneos completos de millones de filas en `agrupa_pozos_volumenes_tecnicos` para poblar catálogos y resúmenes ejecutivos; discrepancias de conversión de unidades y horizontes de concesión en Volúmenes Técnicos.

## Contexto

1. **Duplicación en Ingesta:** Sin verificación criptográfica por período, reintentos o resubidas accidentales del mismo archivo Excel pueden crear lotes redundantes.
2. **Escala y Complejidad de Volúmenes Técnicos (`02-Agrupa Pozos`):** La tabla `agrupa_pozos_volumenes_tecnicos` almacena millones de filas (6 fluidos × meses × documentos). Consultar el detalle para listar archivos disponibles o resumir volúmenes por UMR degradaba la latencia.

## Decisión

1. **Deduplicación Idempotente por SHA-256 (`IDeduplicationService`):** `Sha256DeduplicationService` calcula el hash SHA-256 en streaming y verifica en `lotes_carga_maestros` si ya existe un lote no descartado (`status_code NOT IN ('DRAFT', 'REJECTED')`) para `(domain_code, marco_code, ejercicio_anio, quarter_code, sha256_manifest)`. Si ya existe, devuelve su `release_id` y evita la reingesta; si el mismo archivo se sube en otro período, se procesa normalmente.
   - **Estado real de integración:** El servicio (`deduplication.py`) y el caso de uso (`load_inventory_deduplicated.py`) están implementados y probados al 100 % en aislamiento, pero **aún no están cableados en `backend/main.py` ni en `POST /api/v1/jobs/ingestion`**.
2. **Tablas Auxiliares de Catálogo y Preagregación (`v10`):** Se incorporan `agrupa_pozos_archivos` (catálogo único por lote/marco/archivo) y `agrupa_pozos_volumenes_resumen` (preagregación por UMR, categoría y período) para servir selectores y resúmenes en tiempos inferiores a un segundo.
3. **Servicio de Dominio Puro para Volúmenes Técnicos (`tecnicos_domain_service.py`):** Encapsula los 3 sistemas de unidades (Métrico, Imperial, BOE), el corte por horizonte (`FIN DE VIDA UTIL` vs. `FIN DE CONCESION` + `POST FC`), perfiles mensuales/diarios y exportación dedicada (factores numéricos y reglas detalladas en [SPEC-012](../specs/SPEC-012-volumenes-tecnicos-y-deduplicacion-sha256.md)).

## Consecuencias

- **Pro:** Consultas de Volúmenes Técnicos y listados de archivos en latencias inferiores a un segundo; reglas de conversión y corte de concesión 100 % probadas en aislamiento (`test_tecnicos_domain_service.py`); `Sha256DeduplicationService` soporta inyección de `session_factory` (DIP) y cuenta con cobertura unitaria 100 % aprobada (`test_deduplication.py` y `test_deduplication_phase3.py`).
- **Con / Pendientes:** Durante la ingesta de `02-Agrupa Pozos`, el adaptador debe mantener sincronizadas las tablas `agrupa_pozos_volumenes_tecnicos`, `agrupa_pozos_archivos` y `agrupa_pozos_volumenes_resumen` dentro de una misma transacción. Queda pendiente cablear `IDeduplicationService` en el flujo activo de ingesta (`async_ingestion.py`) y documentar el ruteo resumen vs. detalle para lotes históricos anteriores a `v10`.

## Trazabilidad en Código

- `backend/src/domain/ports/deduplication_port.py`, `backend/src/infrastructure/deduplication.py`, `backend/src/application/use_cases/load_inventory_deduplicated.py`
- `backend/src/domain/services/tecnicos_domain_service.py`
- `backend/src/infrastructure/persistence/models.py` (`AgrupaPozosArchivoModel`, `AgrupaPozosVolumenResumenModel`)
- `alembic/versions/v10_agrupa_pozos_summary_and_catalog.py`
- `backend/src/application/use_cases/masters_pipeline.py` (`/masters/tecnicos`, `/masters/tecnicos/export`)
