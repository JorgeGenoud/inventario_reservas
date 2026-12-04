"""Enforce chk_release_period_rule in MariaDB: PA/KMZ sin anio/Q; periodicos con anio/Q.

Revision ID: v5_enforce_period_rule
Revises: v4_nullable_period_pa_kmz
Create Date: 2026-11-19 23:50:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "v5_enforce_period_rule"
down_revision: Union[str, Sequence[str], None] = "v4_nullable_period_pa_kmz"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        sa.text(
            "UPDATE lotes_carga_maestros SET ejercicio_anio = NULL, quarter_code = NULL "
            "WHERE domain_code IN ('PA', 'KMZ')"
        )
    )
    op.execute(sa.text("ALTER TABLE lotes_carga_maestros DROP CONSTRAINT IF EXISTS chk_release_period_rule"))
    op.execute(
        sa.text(
            "ALTER TABLE lotes_carga_maestros ADD CONSTRAINT chk_release_period_rule CHECK ("
            "(domain_code IN ('PA', 'KMZ') AND ejercicio_anio IS NULL AND quarter_code IS NULL) "
            "OR (domain_code IN ('INVENTARIO', 'POZOS_TIPO', 'TECNICOS', 'RESREC') "
            "AND ejercicio_anio IS NOT NULL AND quarter_code IN ('Q1', 'Q2', 'Q3', 'Q4'))"
            ")"
        )
    )


def downgrade() -> None:
    op.execute(sa.text("ALTER TABLE lotes_carga_maestros DROP CONSTRAINT IF EXISTS chk_release_period_rule"))
