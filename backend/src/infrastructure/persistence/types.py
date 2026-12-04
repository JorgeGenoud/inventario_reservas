"""Mapeo de tipos SQLAlchemy portable MariaDB ↔ SQL Server.

Single Source of Truth para todos los tipos de columna y convenciones de nombres.
Uso: from src.infrastructure.persistence.types import NVARCHAR, DECIMAL_18_6, NAMING_CONVENTION, utc_now
"""
from __future__ import annotations

import json

from sqlalchemy import (
    BigInteger,
    Boolean,
    CHAR,
    Date,
    DateTime,
    Integer,
    NVARCHAR as SA_NVARCHAR,
    Numeric,
    SmallInteger,
    String,
    Text,
    TypeDecorator,
    func,
)
from sqlalchemy.dialects import mssql, mysql

from src.config.database import NAMING_CONVENTION  # noqa: F401


# ============================================================
# CONVENCIONES DE NOMBRES (RE-EXPORTADAS DESDE src.config.database)
# ============================================================

MARIADB_TABLE_OPTS = {
    "mysql_engine": "InnoDB",
    "mysql_charset": "utf8mb4",
    "mysql_collate": "utf8mb4_unicode_ci",
}


# ============================================================
# ENTEROS
# ============================================================

PK_INT = Integer          # INT AUTO_INCREMENT (MariaDB) / INT IDENTITY(1,1) (SQL Server)
INT_TYPE = Integer        # INT en ambos (contadores, secuencias, FKs enteras)
SMALL_INT = SmallInteger  # SMALLINT en ambos
BIG_INT = BigInteger      # BIGINT en ambos


# ============================================================
# STRINGS — UNICODE PORTABLE (NVARCHAR / NCHAR) + ASCII PURO
# ============================================================

def NVARCHAR(length: int):
    """NVARCHAR(n) en SQL Server, VARCHAR(n) sobre utf8mb4 en MariaDB."""
    return String(length).with_variant(SA_NVARCHAR(length), "mssql")


def NVARCHAR_MAX():
    """NVARCHAR(MAX) en SQL Server, LONGTEXT en MariaDB."""
    return (
        Text()
        .with_variant(mysql.LONGTEXT(), "mysql")
        .with_variant(mssql.NVARCHAR("max"), "mssql")
    )


def NCHAR(length: int):
    """NCHAR(n) en SQL Server, CHAR(n) en MariaDB."""
    return CHAR(length).with_variant(mssql.NCHAR(length), "mssql")


def ASCII_CHAR(length: int):
    """VARCHAR(n) solo para códigos/hashes ASCII puros (ej. SHA-256 hex de 64 chars)."""
    return String(length)


def NVARCHAR_LIST():
    """Almacenamiento portable de listas serializadas (NVARCHAR(MAX) / LONGTEXT)."""
    return NVARCHAR_MAX()


# ============================================================
# NUMÉRICOS EXACTOS — DECIMAL/NUMERIC IDÉNTICOS EN AMBOS
# ============================================================

DECIMAL_19_4 = Numeric(19, 4)
DECIMAL_14_2 = Numeric(14, 2)
DECIMAL_14_4 = Numeric(14, 4)
DECIMAL_14_6 = Numeric(14, 6)
DECIMAL_16_6 = Numeric(16, 6)
DECIMAL_18_6 = Numeric(18, 6)
DECIMAL_10_6 = Numeric(10, 6)
DECIMAL_10_2 = Numeric(10, 2)
DECIMAL_8_2 = Numeric(8, 2)
DECIMAL_8_4 = Numeric(8, 4)
DECIMAL_4_2 = Numeric(4, 2)


# ============================================================
# FECHAS Y HORAS — SIN DATETIME CLÁSICO EN SQL SERVER
# ============================================================

DATE_TYPE = Date().with_variant(mssql.DATE(), "mssql")
DATETIME_TYPE = (
    DateTime()
    .with_variant(mysql.DATETIME(fsp=6), "mysql")
    .with_variant(mssql.DATETIME2(6), "mssql")
)


# ============================================================
# BOOLEANOS — TINYINT(1) EN MARIADB / BIT EN SQL SERVER
# ============================================================

BOOL_TYPE = (
    Boolean()
    .with_variant(mysql.TINYINT(1), "mysql")
    .with_variant(mssql.BIT(), "mssql")
)


# ============================================================
# UUID PORTABLE
# ============================================================

UUID_PORTABLE = (
    CHAR(36)
    .with_variant(mssql.UNIQUEIDENTIFIER(), "mssql")
)


# ============================================================
# JSON PORTABLE (SQL SERVER 2019/2022 SAFE + MARIADB LONGTEXT)
# ============================================================

class PortableJSON(TypeDecorator):
    """NVARCHAR(MAX) en SQL Server (2019/2022/Azure) y LONGTEXT en MariaDB.

    Nota DBA SQL Server: El tipo nativo `JSON` no existe en SQL Server 2019/2022
    (solo en Azure SQL / SQL Server 2025). Usar NVARCHAR(MAX) + CHECK (ISJSON(...)=1)
    garantiza portabilidad real sin errores de tipo inexistente.
    """

    impl = Text
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "mssql":
            return dialect.type_descriptor(mssql.NVARCHAR("max"))
        if dialect.name in ("mysql", "mariadb"):
            return dialect.type_descriptor(mysql.LONGTEXT())
        return dialect.type_descriptor(Text())

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if isinstance(value, str):
            return value
        return json.dumps(value, ensure_ascii=False)

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        if isinstance(value, (dict, list)):
            return value
        return json.loads(value)


PORTABLE_JSON = PortableJSON
JSON_PORTABLE = PortableJSON()


# ============================================================
# DEFAULT TIMESTAMP PORTABLE
# ============================================================

def utc_now():
    """DEFAULT CURRENT_TIMESTAMP portable."""
    return func.current_timestamp()


# ============================================================
# HELPERS PARA MIGRACIONES ALEMBIC (T-SQL portable)
# ============================================================

def drop_fk_if_exists_sql(table: str, column: str) -> str:
    """SQL para dropear FK si existe (SQL Server)."""
    return f"""
        IF EXISTS (
            SELECT 1 FROM sys.foreign_keys fk
            JOIN sys.foreign_key_columns fkc ON fk.object_id = fkc.constraint_object_id
            JOIN sys.columns c ON fkc.parent_column_id = c.column_id AND fkc.parent_object_id = c.object_id
            WHERE fk.parent_object_id = OBJECT_ID('dbo.{table}') AND c.name = '{column}'
        )
        BEGIN
            DECLARE @fk_name sysname
            SELECT @fk_name = fk.name FROM sys.foreign_keys fk
            JOIN sys.foreign_key_columns fkc ON fk.object_id = fkc.constraint_object_id
            JOIN sys.columns c ON fkc.parent_column_id = c.column_id AND fkc.parent_object_id = c.object_id
            WHERE fk.parent_object_id = OBJECT_ID('dbo.{table}') AND c.name = '{column}'
            EXEC('ALTER TABLE dbo.[{table}] DROP CONSTRAINT [' + @fk_name + ']')
        END
    """


def add_column_if_not_exists_sql(table: str, column: str, ddl: str) -> str:
    """SQL para añadir columna si no existe (SQL Server)."""
    return f"""
        IF NOT EXISTS (SELECT 1 FROM sys.columns WHERE object_id = OBJECT_ID('dbo.{table}') AND name = '{column}')
        BEGIN
            ALTER TABLE dbo.[{table}] ADD {ddl}
        END
    """


def drop_constraint_if_exists_sql(table: str, constraint: str) -> str:
    """SQL para dropear constraint si existe (SQL Server)."""
    return f"""
        IF EXISTS (SELECT 1 FROM sys.objects WHERE object_id = OBJECT_ID('dbo.{constraint}') AND parent_object_id = OBJECT_ID('dbo.{table}'))
        BEGIN
            ALTER TABLE dbo.[{table}] DROP CONSTRAINT [{constraint}]
        END
    """


def rename_table_sql(old_name: str, new_name: str) -> str:
    """sp_rename para SQL Server."""
    return f"EXEC sp_rename 'dbo.{old_name}', '{new_name}'"
