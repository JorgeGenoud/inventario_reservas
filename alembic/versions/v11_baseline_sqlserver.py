"""Migración v11: Baseline portable DER_v1 (19 tablas) desde modelos SQLAlchemy unificados.

Revision ID: v11_baseline_sqlserver
Revises: v10_agrupa_pozos_summary
Create Date: 2026-11-26
"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import context, op
import sqlalchemy as sa
from sqlalchemy.schema import CreateIndex, CreateTable

revision: str = "v11_baseline_sqlserver"
down_revision: Union[str, Sequence[str], None] = "v10_agrupa_pozos_summary"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _get_metadata():
    from src.config.database import Base
    from src.infrastructure.persistence import models  # noqa: F401

    return Base.metadata


def _dialect_name() -> str:
    return context.get_context().dialect.name


def upgrade() -> None:
    metadata = _get_metadata()
    dialect = context.get_context().dialect

    if context.is_offline_mode():
        # Modo offline (--sql): emitir DDL completo desde Base.metadata para lint y revisión
        for table in metadata.sorted_tables:
            ddl = str(CreateTable(table).compile(dialect=dialect))
            if dialect.name == "mssql":
                op.execute(
                    sa.text(
                        f"IF OBJECT_ID(N'dbo.{table.name}', N'U') IS NULL\nBEGIN\n{ddl};\nEND"
                    )
                )
            else:
                op.execute(sa.text(ddl.replace("CREATE TABLE ", "CREATE TABLE IF NOT EXISTS ", 1)))

            for index in table.indexes:
                idx_ddl = str(CreateIndex(index).compile(dialect=dialect))
                if dialect.name == "mssql":
                    op.execute(
                        sa.text(
                            f"IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'{index.name}' "
                            f"AND object_id = OBJECT_ID(N'dbo.{table.name}'))\nBEGIN\n{idx_ddl};\nEND"
                        )
                    )
                else:
                    op.execute(sa.text(idx_ddl))
        return

    # Modo online: creación idempotente de cualquier tabla faltante (SQL Server vacío o MariaDB)
    conn = op.get_bind()
    metadata.create_all(bind=conn, checkfirst=True)


def downgrade() -> None:
    metadata = _get_metadata()
    dialect_name = _dialect_name()

    for table in reversed(metadata.sorted_tables):
        if dialect_name == "mssql":
            op.execute(sa.text(f"DROP TABLE IF EXISTS dbo.[{table.name}]"))
        else:
            op.execute(sa.text(f"DROP TABLE IF EXISTS `{table.name}`"))
