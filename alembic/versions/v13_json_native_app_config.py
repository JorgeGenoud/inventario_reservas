"""Migración v13: Validación JSON estricta en app_config.datos (ISJSON en SQL Server 2019/2022, JSON_VALID en MariaDB).

Nota técnica DBA SQL Server: SQL Server 2022 (ProductMajorVersion = 16) no posee tipo nativo
`JSON` (introducido en Azure SQL / SQL Server 2025, v17). Esta migración usa `NVARCHAR(MAX) NOT NULL`
con `CONSTRAINT [CK_app_config_datos_isjson] CHECK (ISJSON([datos]) = 1)` en SQL Server 2019/2022
y `CHECK (JSON_VALID(datos))` en MariaDB.

Revision ID: v13_json_native_app_config
Revises: v12_filtered_unique_active_actual
Create Date: 2026-11-26
"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import context, op
import sqlalchemy as sa

revision: str = "v13_json_native_app_config"
down_revision: Union[str, Sequence[str], None] = "v12_filtered_unique_active_actual"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

MSSQL_CK = "CK_app_config_datos_isjson"
MARIADB_CK = "ck_app_config_datos_json_valid"


def _dialect_name() -> str:
    return context.get_context().dialect.name


def upgrade() -> None:
    dialect_name = _dialect_name()

    if dialect_name == "mssql":
        op.execute(
            sa.text(
                f"""
                IF NOT EXISTS (
                    SELECT 1 FROM sys.check_constraints
                    WHERE name = N'{MSSQL_CK}'
                      AND parent_object_id = OBJECT_ID(N'dbo.app_config')
                )
                BEGIN
                    ALTER TABLE dbo.[app_config]
                    ADD CONSTRAINT [{MSSQL_CK}] CHECK (ISJSON([datos]) = 1);
                END
                """
            )
        )
        return

    # MariaDB: asegurar CHECK (JSON_VALID(datos))
    if context.is_offline_mode():
        op.execute(
            sa.text(
                f"ALTER TABLE `app_config` "
                f"ADD CONSTRAINT `{MARIADB_CK}` CHECK (JSON_VALID(`datos`)), "
                f"ALGORITHM=INPLACE, LOCK=NONE"
            )
        )
        return

    conn = op.get_bind()
    exists = conn.execute(
        sa.text(
            """
            SELECT 1
            FROM information_schema.TABLE_CONSTRAINTS
            WHERE TABLE_SCHEMA = DATABASE()
              AND TABLE_NAME = 'app_config'
              AND CONSTRAINT_NAME = :ck
            """
        ),
        {"ck": MARIADB_CK},
    ).fetchone()
    if not exists:
        op.execute(
            sa.text(
                f"ALTER TABLE `app_config` "
                f"ADD CONSTRAINT `{MARIADB_CK}` CHECK (JSON_VALID(`datos`)), "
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
                    SELECT 1 FROM sys.check_constraints
                    WHERE name = N'{MSSQL_CK}'
                      AND parent_object_id = OBJECT_ID(N'dbo.app_config')
                )
                BEGIN
                    ALTER TABLE dbo.[app_config]
                    DROP CONSTRAINT [{MSSQL_CK}];
                END
                """
            )
        )
        return

    if context.is_offline_mode():
        op.execute(
            sa.text(
                f"ALTER TABLE `app_config` DROP CONSTRAINT `{MARIADB_CK}`, ALGORITHM=INPLACE, LOCK=NONE"
            )
        )
        return

    conn = op.get_bind()
    exists = conn.execute(
        sa.text(
            """
            SELECT 1
            FROM information_schema.TABLE_CONSTRAINTS
            WHERE TABLE_SCHEMA = DATABASE()
              AND TABLE_NAME = 'app_config'
              AND CONSTRAINT_NAME = :ck
            """
        ),
        {"ck": MARIADB_CK},
    ).fetchone()
    if exists:
        op.execute(
            sa.text(
                f"ALTER TABLE `app_config` DROP CONSTRAINT `{MARIADB_CK}`, ALGORITHM=INPLACE, LOCK=NONE"
            )
        )
