"""Propagar ejercicio_anio y quarter_code a todas las tablas hijas de Inventarios, Agrupa Pozos y RES-REC.

Revision ID: v6_propagate_year_q
Revises: v5_enforce_period_rule
Create Date: 2026-11-20 00:15:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "v6_propagate_year_q"
down_revision: Union[str, Sequence[str], None] = "v5_enforce_period_rule"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

RELEASE_DIRECT_CHILD_TABLES = (
    "inventarios_libros",
    "inventarios_pozos",
    "agrupa_pozos_curvas",
    "agrupa_pozos_volumenes_tecnicos",
    "resrec_balances",
)

ALL_PERIOD_CHILD_TABLES = (
    *RELEASE_DIRECT_CHILD_TABLES,
    "inventarios_poligonos_libros",
    "agrupa_pozos_curvas_meses",
)


def upgrade() -> None:
    for tbl in ALL_PERIOD_CHILD_TABLES:
        op.execute(sa.text(f"ALTER TABLE `{tbl}` ADD COLUMN IF NOT EXISTS ejercicio_anio SMALLINT NULL"))
        op.execute(sa.text(f"ALTER TABLE `{tbl}` ADD COLUMN IF NOT EXISTS quarter_code CHAR(2) NULL"))

    for tbl in RELEASE_DIRECT_CHILD_TABLES:
        op.execute(
            sa.text(
                f"UPDATE `{tbl}` t "
                "JOIN lotes_carga_maestros l ON t.release_id = l.release_id "
                "SET t.ejercicio_anio = COALESCE(l.ejercicio_anio, 2026), "
                "    t.quarter_code = COALESCE(l.quarter_code, 'Q3')"
            )
        )

    op.execute(
        sa.text(
            "UPDATE inventarios_poligonos_libros p "
            "JOIN inventarios_libros w ON p.workbook_id = w.workbook_id "
            "SET p.ejercicio_anio = w.ejercicio_anio, p.quarter_code = w.quarter_code"
        )
    )
    op.execute(
        sa.text(
            "UPDATE agrupa_pozos_curvas_meses m "
            "JOIN agrupa_pozos_curvas c ON m.type_well_id = c.type_well_id "
            "SET m.ejercicio_anio = c.ejercicio_anio, m.quarter_code = c.quarter_code"
        )
    )

    for tbl in ALL_PERIOD_CHILD_TABLES:
        op.execute(sa.text(f"ALTER TABLE `{tbl}` MODIFY COLUMN ejercicio_anio SMALLINT NOT NULL"))
        op.execute(sa.text(f"ALTER TABLE `{tbl}` MODIFY COLUMN quarter_code CHAR(2) NOT NULL"))


def downgrade() -> None:
    for tbl in ALL_PERIOD_CHILD_TABLES:
        op.execute(sa.text(f"ALTER TABLE `{tbl}` DROP COLUMN IF EXISTS quarter_code"))
        op.execute(sa.text(f"ALTER TABLE `{tbl}` DROP COLUMN IF EXISTS ejercicio_anio"))
