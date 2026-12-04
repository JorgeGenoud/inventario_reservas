# ADR-004 — Modelo Relacional Portable Dual-DBMS (`DER_v1` en Castellano, `v15`): Maestros Periódicos vs. Maestros Globales Siempre Vigentes

- **Estado:** `ACCEPTED / IMPLEMENTED` — Actualizado: `2026-11-30`
- **Previene:** mezclar maestros sin temporalidad (`Pivot`, `KMZ`, `PA`) dentro del ciclo de versionado trimestral `Año`/`Q`; concentrar hechos en JSON crudo sin índices relacionales; acoplar el esquema a un único DBMS; divergencias de nombres de constraints/índices o de semántica `UNIQUE` con valores `NULL` entre MariaDB y SQL Server.

## Contexto

El sistema migró desde un almacenamiento heredado en Excel/JSON hacia un modelo relacional normalizado que debe operar con paridad estricta en **MariaDB 10.6+/11.x** y **Microsoft SQL Server 2019/2022/Azure SQL** (ver [ADR-027](ADR-027-persistencia-dual-dbms-mariadb-sqlserver.md)).

## Decisión

El modelo relacional (**19 tablas físicas** / 19 modelos SQLAlchemy 2.0 en `models.py`, migrado hasta **`v15_seed_app_config`**) utiliza tipos portables unificados (`types.py`) y separa estrictamente las tablas en cuatro grupos:

1. **Versionado y Auditoría (2 tablas):** `lotes_carga_maestros` y `auditoria_promocion_lotes`. Un único lote `ACTUAL` por `(domain_code, marco_code)` queda garantizado mediante `active_actual_key NVARCHAR(45) NULL` + índice único filtrado `UQ_lotes_carga_maestros_active_actual_key` (`WHERE active_actual_key IS NOT NULL` en SQL Server, `v12`).
2. **Maestros Periódicos con `ejercicio_anio` y `quarter_code` (`Q1..Q4`) (9 tablas):**
   - `01-Inventarios`: `inventarios_libros`, `inventarios_pozos`, `inventarios_poligonos_libros`.
   - `02-Agrupa Pozos`: `agrupa_pozos_curvas`, `agrupa_pozos_curvas_meses`, `agrupa_pozos_volumenes_tecnicos`, `agrupa_pozos_archivos` (`v10`), `agrupa_pozos_volumenes_resumen` (`v10`).
   - `03-RES-REC`: `resrec_balances`.
3. **Maestros Globales Siempre Vigentes sin `release_id` (7 tablas):**
   - `00-Archivos_Pivot`: `archivos_pivot_hub_adr`, `archivos_pivot_gor_poti`, `archivos_pivot_equivalencia_niveles`, `archivos_pivot_pozos_pd_ref`.
   - `05-PA`: `pa_pozos` (desacoplado de `lotes_carga_maestros` desde `v8`).
   - `04-Poligonos KMZ`: `poligonos_kmz_capas`, `poligonos_kmz_vertices` (desacoplados desde `v8`).
4. **Configuración Global Documental Cero-DDL (1 tabla):** `app_config` (`nombre NCHAR(50) PK`, `datos JSON_PORTABLE NOT NULL` — alias de `PortableJSON` — con `CHECK (ISJSON(datos)=1)` en SQL Server / `CHECK (JSON_VALID(datos))` en MariaDB, `v13` + seed idempotente `v15`, ver [ADR-024](ADR-024-configuracion-global-app-config-singleton-document-storage.md)).

*(Verificación aritmética: `2 + 9 + 7 + 1 = 19` tablas físicas).*

Toda columna usa `types.py` y `NAMING_CONVENTION` (`PK_*`, `FK_*`, `UQ_*`, `CK_*`, `IX_*`). Se mantienen alias de compatibilidad en inglés al final de `models.py`.

## Alternativas Consideradas

1. **Esquema NoSQL / Documental:** Elimina integridad referencial, índices compuestos y joins atómicos.
2. **Esquema híbrido con `raw_data JSON` (legacy):** Impide indexación sobre coordenadas/categorías/años y obliga a parsear JSON en memoria.
3. **Columna virtual `GENERATED ALWAYS AS`:** Propietaria e incompatible entre motores; reemplazada en `v9` por `active_actual_key` gestionada en aplicación + índice filtrado en `v12`.

## Consecuencias

- **Pro:** 19 tablas 100 % portables MariaDB ↔ SQL Server; integridad referencial con prevención de `Msg 1785` (`ON DELETE NO ACTION` en rutas secundarias); tablas preagregadas `v10` aceleran Volúmenes Técnicos; precisión temporal de microsegundos (`v14`).
- **Con:** Todo cambio de esquema exige migración Alembic idempotente probada para ambos dialectos y validada con `dba-mariadb` / `dba-sqlserver` (`docs/AGENTS.md`).

## Trazabilidad en Código

- `backend/src/infrastructure/persistence/models.py`
- `backend/src/infrastructure/persistence/types.py`
- `alembic/versions/initial_initial_schema.py` → `alembic/versions/v15_seed_app_config.py`
