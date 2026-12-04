-- ============================================================
-- LIMPIEZA TABLAS PADRE/HIJO - MARIADB (mapeo_inventario)
-- Ejecución directa en orden topológico inverso (hijos → padres)
-- ============================================================

SET @dry_run = 0;              -- 1 = dry-run, 0 = EJECUTA
SET @confirm = 'CONFIRMO_BORRADO';
SET @schema = 'mapeo_inventario';

-- Tabla de auditoría
CREATE TABLE IF NOT EXISTS `mapeo_inventario`.`cleanup_audit_log` (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    table_name      VARCHAR(128)    NOT NULL,
    rows_before     BIGINT UNSIGNED NOT NULL DEFAULT 0,
    rows_after      BIGINT UNSIGNED NOT NULL DEFAULT 0,
    action          ENUM('DRY_RUN','TRUNCATE') NOT NULL,
    executed_by     VARCHAR(128)    NOT NULL DEFAULT CURRENT_USER(),
    executed_at     TIMESTAMP(6)    NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    INDEX idx_table_action (table_name, action)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================
-- DRY-RUN: Conteos previos
-- ============================================================
SELECT 'DRY_RUN' AS phase, t.TABLE_NAME, COALESCE(t.TABLE_ROWS,0) AS rows_est
FROM information_schema.TABLES t
WHERE t.TABLE_SCHEMA = @schema
  AND t.TABLE_NAME IN (
    'agrupa_pozos_curvas_meses',
    'agrupa_pozos_volumenes_tecnicos',
    'archivos_pivot_equivalencia_niveles',
    'archivos_pivot_gor_poti',
    'archivos_pivot_hub_adr',
    'archivos_pivot_pozos_pd_ref',
    'auditoria_promocion_lotes',
    'inventarios_poligonos_libros',
    'inventarios_pozos',
    'pa_pozos',
    'poligonos_kmz_vertices',
    'resrec_balances',
    'agrupa_pozos_curvas',
    'inventarios_libros',
    'poligonos_kmz_capas',
    'lotes_carga_maestros'
  )
ORDER BY FIELD(t.TABLE_NAME,
    'agrupa_pozos_curvas_meses',
    'agrupa_pozos_volumenes_tecnicos',
    'archivos_pivot_equivalencia_niveles',
    'archivos_pivot_gor_poti',
    'archivos_pivot_hub_adr',
    'archivos_pivot_pozos_pd_ref',
    'auditoria_promocion_lotes',
    'inventarios_poligonos_libros',
    'inventarios_pozos',
    'pa_pozos',
    'poligonos_kmz_vertices',
    'resrec_balances',
    'agrupa_pozos_curvas',
    'inventarios_libros',
    'poligonos_kmz_capas',
    'lotes_carga_maestros'
);

-- Log dry-run
INSERT INTO `mapeo_inventario`.`cleanup_audit_log` (table_name, rows_before, rows_after, action)
SELECT t.TABLE_NAME, COALESCE(t.TABLE_ROWS,0), 0, 'DRY_RUN'
FROM information_schema.TABLES t
WHERE t.TABLE_SCHEMA = @schema
  AND t.TABLE_NAME IN (
    'agrupa_pozos_curvas_meses',
    'agrupa_pozos_volumenes_tecnicos',
    'archivos_pivot_equivalencia_niveles',
    'archivos_pivot_gor_poti',
    'archivos_pivot_hub_adr',
    'archivos_pivot_pozos_pd_ref',
    'auditoria_promocion_lotes',
    'inventarios_poligonos_libros',
    'inventarios_pozos',
    'pa_pozos',
    'poligonos_kmz_vertices',
    'resrec_balances',
    'agrupa_pozos_curvas',
    'inventarios_libros',
    'poligonos_kmz_capas',
    'lotes_carga_maestros'
  );

-- ============================================================
-- EJECUCIÓN REAL - TRUNCATE individual por tabla
-- ============================================================
-- Solo ejecuta si @dry_run=0 y @confirm='CONFIRMO_BORRADO'
SET @exec = IF(@dry_run = 0 AND @confirm = 'CONFIRMO_BORRADO', 1, 0);

-- Deshabilitar FK checks
SET FOREIGN_KEY_CHECKS = IF(@exec = 1, 0, 1);

-- Nivel 1: Hojas (sin hijos)
SET @sql = IF(@exec = 1, 'TRUNCATE TABLE `mapeo_inventario`.`agrupa_pozos_curvas_meses`', 'SELECT "SKIP"');
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @sql = IF(@exec = 1, 'TRUNCATE TABLE `mapeo_inventario`.`agrupa_pozos_volumenes_tecnicos`', 'SELECT "SKIP"');
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @sql = IF(@exec = 1, 'TRUNCATE TABLE `mapeo_inventario`.`archivos_pivot_equivalencia_niveles`', 'SELECT "SKIP"');
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @sql = IF(@exec = 1, 'TRUNCATE TABLE `mapeo_inventario`.`archivos_pivot_gor_poti`', 'SELECT "SKIP"');
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @sql = IF(@exec = 1, 'TRUNCATE TABLE `mapeo_inventario`.`archivos_pivot_hub_adr`', 'SELECT "SKIP"');
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @sql = IF(@exec = 1, 'TRUNCATE TABLE `mapeo_inventario`.`archivos_pivot_pozos_pd_ref`', 'SELECT "SKIP"');
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @sql = IF(@exec = 1, 'TRUNCATE TABLE `mapeo_inventario`.`auditoria_promocion_lotes`', 'SELECT "SKIP"');
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @sql = IF(@exec = 1, 'TRUNCATE TABLE `mapeo_inventario`.`inventarios_poligonos_libros`', 'SELECT "SKIP"');
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @sql = IF(@exec = 1, 'TRUNCATE TABLE `mapeo_inventario`.`inventarios_pozos`', 'SELECT "SKIP"');
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @sql = IF(@exec = 1, 'TRUNCATE TABLE `mapeo_inventario`.`pa_pozos`', 'SELECT "SKIP"');
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @sql = IF(@exec = 1, 'TRUNCATE TABLE `mapeo_inventario`.`poligonos_kmz_vertices`', 'SELECT "SKIP"');
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @sql = IF(@exec = 1, 'TRUNCATE TABLE `mapeo_inventario`.`resrec_balances`', 'SELECT "SKIP"');
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- Nivel 2: Intermedios
SET @sql = IF(@exec = 1, 'TRUNCATE TABLE `mapeo_inventario`.`agrupa_pozos_curvas`', 'SELECT "SKIP"');
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @sql = IF(@exec = 1, 'TRUNCATE TABLE `mapeo_inventario`.`inventarios_libros`', 'SELECT "SKIP"');
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @sql = IF(@exec = 1, 'TRUNCATE TABLE `mapeo_inventario`.`poligonos_kmz_capas`', 'SELECT "SKIP"');
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- Nivel 3: Raíces
SET @sql = IF(@exec = 1, 'TRUNCATE TABLE `mapeo_inventario`.`lotes_carga_maestros`', 'SELECT "SKIP"');
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- Rehabilitar FK checks
SET FOREIGN_KEY_CHECKS = 1;

-- ============================================================
-- VERIFICACIÓN POST + AUDITORÍA
-- ============================================================
SELECT 'POST_VERIFY' AS phase, t.TABLE_NAME, COALESCE(t.TABLE_ROWS,0) AS rows_after
FROM information_schema.TABLES t
WHERE t.TABLE_SCHEMA = @schema
  AND t.TABLE_NAME IN (
    'agrupa_pozos_curvas_meses',
    'agrupa_pozos_volumenes_tecnicos',
    'archivos_pivot_equivalencia_niveles',
    'archivos_pivot_gor_poti',
    'archivos_pivot_hub_adr',
    'archivos_pivot_pozos_pd_ref',
    'auditoria_promocion_lotes',
    'inventarios_poligonos_libros',
    'inventarios_pozos',
    'pa_pozos',
    'poligonos_kmz_vertices',
    'resrec_balances',
    'agrupa_pozos_curvas',
    'inventarios_libros',
    'poligonos_kmz_capas',
    'lotes_carga_maestros'
  )
ORDER BY FIELD(t.TABLE_NAME,
    'agrupa_pozos_curvas_meses',
    'agrupa_pozos_volumenes_tecnicos',
    'archivos_pivot_equivalencia_niveles',
    'archivos_pivot_gor_poti',
    'archivos_pivot_hub_adr',
    'archivos_pivot_pozos_pd_ref',
    'auditoria_promocion_lotes',
    'inventarios_poligonos_libros',
    'inventarios_pozos',
    'pa_pozos',
    'poligonos_kmz_vertices',
    'resrec_balances',
    'agrupa_pozos_curvas',
    'inventarios_libros',
    'poligonos_kmz_capas',
    'lotes_carga_maestros'
);

-- Actualizar auditoría
UPDATE `mapeo_inventario`.`cleanup_audit_log` a
JOIN (
    SELECT t.TABLE_NAME as table_name, COALESCE(t.TABLE_ROWS,0) as rows_after
    FROM information_schema.TABLES t
    WHERE t.TABLE_SCHEMA = @schema
      AND t.TABLE_NAME IN (
        'agrupa_pozos_curvas_meses',
        'agrupa_pozos_volumenes_tecnicos',
        'archivos_pivot_equivalencia_niveles',
        'archivos_pivot_gor_poti',
        'archivos_pivot_hub_adr',
        'archivos_pivot_pozos_pd_ref',
        'auditoria_promocion_lotes',
        'inventarios_poligonos_libros',
        'inventarios_pozos',
        'pa_pozos',
        'poligonos_kmz_vertices',
        'resrec_balances',
        'agrupa_pozos_curvas',
        'inventarios_libros',
        'poligonos_kmz_capas',
        'lotes_carga_maestros'
      )
) v ON v.table_name = a.table_name
SET a.rows_after = v.rows_after,
    a.action = CASE WHEN @dry_run = 0 THEN 'TRUNCATE' ELSE 'DRY_RUN' END
WHERE a.action = 'DRY_RUN'
  AND a.executed_at = (SELECT MAX(executed_at) FROM `mapeo_inventario`.`cleanup_audit_log`);

-- Resumen final
SELECT
    table_name,
    SUM(rows_before) AS total_before,
    SUM(rows_after)  AS total_after,
    MAX(action)      AS action,
    MAX(executed_by) AS executed_by,
    MAX(executed_at) AS executed_at
FROM `mapeo_inventario`.`cleanup_audit_log`
WHERE executed_at = (SELECT MAX(executed_at) FROM `mapeo_inventario`.`cleanup_audit_log`)
GROUP BY table_name
ORDER BY total_before DESC;