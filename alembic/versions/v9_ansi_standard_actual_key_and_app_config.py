"""Convertir active_actual_key a columna ANSI estandar y registrar app_config.

Revision ID: v9_ansi_standard_actual_key
Revises: v8_decouple_global_and_period
Create Date: 2026-11-23 23:05:00.000000
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "v9_ansi_standard_actual_key"
down_revision: Union[str, Sequence[str], None] = "v8_decouple_global_and_period"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()

    # 1. Asegurar tabla app_config
    op.execute(
        sa.text(
            """
            CREATE TABLE IF NOT EXISTS app_config (
                nombre VARCHAR(50) NOT NULL PRIMARY KEY,
                datos LONGTEXT NOT NULL
            )
            """
        )
    )
    op.execute(
        sa.text(
            """
            INSERT IGNORE INTO app_config (nombre, datos)
            VALUES ('App_config', '{"q_actual": "Q3"}')
            """
        )
    )

    # 2. Migrar active_actual_key a columna ANSI VARCHAR(45) NULL
    # Si la columna es VIRTUAL GENERATED, recrearla como estándar
    cols = conn.execute(
        sa.text(
            "SELECT EXTRA FROM information_schema.COLUMNS "
            "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'lotes_carga_maestros' AND COLUMN_NAME = 'active_actual_key'"
        )
    ).fetchall()

    if cols and "VIRTUAL" in str(cols[0][0]).upper():
        try:
            op.execute(sa.text("ALTER TABLE lotes_carga_maestros DROP INDEX uq_release_actual_domain_marco"))
        except Exception:
            pass
        try:
            op.execute(sa.text("ALTER TABLE lotes_carga_maestros DROP COLUMN active_actual_key"))
        except Exception:
            pass
        op.execute(sa.text("ALTER TABLE lotes_carga_maestros ADD COLUMN active_actual_key VARCHAR(45) NULL"))
        op.execute(sa.text("ALTER TABLE lotes_carga_maestros ADD UNIQUE KEY uq_release_actual_domain_marco (active_actual_key)"))
        op.execute(
            sa.text(
                "UPDATE lotes_carga_maestros SET active_actual_key = CONCAT(domain_code, ':', marco_code) "
                "WHERE is_current_actual = 1"
            )
        )


def downgrade() -> None:
    pass
