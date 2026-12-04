"""Desacoplar PA y KMZ de lotes_carga_maestros y consolidar ACTUAL/HISTORICO por Año y Q.

Revision ID: v8_decouple_global_and_period
Revises: v7_add_nombre_archivo
Create Date: 2026-11-20 13:35:00.000000
"""
from datetime import datetime
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "v8_decouple_global_and_period"
down_revision: Union[str, Sequence[str], None] = "v7_add_nombre_archivo"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _drop_fk_for_column(table_name: str, column_name: str) -> None:
    conn = op.get_bind()
    rows = conn.execute(
        sa.text(
            "SELECT CONSTRAINT_NAME FROM information_schema.KEY_COLUMN_USAGE "
            "WHERE TABLE_SCHEMA = DATABASE() "
            "AND TABLE_NAME = :tbl "
            "AND COLUMN_NAME = :col "
            "AND REFERENCED_TABLE_NAME IS NOT NULL"
        ),
        {"tbl": table_name, "col": column_name},
    ).fetchall()
    for (cname,) in rows:
        op.execute(sa.text(f"ALTER TABLE `{table_name}` DROP FOREIGN KEY `{cname}`"))


def upgrade() -> None:
    # 1. pa_pozos: agregar trazabilidad directa y desvincular de lotes_carga_maestros
    op.execute(sa.text("ALTER TABLE pa_pozos ADD COLUMN IF NOT EXISTS nombre_archivo VARCHAR(255) NULL"))
    op.execute(
        sa.text(
            "ALTER TABLE pa_pozos ADD COLUMN IF NOT EXISTS updated_at DATETIME NOT NULL "
            "DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"
        )
    )
    op.execute(
        sa.text(
            "UPDATE pa_pozos p "
            "LEFT JOIN lotes_carga_maestros l ON p.release_id = l.release_id "
            "SET p.nombre_archivo = COALESCE(p.nombre_archivo, l.nombre_archivo, 'DATOS PA.xlsx')"
        )
    )
    _drop_fk_for_column("pa_pozos", "release_id")
    op.execute(sa.text("ALTER TABLE pa_pozos DROP INDEX IF EXISTS idx_pa_wells_match"))
    op.execute(sa.text("ALTER TABLE pa_pozos DROP COLUMN IF EXISTS release_id"))
    op.execute(sa.text("CREATE INDEX idx_pa_wells_match ON pa_pozos (umr_id, pozo_dbu_norm)"))

    # 2. poligonos_kmz_capas: agregar trazabilidad directa y desvincular de lotes_carga_maestros
    op.execute(sa.text("ALTER TABLE poligonos_kmz_capas ADD COLUMN IF NOT EXISTS nombre_archivo VARCHAR(255) NULL"))
    op.execute(
        sa.text(
            "ALTER TABLE poligonos_kmz_capas ADD COLUMN IF NOT EXISTS updated_at DATETIME NOT NULL "
            "DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"
        )
    )
    op.execute(
        sa.text(
            "UPDATE poligonos_kmz_capas "
            "SET nombre_archivo = COALESCE(nombre_archivo, kmz_layer_type)"
        )
    )
    _drop_fk_for_column("poligonos_kmz_capas", "release_id")
    op.execute(sa.text("ALTER TABLE poligonos_kmz_capas DROP INDEX IF EXISTS release_id"))
    op.execute(sa.text("ALTER TABLE poligonos_kmz_capas DROP COLUMN IF EXISTS release_id"))
    op.execute(sa.text("CREATE INDEX idx_kmz_layer_type ON poligonos_kmz_capas (kmz_layer_type)"))

    # 3. Limpiar lotes PA/KMZ de lotes_carga_maestros (sin tocar pa_pozos ni poligonos_kmz_capas)
    op.execute(
        sa.text(
            "DELETE a FROM auditoria_promocion_lotes a "
            "JOIN lotes_carga_maestros l ON a.release_id = l.release_id OR a.previous_actual_release_id = l.release_id "
            "WHERE l.domain_code IN ('PA', 'KMZ')"
        )
    )
    op.execute(sa.text("DELETE FROM lotes_carga_maestros WHERE domain_code IN ('PA', 'KMZ')"))

    # 4. Restringir lotes_carga_maestros solo a dominios con Año y Q obligatorios
    op.execute(sa.text("ALTER TABLE lotes_carga_maestros DROP CONSTRAINT IF EXISTS chk_release_period_rule"))
    op.execute(sa.text("ALTER TABLE lotes_carga_maestros DROP CONSTRAINT IF EXISTS chk_release_domain"))
    op.execute(sa.text("ALTER TABLE lotes_carga_maestros DROP CONSTRAINT IF EXISTS chk_release_quarter"))
    op.execute(sa.text("ALTER TABLE lotes_carga_maestros MODIFY COLUMN ejercicio_anio SMALLINT NOT NULL"))
    op.execute(sa.text("ALTER TABLE lotes_carga_maestros MODIFY COLUMN quarter_code CHAR(2) NOT NULL"))
    op.execute(
        sa.text(
            "ALTER TABLE lotes_carga_maestros ADD CONSTRAINT chk_release_domain "
            "CHECK (domain_code IN ('INVENTARIO', 'POZOS_TIPO', 'TECNICOS', 'RESREC'))"
        )
    )
    op.execute(
        sa.text(
            "ALTER TABLE lotes_carga_maestros ADD CONSTRAINT chk_release_quarter "
            "CHECK (quarter_code IN ('Q1', 'Q2', 'Q3', 'Q4'))"
        )
    )

    # 5. Normalizar estados ACTUAL vs HISTORICO existentes segun año actual
    cur_year = datetime.now().year
    op.execute(
        sa.text(
            "UPDATE lotes_carga_maestros SET status_code = 'HISTORICO', is_current_actual = 0 "
            "WHERE ejercicio_anio < :yr"
        ).bindparams(yr=cur_year)
    )
    op.execute(
        sa.text(
            "UPDATE lotes_carga_maestros SET is_current_actual = 0 "
            "WHERE is_current_actual = 1"
        )
    )
    # Promover al periodo mas reciente de cada (domain_code, marco_code) en el año actual (o ultimo disponible)
    conn = op.get_bind()
    pairs = conn.execute(
        sa.text(
            "SELECT DISTINCT domain_code, marco_code FROM lotes_carga_maestros "
            "WHERE status_code != 'REJECTED' AND ejercicio_anio >= :yr"
        ),
        {"yr": cur_year},
    ).fetchall()
    for dom, mrc in pairs:
        top = conn.execute(
            sa.text(
                "SELECT release_id FROM lotes_carga_maestros "
                "WHERE domain_code = :d AND marco_code = :m AND status_code != 'REJECTED' AND ejercicio_anio >= :yr "
                "ORDER BY ejercicio_anio DESC, FIELD(quarter_code, 'Q4', 'Q3', 'Q2', 'Q1') ASC, release_id DESC "
                "LIMIT 1"
            ),
            {"d": dom, "m": mrc, "yr": cur_year},
        ).fetchone()
        if top:
            conn.execute(
                sa.text(
                    "UPDATE lotes_carga_maestros "
                    "SET status_code = 'ACTUAL', is_current_actual = 1, promoted_at = COALESCE(promoted_at, CURRENT_TIMESTAMP), promoted_by = COALESCE(promoted_by, 'migration_v8') "
                    "WHERE release_id = :rid"
                ),
                {"rid": top[0]},
            )


def downgrade() -> None:
    op.execute(sa.text("ALTER TABLE lotes_carga_maestros DROP CONSTRAINT IF EXISTS chk_release_quarter"))
    op.execute(sa.text("ALTER TABLE lotes_carga_maestros DROP CONSTRAINT IF EXISTS chk_release_domain"))
    op.execute(sa.text("ALTER TABLE lotes_carga_maestros MODIFY COLUMN ejercicio_anio SMALLINT NULL"))
    op.execute(sa.text("ALTER TABLE lotes_carga_maestros MODIFY COLUMN quarter_code CHAR(2) NULL"))
    op.execute(
        sa.text(
            "ALTER TABLE lotes_carga_maestros ADD CONSTRAINT chk_release_domain "
            "CHECK (domain_code IN ('INVENTARIO', 'POZOS_TIPO', 'TECNICOS', 'RESREC', 'PA', 'KMZ'))"
        )
    )
    op.execute(
        sa.text(
            "ALTER TABLE lotes_carga_maestros ADD CONSTRAINT chk_release_quarter "
            "CHECK (quarter_code IS NULL OR quarter_code IN ('Q1', 'Q2', 'Q3', 'Q4'))"
        )
    )
