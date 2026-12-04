# ADR-018 — 17 Filtros Multi-Valor con Opciones Dinámicas desde Base de Datos

- **Binds:** `filter_data.py`, `inventory_data.py`, `masters_pipeline.py` (UC-02, UC-03), `Sidebar.tsx` (17 MultiSelect)
- **Prevents:** filtros escalares hardcodeados (1 valor); opciones estáticas que no reflejan datos reales; inconsistencia entre filtros UI y query DB
- **Rule:** Los **17 filtros del Sidebar** aceptan **valores múltiples** (`List[str]`/`List[int]`) y sus **opciones dinámicas** se obtienen de la base de datos (`GET /api/v1/filter/options`) en tiempo real:

| # | Filtro | Clave DTO | Tipo | Fuente DB |
|---|--------|-----------|------|-----------|
| 1 | Hub | `hubs` | `List[str]` | `archivos_pivot_hub_adr` |
| 2 | Tipo Área | `tipo_areas` | `List[str]` | `archivos_pivot_hub_adr` |
| 3 | AdR | `adrs` | `List[str]` | `archivos_pivot_hub_adr` |
| 4 | Área | `areas` | `List[str]` | `inventarios_pozos` / `archivos_pivot_hub_adr` |
| 5 | Fluido | `fluidos` | `List[str]` | `fluido_principal` |
| 6 | Archivo Fuente | `archivos_fuente` | `List[str]` | `source_filename` |
| 7 | Tipo Inventario | `tipos_inventario` | `List[str]` | `archivos_pivot_hub_adr` |
| 8 | UMR ID | `umr_ids` | `List[str]` | `umr_id` |
| 9 | Trimestre | `trimestres` | `List[str]` | `quarter_code` / `trimestre` |
| 10 | Nivel | `niveles` | `List[str]` | `nivel_valido` |
| 11 | PoTi | `potis` | `List[str]` | `p_tipo_code` |
| 12 | Categoría | `categorias` | `List[str]` | `cat_sec_nueva` / `cat_prms_nueva` |
| 13 | Pad | `pads` | `List[str]` | `pad_code` |
| 14 | Pozo | `pozos` | `List[str]` | `pozo_dbu` |
| 15 | Año | `anios` | `List[int]` | `anio_pem` |
| 16 | Zona | `zonas` | `List[str]` | `zona_code` |
| 17 | Cambio | `cambios` | `List[str]` | `cambio_flag_sec` / `cambio_flag_prms` |

El DTO `MultiFilterInventoryRequest` usa listas opcionales manteniendo retrocompatibilidad con campos escalares legacy. Límite por defecto: `limit=2000` (configurable hasta 50000).
- **Status:** [ADOPTED] — verificado en `backend/src/application/use_cases/filter_data.py`, `backend/src/application/use_cases/masters_pipeline.py`

## Consecuencias

- **Pro:** Filtros siempre reflejan datos reales. Multi-select permite análisis combinados (ej. "Hub OIL Y HUB GAS"). Opciones dinámicas = 0 mantenimiento manual.
- **Con:** 17 queries `DISTINCT` en `/filter/options` (optimizable con vista materializada). DTO más complejo.
- **Adopción:** 100% implementado. UC-02 y UC-03 usan `MultiFilterInventoryRequest`.
