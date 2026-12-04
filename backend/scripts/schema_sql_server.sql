-- ============================================================================
-- SCRIPT DDL: CREACION DE BASE DE DATOS Y TABLAS (MICROSOFT SQL SERVER)
-- Base de datos: mapeo_inventario
-- Arquitectura: DER_v1 (Nomenclatura operativa en espanol)
-- Compatibilidad: Microsoft SQL Server 2016 / 2019 / 2022 / Azure SQL
-- ============================================================================

IF NOT EXISTS (SELECT * FROM sys.databases WHERE name = N'mapeo_inventario')
BEGIN
    CREATE DATABASE [mapeo_inventario];
END;
GO

USE [mapeo_inventario];
GO

--------------------------------------------------------------------------------
-- TABLA: app_config
--------------------------------------------------------------------------------
CREATE TABLE app_config (
	nombre VARCHAR(50) NOT NULL, 
	datos TEXT NOT NULL, 
	PRIMARY KEY (nombre)
);
GO

--------------------------------------------------------------------------------
-- TABLA: archivos_pivot_equivalencia_niveles
--------------------------------------------------------------------------------
CREATE TABLE archivos_pivot_equivalencia_niveles (
	nivel_alias_key VARCHAR(80) NOT NULL, 
	nivel_valido VARCHAR(80) NOT NULL, 
	nivel_general VARCHAR(80) NULL, 
	nivel_orden SMALLINT NOT NULL, 
	color_hexa VARCHAR(7) NOT NULL, 
	PRIMARY KEY (nivel_alias_key)
);
GO

--------------------------------------------------------------------------------
-- TABLA: archivos_pivot_gor_poti
--------------------------------------------------------------------------------
CREATE TABLE archivos_pivot_gor_poti (
	p_tipo_key VARCHAR(120) NOT NULL, 
	p_tipo_display VARCHAR(120) NOT NULL, 
	gor_poti NUMERIC(14, 4) NOT NULL, 
	comentario VARCHAR(500) NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (p_tipo_key)
);
GO

--------------------------------------------------------------------------------
-- TABLA: archivos_pivot_hub_adr
--------------------------------------------------------------------------------
CREATE TABLE archivos_pivot_hub_adr (
	hub_rule_id INTEGER NOT NULL IDENTITY, 
	umr_id VARCHAR(40) NOT NULL, 
	archivo_origen_key VARCHAR(150) NOT NULL, 
	tipo_inventario_key VARCHAR(40) NOT NULL, 
	priority_level SMALLINT NOT NULL, 
	hub_name VARCHAR(80) NOT NULL, 
	tipo_area VARCHAR(40) NOT NULL, 
	adr_code VARCHAR(120) NOT NULL, 
	adr_nombre VARCHAR(150) NULL, 
	area_name VARCHAR(120) NOT NULL, 
	tipo_inventario VARCHAR(60) NULL, 
	archivo_origen VARCHAR(255) NULL, 
	fluido VARCHAR(40) NULL, 
	inv_pd VARCHAR(120) NULL, 
	inv_pd_actualizado VARCHAR(60) NULL, 
	inv_res VARCHAR(120) NULL, 
	inv_res_actualizado VARCHAR(60) NULL, 
	agrupa VARCHAR(120) NULL, 
	agrupa_actualizado VARCHAR(60) NULL, 
	observacion VARCHAR(500) NULL, 
	fin_concesion_date DATETIME NULL, 
	is_active BIT NOT NULL, 
	PRIMARY KEY (hub_rule_id)
);
GO

CREATE INDEX idx_dim_hub_cascade ON archivos_pivot_hub_adr (umr_id, priority_level, archivo_origen_key, tipo_inventario_key);
GO

--------------------------------------------------------------------------------
-- TABLA: archivos_pivot_pozos_pd_ref
--------------------------------------------------------------------------------
CREATE TABLE archivos_pivot_pozos_pd_ref (
	ref_pd_well_id INTEGER NOT NULL IDENTITY, 
	pozo_name VARCHAR(120) NOT NULL, 
	reserva_cat VARCHAR(30) NOT NULL, 
	mapa_source VARCHAR(150) NULL, 
	yacimiento_name VARCHAR(120) NULL, 
	incertidumbre_fluid VARCHAR(40) NULL, 
	fluido_code VARCHAR(40) NULL, 
	xl_coord NUMERIC(14, 2) NOT NULL, 
	yl_coord NUMERIC(14, 2) NOT NULL, 
	xe_coord NUMERIC(14, 2) NOT NULL, 
	ye_coord NUMERIC(14, 2) NOT NULL, 
	PRIMARY KEY (ref_pd_well_id)
);
GO

--------------------------------------------------------------------------------
-- TABLA: inventarios_poligonos_libros
--------------------------------------------------------------------------------
CREATE TABLE inventarios_poligonos_libros (
	workbook_id INTEGER NOT NULL, 
	vertex_seq INTEGER NOT NULL, 
	x_gk NUMERIC(14, 2) NOT NULL, 
	y_gk NUMERIC(14, 2) NOT NULL, 
	ejercicio_anio SMALLINT NOT NULL, 
	quarter_code VARCHAR(2) NOT NULL, 
	PRIMARY KEY (workbook_id, vertex_seq)
);
GO

--------------------------------------------------------------------------------
-- TABLA: lotes_carga_maestros
--------------------------------------------------------------------------------
CREATE TABLE lotes_carga_maestros (
	release_id INTEGER NOT NULL IDENTITY, 
	domain_code VARCHAR(30) NOT NULL, 
	marco_code VARCHAR(10) NOT NULL, 
	ejercicio_anio SMALLINT NOT NULL, 
	quarter_code VARCHAR(2) NOT NULL, 
	revision_label VARCHAR(50) NOT NULL, 
	status_code VARCHAR(15) NOT NULL, 
	is_current_actual BIT NOT NULL, 
	sha256_manifest VARCHAR(64) NOT NULL, 
	created_by VARCHAR(100) NOT NULL, 
	created_at DATETIME NOT NULL, 
	promoted_by VARCHAR(100) NULL, 
	promoted_at DATETIME NULL, 
	nombre_archivo VARCHAR(255) NULL, 
	active_actual_key VARCHAR(45) NULL, 
	PRIMARY KEY (release_id), 
	CONSTRAINT uq_release_actual_domain_marco UNIQUE (active_actual_key)
);
GO

CREATE INDEX idx_releases_lookup ON lotes_carga_maestros (domain_code, marco_code, status_code, ejercicio_anio, quarter_code);
GO

--------------------------------------------------------------------------------
-- TABLA: pa_pozos
--------------------------------------------------------------------------------
CREATE TABLE pa_pozos (
	pa_well_id INTEGER NOT NULL IDENTITY, 
	pa_area_reserva VARCHAR(120) NULL, 
	pozo_pa VARCHAR(120) NOT NULL, 
	fecha_pem_pa DATETIME NULL, 
	umr_id VARCHAR(40) NOT NULL, 
	pozo_dbu VARCHAR(120) NULL, 
	pozo_dbu_norm VARCHAR(120) NOT NULL, 
	pa_boca_x NUMERIC(14, 2) NULL, 
	pa_boca_y NUMERIC(14, 2) NULL, 
	pa_lp_x NUMERIC(14, 2) NULL, 
	pa_lp_y NUMERIC(14, 2) NULL, 
	pa_ep_x NUMERIC(14, 2) NULL, 
	pa_ep_y NUMERIC(14, 2) NULL, 
	pa_nivel VARCHAR(80) NULL, 
	nombre_archivo VARCHAR(255) NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (pa_well_id)
);
GO

CREATE INDEX idx_pa_wells_match ON pa_pozos (umr_id, pozo_dbu_norm);
GO

--------------------------------------------------------------------------------
-- TABLA: poligonos_kmz_capas
--------------------------------------------------------------------------------
CREATE TABLE poligonos_kmz_capas (
	placemark_id INTEGER NOT NULL IDENTITY, 
	kmz_layer_type VARCHAR(40) NOT NULL, 
	placemark_name VARCHAR(150) NOT NULL, 
	geometry_type VARCHAR(20) NOT NULL, 
	line_color_hex VARCHAR(7) NOT NULL, 
	fill_color_hex VARCHAR(30) NULL, 
	line_width NUMERIC(4, 2) NOT NULL, 
	predominant_adr VARCHAR(120) NULL, 
	bbox_min_x NUMERIC(14, 2) NOT NULL, 
	bbox_max_x NUMERIC(14, 2) NOT NULL, 
	bbox_min_y NUMERIC(14, 2) NOT NULL, 
	bbox_max_y NUMERIC(14, 2) NOT NULL, 
	nombre_archivo VARCHAR(255) NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (placemark_id)
);
GO

CREATE INDEX idx_kmz_layer_type ON poligonos_kmz_capas (kmz_layer_type);
GO

--------------------------------------------------------------------------------
-- TABLA: agrupa_pozos_archivos
--------------------------------------------------------------------------------
CREATE TABLE agrupa_pozos_archivos (
	archivo_id INTEGER NOT NULL IDENTITY, 
	release_id INTEGER NOT NULL, 
	marco_code VARCHAR(10) NOT NULL, 
	ejercicio_anio SMALLINT NOT NULL, 
	quarter_code VARCHAR(2) NOT NULL, 
	source_filename VARCHAR(255) NOT NULL, 
	nombre_archivo VARCHAR(255) NULL, 
	registros_count INTEGER NOT NULL, 
	PRIMARY KEY (archivo_id), 
	CONSTRAINT uq_agrupa_archivos_rel_marco_file UNIQUE (release_id, marco_code, source_filename), 
	FOREIGN KEY(release_id) REFERENCES lotes_carga_maestros (release_id) ON DELETE CASCADE
);
GO

CREATE INDEX idx_agrupa_archivos_lookup ON agrupa_pozos_archivos (release_id, marco_code);
GO

--------------------------------------------------------------------------------
-- TABLA: agrupa_pozos_curvas
--------------------------------------------------------------------------------
CREATE TABLE agrupa_pozos_curvas (
	type_well_id INTEGER NOT NULL IDENTITY, 
	release_id INTEGER NOT NULL, 
	ejercicio_anio SMALLINT NOT NULL, 
	quarter_code VARCHAR(2) NOT NULL, 
	source_filename_key VARCHAR(150) NOT NULL, 
	p_tipo_code VARCHAR(120) NOT NULL, 
	p_tipo_key VARCHAR(120) NOT NULL, 
	incr_p50_p90 NUMERIC(10, 6) NOT NULL, 
	factor_fasb_bdp NUMERIC(10, 6) NULL, 
	factor_ngl_bdp NUMERIC(10, 6) NULL, 
	factor_gasol_bdp NUMERIC(10, 6) NULL, 
	eur_gas_p90_tabla_mm3 NUMERIC(14, 4) NULL, 
	eur_gas_p50_tabla_mm3 NUMERIC(14, 4) NULL, 
	eur_oil_p90_tabla_km3 NUMERIC(14, 4) NULL, 
	eur_oil_p50_tabla_km3 NUMERIC(14, 4) NULL, 
	qi_qmax NUMERIC(14, 4) NULL, 
	t_qmax_mes NUMERIC(8, 2) NULL, 
	dei_anual NUMERIC(10, 6) NULL, 
	b_exponent NUMERIC(8, 4) NULL, 
	t_switch_mes NUMERIC(8, 2) NULL, 
	def_anual NUMERIC(10, 6) NULL, 
	long_referencia_m NUMERIC(10, 2) NULL, 
	long_max_pnd_m NUMERIC(10, 2) NULL, 
	eur_oil_p90_calc_km3 NUMERIC(14, 4) NOT NULL, 
	eur_gas_p90_calc_mm3 NUMERIC(14, 4) NOT NULL, 
	nombre_archivo VARCHAR(255) NULL, 
	PRIMARY KEY (type_well_id), 
	FOREIGN KEY(release_id) REFERENCES lotes_carga_maestros (release_id) ON DELETE CASCADE
);
GO

CREATE INDEX idx_tw_lookup ON agrupa_pozos_curvas (release_id, source_filename_key, p_tipo_key);
GO

--------------------------------------------------------------------------------
-- TABLA: agrupa_pozos_volumenes_resumen
--------------------------------------------------------------------------------
CREATE TABLE agrupa_pozos_volumenes_resumen (
	resumen_id INTEGER NOT NULL IDENTITY, 
	release_id INTEGER NOT NULL, 
	marco_code VARCHAR(10) NOT NULL, 
	ejercicio_anio SMALLINT NOT NULL, 
	quarter_code VARCHAR(2) NOT NULL, 
	source_filename VARCHAR(255) NOT NULL, 
	umr_id VARCHAR(40) NOT NULL, 
	cat_actual VARCHAR(40) NOT NULL, 
	fecha_periodo DATETIME NULL, 
	anio_produccion SMALLINT NOT NULL, 
	primaria_m3_d NUMERIC(18, 6) NOT NULL, 
	condensado_m3_d NUMERIC(18, 6) NOT NULL, 
	ngl_m3_d NUMERIC(18, 6) NOT NULL, 
	gasolina_m3_d NUMERIC(18, 6) NOT NULL, 
	gas_libre_km3_d NUMERIC(18, 6) NOT NULL, 
	gas_disuelto_km3_d NUMERIC(18, 6) NOT NULL, 
	registros_count INTEGER NOT NULL, 
	PRIMARY KEY (resumen_id), 
	FOREIGN KEY(release_id) REFERENCES lotes_carga_maestros (release_id) ON DELETE CASCADE
);
GO

CREATE INDEX idx_tech_resumen_lookup ON agrupa_pozos_volumenes_resumen (release_id, marco_code, umr_id, source_filename);
GO

--------------------------------------------------------------------------------
-- TABLA: agrupa_pozos_volumenes_tecnicos
--------------------------------------------------------------------------------
CREATE TABLE agrupa_pozos_volumenes_tecnicos (
	tech_profile_id INTEGER NOT NULL IDENTITY, 
	release_id INTEGER NOT NULL, 
	marco_code VARCHAR(10) NOT NULL, 
	ejercicio_anio SMALLINT NOT NULL, 
	quarter_code VARCHAR(2) NOT NULL, 
	source_filename VARCHAR(255) NOT NULL, 
	area_reserva VARCHAR(120) NULL, 
	umr_id VARCHAR(40) NOT NULL, 
	documento_name VARCHAR(150) NULL, 
	cat_actual VARCHAR(40) NOT NULL, 
	periodo_num INTEGER NULL, 
	primaria_m3_d NUMERIC(16, 6) NOT NULL, 
	condensado_m3_d NUMERIC(16, 6) NOT NULL, 
	ngl_m3_d NUMERIC(16, 6) NOT NULL, 
	gasolina_m3_d NUMERIC(16, 6) NOT NULL, 
	gas_libre_km3_d NUMERIC(16, 6) NOT NULL, 
	gas_disuelto_km3_d NUMERIC(16, 6) NOT NULL, 
	fecha_periodo DATETIME NULL, 
	anio_produccion SMALLINT NOT NULL, 
	incluir_flag VARCHAR(10) NOT NULL, 
	nombre_archivo VARCHAR(255) NULL, 
	PRIMARY KEY (tech_profile_id), 
	FOREIGN KEY(release_id) REFERENCES lotes_carga_maestros (release_id) ON DELETE CASCADE
);
GO

CREATE INDEX idx_tech_vol_file_doc ON agrupa_pozos_volumenes_tecnicos (release_id, marco_code, source_filename, documento_name);
GO

CREATE INDEX idx_tech_vol_umr ON agrupa_pozos_volumenes_tecnicos (release_id, marco_code, umr_id, cat_actual, anio_produccion, incluir_flag);
GO

--------------------------------------------------------------------------------
-- TABLA: auditoria_promocion_lotes
--------------------------------------------------------------------------------
CREATE TABLE auditoria_promocion_lotes (
	audit_id INTEGER NOT NULL IDENTITY, 
	release_id INTEGER NOT NULL, 
	previous_actual_release_id INTEGER NULL, 
	from_status VARCHAR(15) NOT NULL, 
	to_status VARCHAR(15) NOT NULL, 
	sha256_verified VARCHAR(64) NOT NULL, 
	qaqc_passed BIT NOT NULL, 
	actor_user VARCHAR(100) NOT NULL, 
	comments VARCHAR(500) NULL, 
	executed_at DATETIME NOT NULL, 
	PRIMARY KEY (audit_id), 
	FOREIGN KEY(release_id) REFERENCES lotes_carga_maestros (release_id), 
	FOREIGN KEY(previous_actual_release_id) REFERENCES lotes_carga_maestros (release_id)
);
GO

--------------------------------------------------------------------------------
-- TABLA: inventarios_libros
--------------------------------------------------------------------------------
CREATE TABLE inventarios_libros (
	workbook_id INTEGER NOT NULL IDENTITY, 
	release_id INTEGER NOT NULL, 
	ejercicio_anio SMALLINT NOT NULL, 
	quarter_code VARCHAR(10) NOT NULL, 
	source_filename VARCHAR(255) NOT NULL, 
	umr_id VARCHAR(40) NULL, 
	area_inicio VARCHAR(120) NULL, 
	fluido_principal VARCHAR(40) NULL, 
	trimestre_inicio VARCHAR(40) NULL, 
	adr_inicio VARCHAR(120) NULL, 
	fin_concesion_date DATETIME NULL, 
	ejercicio_tag VARCHAR(40) NULL, 
	created_at DATETIME NULL, 
	promoted_by VARCHAR(100) NULL, 
	promoted_at DATETIME NULL, 
	file_sha256 VARCHAR(64) NULL, 
	fin_concesion_b4 VARCHAR(100) NULL, 
	tipo_perfil VARCHAR(100) NULL, 
	usar_gor_individual VARCHAR(100) NULL, 
	tipo_recurso VARCHAR(100) NULL, 
	fecha_inicio_inventario VARCHAR(100) NULL, 
	adr_fm_code VARCHAR(100) NULL, 
	fecha_corte_pd VARCHAR(100) NULL, 
	PRIMARY KEY (workbook_id), 
	FOREIGN KEY(release_id) REFERENCES lotes_carga_maestros (release_id) ON DELETE CASCADE
);
GO

--------------------------------------------------------------------------------
-- TABLA: poligonos_kmz_vertices
--------------------------------------------------------------------------------
CREATE TABLE poligonos_kmz_vertices (
	placemark_id INTEGER NOT NULL, 
	ring_index SMALLINT NOT NULL, 
	vertex_seq INTEGER NOT NULL, 
	x_gk NUMERIC(14, 2) NOT NULL, 
	y_gk NUMERIC(14, 2) NOT NULL, 
	PRIMARY KEY (placemark_id, ring_index, vertex_seq), 
	FOREIGN KEY(placemark_id) REFERENCES poligonos_kmz_capas (placemark_id) ON DELETE CASCADE
);
GO

--------------------------------------------------------------------------------
-- TABLA: resrec_balances
--------------------------------------------------------------------------------
CREATE TABLE resrec_balances (
	resrec_id INTEGER NOT NULL IDENTITY, 
	release_id INTEGER NOT NULL, 
	marco_code VARCHAR(10) NOT NULL, 
	ejercicio_anio SMALLINT NOT NULL, 
	quarter_code VARCHAR(2) NOT NULL, 
	source_filename VARCHAR(255) NOT NULL, 
	run_header_tag VARCHAR(120) NULL, 
	pais VARCHAR(60) NULL, 
	regional_abrev VARCHAR(40) NULL, 
	negocio_abrev VARCHAR(40) NULL, 
	area_reservas VARCHAR(120) NULL, 
	umr_nombre VARCHAR(120) NULL, 
	codigo_fluido VARCHAR(30) NULL, 
	nombre_fluido VARCHAR(80) NULL, 
	codigo_categoria_reservas VARCHAR(30) NULL, 
	categoria_reservas VARCHAR(40) NOT NULL, 
	provincia_abrev VARCHAR(20) NULL, 
	operada_flag VARCHAR(1) NULL, 
	operador_nombre VARCHAR(120) NULL, 
	participacion_wi NUMERIC(10, 6) NULL, 
	codigo_compania VARCHAR(30) NULL, 
	compania_nombre VARCHAR(120) NULL, 
	vol_metrico_gross NUMERIC(18, 6) NOT NULL, 
	vol_metrico_neto NUMERIC(18, 6) NOT NULL, 
	vol_imperial_gross NUMERIC(18, 6) NOT NULL, 
	vol_imperial_neto NUMERIC(18, 6) NOT NULL, 
	vol_boe_gross NUMERIC(18, 6) NOT NULL, 
	vol_boe_neto NUMERIC(18, 6) NOT NULL, 
	liquido_gas_flag VARCHAR(1) NOT NULL, 
	reservorio_id VARCHAR(40) NULL, 
	umr_id VARCHAR(40) NOT NULL, 
	concesion_nombre VARCHAR(150) NULL, 
	res_rec_tipo VARCHAR(15) NULL, 
	tipo_res_flag VARCHAR(10) NULL, 
	PRIMARY KEY (resrec_id), 
	FOREIGN KEY(release_id) REFERENCES lotes_carga_maestros (release_id) ON DELETE CASCADE
);
GO

CREATE INDEX idx_resrec_umr ON resrec_balances (release_id, marco_code, umr_id, categoria_reservas, liquido_gas_flag);
GO

--------------------------------------------------------------------------------
-- TABLA: agrupa_pozos_curvas_meses
--------------------------------------------------------------------------------
CREATE TABLE agrupa_pozos_curvas_meses (
	type_well_id INTEGER NOT NULL, 
	periodo_mes SMALLINT NOT NULL, 
	gas_km3_d NUMERIC(14, 6) NOT NULL, 
	oil_m3_d NUMERIC(14, 6) NOT NULL, 
	ejercicio_anio SMALLINT NOT NULL, 
	quarter_code VARCHAR(2) NOT NULL, 
	PRIMARY KEY (type_well_id, periodo_mes), 
	FOREIGN KEY(type_well_id) REFERENCES agrupa_pozos_curvas (type_well_id) ON DELETE CASCADE
);
GO

--------------------------------------------------------------------------------
-- TABLA: inventarios_pozos
--------------------------------------------------------------------------------
CREATE TABLE inventarios_pozos (
	id INTEGER NOT NULL IDENTITY, 
	release_id INTEGER NULL, 
	workbook_id INTEGER NULL, 
	ejercicio_anio INTEGER NOT NULL, 
	quarter_code VARCHAR(10) NOT NULL, 
	pozo_dbu VARCHAR(120) NULL, 
	pozo_dbu_norm VARCHAR(120) NULL, 
	pad_code VARCHAR(120) NULL, 
	umr_id VARCHAR(40) NULL, 
	nivel_original VARCHAR(80) NULL, 
	nivel_valido VARCHAR(80) NULL, 
	zona_code VARCHAR(60) NULL, 
	p_tipo_code VARCHAR(120) NULL, 
	p_tipo_key VARCHAR(120) NULL, 
	fecha_pem VARCHAR(10) NULL, 
	anio_pem INTEGER NULL, 
	long_rama_m VARCHAR(20) NULL, 
	gor_fila VARCHAR(20) NULL, 
	cat_sec_previa VARCHAR(40) NULL, 
	cat_sec_nueva VARCHAR(40) NULL, 
	cat_prms_previa VARCHAR(40) NULL, 
	cat_prms_nueva VARCHAR(40) NULL, 
	is_ups_sec BIT NULL, 
	is_ups_prms BIT NULL, 
	cambio_flag_sec BIT NULL, 
	cambio_flag_prms BIT NULL, 
	boca_x VARCHAR(50) NULL, 
	boca_y VARCHAR(50) NULL, 
	lp_x VARCHAR(50) NULL, 
	lp_y VARCHAR(50) NULL, 
	ep_x VARCHAR(50) NULL, 
	ep_y VARCHAR(50) NULL, 
	grosor_traza VARCHAR(20) NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(release_id) REFERENCES lotes_carga_maestros (release_id) ON DELETE CASCADE, 
	FOREIGN KEY(workbook_id) REFERENCES inventarios_libros (workbook_id) ON DELETE CASCADE
);
GO

CREATE INDEX idx_inv_wells_release_filter ON inventarios_pozos (release_id, umr_id, nivel_valido, anio_pem, cat_sec_nueva, cat_prms_nueva);
GO

CREATE INDEX idx_inv_wells_dbu ON inventarios_pozos (release_id, pozo_dbu_norm);
GO

--------------------------------------------------------------------------------
-- DATOS INICIALES: app_config
--------------------------------------------------------------------------------
IF NOT EXISTS (SELECT 1 FROM app_config WHERE nombre = 'App_config')
BEGIN
    INSERT INTO app_config (nombre, datos)
    VALUES ('App_config', '{"q_actual": "Q3"}');
END;
GO
