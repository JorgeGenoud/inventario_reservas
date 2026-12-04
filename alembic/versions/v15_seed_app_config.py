"""Migración v15: Seed idempotente de app_config con {"q_actual": "Q3"}.

Usa MERGE ... WITH (HOLDLOCK) en SQL Server (sin sobrescribir valores ya promovidos)
y INSERT ... ON DUPLICATE KEY UPDATE sin mutación en MariaDB.

Revision ID: v15_seed_app_config
Revises: v14_datetime2_precision
Create Date: 2026-11-26
"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import context, op
import sqlalchemy as sa

revision: str = "v15_seed_app_config"
down_revision: Union[str, Sequence[str], None] = "v14_datetime2_precision"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _dialect_name() -> str:
    return context.get_context().dialect.name


def upgrade() -> None:
    dialect_name = _dialect_name()

    if dialect_name == "mssql":
        op.execute(
            sa.text(
                """
                MERGE INTO dbo.[app_config] WITH (HOLDLOCK) AS target
                USING (
                    SELECT CAST(N'App_config' AS NCHAR(50)) AS [nombre],
                           N'{"q_actual": "Q3"}' AS [datos]
                ) AS source
                ON target.[nombre] = source.[nombre]
                WHEN NOT MATCHED BY TARGET THEN
                    INSERT ([nombre], [datos]) VALUES (source.[nombre], source.[datos]);
                """
            )
        )
        return

    # MariaDB: inserción idempotente sin pisar configuración existente
    op.execute(
        sa.text(
            """
            INSERT INTO `app_config` (`nombre`, `datos`)
            VALUES ('App_config', '{"q_actual": "Q3"}')
            ON DUPLICATE KEY UPDATE `nombre` = `nombre`
            """
        )
    )


def downgrade() -> None:
    dialect_name = _dialect_name()
    if dialect_name == "mssql":
        op.execute(sa.text("DELETE FROM dbo.[app_config] WHERE [nombre] = N'App_config'"))
    else:
        op.execute(sa.text("DELETE FROM `app_config` WHERE `nombre` = 'App_config'"))
