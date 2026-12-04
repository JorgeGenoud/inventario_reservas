"""Migración v12: Índice único filtrado para active_actual_key (paridad NULLs SQL Server ↔ MariaDB).

Revision ID: v12_filtered_unique_active_actual
Revises: v11_baseline_sqlserver
Create Date: 2026-11-26
"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import context, op
import sqlalchemy as sa

revision: str = "v12_filtered_unique_active_actual"
down_revision: Union[str, Sequence[str], None] = "v11_baseline_sqlserver"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

INDEX_NAME = "UQ_lotes_carga_maestros_active_actual_key"
TABLE_NAME = "lotes_carga_maestros"


def _dialect_name() -> str:
    return context.get_context().dialect.name


def upgrade() -> None:
    dialect_name = _dialect_name()

    if dialect_name == "mssql":
        op.execute(
            sa.text(
                f"""
                IF NOT EXISTS (
                    SELECT 1 FROM sys.indexes
                    WHERE name = N'{INDEX_NAME}'
                      AND object_id = OBJECT_ID(N'dbo.{TABLE_NAME}')
                )
                BEGIN
                    CREATE UNIQUE NONCLUSTERED INDEX [{INDEX_NAME}]
                    ON dbo.[{TABLE_NAME}] ([active_actual_key])
                    WHERE [active_actual_key] IS NOT NULL;
                END
                """
            )
        )
        return

    # MariaDB permite múltiples NULLs nativamente en un índice UNIQUE estándar
    if context.is_offline_mode():
        op.execute(
            sa.text(
                f"ALTER TABLE `{TABLE_NAME}` "
                f"ADD UNIQUE INDEX `{INDEX_NAME}` (`active_actual_key`), "
                f"ALGORITHM=INPLACE, LOCK=NONE"
            )
        )
        return

    conn = op.get_bind()
    inspector = sa.inspect(conn)
    existing = {idx["name"] for idx in inspector.get_indexes(TABLE_NAME)}
    if INDEX_NAME not in existing:
        op.execute(
            sa.text(
                f"ALTER TABLE `{TABLE_NAME}` "
                f"ADD UNIQUE INDEX `{INDEX_NAME}` (`active_actual_key`), "
                f"ALGORITHM=INPLACE, LOCK=NONE"
            )
        )


def downgrade() -> None:
    dialect_name = _dialect_name()

    if dialect_name == "mssql":
        op.execute(
            sa.text(
                f"""
                IF EXISTS (
                    SELECT 1 FROM sys.indexes
                    WHERE name = N'{INDEX_NAME}'
                      AND object_id = OBJECT_ID(N'dbo.{TABLE_NAME}')
                )
                BEGIN
                    DROP INDEX [{INDEX_NAME}] ON dbo.[{TABLE_NAME}];
                END
                """
            )
        )
        return

    if context.is_offline_mode():
        op.execute(
            sa.text(
                f"ALTER TABLE `{TABLE_NAME}` DROP INDEX `{INDEX_NAME}`, ALGORITHM=INPLACE, LOCK=NONE"
            )
        )
        return

    conn = op.get_bind()
    inspector = sa.inspect(conn)
    existing = {idx["name"] for idx in inspector.get_indexes(TABLE_NAME)}
    if INDEX_NAME in existing:
        op.execute(
            sa.text(
                f"ALTER TABLE `{TABLE_NAME}` DROP INDEX `{INDEX_NAME}`, ALGORITHM=INPLACE, LOCK=NONE"
            )
        )
