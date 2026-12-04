# Plan de Trabajo: Paridad Dual-DBMS (`reference_quarter`) entre MariaDB y SQL Server

## Diagnóstico Arquitectónico y DBA

Tras el análisis en profundidad del código actual —cruzando los 9 puertos hexagonales en [master_repositories.py](file:///C:/proyectos/new_mapeo/backend/src/domain/ports/master_repositories.py), sus implementaciones en [mariadb_repositories.py](file:///C:/proyectos/new_mapeo/backend/src/infrastructure/persistence/mariadb_repositories.py) y [sqlserver_repositories/](file:///C:/proyectos/new_mapeo/backend/src/infrastructure/persistence/sqlserver_repositories), el modelo ORM [models.py](file:///C:/proyectos/new_mapeo/backend/src/infrastructure/persistence/models.py) y la suite de contratos— **se confirma que el problema existe en el código actual** y se identificó su alcance exacto.

### Hallazgos Confirmados

| Severidad | Componente | Problema Detectado | Impacto en SQL Server |
| :--- | :--- | :--- | :--- |
| **P0 (Crítico)** | `SqlServerReleaseRepository.resolve_effective_releases` | Falta parámetro `reference_quarter: Optional[str] = None` y filtros por `(ejercicio_anio, quarter_code)` en modos `ACTUAL` e `HISTORICO`. | `TypeError` → **HTTP 500** inmediato en `/api/v1/masters/tecnicos`, `/api/v1/masters/resrec`, `/api/v1/inventory` y `/api/v1/masters/versions`. |
| **P0 (Crítico)** | `SqlServerReleaseRepository.upsert_period_release` | Falta `reference_quarter`, guardia de períodos futuros (`> (ref_year, ref_q)` sin `DRAFT`) y cálculo trimestral de `is_hist` / `should_be_actual`. | `TypeError` → **Falla toda ingesta periódica** en `/api/v1/jobs/ingestion` y `load_inventory.py`. |
| **P0 (Crítico)** | `SqlServerReleaseRepository.list_historical_tree` | Falta `reference_quarter`, filtro histórico por trimestre y **ordena trimestres ascendente** (`['Q1', 'Q2']`) en lugar de descendente (`['Q2', 'Q1']`). | `TypeError` → **HTTP 500** en `/api/v1/masters/versions` + orden inconsistente con MariaDB (`LOGICA_x_Q`). |
| **P1 (Arquitectura)** | `master_repositories.py` (Ports) | Drift de firmas en `IReleaseRepositoryPort` (`as_draft`, `reference_year`, `list_draft_summary`), `ITechnicalVolumeRepositoryPort` y `IPivotMasterRepositoryPort`. | Los contratos `Protocol` no reflejan la interfaz real consumida por los casos de uso. |
| **P1 (QA / Regresión)** | `test_repository_contracts.py` y `test_quarter_rollover.py` | `test_period_rules_brecha_1_and_2_with_sqlite` solo prueba `MariaDbReleaseRepository`; no existe test automático de paridad de firmas (`inspect.signature`) entre MariaDB y SQL Server. | Los 22 tests pasan en verde aun con SQL Server roto. |

> [!NOTE]
> **Verificación de los otros 8 repositorios:** La introspección automática de firmas confirmó **0 diferencias** entre MariaDB y SQL Server en `Inventory`, `TypeWell`, `TechnicalVolume`, `ResRec`, `Pivot`, `Kmz`, `Config` y `PA`. El desfasaje en runtime está 100% acotado a `SqlServerReleaseRepository`.

### Evaluación DBA (MariaDB vs SQL Server)

- **DDL / Migraciones:** **No se requiere migración de esquema ni cambios en Alembic.** La tabla `lotes_carga_maestros` ya cuenta con:
  - `ejercicio_anio` (`SMALLINT`), `quarter_code` (`NCHAR(2)`), `marco_code` (`NCHAR(10)`), `status_code` (`NVARCHAR(15)`), `domain_code` (`NVARCHAR(30)`).
  - Índice compuesto `IX_lotes_carga_maestros_lookup (domain_code, marco_code, status_code, ejercicio_anio, quarter_code)`.
  - Índice único filtrado en SQL Server `UQ_lotes_carga_maestros_active_actual_key (active_actual_key) WHERE active_actual_key IS NOT NULL`.
- **SARGabilidad T-SQL (`dba-sqlserver`):**
  - Las comparaciones `ejercicio_anio < ref_year OR (ejercicio_anio = ref_year AND quarter_code < ref_q)` y `quarter_code = ref_q` operan directo sobre la columna sin aplicar `RTRIM()`/`LTRIM()` en SQL, preservando SARGabilidad sobre `IX_lotes_carga_maestros_lookup`.
  - Como `quarter_code` es `NCHAR(2)` y los valores normalizados son exactamente 2 caracteres (`'Q1'`–`'Q4'`), el orden lexicográfico coincide exactamente con el orden cronológico trimestral.
  - Se mantiene `strip_fixed_char(...)` en Python al leer `marco_code` (`NCHAR(10)`) y `quarter_code` (`NCHAR(2)`).
- **Concurrencia y Aislamiento (`dba-mariadb` + `dba-sqlserver`):**
  - En MariaDB (InnoDB, `REPEATABLE READ`), `.with_for_update()` emite `FOR UPDATE`.
  - En SQL Server (2019/2022/Azure SQL; `RCSI` recomendado), `.with_for_update()` compila a `WITH (UPDLOCK, ROWLOCK)`.
  - Se conserva el `db.flush()` inmediato tras nulificar `active_actual_key = None` en el lote `ACTUAL` anterior para evitar colisiones con el índice único filtrado en SQL Server.

```mermaid
flowchart LR
    UC["Use Cases<br/>(masters_pipeline, async_ingestion, load_inventory)"]
    PORT["IReleaseRepositoryPort<br/>(reference_quarter)"]
    MDB["MariaDbReleaseRepository<br/>✅ Implementado"]
    SQL["SqlServerReleaseRepository<br/>❌ Sin reference_quarter"]
    TESTS["Contract & Parity Tests<br/>(inspect.signature + Dual-DBMS)"]

    UC --> PORT
    PORT --> MDB
    PORT --> SQL
    TESTS -. "Fase 3: Bloquea drift en CI" .-> MDB
    TESTS -. "Fase 3: Bloquea drift en CI" .-> SQL
```

---

## Plan de Trabajo por Fases

### Fase 1 — Paridad Crítica en `SqlServerReleaseRepository` (P0)

#### [MODIFY] `backend/src/infrastructure/persistence/sqlserver_repositories/sqlserver_release_repository.py`

1. **Imports:** Agregar `and_` a `from sqlalchemy import and_, delete, or_, select, update`.
2. **`upsert_period_release` (L90–L183):**
   - Agregar parámetro `reference_quarter: Optional[str] = None` (antes de `as_draft: bool = False`, idéntico a `MariaDbReleaseRepository`).
   - Normalizar `ref_q = self._normalize_quarter(reference_quarter) if reference_quarter else None`.
   - Cuando `ref_q is not None`:
     - Si `not as_draft and (anio, q_norm) > (ref_year, ref_q)`: lanzar `ValueError` exigiendo modo `DRAFT`.
     - Calcular `is_hist = (anio, q_norm) < (ref_year, ref_q)`.
     - Calcular `should_be_actual = ((anio, q_norm) == (ref_year, ref_q))` (con fallback a la lógica previa por año cuando `ref_q is None`).
3. **`resolve_effective_releases` (L256–L350):**
   - Agregar parámetro `reference_quarter: Optional[str] = None`.
   - Normalizar `ref_q = self._normalize_quarter(reference_quarter) if reference_quarter else None`.
   - En modo `HISTORICO` con `ref_q is not None`:
     - Filtrar por `or_(ejercicio_anio < ref_year, and_(ejercicio_anio == ref_year, quarter_code < ref_q))`.
     - Si se pide `(ejercicio_anio, quarter_code)` explícito y `(req_anio, req_q) >= (ref_year, ref_q)`, retornar `[]`.
     - Si se pide solo `ejercicio_anio` y `req_anio > ref_year`, retornar `[]`.
   - En modo `ACTUAL` con `ref_q is not None and ejercicio_anio is None and not quarter_code`:
     - Filtrar estrictamente `status_code == "ACTUAL"`, `is_current_actual == True`, `ejercicio_anio == ref_year`, `quarter_code == ref_q`.
   - Mantener `strip_fixed_char(...)` al filtrar `marco_code`, `status_code` y `quarter_code` en memoria.
4. **`list_historical_tree` (L352–L376):**
   - Agregar parámetro `reference_quarter: Optional[str] = None`.
   - Aplicar `hist_filter` trimestral cuando `ref_q is not None` (`ejercicio_anio < ref_year OR (ejercicio_anio == ref_year AND quarter_code < ref_q)`).
   - Corregir el orden de trimestres a **descendente** (`sorted(list(qs), reverse=True)`) para paridad exacta con MariaDB (`['Q4', 'Q3', 'Q2', 'Q1']`).

---

### Fase 2 — Sincronización de Puertos Hexagonales (P1)

#### [MODIFY] `backend/src/domain/ports/master_repositories.py`

Actualizar los `Protocol` para reflejar el contrato real ya compartido por MariaDB y SQL Server:
- `IReleaseRepositoryPort`:
  - Agregar `as_draft: bool = False` a `upsert_period_release`.
  - Agregar `reference_year: Optional[int] = None` a `get_active_actual`.
  - Declarar `list_draft_summary(self, domain_codes: tuple[str, ...]) -> List[Dict[str, Any]]`.
- `ITechnicalVolumeRepositoryPort`:
  - Declarar `list_technical_documents_for_releases`, `list_technical_files_for_releases`, `load_technical_summary_for_releases` y los parámetros opcionales `source_filenames`, `umr_ids`, `documentos` en `load_technical_volumes_for_releases`.
- `IPivotMasterRepositoryPort`:
  - Declarar `upsert_reference_pd_wells(self, rows: ...)`.

---

### Fase 3 — Blindaje de Contratos y Tests Dual-DBMS (P1)

#### [MODIFY] `backend/tests/test_repository_contracts.py`

1. **Test de Paridad de Firmas Automático (`test_mariadb_sqlserver_method_signature_parity`):**
   - Recorre los 9 pares `(MariaDb*, SqlServer*)` y verifica con `inspect.signature` que todo método público compartido tenga exactamente los mismos parámetros y valores por defecto (y que todos los métodos declarados en el `Protocol` existan con firma compatible en ambos motores).
2. **Extensión de `test_release_lifecycle_promotion_reject_and_rollover_contract`:**
   - Validar `upsert_period_release`, `resolve_effective_releases` (`ACTUAL`, `HISTORICO`, `DRAFT`) y `list_historical_tree` pasando `reference_quarter` sobre ambos motores (`mariadb` y `sqlserver`).

#### [MODIFY] `backend/tests/test_quarter_rollover.py`

1. Parametrizar `test_period_rules_brecha_1_and_2_with_sqlite` con `@pytest.mark.parametrize("dbms", ["mariadb", "sqlserver"])` usando `get_repositories(dbms=dbms, session_factory=Session)["release"]` para garantizar paridad exacta en Brecha 1 (histórico mismo año) y Brecha 2 (orden descendente de trimestres + rechazo de futuro sin `DRAFT`).

---

### Fase 4 — Verificación y Despliegue

#### Tests Automatizados
Ejecutar la suite relevante del backend:
```powershell
python -m pytest backend/tests/test_repository_contracts.py backend/tests/test_quarter_rollover.py backend/tests/test_async_ingestion.py -v
```
Y validar la suite completa de backend:
```powershell
python -m pytest backend/tests -q
```

#### Verificación Manual en el Ambiente SQL Server (`App_Reservas_work`)
Una vez aplicados y desplegados los cambios en `App_Reservas_work`:
1. Reiniciar Uvicorn/FastAPI.
2. Verificar `POST /api/v1/masters/tecnicos` y `POST /api/v1/masters/resrec` → deben responder `200 OK` sin `TypeError`.
3. Verificar `GET /api/v1/masters/versions` → debe responder `200 OK` con el árbol histórico ordenado descendentemente por año y trimestre (`Q4..Q1`).
4. Probar una carga de prueba en `POST /api/v1/jobs/ingestion` (modo `ACTUAL` e `HISTORICO` / `DRAFT`) para confirmar que `upsert_period_release(..., reference_quarter=...)` persiste correctamente en SQL Server.

---

## Aprobación Requerida

> [!IMPORTANT]
> - **Fase 1** resuelve el incidente productivo inmediato en SQL Server.
> - **Fases 2 y 3** sincronizan los puertos hexagonales y agregan tests automáticos de paridad para evitar que este tipo de regresión vuelva a ocurrir.
> - No se requieren cambios de DDL ni migraciones de base de datos.
>
> Confirmar si se aprueban las **Fases 1 a 4** para iniciar la ejecución.
