"""Permitir ejercicio_anio y quarter_code NULL para maestros sin periodo (PA y KMZ).

Revision ID: v4_nullable_period_pa_kmz
Revises: v3_rename_spanish
Create Date: 2026-11-19 23:45:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "v4_nullable_period_pa_kmz"
down_revision: Union[str, Sequence[str], None] = "v3_rename_spanish"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(sa.text("ALTER TABLE lotes_carga_maestros DROP CONSTRAINT IF EXISTS chk_release_quarter"))
    op.execute(sa.text("ALTER TABLE lotes_carga_maestros MODIFY COLUMN ejercicio_anio SMALLINT NULL"))
    op.execute(sa.text("ALTER TABLE lotes_carga_maestros MODIFY COLUMN quarter_code CHAR(2) NULL"))
    op.execute(
        sa.text(
            "ALTER TABLE lotes_carga_maestros ADD CONSTRAINT chk_release_quarter "
            "CHECK (quarter_code IS NULL OR quarter_code IN ('Q1', 'Q2', 'Q3', 'Q4'))"
        )
    )
    op.execute(
        sa.text(
            "UPDATE lotes_carga_maestros SET ejercicio_anio = NULL, quarter_code = NULL "
            "WHERE domain_code IN ('PA', 'KMZ')"
        )
    )


def downgrade() -> None:
    op.execute(
        sa.text(
            "UPDATE lotes_carga_maestros SET ejercicio_anio = 2026, quarter_code = 'Q3' "
            "WHERE ejercicio_anio IS NULL OR quarter_code IS NULL"
        )
    )
    op.execute(sa.text("ALTER TABLE lotes_carga_maestros DROP CONSTRAINT IF EXISTS chk_release_quarter"))
    op.execute(sa.text("ALTER TABLE lotes_carga_maestros MODIFY COLUMN ejercicio_anio SMALLINT NOT NULL"))
    op.execute(sa.text("ALTER TABLE lotes_carga_maestros MODIFY COLUMN quarter_code CHAR(2) NOT NULL"))
    op.execute(
        sa.text(
            "ALTER TABLE lotes_carga_maestros ADD CONSTRAINT chk_release_quarter "
            "CHECK (quarter_code IN ('Q1', 'Q2', 'Q3', 'Q4'))"
        )
    )
