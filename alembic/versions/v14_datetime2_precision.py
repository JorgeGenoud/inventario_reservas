"""Migración v14: Garantizar precisión de microsegundos (DATETIME2(6) en SQL Server / DATETIME(6) en MariaDB).

Solo actúa sobre columnas temporales reales (excluye columnas DATE como fecha_periodo o fecha_pem_pa).
En SQL Server suelta y recrea cualquier DEFAULT constraint dependiente antes de ejecutar ALTER COLUMN.

Revision ID: v14_datetime2_precision
Revises: v13_json_native_app_config
Create Date: 2026-11-26
"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import context, op
import sqlalchemy as sa

revision: str = "v14_datetime2_precision"
down_revision: Union[str, Sequence[str], None] = "v13_json_native_app_config"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# (table, column, nullable, has_utc_default)
TIMESTAMP_COLUMNS: list[tuple[str, str, bool, bool]] = [
    ("lotes_carga_maestros", "created_at", False, True),
    ("lotes_carga_maestros", "promoted_at", True, False),
    ("auditoria_promocion_lotes", "executed_at", False, True),
    ("archivos_pivot_gor_poti", "updated_at", False, True),
    ("inventarios_libros", "fin_concesion_date", True, False),
    ("inventarios_libros", "created_at", True, True),
    ("inventarios_libros", "promoted_at", True, False),
    ("pa_pozos", "updated_at", False, True),
    ("poligonos_kmz_capas", "updated_at", False, True),
]


def _dialect_name() -> str:
    return context.get_context().dialect.name


def upgrade() -> None:
    dialect_name = _dialect_name()

    if dialect_name == "mssql":
        for table, col, nullable, has_default in TIMESTAMP_COLUMNS:
            null_sql = "NULL" if nullable else "NOT NULL"
            recreate_df = (
                f"ALTER TABLE dbo.[{table}] ADD CONSTRAINT [DF_{table}_{col}] DEFAULT (SYSUTCDATETIME()) FOR [{col}];"
                if has_default
                else ""
            )
            op.execute(
                sa.text(
                    f"""
                    IF EXISTS (
                        SELECT 1
                        FROM sys.columns c
                        JOIN sys.types t ON c.user_type_id = t.user_type_id
                        WHERE c.object_id = OBJECT_ID(N'dbo.{table}')
                          AND c.name = N'{col}'
                          AND (t.name <> N'datetime2' OR c.scale <> 6)
                    )
                    BEGIN
                        DECLARE @df_{table}_{col} sysname;
                        SELECT @df_{table}_{col} = dc.name
                        FROM sys.default_constraints dc
                        JOIN sys.columns c
                          ON dc.parent_object_id = c.object_id
                         AND dc.parent_column_id = c.column_id
                        WHERE dc.parent_object_id = OBJECT_ID(N'dbo.{table}')
                          AND c.name = N'{col}';
                        IF @df_{table}_{col} IS NOT NULL
                            EXEC(N'ALTER TABLE dbo.[{table}] DROP CONSTRAINT [' + @df_{table}_{col} + N']');
                        ALTER TABLE dbo.[{table}] ALTER COLUMN [{col}] DATETIME2(6) {null_sql};
                        {recreate_df}
                    END
                    """
                )
            )
        return

    # MariaDB: asegurar DATETIME(6) en todas las columnas timestamp
    for table, col, nullable, has_default in TIMESTAMP_COLUMNS:
        null_sql = "NULL" if nullable else "NOT NULL"
        default_sql = " DEFAULT CURRENT_TIMESTAMP(6)" if has_default else ""
        if context.is_offline_mode():
            op.execute(
                sa.text(
                    f"ALTER TABLE `{table}` MODIFY COLUMN `{col}` DATETIME(6) {null_sql}{default_sql}, "
                    f"ALGORITHM=COPY, LOCK=SHARED"
                )
            )
        else:
            conn = op.get_bind()
            row = conn.execute(
                sa.text(
                    """
                    SELECT DATETIME_PRECISION
                    FROM information_schema.COLUMNS
                    WHERE TABLE_SCHEMA = DATABASE()
                      AND TABLE_NAME = :tbl
                      AND COLUMN_NAME = :col
                    """
                ),
                {"tbl": table, "col": col},
            ).fetchone()
            if row is not None and row[0] != 6:
                op.execute(
                    sa.text(
                        f"ALTER TABLE `{table}` MODIFY COLUMN `{col}` DATETIME(6) {null_sql}{default_sql}, "
                        f"ALGORITHM=COPY, LOCK=SHARED"
                    )
                )


def downgrade() -> None:
    # Mantener DATETIME2(6) / DATETIME(6) por seguridad (no degradar a DATETIME clásico de 3.33ms)
    pass
