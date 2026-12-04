"""SQLAlchemy 2.0 ORM Models portable MariaDB / SQL Server (DER_v1 con nomenclatura en español).

Usa exclusivamente la Base unificada (`src.config.database.Base`) con `NAMING_CONVENTION`
y tipos portables desde `src.infrastructure.persistence.types` para 100% compatibilidad
entre MariaDB (10.6+/11.x) y Microsoft SQL Server (2019/2022/Azure SQL).
"""
from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    ForeignKey,
    Index,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from src.config.database import Base
from src.infrastructure.persistence.types import (
    ASCII_CHAR,
    BOOL_TYPE,
    DATE_TYPE,
    DATETIME_TYPE,
    DECIMAL_4_2,
    DECIMAL_8_2,
    DECIMAL_8_4,
    DECIMAL_10_2,
    DECIMAL_10_6,
    DECIMAL_14_2,
    DECIMAL_14_4,
    DECIMAL_14_6,
    DECIMAL_18_6,
    INT_TYPE,
    JSON_PORTABLE,
    MARIADB_TABLE_OPTS,
    NCHAR,
    NVARCHAR,
    NVARCHAR_MAX,
    PK_INT,
    SMALL_INT,
    utc_now,
)


# ============================================================================
# 1. NÚCLEO DE VERSIONADO TRIMESTRAL Y CICLO DE VIDA (DRAFT -> ACTUAL -> HISTORICO)
# ============================================================================
class LoteCargaMaestroModel(Base):
    __tablename__ = "lotes_carga_maestros"
    __table_args__ = (
        Index("IX_lotes_carga_maestros_lookup", "domain_code", "marco_code", "status_code", "ejercicio_anio", "quarter_code"),
        Index(
            "UQ_lotes_carga_maestros_active_actual_key",
            "active_actual_key",
            unique=True,
            mssql_where=text("active_actual_key IS NOT NULL"),
        ),
        MARIADB_TABLE_OPTS,
    )

    release_id: Mapped[int] = mapped_column(PK_INT, primary_key=True, autoincrement=True)
    domain_code: Mapped[str] = mapped_column(NVARCHAR(30), nullable=False)
    marco_code: Mapped[str] = mapped_column(NCHAR(10), nullable=False)
    ejercicio_anio: Mapped[int] = mapped_column(SMALL_INT, nullable=False)
    quarter_code: Mapped[str] = mapped_column(NCHAR(2), nullable=False)
    revision_label: Mapped[str] = mapped_column(NVARCHAR(50), nullable=False)
    status_code: Mapped[str] = mapped_column(NVARCHAR(15), nullable=False, default="DRAFT")
    is_current_actual: Mapped[bool] = mapped_column(BOOL_TYPE, nullable=False, default=False)
    sha256_manifest: Mapped[str] = mapped_column(ASCII_CHAR(64), nullable=False)
    created_by: Mapped[str] = mapped_column(NVARCHAR(100), nullable=False, default="system")
    created_at: Mapped[datetime] = mapped_column(DATETIME_TYPE, nullable=False, default=utc_now())
    promoted_by: Mapped[Optional[str]] = mapped_column(NVARCHAR(100), nullable=True)
    promoted_at: Mapped[Optional[datetime]] = mapped_column(DATETIME_TYPE, nullable=True)
    nombre_archivo: Mapped[Optional[str]] = mapped_column(NVARCHAR_MAX(), nullable=True)
    active_actual_key: Mapped[Optional[str]] = mapped_column(NVARCHAR(45), nullable=True)


class AuditoriaPromocionLoteModel(Base):
    __tablename__ = "auditoria_promocion_lotes"
    __table_args__ = (
        Index("IX_auditoria_promocion_lotes_release_status", "release_id", "from_status", "to_status"),
        Index("IX_auditoria_promocion_lotes_prev_release_id", "previous_actual_release_id"),
        MARIADB_TABLE_OPTS,
    )

    audit_id: Mapped[int] = mapped_column(PK_INT, primary_key=True, autoincrement=True)
    release_id: Mapped[int] = mapped_column(
        INT_TYPE,
        ForeignKey(
            "lotes_carga_maestros.release_id",
            ondelete="CASCADE",
            name="FK_auditoria_promocion_lotes_release_id_lotes_carga_maestros",
        ),
        nullable=False,
    )
    # NO ACTION evita Msg 1785 (múltiples rutas CASCADE) en Microsoft SQL Server
    previous_actual_release_id: Mapped[Optional[int]] = mapped_column(
        INT_TYPE,
        ForeignKey(
            "lotes_carga_maestros.release_id",
            ondelete="NO ACTION",
            name="FK_auditoria_promocion_lotes_prev_release_id_lotes_carga_maestros",
        ),
        nullable=True,
    )
    from_status: Mapped[str] = mapped_column(NVARCHAR(15), nullable=False)
    to_status: Mapped[str] = mapped_column(NVARCHAR(15), nullable=False)
    sha256_verified: Mapped[str] = mapped_column(ASCII_CHAR(64), nullable=False)
    qaqc_passed: Mapped[bool] = mapped_column(BOOL_TYPE, nullable=False)
    actor_user: Mapped[str] = mapped_column(NVARCHAR(100), nullable=False)
    comments: Mapped[Optional[str]] = mapped_column(NVARCHAR_MAX(), nullable=True)
    executed_at: Mapped[datetime] = mapped_column(DATETIME_TYPE, nullable=False, default=utc_now())


# ============================================================================
# 2. MAESTRO 00-Archivos_Pivot
# ============================================================================
class ArchivoPivotHubAdrModel(Base):
    __tablename__ = "archivos_pivot_hub_adr"
    __table_args__ = (
        Index("IX_archivos_pivot_hub_adr_cascade", "umr_id", "priority_level", "archivo_origen_key", "tipo_inventario_key"),
        MARIADB_TABLE_OPTS,
    )

    hub_rule_id: Mapped[int] = mapped_column(PK_INT, primary_key=True, autoincrement=True)
    umr_id: Mapped[str] = mapped_column(NVARCHAR(40), nullable=False)
    archivo_origen_key: Mapped[str] = mapped_column(NVARCHAR(150), nullable=False, default="")
    tipo_inventario_key: Mapped[str] = mapped_column(NVARCHAR(40), nullable=False, default="")
    priority_level: Mapped[int] = mapped_column(SMALL_INT, nullable=False)
    hub_name: Mapped[str] = mapped_column(NVARCHAR(80), nullable=False)
    tipo_area: Mapped[str] = mapped_column(NVARCHAR(40), nullable=False)
    adr_code: Mapped[str] = mapped_column(NVARCHAR(120), nullable=False)
    adr_nombre: Mapped[Optional[str]] = mapped_column(NVARCHAR(150), nullable=True)
    area_name: Mapped[str] = mapped_column(NVARCHAR(120), nullable=False)
    tipo_inventario: Mapped[Optional[str]] = mapped_column(NVARCHAR(60), nullable=True)
    archivo_origen: Mapped[Optional[str]] = mapped_column(NVARCHAR_MAX(), nullable=True)
    fluido: Mapped[Optional[str]] = mapped_column(NVARCHAR(40), nullable=True)
    inv_pd: Mapped[Optional[str]] = mapped_column(NVARCHAR(120), nullable=True)
    inv_pd_actualizado: Mapped[Optional[str]] = mapped_column(NVARCHAR(60), nullable=True)
    inv_res: Mapped[Optional[str]] = mapped_column(NVARCHAR(120), nullable=True)
    inv_res_actualizado: Mapped[Optional[str]] = mapped_column(NVARCHAR(60), nullable=True)
    agrupa: Mapped[Optional[str]] = mapped_column(NVARCHAR(120), nullable=True)
    agrupa_actualizado: Mapped[Optional[str]] = mapped_column(NVARCHAR(60), nullable=True)
    observacion: Mapped[Optional[str]] = mapped_column(NVARCHAR(500), nullable=True)
    fin_concesion_date: Mapped[Optional[date]] = mapped_column(DATE_TYPE, nullable=True)
    is_active: Mapped[bool] = mapped_column(BOOL_TYPE, nullable=False, default=True)


class ArchivoPivotGorPotiModel(Base):
    __tablename__ = "archivos_pivot_gor_poti"
    __table_args__ = (MARIADB_TABLE_OPTS,)

    p_tipo_key: Mapped[str] = mapped_column(NVARCHAR(120), primary_key=True)
    p_tipo_display: Mapped[str] = mapped_column(NVARCHAR(120), nullable=False)
    gor_poti: Mapped[Decimal] = mapped_column(DECIMAL_14_4, nullable=False)
    comentario: Mapped[Optional[str]] = mapped_column(NVARCHAR_MAX(), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DATETIME_TYPE, nullable=False, default=utc_now())


class ArchivoPivotEquivalenciaNivelesModel(Base):
    __tablename__ = "archivos_pivot_equivalencia_niveles"
    __table_args__ = (MARIADB_TABLE_OPTS,)

    nivel_alias_key: Mapped[str] = mapped_column(NVARCHAR(80), primary_key=True)
    nivel_valido: Mapped[str] = mapped_column(NVARCHAR(80), nullable=False)
    nivel_general: Mapped[Optional[str]] = mapped_column(NVARCHAR(80), nullable=True)
    nivel_orden: Mapped[int] = mapped_column(SMALL_INT, nullable=False, default=999)
    color_hexa: Mapped[str] = mapped_column(NCHAR(7), nullable=False, default="#A5A5A5")


class ArchivoPivotPozosPdRefModel(Base):
    __tablename__ = "archivos_pivot_pozos_pd_ref"
    __table_args__ = (MARIADB_TABLE_OPTS,)

    ref_pd_well_id: Mapped[int] = mapped_column(PK_INT, primary_key=True, autoincrement=True)
    pozo_name: Mapped[str] = mapped_column(NVARCHAR(120), nullable=False)
    reserva_cat: Mapped[str] = mapped_column(NVARCHAR(30), nullable=False, default="PD")
    mapa_source: Mapped[Optional[str]] = mapped_column(NVARCHAR(150), nullable=True)
    yacimiento_name: Mapped[Optional[str]] = mapped_column(NVARCHAR(120), nullable=True)
    incertidumbre_fluid: Mapped[Optional[str]] = mapped_column(NVARCHAR(40), nullable=True)
    fluido_code: Mapped[Optional[str]] = mapped_column(NVARCHAR(40), nullable=True)
    xl_coord: Mapped[Decimal] = mapped_column(DECIMAL_14_2, nullable=False)
    yl_coord: Mapped[Decimal] = mapped_column(DECIMAL_14_2, nullable=False)
    xe_coord: Mapped[Decimal] = mapped_column(DECIMAL_14_2, nullable=False)
    ye_coord: Mapped[Decimal] = mapped_column(DECIMAL_14_2, nullable=False)


# ============================================================================
# 3. MAESTRO 01-Inventarios (Libros, Pozos y Polígonos de Libro)
# ============================================================================
class InventarioLibroModel(Base):
    __tablename__ = "inventarios_libros"
    __table_args__ = (
        Index("IX_inventarios_libros_release_id", "release_id"),
        MARIADB_TABLE_OPTS,
    )

    workbook_id: Mapped[int] = mapped_column(PK_INT, primary_key=True, autoincrement=True)
    release_id: Mapped[int] = mapped_column(
        INT_TYPE,
        ForeignKey(
            "lotes_carga_maestros.release_id",
            ondelete="CASCADE",
            name="FK_inventarios_libros_release_id_lotes_carga_maestros",
        ),
        nullable=False,
    )
    ejercicio_anio: Mapped[int] = mapped_column(SMALL_INT, nullable=False)
    quarter_code: Mapped[str] = mapped_column(NVARCHAR(10), nullable=False)
    source_filename: Mapped[str] = mapped_column(NVARCHAR_MAX(), nullable=False)
    umr_id: Mapped[Optional[str]] = mapped_column(NVARCHAR(40), nullable=True)
    area_inicio: Mapped[Optional[str]] = mapped_column(NVARCHAR(120), nullable=True)
    fluido_principal: Mapped[Optional[str]] = mapped_column(NVARCHAR(40), nullable=True)
    trimestre_inicio: Mapped[Optional[str]] = mapped_column(NVARCHAR(40), nullable=True)
    adr_inicio: Mapped[Optional[str]] = mapped_column(NVARCHAR(120), nullable=True)
    fin_concesion_date: Mapped[Optional[datetime]] = mapped_column(DATETIME_TYPE, nullable=True)
    ejercicio_tag: Mapped[Optional[str]] = mapped_column(NVARCHAR(40), nullable=True)
    created_at: Mapped[Optional[datetime]] = mapped_column(DATETIME_TYPE, nullable=True, default=utc_now())
    promoted_by: Mapped[Optional[str]] = mapped_column(NVARCHAR(100), nullable=True)
    promoted_at: Mapped[Optional[datetime]] = mapped_column(DATETIME_TYPE, nullable=True)
    file_sha256: Mapped[Optional[str]] = mapped_column(ASCII_CHAR(64), nullable=True)
    fin_concesion_b4: Mapped[Optional[str]] = mapped_column(NVARCHAR(100), nullable=True)
    tipo_perfil: Mapped[Optional[str]] = mapped_column(NVARCHAR(100), nullable=True)
    usar_gor_individual: Mapped[Optional[str]] = mapped_column(NVARCHAR(100), nullable=True)
    tipo_recurso: Mapped[Optional[str]] = mapped_column(NVARCHAR(100), nullable=True)
    fecha_inicio_inventario: Mapped[Optional[str]] = mapped_column(NVARCHAR(100), nullable=True)
    adr_fm_code: Mapped[Optional[str]] = mapped_column(NVARCHAR(100), nullable=True)
    fecha_corte_pd: Mapped[Optional[str]] = mapped_column(NVARCHAR(100), nullable=True)


class InventarioPozoModel(Base):
    __tablename__ = "inventarios_pozos"
    __table_args__ = (
        Index("IX_inventarios_pozos_release_filter", "release_id", "umr_id", "nivel_valido", "anio_pem", "cat_sec_nueva", "cat_prms_nueva"),
        Index("IX_inventarios_pozos_dbu", "release_id", "pozo_dbu_norm"),
        Index("IX_inventarios_pozos_workbook_id", "workbook_id"),
        MARIADB_TABLE_OPTS,
    )

    id: Mapped[int] = mapped_column(PK_INT, primary_key=True, autoincrement=True)
    # NO ACTION evita Msg 1785 en SQL Server (la cascada llega por workbook_id -> inventarios_libros -> lotes_carga_maestros)
    release_id: Mapped[Optional[int]] = mapped_column(
        INT_TYPE,
        ForeignKey(
            "lotes_carga_maestros.release_id",
            ondelete="NO ACTION",
            name="FK_inventarios_pozos_release_id_lotes_carga_maestros",
        ),
        nullable=True,
    )
    workbook_id: Mapped[Optional[int]] = mapped_column(
        INT_TYPE,
        ForeignKey(
            "inventarios_libros.workbook_id",
            ondelete="CASCADE",
            name="FK_inventarios_pozos_workbook_id_inventarios_libros",
        ),
        nullable=True,
    )
    ejercicio_anio: Mapped[int] = mapped_column(SMALL_INT, nullable=False)
    quarter_code: Mapped[str] = mapped_column(NVARCHAR(10), nullable=False)
    pozo_dbu: Mapped[Optional[str]] = mapped_column(NVARCHAR(120), nullable=True)
    pozo_dbu_norm: Mapped[Optional[str]] = mapped_column(NVARCHAR(120), nullable=True)
    pad_code: Mapped[Optional[str]] = mapped_column(NVARCHAR(120), nullable=True)
    umr_id: Mapped[Optional[str]] = mapped_column(NVARCHAR(40), nullable=True)
    nivel_original: Mapped[Optional[str]] = mapped_column(NVARCHAR(80), nullable=True)
    nivel_valido: Mapped[Optional[str]] = mapped_column(NVARCHAR(80), nullable=True)
    zona_code: Mapped[Optional[str]] = mapped_column(NVARCHAR(60), nullable=True)
    p_tipo_code: Mapped[Optional[str]] = mapped_column(NVARCHAR(120), nullable=True)
    p_tipo_key: Mapped[Optional[str]] = mapped_column(NVARCHAR(120), nullable=True)
    fecha_pem: Mapped[Optional[str]] = mapped_column(NVARCHAR(10), nullable=True)
    anio_pem: Mapped[Optional[int]] = mapped_column(INT_TYPE, nullable=True)
    long_rama_m: Mapped[Optional[str]] = mapped_column(NVARCHAR(20), nullable=True)
    gor_fila: Mapped[Optional[str]] = mapped_column(NVARCHAR(20), nullable=True)
    cat_sec_previa: Mapped[Optional[str]] = mapped_column(NVARCHAR(40), nullable=True)
    cat_sec_nueva: Mapped[Optional[str]] = mapped_column(NVARCHAR(40), nullable=True)
    cat_prms_previa: Mapped[Optional[str]] = mapped_column(NVARCHAR(40), nullable=True)
    cat_prms_nueva: Mapped[Optional[str]] = mapped_column(NVARCHAR(40), nullable=True)
    is_ups_sec: Mapped[Optional[bool]] = mapped_column(BOOL_TYPE, nullable=True, default=False)
    is_ups_prms: Mapped[Optional[bool]] = mapped_column(BOOL_TYPE, nullable=True, default=False)
    cambio_flag_sec: Mapped[Optional[bool]] = mapped_column(BOOL_TYPE, nullable=True, default=False)
    cambio_flag_prms: Mapped[Optional[bool]] = mapped_column(BOOL_TYPE, nullable=True, default=False)
    boca_x: Mapped[Optional[str]] = mapped_column(NVARCHAR(50), nullable=True)
    boca_y: Mapped[Optional[str]] = mapped_column(NVARCHAR(50), nullable=True)
    lp_x: Mapped[Optional[str]] = mapped_column(NVARCHAR(50), nullable=True)
    lp_y: Mapped[Optional[str]] = mapped_column(NVARCHAR(50), nullable=True)
    ep_x: Mapped[Optional[str]] = mapped_column(NVARCHAR(50), nullable=True)
    ep_y: Mapped[Optional[str]] = mapped_column(NVARCHAR(50), nullable=True)
    grosor_traza: Mapped[Optional[str]] = mapped_column(NVARCHAR(20), nullable=True)


class InventarioPoligonoLibroModel(Base):
    __tablename__ = "inventarios_poligonos_libros"
    __table_args__ = (MARIADB_TABLE_OPTS,)

    workbook_id: Mapped[int] = mapped_column(
        INT_TYPE,
        ForeignKey(
            "inventarios_libros.workbook_id",
            ondelete="CASCADE",
            name="FK_inventarios_poligonos_libros_workbook_id_inventarios_libros",
        ),
        primary_key=True,
    )
    vertex_seq: Mapped[int] = mapped_column(INT_TYPE, primary_key=True)
    x_gk: Mapped[Decimal] = mapped_column(DECIMAL_14_2, nullable=False)
    y_gk: Mapped[Decimal] = mapped_column(DECIMAL_14_2, nullable=False)
    ejercicio_anio: Mapped[int] = mapped_column(SMALL_INT, nullable=False)
    quarter_code: Mapped[str] = mapped_column(NVARCHAR(2), nullable=False)


# ============================================================================
# 4. MAESTRO 02-Agrupa Pozos (Pozos Tipo y Volúmenes Técnicos)
# ============================================================================
class AgrupaPozosCurvaModel(Base):
    __tablename__ = "agrupa_pozos_curvas"
    __table_args__ = (
        Index("IX_agrupa_pozos_curvas_lookup", "release_id", "source_filename_key", "p_tipo_key"),
        MARIADB_TABLE_OPTS,
    )

    type_well_id: Mapped[int] = mapped_column(PK_INT, primary_key=True, autoincrement=True)
    release_id: Mapped[int] = mapped_column(
        INT_TYPE,
        ForeignKey(
            "lotes_carga_maestros.release_id",
            ondelete="CASCADE",
            name="FK_agrupa_pozos_curvas_release_id_lotes_carga_maestros",
        ),
        nullable=False,
    )
    ejercicio_anio: Mapped[int] = mapped_column(SMALL_INT, nullable=False)
    quarter_code: Mapped[str] = mapped_column(NVARCHAR(2), nullable=False)
    source_filename_key: Mapped[str] = mapped_column(NVARCHAR(150), nullable=False)
    p_tipo_code: Mapped[str] = mapped_column(NVARCHAR(120), nullable=False)
    p_tipo_key: Mapped[str] = mapped_column(NVARCHAR(120), nullable=False)
    incr_p50_p90: Mapped[Decimal] = mapped_column(DECIMAL_10_6, nullable=False, default=Decimal("0.0"))
    factor_fasb_bdp: Mapped[Optional[Decimal]] = mapped_column(DECIMAL_10_6, nullable=True)
    factor_ngl_bdp: Mapped[Optional[Decimal]] = mapped_column(DECIMAL_10_6, nullable=True)
    factor_gasol_bdp: Mapped[Optional[Decimal]] = mapped_column(DECIMAL_10_6, nullable=True)
    eur_gas_p90_tabla_mm3: Mapped[Optional[Decimal]] = mapped_column(DECIMAL_14_4, nullable=True)
    eur_gas_p50_tabla_mm3: Mapped[Optional[Decimal]] = mapped_column(DECIMAL_14_4, nullable=True)
    eur_oil_p90_tabla_km3: Mapped[Optional[Decimal]] = mapped_column(DECIMAL_14_4, nullable=True)
    eur_oil_p50_tabla_km3: Mapped[Optional[Decimal]] = mapped_column(DECIMAL_14_4, nullable=True)
    qi_qmax: Mapped[Optional[Decimal]] = mapped_column(DECIMAL_14_4, nullable=True)
    t_qmax_mes: Mapped[Optional[Decimal]] = mapped_column(DECIMAL_8_2, nullable=True)
    dei_anual: Mapped[Optional[Decimal]] = mapped_column(DECIMAL_10_6, nullable=True)
    b_exponent: Mapped[Optional[Decimal]] = mapped_column(DECIMAL_8_4, nullable=True)
    t_switch_mes: Mapped[Optional[Decimal]] = mapped_column(DECIMAL_8_2, nullable=True)
    def_anual: Mapped[Optional[Decimal]] = mapped_column(DECIMAL_10_6, nullable=True)
    long_referencia_m: Mapped[Optional[Decimal]] = mapped_column(DECIMAL_10_2, nullable=True)
    long_max_pnd_m: Mapped[Optional[Decimal]] = mapped_column(DECIMAL_10_2, nullable=True)
    eur_oil_p90_calc_km3: Mapped[Decimal] = mapped_column(DECIMAL_14_4, nullable=False, default=Decimal("0.0"))
    eur_gas_p90_calc_mm3: Mapped[Decimal] = mapped_column(DECIMAL_14_4, nullable=False, default=Decimal("0.0"))
    nombre_archivo: Mapped[Optional[str]] = mapped_column(NVARCHAR(255), nullable=True)


class AgrupaPozosCurvaMesModel(Base):
    __tablename__ = "agrupa_pozos_curvas_meses"
    __table_args__ = (MARIADB_TABLE_OPTS,)

    type_well_id: Mapped[int] = mapped_column(
        INT_TYPE,
        ForeignKey(
            "agrupa_pozos_curvas.type_well_id",
            ondelete="CASCADE",
            name="FK_agrupa_pozos_curvas_meses_type_well_id_agrupa_pozos_curvas",
        ),
        primary_key=True,
    )
    periodo_mes: Mapped[int] = mapped_column(SMALL_INT, primary_key=True)
    gas_km3_d: Mapped[Decimal] = mapped_column(DECIMAL_14_6, nullable=False, default=Decimal("0.0"))
    oil_m3_d: Mapped[Decimal] = mapped_column(DECIMAL_14_6, nullable=False, default=Decimal("0.0"))
    ejercicio_anio: Mapped[int] = mapped_column(SMALL_INT, nullable=False)
    quarter_code: Mapped[str] = mapped_column(NVARCHAR(2), nullable=False)


class AgrupaPozosVolumenTecnicoModel(Base):
    __tablename__ = "agrupa_pozos_volumenes_tecnicos"
    __table_args__ = (
        Index("IX_agrupa_pozos_volumenes_tecnicos_umr", "release_id", "marco_code", "umr_id", "cat_actual", "anio_produccion", "incluir_flag"),
        Index("IX_agrupa_pozos_volumenes_tecnicos_file_doc", "release_id", "marco_code", "source_filename", "documento_name"),
        MARIADB_TABLE_OPTS,
    )

    tech_profile_id: Mapped[int] = mapped_column(PK_INT, primary_key=True, autoincrement=True)
    release_id: Mapped[int] = mapped_column(
        INT_TYPE,
        ForeignKey(
            "lotes_carga_maestros.release_id",
            ondelete="CASCADE",
            name="FK_agrupa_pozos_vol_tecnicos_release_id_lotes_carga_maestros",
        ),
        nullable=False,
    )
    marco_code: Mapped[str] = mapped_column(NCHAR(10), nullable=False)
    ejercicio_anio: Mapped[int] = mapped_column(SMALL_INT, nullable=False)
    quarter_code: Mapped[str] = mapped_column(NVARCHAR(2), nullable=False)
    source_filename: Mapped[str] = mapped_column(NVARCHAR(255), nullable=False)
    area_reserva: Mapped[Optional[str]] = mapped_column(NVARCHAR(120), nullable=True)
    umr_id: Mapped[str] = mapped_column(NVARCHAR(40), nullable=False)
    documento_name: Mapped[Optional[str]] = mapped_column(NVARCHAR(150), nullable=True)
    cat_actual: Mapped[str] = mapped_column(NVARCHAR(40), nullable=False)
    periodo_num: Mapped[Optional[int]] = mapped_column(INT_TYPE, nullable=True)
    primaria_m3_d: Mapped[Decimal] = mapped_column(DECIMAL_18_6, nullable=False, default=Decimal("0.0"))
    condensado_m3_d: Mapped[Decimal] = mapped_column(DECIMAL_18_6, nullable=False, default=Decimal("0.0"))
    ngl_m3_d: Mapped[Decimal] = mapped_column(DECIMAL_18_6, nullable=False, default=Decimal("0.0"))
    gasolina_m3_d: Mapped[Decimal] = mapped_column(DECIMAL_18_6, nullable=False, default=Decimal("0.0"))
    gas_libre_km3_d: Mapped[Decimal] = mapped_column(DECIMAL_18_6, nullable=False, default=Decimal("0.0"))
    gas_disuelto_km3_d: Mapped[Decimal] = mapped_column(DECIMAL_18_6, nullable=False, default=Decimal("0.0"))
    fecha_periodo: Mapped[Optional[date]] = mapped_column(DATE_TYPE, nullable=True)
    anio_produccion: Mapped[int] = mapped_column(SMALL_INT, nullable=False)
    incluir_flag: Mapped[str] = mapped_column(NVARCHAR(10), nullable=False, default="SI")
    nombre_archivo: Mapped[Optional[str]] = mapped_column(NVARCHAR_MAX(), nullable=True)


class AgrupaPozosArchivoModel(Base):
    __tablename__ = "agrupa_pozos_archivos"
    __table_args__ = (
        UniqueConstraint("release_id", "marco_code", "source_filename", name="UQ_agrupa_pozos_archivos_rel_marco_file"),
        Index("IX_agrupa_pozos_archivos_lookup", "release_id", "marco_code"),
        MARIADB_TABLE_OPTS,
    )

    archivo_id: Mapped[int] = mapped_column(PK_INT, primary_key=True, autoincrement=True)
    release_id: Mapped[int] = mapped_column(
        INT_TYPE,
        ForeignKey(
            "lotes_carga_maestros.release_id",
            ondelete="CASCADE",
            name="FK_agrupa_pozos_archivos_release_id_lotes_carga_maestros",
        ),
        nullable=False,
    )
    marco_code: Mapped[str] = mapped_column(NCHAR(10), nullable=False)
    ejercicio_anio: Mapped[int] = mapped_column(SMALL_INT, nullable=False)
    quarter_code: Mapped[str] = mapped_column(NVARCHAR(2), nullable=False)
    source_filename: Mapped[str] = mapped_column(NVARCHAR(255), nullable=False)
    nombre_archivo: Mapped[Optional[str]] = mapped_column(NVARCHAR(255), nullable=True)
    registros_count: Mapped[int] = mapped_column(INT_TYPE, nullable=False, default=0)


class AgrupaPozosVolumenResumenModel(Base):
    __tablename__ = "agrupa_pozos_volumenes_resumen"
    __table_args__ = (
        Index("IX_agrupa_pozos_volumenes_resumen_lookup", "release_id", "marco_code", "umr_id", "source_filename"),
        MARIADB_TABLE_OPTS,
    )

    resumen_id: Mapped[int] = mapped_column(PK_INT, primary_key=True, autoincrement=True)
    release_id: Mapped[int] = mapped_column(
        INT_TYPE,
        ForeignKey(
            "lotes_carga_maestros.release_id",
            ondelete="CASCADE",
            name="FK_agrupa_pozos_vol_resumen_release_id_lotes_carga_maestros",
        ),
        nullable=False,
    )
    marco_code: Mapped[str] = mapped_column(NCHAR(10), nullable=False)
    ejercicio_anio: Mapped[int] = mapped_column(SMALL_INT, nullable=False)
    quarter_code: Mapped[str] = mapped_column(NVARCHAR(2), nullable=False)
    source_filename: Mapped[str] = mapped_column(NVARCHAR(255), nullable=False)
    umr_id: Mapped[str] = mapped_column(NVARCHAR(40), nullable=False)
    cat_actual: Mapped[str] = mapped_column(NVARCHAR(40), nullable=False)
    fecha_periodo: Mapped[Optional[date]] = mapped_column(DATE_TYPE, nullable=True)
    anio_produccion: Mapped[int] = mapped_column(SMALL_INT, nullable=False)
    primaria_m3_d: Mapped[Decimal] = mapped_column(DECIMAL_18_6, nullable=False, default=Decimal("0.0"))
    condensado_m3_d: Mapped[Decimal] = mapped_column(DECIMAL_18_6, nullable=False, default=Decimal("0.0"))
    ngl_m3_d: Mapped[Decimal] = mapped_column(DECIMAL_18_6, nullable=False, default=Decimal("0.0"))
    gasolina_m3_d: Mapped[Decimal] = mapped_column(DECIMAL_18_6, nullable=False, default=Decimal("0.0"))
    gas_libre_km3_d: Mapped[Decimal] = mapped_column(DECIMAL_18_6, nullable=False, default=Decimal("0.0"))
    gas_disuelto_km3_d: Mapped[Decimal] = mapped_column(DECIMAL_18_6, nullable=False, default=Decimal("0.0"))
    registros_count: Mapped[int] = mapped_column(INT_TYPE, nullable=False, default=1)


# ============================================================================
# 5. MAESTRO 03-RES-REC (Balances Volumétricos)
# ============================================================================
class ResRecBalanceModel(Base):
    __tablename__ = "resrec_balances"
    __table_args__ = (
        Index("IX_resrec_balances_umr", "release_id", "marco_code", "umr_id", "categoria_reservas", "liquido_gas_flag"),
        MARIADB_TABLE_OPTS,
    )

    resrec_id: Mapped[int] = mapped_column(PK_INT, primary_key=True, autoincrement=True)
    release_id: Mapped[int] = mapped_column(
        INT_TYPE,
        ForeignKey(
            "lotes_carga_maestros.release_id",
            ondelete="CASCADE",
            name="FK_resrec_balances_release_id_lotes_carga_maestros",
        ),
        nullable=False,
    )
    marco_code: Mapped[str] = mapped_column(NCHAR(10), nullable=False)
    ejercicio_anio: Mapped[int] = mapped_column(SMALL_INT, nullable=False)
    quarter_code: Mapped[str] = mapped_column(NVARCHAR(2), nullable=False)
    source_filename: Mapped[str] = mapped_column(NVARCHAR_MAX(), nullable=False)
    run_header_tag: Mapped[Optional[str]] = mapped_column(NVARCHAR(120), nullable=True)
    pais: Mapped[Optional[str]] = mapped_column(NVARCHAR(60), nullable=True)
    regional_abrev: Mapped[Optional[str]] = mapped_column(NVARCHAR(40), nullable=True)
    negocio_abrev: Mapped[Optional[str]] = mapped_column(NVARCHAR(40), nullable=True)
    area_reservas: Mapped[Optional[str]] = mapped_column(NVARCHAR(120), nullable=True)
    umr_nombre: Mapped[Optional[str]] = mapped_column(NVARCHAR(120), nullable=True)
    codigo_fluido: Mapped[Optional[str]] = mapped_column(NVARCHAR(30), nullable=True)
    nombre_fluido: Mapped[Optional[str]] = mapped_column(NVARCHAR(80), nullable=True)
    codigo_categoria_reservas: Mapped[Optional[str]] = mapped_column(NVARCHAR(30), nullable=True)
    categoria_reservas: Mapped[str] = mapped_column(NVARCHAR(40), nullable=False)
    provincia_abrev: Mapped[Optional[str]] = mapped_column(NVARCHAR(20), nullable=True)
    operada_flag: Mapped[Optional[str]] = mapped_column(NVARCHAR(1), nullable=True)
    operador_nombre: Mapped[Optional[str]] = mapped_column(NVARCHAR(120), nullable=True)
    participacion_wi: Mapped[Optional[Decimal]] = mapped_column(DECIMAL_10_6, nullable=True)
    codigo_compania: Mapped[Optional[str]] = mapped_column(NVARCHAR(30), nullable=True)
    compania_nombre: Mapped[Optional[str]] = mapped_column(NVARCHAR(120), nullable=True)
    vol_metrico_gross: Mapped[Decimal] = mapped_column(DECIMAL_18_6, nullable=False, default=Decimal("0.0"))
    vol_metrico_neto: Mapped[Decimal] = mapped_column(DECIMAL_18_6, nullable=False, default=Decimal("0.0"))
    vol_imperial_gross: Mapped[Decimal] = mapped_column(DECIMAL_18_6, nullable=False, default=Decimal("0.0"))
    vol_imperial_neto: Mapped[Decimal] = mapped_column(DECIMAL_18_6, nullable=False, default=Decimal("0.0"))
    vol_boe_gross: Mapped[Decimal] = mapped_column(DECIMAL_18_6, nullable=False, default=Decimal("0.0"))
    vol_boe_neto: Mapped[Decimal] = mapped_column(DECIMAL_18_6, nullable=False, default=Decimal("0.0"))
    liquido_gas_flag: Mapped[str] = mapped_column(NVARCHAR(1), nullable=False)
    reservorio_id: Mapped[Optional[str]] = mapped_column(NVARCHAR(40), nullable=True)
    umr_id: Mapped[str] = mapped_column(NVARCHAR(40), nullable=False)
    concesion_nombre: Mapped[Optional[str]] = mapped_column(NVARCHAR(150), nullable=True)
    res_rec_tipo: Mapped[Optional[str]] = mapped_column(NVARCHAR(15), nullable=True)
    tipo_res_flag: Mapped[Optional[str]] = mapped_column(NVARCHAR(10), nullable=True)


# ============================================================================
# 6. MAESTRO 05-PA (Plan Anual - Siempre Vigente sin release_id desde v8)
# ============================================================================
class PaPozoModel(Base):
    __tablename__ = "pa_pozos"
    __table_args__ = (
        Index("IX_pa_pozos_match", "umr_id", "pozo_dbu_norm"),
        MARIADB_TABLE_OPTS,
    )

    pa_well_id: Mapped[int] = mapped_column(PK_INT, primary_key=True, autoincrement=True)
    pa_area_reserva: Mapped[Optional[str]] = mapped_column(NVARCHAR(120), nullable=True)
    pozo_pa: Mapped[str] = mapped_column(NVARCHAR(120), nullable=False)
    fecha_pem_pa: Mapped[Optional[date]] = mapped_column(DATE_TYPE, nullable=True)
    umr_id: Mapped[str] = mapped_column(NVARCHAR(40), nullable=False)
    pozo_dbu: Mapped[Optional[str]] = mapped_column(NVARCHAR(120), nullable=True)
    pozo_dbu_norm: Mapped[str] = mapped_column(NVARCHAR(120), nullable=False, default="")
    pa_boca_x: Mapped[Optional[Decimal]] = mapped_column(DECIMAL_14_2, nullable=True)
    pa_boca_y: Mapped[Optional[Decimal]] = mapped_column(DECIMAL_14_2, nullable=True)
    pa_lp_x: Mapped[Optional[Decimal]] = mapped_column(DECIMAL_14_2, nullable=True)
    pa_lp_y: Mapped[Optional[Decimal]] = mapped_column(DECIMAL_14_2, nullable=True)
    pa_ep_x: Mapped[Optional[Decimal]] = mapped_column(DECIMAL_14_2, nullable=True)
    pa_ep_y: Mapped[Optional[Decimal]] = mapped_column(DECIMAL_14_2, nullable=True)
    pa_nivel: Mapped[Optional[str]] = mapped_column(NVARCHAR(80), nullable=True)
    nombre_archivo: Mapped[Optional[str]] = mapped_column(NVARCHAR(255), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DATETIME_TYPE, nullable=False, default=utc_now())


# ============================================================================
# 7. MAESTRO 04-Poligonos KMZ (Capas y Vértices - Siempre Vigente sin release_id desde v8)
# ============================================================================
class PoligonoKmzCapaModel(Base):
    __tablename__ = "poligonos_kmz_capas"
    __table_args__ = (
        Index("IX_poligonos_kmz_capas_layer_type", "kmz_layer_type"),
        MARIADB_TABLE_OPTS,
    )

    placemark_id: Mapped[int] = mapped_column(PK_INT, primary_key=True, autoincrement=True)
    kmz_layer_type: Mapped[str] = mapped_column(NVARCHAR(40), nullable=False)
    placemark_name: Mapped[str] = mapped_column(NVARCHAR(150), nullable=False)
    geometry_type: Mapped[str] = mapped_column(NVARCHAR(20), nullable=False)
    line_color_hex: Mapped[str] = mapped_column(NCHAR(7), nullable=False, default="#64748B")
    fill_color_hex: Mapped[Optional[str]] = mapped_column(NVARCHAR(30), nullable=True)
    line_width: Mapped[Decimal] = mapped_column(DECIMAL_4_2, nullable=False, default=Decimal("1.40"))
    predominant_adr: Mapped[Optional[str]] = mapped_column(NVARCHAR(120), nullable=True)
    bbox_min_x: Mapped[Decimal] = mapped_column(DECIMAL_14_2, nullable=False)
    bbox_max_x: Mapped[Decimal] = mapped_column(DECIMAL_14_2, nullable=False)
    bbox_min_y: Mapped[Decimal] = mapped_column(DECIMAL_14_2, nullable=False)
    bbox_max_y: Mapped[Decimal] = mapped_column(DECIMAL_14_2, nullable=False)
    nombre_archivo: Mapped[Optional[str]] = mapped_column(NVARCHAR_MAX(), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DATETIME_TYPE, nullable=False, default=utc_now())


class PoligonoKmzVerticeModel(Base):
    __tablename__ = "poligonos_kmz_vertices"
    __table_args__ = (MARIADB_TABLE_OPTS,)

    placemark_id: Mapped[int] = mapped_column(
        INT_TYPE,
        ForeignKey(
            "poligonos_kmz_capas.placemark_id",
            ondelete="CASCADE",
            name="FK_poligonos_kmz_vertices_placemark_id_poligonos_kmz_capas",
        ),
        primary_key=True,
    )
    ring_index: Mapped[int] = mapped_column(SMALL_INT, primary_key=True, default=0)
    vertex_seq: Mapped[int] = mapped_column(INT_TYPE, primary_key=True)
    x_gk: Mapped[Decimal] = mapped_column(DECIMAL_14_2, nullable=False)
    y_gk: Mapped[Decimal] = mapped_column(DECIMAL_14_2, nullable=False)


# ============================================================================
# 8. CONFIGURACIÓN DEL SISTEMA
# ============================================================================
class AppConfigModel(Base):
    __tablename__ = "app_config"
    __table_args__ = (MARIADB_TABLE_OPTS,)

    nombre: Mapped[str] = mapped_column(NCHAR(50), primary_key=True)
    datos: Mapped[str] = mapped_column(JSON_PORTABLE, nullable=False)


# ============================================================================
# 9. ALIAS DE COMPATIBILIDAD CON DER_v1 (INGLÉS / CASTELLANO)
# ============================================================================
DatasetReleaseModel = LoteCargaMaestroModel
DatasetPromotionAuditModel = AuditoriaPromocionLoteModel
InventoryWorkbookModel = InventarioLibroModel
InventoryWellRecordModel = InventarioPozoModel
InventoryWorkbookPolygonModel = InventarioPoligonoLibroModel
TypeWellHeaderModel = AgrupaPozosCurvaModel
TypeWellMonthlyPointModel = AgrupaPozosCurvaMesModel
TechnicalVolumeProfileModel = AgrupaPozosVolumenTecnicoModel
ResRecUmrBalanceModel = ResRecBalanceModel
AnnualPlanWellModel = PaPozoModel
KmzSpatialLayerModel = PoligonoKmzCapaModel
KmzLayerVertexModel = PoligonoKmzVerticeModel
DimHubAdrUmrModel = ArchivoPivotHubAdrModel
DimGorPotiModel = ArchivoPivotGorPotiModel
DimNivelEquivalenceModel = ArchivoPivotEquivalenciaNivelesModel
DimReferencePdWellModel = ArchivoPivotPozosPdRefModel
