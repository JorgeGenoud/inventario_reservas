"""Agregar columna nombre_archivo en lotes_carga_maestros, agrupa_pozos_curvas y agrupa_pozos_volumenes_tecnicos.

Revision ID: v7_add_nombre_archivo
Revises: v6_propagate_year_q
Create Date: 2026-11-20 01:25:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "v7_add_nombre_archivo"
down_revision: Union[str, Sequence[str], None] = "v6_propagate_year_q"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

TABLES = (
    "lotes_carga_maestros",
    "agrupa_pozos_curvas",
    "agrupa_pozos_volumenes_tecnicos",
)


def upgrade() -> None:
    for tbl in TABLES:
        op.execute(sa.text(f"ALTER TABLE `{tbl}` ADD COLUMN IF NOT EXISTS nombre_archivo VARCHAR(255) NULL"))

    op.execute(
        sa.text(
            "UPDATE agrupa_pozos_curvas SET nombre_archivo = source_filename_key "
            "WHERE nombre_archivo IS NULL"
        )
    )
    op.execute(
        sa.text(
            "UPDATE agrupa_pozos_volumenes_tecnicos SET nombre_archivo = source_filename "
            "WHERE nombre_archivo IS NULL"
        )
    )


def downgrade() -> None:
    for tbl in reversed(TABLES):
        op.execute(sa.text(f"ALTER TABLE `{tbl}` DROP COLUMN IF EXISTS nombre_archivo"))
