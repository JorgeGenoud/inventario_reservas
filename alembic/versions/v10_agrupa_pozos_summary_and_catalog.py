"""Agregar catalogo de archivos y tabla resumen pre-agregada para Agrupa Pozos.

Revision ID: v10_agrupa_pozos_summary_and_catalog
Revises: v9_ansi_standard_actual_key
Create Date: 2026-11-24 16:55:00.000000
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "v10_agrupa_pozos_summary"
down_revision: Union[str, Sequence[str], None] = "v9_ansi_standard_actual_key"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    existing_tables = set(inspector.get_table_names())

    if "agrupa_pozos_archivos" not in existing_tables:
        op.create_table(
            "agrupa_pozos_archivos",
            sa.Column("archivo_id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column(
                "release_id",
                sa.Integer(),
                sa.ForeignKey("lotes_carga_maestros.release_id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("marco_code", sa.String(10), nullable=False),
            sa.Column("ejercicio_anio", sa.SmallInteger(), nullable=False),
            sa.Column("quarter_code", sa.String(2), nullable=False),
            sa.Column("source_filename", sa.String(255), nullable=False),
            sa.Column("nombre_archivo", sa.String(255), nullable=True),
            sa.Column("registros_count", sa.Integer(), nullable=False, server_default="0"),
            sa.UniqueConstraint("release_id", "marco_code", "source_filename", name="uq_agrupa_archivos_rel_marco_file"),
        )
        op.create_index("idx_agrupa_archivos_lookup", "agrupa_pozos_archivos", ["release_id", "marco_code"])

    if "agrupa_pozos_volumenes_resumen" not in existing_tables:
        op.create_table(
            "agrupa_pozos_volumenes_resumen",
            sa.Column("resumen_id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column(
                "release_id",
                sa.Integer(),
                sa.ForeignKey("lotes_carga_maestros.release_id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("marco_code", sa.String(10), nullable=False),
            sa.Column("ejercicio_anio", sa.SmallInteger(), nullable=False),
            sa.Column("quarter_code", sa.String(2), nullable=False),
            sa.Column("source_filename", sa.String(255), nullable=False),
            sa.Column("umr_id", sa.String(40), nullable=False),
            sa.Column("cat_actual", sa.String(40), nullable=False),
            sa.Column("fecha_periodo", sa.Date(), nullable=True),
            sa.Column("anio_produccion", sa.SmallInteger(), nullable=False),
            sa.Column("primaria_m3_d", sa.Numeric(18, 6), nullable=False, server_default="0"),
            sa.Column("condensado_m3_d", sa.Numeric(18, 6), nullable=False, server_default="0"),
            sa.Column("ngl_m3_d", sa.Numeric(18, 6), nullable=False, server_default="0"),
            sa.Column("gasolina_m3_d", sa.Numeric(18, 6), nullable=False, server_default="0"),
            sa.Column("gas_libre_km3_d", sa.Numeric(18, 6), nullable=False, server_default="0"),
            sa.Column("gas_disuelto_km3_d", sa.Numeric(18, 6), nullable=False, server_default="0"),
            sa.Column("registros_count", sa.Integer(), nullable=False, server_default="1"),
        )
        op.create_index(
            "idx_tech_resumen_lookup",
            "agrupa_pozos_volumenes_resumen",
            ["release_id", "marco_code", "umr_id", "source_filename"],
        )

    existing_idx = {idx["name"] for idx in inspector.get_indexes("agrupa_pozos_volumenes_tecnicos")}
    if "idx_tech_vol_file_doc" not in existing_idx:
        op.create_index(
            "idx_tech_vol_file_doc",
            "agrupa_pozos_volumenes_tecnicos",
            ["release_id", "marco_code", "source_filename", "documento_name"],
        )

    # Backfill por release_id para no bloquear ni exceder timeouts sobre 6.17M filas
    release_rows = conn.execute(
        sa.text("SELECT DISTINCT release_id FROM agrupa_pozos_volumenes_tecnicos ORDER BY release_id")
    ).fetchall()

    for (rid,) in release_rows:
        has_arch = conn.execute(
            sa.text("SELECT 1 FROM agrupa_pozos_archivos WHERE release_id = :rid LIMIT 1"),
            {"rid": rid},
        ).fetchone()
        if not has_arch:
            conn.execute(
                sa.text(
                    """
                    INSERT INTO agrupa_pozos_archivos (
                        release_id, marco_code, ejercicio_anio, quarter_code,
                        source_filename, nombre_archivo, registros_count
                    )
                    SELECT
                        release_id, marco_code, MAX(ejercicio_anio), MAX(quarter_code),
                        source_filename, MAX(nombre_archivo), COUNT(*)
                    FROM agrupa_pozos_volumenes_tecnicos
                    WHERE release_id = :rid
                    GROUP BY release_id, marco_code, source_filename
                    """
                ),
                {"rid": rid},
            )

        has_res = conn.execute(
            sa.text("SELECT 1 FROM agrupa_pozos_volumenes_resumen WHERE release_id = :rid LIMIT 1"),
            {"rid": rid},
        ).fetchone()
        if not has_res:
            conn.execute(
                sa.text(
                    """
                    INSERT INTO agrupa_pozos_volumenes_resumen (
                        release_id, marco_code, ejercicio_anio, quarter_code,
                        source_filename, umr_id, cat_actual, fecha_periodo, anio_produccion,
                        primaria_m3_d, condensado_m3_d, ngl_m3_d, gasolina_m3_d,
                        gas_libre_km3_d, gas_disuelto_km3_d, registros_count
                    )
                    SELECT
                        release_id, marco_code, MAX(ejercicio_anio), MAX(quarter_code),
                        source_filename, umr_id, cat_actual, fecha_periodo, anio_produccion,
                        COALESCE(SUM(primaria_m3_d), 0),
                        COALESCE(SUM(condensado_m3_d), 0),
                        COALESCE(SUM(ngl_m3_d), 0),
                        COALESCE(SUM(gasolina_m3_d), 0),
                        COALESCE(SUM(gas_libre_km3_d), 0),
                        COALESCE(SUM(gas_disuelto_km3_d), 0),
                        COUNT(*)
                    FROM agrupa_pozos_volumenes_tecnicos
                    WHERE release_id = :rid
                    GROUP BY
                        release_id, marco_code, source_filename,
                        umr_id, cat_actual, fecha_periodo, anio_produccion
                    """
                ),
                {"rid": rid},
            )


def downgrade() -> None:
    op.drop_index("idx_tech_vol_file_doc", table_name="agrupa_pozos_volumenes_tecnicos")
    op.drop_table("agrupa_pozos_volumenes_resumen")
    op.drop_table("agrupa_pozos_archivos")
