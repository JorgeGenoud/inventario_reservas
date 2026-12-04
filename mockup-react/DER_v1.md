# DER_v1 — Modelo Relacional Completo y Agnóstico (100% de Columnas y Hojas Auditadas)

> **Rol:** Arquitectura de Datos / DBA
> **Objetivo:** Reemplazar el 100% de los archivos de las 6 carpetas locales (`00-Archivos_Pivot`, `01-Inventarios`, `02-Agrupa Pozos`, `03-RES-REC`, `04-Poligonos KMZ`, `05-PA`) por un modelo relacional normalizado (3NF con tablas de hechos versionadas) **100% agnóstico del motor de base de datos (ANSI SQL estándar)**, gobernado por una entidad central de **Versionado Trimestral (`Q1..Q4`) y Ciclo de Vida (`DRAFT` → `ACTUAL` → `HISTORICO`)**, incluyendo la totalidad de las columnas reales auditadas en cada hoja Excel y archivo KMZ.

---

## 1. Diseño Conceptual DBA: Gobierno de Versiones (`DRAFT` → `ACTUAL` → `HISTORICO`) por Quarter

El corazón del modelo es la tabla **`dataset_releases`** (Lote / Versión Trimestral). Ningún dato de inventario, curva, volumen técnico, RES-REC, KMZ o Plan Anual existe suelto: todo registro pertenece a un `release_id`.

### Reglas de Invariantes DBA para `DRAFT` y `ACTUAL`
1. **Granularidad Trimestral Obligatoria**:
   - Todo lote cargado registra `ejercicio_anio` (ej. `2026`) y `quarter_code` (`CHECK (quarter_code IN ('Q1', 'Q2', 'Q3', 'Q4'))`).
2. **Ingreso en `DRAFT` (Aislamiento de Lectura)**:
   - Cuando un usuario sube uno o varios archivos de inventario (o de `Agrupa Pozos`, `RES-REC`, `PA`, `KMZ`), se crea un registro en `dataset_releases` con `status_code = 'DRAFT'` e `is_current_actual = FALSE`.
   - Mientras está en `DRAFT`, los usuarios pueden previsualizarlo y correr el motor de **QA/QC** y **Validación SHA-256** sin afectar el tablero productivo (que por defecto filtra `WHERE r.status_code = 'ACTUAL'`).
3. **Promoción Atómica (`DRAFT` → `ACTUAL` y rotación a `HISTORICO`)**:
   - Cuando se ejecuta la acción *"Marcar como ACTUAL"* sobre un `release_id` en estado `DRAFT`, en una **única transacción ACID**:
     1. El lote que hasta ese momento tenía `status_code = 'ACTUAL'` para ese dominio pasa automáticamente a `status_code = 'HISTORICO'` (`is_current_actual = FALSE`).
     2. El lote `DRAFT` promovido pasa a `status_code = 'ACTUAL'` (`is_current_actual = TRUE`, `promoted_at = CURRENT_TIMESTAMP`).
     3. Se inserta el registro inmutable en `dataset_promotion_audit` con el hash `SHA-256` verificado.

---

## 2. Diagrama Entidad-Relación Completo (14 Tablas ANSI SQL)

```mermaid
erDiagram
    DATASET_RELEASES ||--o{ DATASET_PROMOTION_AUDIT : "audita promocion"
    DATASET_RELEASES ||--o{ INVENTORY_WORKBOOKS : "agrupa libros (01-Inventarios)"
    INVENTORY_WORKBOOKS ||--o{ INVENTORY_WELL_RECORDS : "contiene pozos (Inventario-Crono / DATOS)"
    INVENTORY_WORKBOOKS ||--o{ INVENTORY_WORKBOOK_POLYGONS : "poligono legado (DATOS cols T:U)"
    DATASET_RELEASES ||--o{ TYPE_WELL_HEADERS : "versiona curvas (PozosTipo)"
    TYPE_WELL_HEADERS ||--o{ TYPE_WELL_MONTHLY_POINTS : "serie mensual 1..N (cols I, J-K..)"
    DATASET_RELEASES ||--o{ TECHNICAL_VOLUME_PROFILES : "versiona Salida_Inventario (02-Agrupa)"
    DATASET_RELEASES ||--o{ RESREC_UMR_BALANCES : "versiona balances (03-RES-REC)"
    DATASET_RELEASES ||--o{ ANNUAL_PLAN_WELLS : "versiona Plan Anual (05-PA)"
    DATASET_RELEASES ||--o{ KMZ_SPATIAL_LAYERS : "versiona poligonos (04-KMZ)"
    KMZ_SPATIAL_LAYERS ||--o{ KMZ_LAYER_VERTICES : "vertices X/Y EPSG:22182"

    DIM_HUB_ADR_UMR ||--o{ INVENTORY_WORKBOOKS : "enriquece por UMR_ID (01_Hub y AdR hoja AREAS)"
    DIM_NIVEL_EQUIVALENCE ||--o{ INVENTORY_WELL_RECORDS : "estandariza t_Nivel (01_Hub y AdR hoja Nivel)"
    DIM_REFERENCE_PD_WELLS }o--|| DIM_HUB_ADR_UMR : "pozos PD ref (01_Hub y AdR hoja POZOS PD)"
    DIM_GOR_POTI ||--o{ TYPE_WELL_HEADERS : "asocia GOR por P_Tipo (00_GOR_PoTi)"
```

---

## 3. Especificación DDL ANSI SQL Completa (100% de Columnas Reales)

### 3.1 Núcleo de Versionado Trimestral y Ciclo de Vida (`DRAFT` / `ACTUAL` / `HISTORICO`)

```sql
CREATE TABLE dataset_releases (
    release_id          INTEGER PRIMARY KEY,
    domain_code         VARCHAR(30)  NOT NULL, -- 'INVENTARIO', 'POZOS_TIPO', 'TECNICOS', 'RESREC', 'PA', 'KMZ'
    marco_code          VARCHAR(10)  NOT NULL, -- 'SEC', 'PRMS', 'AMBOS'
    ejercicio_anio      SMALLINT     NOT NULL, -- ej. 2025, 2026
    quarter_code        CHAR(2)      NOT NULL, -- 'Q1', 'Q2', 'Q3', 'Q4'
    revision_label      VARCHAR(50)  NOT NULL, -- ej. 'v8.8_Cierre', 'Preliminar_01'
    status_code         VARCHAR(15)  NOT NULL DEFAULT 'DRAFT',
    is_current_actual   BOOLEAN      NOT NULL DEFAULT FALSE,
    sha256_manifest     CHAR(64)     NOT NULL,
    created_by          VARCHAR(100) NOT NULL,
    created_at          TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    promoted_by         VARCHAR(100),
    promoted_at         TIMESTAMP,
    CONSTRAINT chk_release_domain  CHECK (domain_code IN ('INVENTARIO', 'POZOS_TIPO', 'TECNICOS', 'RESREC', 'PA', 'KMZ')),
    CONSTRAINT chk_release_marco   CHECK (marco_code IN ('SEC', 'PRMS', 'AMBOS')),
    CONSTRAINT chk_release_quarter CHECK (quarter_code IN ('Q1', 'Q2', 'Q3', 'Q4')),
    CONSTRAINT chk_release_status  CHECK (status_code IN ('DRAFT', 'ACTUAL', 'HISTORICO', 'REJECTED'))
);

CREATE INDEX idx_releases_lookup
    ON dataset_releases (domain_code, marco_code, status_code, ejercicio_anio, quarter_code);

CREATE TABLE dataset_promotion_audit (
    audit_id                   INTEGER PRIMARY KEY,
    release_id                 INTEGER      NOT NULL REFERENCES dataset_releases(release_id),
    previous_actual_release_id INTEGER      REFERENCES dataset_releases(release_id),
    from_status                VARCHAR(15)  NOT NULL,
    to_status                  VARCHAR(15)  NOT NULL,
    sha256_verified            CHAR(64)     NOT NULL,
    qaqc_passed                BOOLEAN      NOT NULL,
    actor_user                 VARCHAR(100) NOT NULL,
    comments                   VARCHAR(500),
    executed_at                TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP
);
```

---

### 3.2 Maestros de `00-Archivos_Pivot` (`01_Hub y AdR.xlsx` [3 hojas] y `00_GOR_PoTi.xlsx`)

Incluye las **16 columnas reales** de la hoja `AREAS`, las **5 columnas** de `t_Nivel` (hoja `Nivel`), las **10 columnas** de la 3ra hoja `POZOS PD` y las **3 columnas** de `00_GOR_PoTi.xlsx` (incluyendo `Comentario`):

```sql
-- 1) Hoja 'AREAS' de 01_Hub y AdR.xlsx (16 columnas reales + claves normalizadas)
CREATE TABLE dim_hub_adr_umr (
    hub_rule_id            INTEGER PRIMARY KEY,
    umr_id                 VARCHAR(40)  NOT NULL,
    archivo_origen_key     VARCHAR(255) NOT NULL DEFAULT '',
    tipo_inventario_key    VARCHAR(40)  NOT NULL DEFAULT '',
    priority_level         SMALLINT     NOT NULL, -- 1: Archivo+UMR, 2: UMR+Tipo, 3: Solo UMR
    hub_name               VARCHAR(80)  NOT NULL, -- Col: HUB
    tipo_area              VARCHAR(40)  NOT NULL, -- Col: Tipo Área
    adr_code               VARCHAR(120) NOT NULL, -- Col: AdR
    adr_nombre             VARCHAR(150),          -- Col: AdR Nombre
    area_name              VARCHAR(120) NOT NULL, -- Col: Area
    tipo_inventario        VARCHAR(60),           -- Col: Tipo Inventario
    archivo_origen         VARCHAR(255),          -- Col: Archivo_Origen
    fluido                 VARCHAR(40),           -- Col: Fluido
    inv_pd                 VARCHAR(120),          -- Col: Inv PD
    inv_pd_actualizado     VARCHAR(60),           -- Col: Inv PD Actualizado
    inv_res                VARCHAR(120),          -- Col: Inv RES
    inv_res_actualizado    VARCHAR(60),           -- Col: Inv RES Actualizado
    agrupa                 VARCHAR(120),          -- Col: Agrupa
    agrupa_actualizado     VARCHAR(60),           -- Col: Agrupa Actualizado
    observacion            VARCHAR(500),          -- Col: Observación
    fin_concesion_date     DATE,
    is_active              BOOLEAN      NOT NULL DEFAULT TRUE
);

CREATE INDEX idx_dim_hub_cascade
    ON dim_hub_adr_umr (umr_id, priority_level, archivo_origen_key, tipo_inventario_key);

-- 2) Hoja 'Nivel' (tabla t_Nivel) de 01_Hub y AdR.xlsx
CREATE TABLE dim_nivel_equivalence (
    nivel_alias_key        VARCHAR(80) PRIMARY KEY, -- Col: Nivel_INVENTARIO
    nivel_valido           VARCHAR(80) NOT NULL,    -- Col: Nivel_Valido
    nivel_general          VARCHAR(80),             -- Col: Nivel_GENERAL
    nivel_orden            SMALLINT    NOT NULL DEFAULT 999, -- Col: Nivel_Orden
    color_hexa             CHAR(7)     NOT NULL DEFAULT '#A5A5A5' -- Col: Color_Hexa
);

-- 3) Hoja 'POZOS PD' de 01_Hub y AdR.xlsx (10 columnas reales)
CREATE TABLE dim_reference_pd_wells (
    ref_pd_well_id         INTEGER PRIMARY KEY,
    pozo_name              VARCHAR(120)   NOT NULL, -- Col: POZO
    reserva_cat            VARCHAR(30)    NOT NULL, -- Col: RESERVA (ej. 'PD')
    mapa_source            VARCHAR(150),            -- Col: MAPA
    yacimiento_name        VARCHAR(120),            -- Col: YACIMIENTO
    incertidumbre_fluid    VARCHAR(40),             -- Col: INCERT
    fluido_code            VARCHAR(40),             -- Col: FLUIDO
    xl_coord               DECIMAL(14, 2) NOT NULL, -- Col: XL (Landing Point X)
    yl_coord               DECIMAL(14, 2) NOT NULL, -- Col: YL (Landing Point Y)
    xe_coord               DECIMAL(14, 2) NOT NULL, -- Col: XE (Ending Point X)
    ye_coord               DECIMAL(14, 2) NOT NULL  -- Col: YE (Ending Point Y)
);

-- 4) Archivo 00_GOR_PoTi.xlsx (hoja GOR_PoTi: 3 columnas reales)
CREATE TABLE dim_gor_poti (
    p_tipo_key             VARCHAR(120) PRIMARY KEY,
    p_tipo_display         VARCHAR(120)   NOT NULL, -- Col: P Tipo
    gor_poti               DECIMAL(14, 4) NOT NULL, -- Col: GOR_PoTi
    comentario             VARCHAR(500),            -- Col: Comentario
    updated_at             TIMESTAMP      NOT NULL DEFAULT CURRENT_TIMESTAMP
);
```

---

### 3.3 Maestro de Inventario de Pozos (`01-Inventarios`: Hoja `Inicio`, Hoja `Inventario-Crono` y Hoja `DATOS`)

Incluye todos los metadatos de cabecera y tabla lateral (`V..Z`) de la hoja `Inicio`, las **60+ columnas reales** de la hoja `Inventario-Crono` y la tabla de polígonos legados (`T:U`) de la hoja `DATOS`:

```sql
-- 1) Hoja 'Inicio' de cada libro de inventario
CREATE TABLE inventory_workbooks (
    workbook_id               INTEGER PRIMARY KEY,
    release_id                INTEGER      NOT NULL REFERENCES dataset_releases(release_id),
    source_filename           VARCHAR(255) NOT NULL,
    file_sha256               CHAR(64)     NOT NULL,
    umr_id                    VARCHAR(40)  NOT NULL, -- Inicio!D4 y Col W (UMR_ID)
    area_inicio               VARCHAR(120),          -- Inicio!B1 (Area_Formación)
    fluido_principal          VARCHAR(40),           -- Inicio!B2 (Fluido Principal)
    trimestre_inicio          VARCHAR(40),           -- Inicio!B3 (Trimestre)
    fin_concesion_b4          DATE,                  -- Inicio!B4 (Fin de Concesión mmm-aaaa)
    tipo_perfil               VARCHAR(40),           -- Inicio!D1 (RESERVAS / RECURSOS)
    usar_gor_individual       VARCHAR(10),           -- Inicio!D2 (Sí / No)
    tipo_recurso              VARCHAR(60),           -- Inicio!G1 (Tipo Recurso)
    fecha_inicio_inventario   DATE,                  -- Inicio!I1 (Fecha inicio Inventario)
    adr_inicio                VARCHAR(120),          -- Inicio!Col V (AdR donde Col X == Area)
    adr_fm_code               VARCHAR(60),           -- Inicio!Col X (AdR_FM)
    fin_concesion_date        DATE,                  -- Inicio!Col Y (FIN CONC)
    fecha_corte_pd            DATE,                  -- Inicio!Col Z (PD)
    ejercicio_tag             VARCHAR(40)            -- Regex (Q.*)$ del nombre de archivo
);

-- 2) Hoja 'Inventario-Crono' / 'DATOS' (Todas las columnas técnicas, EUR, CAPEX y Movimientos)
CREATE TABLE inventory_well_records (
    well_record_id            INTEGER PRIMARY KEY,
    release_id                INTEGER        NOT NULL REFERENCES dataset_releases(release_id),
    workbook_id               INTEGER        NOT NULL REFERENCES inventory_workbooks(workbook_id),
    -- Identificación y ubicación
    pozo_dbu                  VARCHAR(120)   NOT NULL, -- Col: Pozo DBU
    pozo_dbu_norm             VARCHAR(120)   NOT NULL,
    pad_code                  VARCHAR(120),            -- Col: Pad
    umr_id                    VARCHAR(40)    NOT NULL,
    nivel_original            VARCHAR(80)    NOT NULL, -- Col: Nivel (texto original)
    nivel_valido              VARCHAR(80)    NOT NULL, -- Resuelto contra dim_nivel_equivalence
    zona_code                 VARCHAR(60),             -- Col: Zona
    p_tipo_code               VARCHAR(120),            -- Col: P Tipo
    p_tipo_key                VARCHAR(120),
    -- Fechas y Años operativos
    fecha_pem                 DATE,                    -- Col: PEM
    ini_prod_ps               DATE,                    -- Col: Ini_Prod_PS
    fecha_perf                DATE,                    -- Col: FechaPerf
    fecha_term                DATE,                    -- Col: FechaTerm
    anio_pem                  SMALLINT,                -- Col: Año / AÑO PEM / EXTRACT(YEAR FROM PEM)
    anio_term                 SMALLINT,                -- Col: AÑO TERM
    anio_perf                 SMALLINT,                -- Col: AÑO PERF
    -- Geometría de rama y factores de longitud/escalamiento
    long_rama_m               DECIMAL(10, 2),          -- Col: Long
    long_max_pnd_j            DECIMAL(10, 2),          -- Col: Long_Max_PND_J
    long_poti                 DECIMAL(10, 2),          -- Col: Long_POTi
    gor_fila                  DECIMAL(14, 4),          -- Col: GOR (propio de la fila)
    factor_esc_pnd_j_lmax     DECIMAL(12, 6),          -- Col: Factor Esc PND_J(@Lmax)
    riesgo_mec                DECIMAL(12, 6),          -- Col: Riesgo Mec
    parent_child              DECIMAL(12, 6),          -- Col: Parent Child
    factor_long_gt_lmax       DECIMAL(12, 6),          -- Col: Factor Long > Lmax
    incr_p50rsk_p90rsk        DECIMAL(12, 6),          -- Col: Incr_(P50Rsk_Lplan)/(P90Rsk_Lmax)
    recuento_posiciones       SMALLINT,                -- Col: recuento posiciones
    -- Volúmenes EUR propios de la hoja Inventario-Crono
    eur_fasb                  DECIMAL(14, 4),          -- Col: EUR_FASB
    eur_oil                   DECIMAL(14, 4),          -- Col: EUR_OIL
    eur_gasol                 DECIMAL(14, 4),          -- Col: EUR_Gasol
    eur_ngl                   DECIMAL(14, 4),          -- Col: EUR_NGL
    eur_kboe                  DECIMAL(14, 4),          -- Col: EUR_KBOE
    -- Costos CAPEX por etapa
    costo_pozo                DECIMAL(14, 4),          -- Col: Costo pozo
    costo_e10                 DECIMAL(14, 4),          -- Col: Costo E10
    costo_e20                 DECIMAL(14, 4),          -- Col: Costo E20
    costo_e30                 DECIMAL(14, 4),          -- Col: Costo E30
    costo_e40                 DECIMAL(14, 4),          -- Col: Costo E40
    costo_e50                 DECIMAL(14, 4),          -- Col: Costo E50
    e30_delta_uhdc            DECIMAL(14, 4),          -- Col: E30 - Delta UHDC
    -- Categorías SEC, PRMS, VOLTS, PS y Movimientos
    cat_sec_previa            VARCHAR(40),             -- Col: CatRes_Previa
    cat_sec_nueva             VARCHAR(40),             -- Col: CatRes_Nueva
    cat_prms_previa           VARCHAR(40),             -- Col: CatRes_PRMS_Previa
    cat_prms_nueva            VARCHAR(40),             -- Col: CatRes_PRMS_Nueva
    nombre_catres             VARCHAR(80),             -- Col: Nombre_CatRes
    catres_volts_actual       VARCHAR(40),             -- Col: CatRes_VOLTS_Actual
    catres_volts_nueva        VARCHAR(40),             -- Col: CatRes_VOLTS_Nueva
    catres_ps_actual          VARCHAR(40),             -- Col: CatRes_PS_Actual
    catres_ps_nueva           VARCHAR(40),             -- Col: CatRes_PS_Nueva
    cat_nueva_caso_activo     VARCHAR(40),             -- Col: CAT_Nueva_Caso_Activo
    mov_code                  VARCHAR(80),             -- Col: Mov
    mov_mosaic                VARCHAR(80),             -- Col: Mov_Mosaic
    tipo_movimiento           VARCHAR(80),             -- Col: Tipo Movimiento
    movimientos               VARCHAR(120),            -- Col: Movimientos
    movimientos_nuevos        VARCHAR(120),            -- Col: Movimientos Nuevos
    is_ups_sec                BOOLEAN        NOT NULL DEFAULT FALSE,
    is_ups_prms               BOOLEAN        NOT NULL DEFAULT FALSE,
    cambio_flag_sec           BOOLEAN        NOT NULL DEFAULT FALSE,
    cambio_flag_prms          BOOLEAN        NOT NULL DEFAULT FALSE,
    -- 6 Coordenadas Gauss-Krüger obligatorias (NOT NULL)
    boca_x                    DECIMAL(14, 2) NOT NULL, -- Col: Coord_E-O_Boca
    boca_y                    DECIMAL(14, 2) NOT NULL, -- Col: Coord_N-S_Boca
    lp_x                      DECIMAL(14, 2) NOT NULL, -- Col: Coord_E-O_LP
    lp_y                      DECIMAL(14, 2) NOT NULL, -- Col: Coord_N-S_LP
    ep_x                      DECIMAL(14, 2) NOT NULL, -- Col: Coord_E-O_EP
    ep_y                      DECIMAL(14, 2) NOT NULL, -- Col: Coord_N-S_EP
    grosor_traza              DECIMAL(4, 2)  NOT NULL DEFAULT 2.80
);

CREATE INDEX idx_inv_wells_release_filter
    ON inventory_well_records (release_id, umr_id, nivel_valido, anio_pem, cat_sec_nueva, cat_prms_nueva);

CREATE INDEX idx_inv_wells_dbu
    ON inventory_well_records (release_id, pozo_dbu_norm);

-- 3) Polígono embebido en archivos legados (Hoja 'DATOS' columnas T:U)
CREATE TABLE inventory_workbook_polygons (
    workbook_id               INTEGER        NOT NULL REFERENCES inventory_workbooks(workbook_id) ON DELETE CASCADE,
    vertex_seq                INTEGER        NOT NULL,
    x_gk                      DECIMAL(14, 2) NOT NULL, -- Col T (X_raw)
    y_gk                      DECIMAL(14, 2) NOT NULL, -- Col U (Y_raw)
    PRIMARY KEY (workbook_id, vertex_seq)
);
```

---

### 3.4 Maestro de Curvas de Pozos Tipo y Parámetros Arps (Hoja `PozosTipo`)

Incluye tanto los valores de cabecera reportados en las 2 filas de `P_Tipo_list` (Columnas `A..G`: `EUR_P90` y `EUR_P50` de Gas y Petróleo, `Incr_P50/P90` y factores `Fasb`, `NGL`, `Gasol`), como los 6 parámetros Arps + longitudes de referencia (`Filas 0..8`) y la serie mensual (`Columnas I, J-K, L-M...`):

```sql
CREATE TABLE type_well_headers (
    type_well_id              INTEGER PRIMARY KEY,
    release_id                INTEGER        NOT NULL REFERENCES dataset_releases(release_id),
    source_filename_key       VARCHAR(255)   NOT NULL,
    p_tipo_code               VARCHAR(120)   NOT NULL, -- Col A: P_Tipo_list
    p_tipo_key                VARCHAR(120)   NOT NULL,
    -- Factores e incrementos de la tabla P_Tipo_list (Cols B..G)
    incr_p50_p90              DECIMAL(10, 6) NOT NULL DEFAULT 0.0, -- Col C: Incr_P50/P90
    factor_fasb_bdp           DECIMAL(10, 6),          -- Col E: Factor Fasb/BdP Fracción
    factor_ngl_bdp            DECIMAL(10, 6),          -- Col F: Factor NGL/BdP (m3/Mm3)
    factor_gasol_bdp          DECIMAL(10, 6),          -- Col G: Factor Gasol/BdP (m3/Mm3)
    eur_gas_p90_tabla_mm3     DECIMAL(14, 4),          -- Col B (fila 1 del par en P_Tipo_list)
    eur_gas_p50_tabla_mm3     DECIMAL(14, 4),          -- Col D (fila 1 del par en P_Tipo_list)
    eur_oil_p90_tabla_km3     DECIMAL(14, 4),          -- Col B (fila 2 del par en P_Tipo_list)
    eur_oil_p50_tabla_km3     DECIMAL(14, 4),          -- Col D (fila 2 del par en P_Tipo_list)
    -- 6 Parámetros de declinación Arps y longitudes de referencia (Filas 0..8 sobre cada par Gas/Oil)
    qi_qmax                   DECIMAL(14, 4),          -- Fila 0: Qi/Qmáx
    t_qmax_mes                DECIMAL(8, 2),           -- Fila 1: t Qmáx
    dei_anual                 DECIMAL(10, 6),          -- Fila 2: Dei (anual)
    b_exponent                DECIMAL(8, 4),           -- Fila 3: b
    t_switch_mes              DECIMAL(8, 2),           -- Fila 4: t switch (mes)
    def_anual                 DECIMAL(10, 6),          -- Fila 5: Def (anual)
    long_referencia_m         DECIMAL(10, 2),          -- Fila 7-8: Long. Referencia [m]
    long_max_pnd_m            DECIMAL(10, 2),          -- Fila 7-8: Long. Max para PND [m]
    -- Totales integrados desde la serie mensual (Points)
    eur_oil_p90_calc_km3      DECIMAL(14, 4) NOT NULL DEFAULT 0.0,
    eur_gas_p90_calc_mm3      DECIMAL(14, 4) NOT NULL DEFAULT 0.0,
    UNIQUE (release_id, source_filename_key, p_tipo_key)
);

CREATE TABLE type_well_monthly_points (
    type_well_id              INTEGER        NOT NULL REFERENCES type_well_headers(type_well_id) ON DELETE CASCADE,
    periodo_mes               SMALLINT       NOT NULL, -- Col I: Mes (1..N)
    gas_km3_d                 DECIMAL(14, 6) NOT NULL DEFAULT 0.0, -- Col impar (J, L, N...): Gas Km3/d
    oil_m3_d                  DECIMAL(14, 6) NOT NULL DEFAULT 0.0, -- Col par (K, M, O...): Oil m3/d
    PRIMARY KEY (type_well_id, periodo_mes)
);
```

---

### 3.5 Maestro de Volúmenes Técnicos (`02-Agrupa Pozos / Salida_Inventario`: 14 Columnas Reales)

Representa las **14 columnas exactas** de la hoja `Salida_Inventario` con sus **6 corrientes de fluido desagregadas** (`Primaria`, `Condensado`, `NGL`, `Gasolina`, `Gas Libre`, `Gas Disuelto`):

```sql
CREATE TABLE technical_volume_profiles (
    tech_profile_id           INTEGER PRIMARY KEY,
    release_id                INTEGER        NOT NULL REFERENCES dataset_releases(release_id),
    marco_code                VARCHAR(10)    NOT NULL, -- 'SEC' | 'PRMS'
    source_filename           VARCHAR(255)   NOT NULL,
    area_reserva              VARCHAR(120),            -- Col: Area de Reserva
    umr_id                    VARCHAR(40)    NOT NULL, -- Col: UMR ID
    documento_name            VARCHAR(150),            -- Col: Documento
    cat_actual                VARCHAR(40)    NOT NULL, -- Col: Cat_Actual
    periodo_num               INTEGER,                 -- Col: Periodo
    primaria_m3_d             DECIMAL(16, 6) NOT NULL DEFAULT 0.0, -- Col: Primaria
    condensado_m3_d           DECIMAL(16, 6) NOT NULL DEFAULT 0.0, -- Col: Condensado
    ngl_m3_d                  DECIMAL(16, 6) NOT NULL DEFAULT 0.0, -- Col: NGL
    gasolina_m3_d             DECIMAL(16, 6) NOT NULL DEFAULT 0.0, -- Col: Gasolina
    gas_libre_km3_d           DECIMAL(16, 6) NOT NULL DEFAULT 0.0, -- Col: Gas Libre
    gas_disuelto_km3_d        DECIMAL(16, 6) NOT NULL DEFAULT 0.0, -- Col: Gas Disuelto
    fecha_periodo             DATE,                    -- Col: FECHA
    anio_produccion           SMALLINT       NOT NULL, -- Col: Año
    incluir_flag              VARCHAR(10)    NOT NULL DEFAULT 'SI' -- Col: Incluir?
);

CREATE INDEX idx_tech_vol_umr
    ON technical_volume_profiles (release_id, marco_code, umr_id, cat_actual, anio_produccion, incluir_flag);
```

---

### 3.6 Maestro de Balances Volumétricos (`03-RES-REC`: 27 Columnas Reales de `Reservas y Recursos`)

Representa las **27 columnas exactas** de la hoja `Reservas y Recursos` de los libros `.xlsb` y `.xlsx`:

```sql
CREATE TABLE resrec_umr_balances (
    resrec_id                 INTEGER PRIMARY KEY,
    release_id                INTEGER        NOT NULL REFERENCES dataset_releases(release_id),
    marco_code                VARCHAR(10)    NOT NULL, -- 'SEC' | 'PRMS'
    source_filename           VARCHAR(255)   NOT NULL,
    run_header_tag            VARCHAR(120),            -- Celda A1 (ej. 'Current Run 20251028_1554')
    pais                      VARCHAR(60),             -- Col: PAIS
    regional_abrev            VARCHAR(40),             -- Col: Regional Abrev.
    negocio_abrev             VARCHAR(40),             -- Col: Negocio Abrev.
    area_reservas             VARCHAR(120),            -- Col: Área de Reservas
    umr_nombre                VARCHAR(120),            -- Col: UMR
    codigo_fluido             VARCHAR(30),             -- Col: Código de Fluido
    nombre_fluido             VARCHAR(80),             -- Col: Nombre de Fluido
    codigo_categoria_reservas VARCHAR(30),             -- Col: Código Categoría Reservas
    categoria_reservas        VARCHAR(40)    NOT NULL, -- Col: Categoría Reservas
    provincia_abrev           VARCHAR(20),             -- Col: Provincia Abrev.
    operada_flag              CHAR(1),                 -- Col: Operada ('S' / 'N')
    operador_nombre           VARCHAR(120),            -- Col: Operador
    participacion_wi          DECIMAL(10, 6),          -- Col: Participación (Working Interest, ej. 0.5)
    codigo_compania           VARCHAR(30),             -- Col: Código de Compañía
    compania_nombre           VARCHAR(120),            -- Col: Compañía
    vol_metrico_gross         DECIMAL(18, 6) NOT NULL DEFAULT 0.0, -- Col: Volumen Métrico Gross (E3m3 Liq / E6m3 Gas)
    vol_metrico_neto          DECIMAL(18, 6) NOT NULL DEFAULT 0.0, -- Col: Volumen Métrico Neto
    vol_imperial_gross        DECIMAL(18, 6) NOT NULL DEFAULT 0.0, -- Col: Volumen Imperial Gross (E3stb Liq / E6scf Gas)
    vol_imperial_neto         DECIMAL(18, 6) NOT NULL DEFAULT 0.0, -- Col: Volumen Imperial Neto
    vol_boe_gross             DECIMAL(18, 6) NOT NULL DEFAULT 0.0, -- Col: Volumen BOE Gross (E3boe)
    vol_boe_neto              DECIMAL(18, 6) NOT NULL DEFAULT 0.0, -- Col: Volumen BOE Neto
    liquido_gas_flag          CHAR(1)        NOT NULL, -- Col: Liquido Gas ('L' / 'G')
    reservorio_id             VARCHAR(40),             -- Col: Reservorio ID
    umr_id                    VARCHAR(40)    NOT NULL, -- Col: UMR ID
    concesion_nombre          VARCHAR(150),            -- Col: Concesión
    res_rec_tipo              VARCHAR(15),             -- Col: ResRec ('Res' / 'Rec')
    tipo_res_flag             VARCHAR(10)              -- Col: Tipo_res ('C' / 'N')
);

CREATE INDEX idx_resrec_umr
    ON resrec_umr_balances (release_id, marco_code, umr_id, categoria_reservas, liquido_gas_flag);
```

---

### 3.7 Maestro de Plan Anual (`05-PA`: 12 Columnas Reales) y Polígonos Geoespaciales (`04-Poligonos KMZ`)

```sql
-- Reemplaza 05-PA/DATOS PA.xlsx (hoja PA: 12 columnas reales)
CREATE TABLE annual_plan_wells (
    pa_well_id                INTEGER PRIMARY KEY,
    release_id                INTEGER        NOT NULL REFERENCES dataset_releases(release_id),
    pa_area_reserva           VARCHAR(120),            -- Col: AREA DE RESERVA
    pozo_pa                   VARCHAR(120)   NOT NULL, -- Col: POZO PA
    fecha_pem_pa              DATE,                    -- Col: FECHA_PEM_PA
    umr_id                    VARCHAR(40)    NOT NULL, -- Col: UMR ID
    pozo_dbu                  VARCHAR(120),            -- Col: Pozo DBU
    pozo_dbu_norm             VARCHAR(120)   NOT NULL DEFAULT '',
    pa_boca_x                 DECIMAL(14, 2),          -- Col: Coord_E-O_Boca
    pa_boca_y                 DECIMAL(14, 2),          -- Col: Coord_N-S_Boca
    pa_lp_x                   DECIMAL(14, 2),          -- Col: Coord_E-O_LP
    pa_lp_y                   DECIMAL(14, 2),          -- Col: Coord_N-S_LP
    pa_ep_x                   DECIMAL(14, 2),          -- Col: Coord_E-O_EP
    pa_ep_y                   DECIMAL(14, 2),          -- Col: Coord_N-S_EP
    pa_nivel                  VARCHAR(80)              -- Col: Nivel
);

CREATE INDEX idx_pa_wells_match
    ON annual_plan_wells (release_id, umr_id, pozo_dbu_norm);

-- Reemplaza 04-Poligonos KMZ (AREAS.kmz, FLUIDOS.kmz, RP_GS, RP_OIL)
CREATE TABLE kmz_spatial_layers (
    placemark_id              INTEGER PRIMARY KEY,
    release_id                INTEGER        NOT NULL REFERENCES dataset_releases(release_id),
    kmz_layer_type            VARCHAR(40)    NOT NULL, -- 'AREAS', 'FLUIDOS', 'RP_GS_A/B/C', 'RP_OIL_COI', 'RP_OIL_RESTO'
    placemark_name            VARCHAR(150)   NOT NULL,
    geometry_type             VARCHAR(20)    NOT NULL, -- 'Polygon' | 'LineString'
    line_color_hex            CHAR(7)        NOT NULL DEFAULT '#64748B',
    fill_color_hex            CHAR(7),
    predominant_adr           VARCHAR(120),
    bbox_min_x                DECIMAL(14, 2) NOT NULL,
    bbox_max_x                DECIMAL(14, 2) NOT NULL,
    bbox_min_y                DECIMAL(14, 2) NOT NULL,
    bbox_max_y                DECIMAL(14, 2) NOT NULL
);

CREATE TABLE kmz_layer_vertices (
    placemark_id              INTEGER        NOT NULL REFERENCES kmz_spatial_layers(placemark_id) ON DELETE CASCADE,
    vertex_seq                INTEGER        NOT NULL,
    x_gk                      DECIMAL(14, 2) NOT NULL,
    y_gk                      DECIMAL(14, 2) NOT NULL,
    PRIMARY KEY (placemark_id, vertex_seq)
);
```
