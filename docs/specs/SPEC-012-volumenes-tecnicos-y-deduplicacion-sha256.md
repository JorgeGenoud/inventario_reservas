---
id: SPEC-012
title: Motor de Volúmenes Técnicos (FVU/FC, 3 Unidades, Preagregación v10) y Deduplicación SHA-256
status: IMPLEMENTED
updated_at: "2026-11-30"
related_adrs:
  - ADR-030
  - ADR-004
---

# SPEC-012 — Motor de Volúmenes Técnicos y Deduplicación SHA-256

## 1. Motor de Volúmenes Técnicos (`backend/src/domain/services/tecnicos_domain_service.py`)

### 1.1 Sistemas de Unidades (`UNIT_SYSTEM_STRATEGIES`)

| Sistema | Líquidos (`Primaria`, `Condensado`, `NGL`, `Gasolina`) | Gas (`Gas Libre`, `Gas Disuelto`) | Columna Total BOE |
|---|---|---|---|
| **Volumen Métrico** | `Km3` (`factor = 1.0`) | `Mm3` (`factor = 1.0`) | No |
| **Volumen Imperial** | `kbbl` (`factor = 6.28935`) | `MMscf` (`factor = 35.3146667`) | No |
| **Volumen BOE** | `KBOE` (`factor = 6.28935`) | `KBOE` (`factor = 6.28935`) | Sí (`Total general [KBOE]`) |

### 1.2 Horizontes y Filtros Cruzados (`TecnicosQueryCriteria`)
- **Horizontes:** `FIN DE VIDA UTIL` vs. `FIN DE CONCESION` (divide los volúmenes en **Principal** y **`POST FC`** usando la fecha de Fin de Concesión parseada por `_parse_fc_ym`; los registros con fecha inválida/`NULL` o `periodo_ym <= fc_ym` permanecen en Principal).
- **Filtros cruzados:** `marco` (`SEC`/`PRMS`), `archivos` (archivo fuente Agrupa Pozos), `documentos` (Pozo/Perfil), `categorias` (`Cat_Actual`), rango `inicio_mes` / `fin_mes`, `profile_rate_mode` (`Volumen mensual` / tasa diaria), `include_post_fc_profiles`, `include_full_data`.
- **Salidas:** Resumen corporativo agrupado por `AdR + Cat_Actual + TOTAL`, perfiles mensuales/diarios (total y por categoría) y exportación dedicada vía `POST /api/v1/masters/tecnicos/export` (TXT / Excel).

### 1.3 Aceleración por Preagregación (`v10_agrupa_pozos_summary_and_catalog.py`)
- **`agrupa_pozos_archivos`:** Índice único `(release_id, marco_code, source_filename)` con `registros_count` para poblar selectores de archivos sin escanear `agrupa_pozos_volumenes_tecnicos`.
- **`agrupa_pozos_volumenes_resumen`:** Agregación por `(release_id, marco_code, source_filename, umr_id, cat_actual, fecha_periodo, anio_produccion)` con los 6 caudales sumados y `registros_count`.
- **Nota de ruteo:** Cuando hay filtros a nivel de `documento`/pozo individual o lotes históricos anteriores a `v10` sin resumen poblado, las consultas deben operar sobre la tabla de detalle `agrupa_pozos_volumenes_tecnicos`.

## 2. Deduplicación Idempotente por SHA-256 (`backend/src/infrastructure/deduplication.py`)

> **Estado de integración (30/11/2026):** `Sha256DeduplicationService` y `load_inventory_deduplicated.py` están implementados y probados al 100 % de forma aislada, pero **aún no se encuentran montados en `backend/main.py` ni cableados en `POST /api/v1/jobs/ingestion`**.

- **Puerto de dominio:** `IDeduplicationService` (`backend/src/domain/ports/deduplication_port.py`).
- **Implementación:** `Sha256DeduplicationService(session_factory=None)`:
  - `compute_sha256(file_path)`: hashing streaming en bloques de 64 KB.
  - `is_duplicate(file_sha256, domain_code, marco_code, ejercicio_anio, quarter_code)`: retorna `True` si existe en `lotes_carga_maestros` un lote con `status_code NOT IN ('DRAFT', 'REJECTED')` y misma tupla + `sha256_manifest`.
  - `get_existing_release(...)`: retorna el `release_id` existente para evitar recargas redundantes.

## 3. Verificación

- `backend/tests/test_tecnicos_domain_service.py`: **100 % aprobados**.
- `backend/tests/test_deduplication.py` y `backend/tests/test_deduplication_phase3.py`: **100 % aprobados** (inyección `session_factory` vía DIP en `Sha256DeduplicationService`, ejecución 100 % offline sin BD viva).
