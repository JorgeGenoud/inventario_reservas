"""Bindings SQL Server sobre los repositorios SQLAlchemy unificados (cero duplicación)."""
from __future__ import annotations

from typing import Callable, Optional

from sqlalchemy.orm import Session

from src.infrastructure.persistence.sqlalchemy_repositories import (
    SQLSERVER_MAX_PARAMS,
    SQLSERVER_MERGE_APP_CONFIG_SQL,
    SqlAlchemyConfigRepository,
    SqlAlchemyInventoryRepository,
    SqlAlchemyKmzRepository,
    SqlAlchemyPaRepository,
    SqlAlchemyPivotRepository,
    SqlAlchemyReleaseRepository,
    SqlAlchemyResRecRepository,
    SqlAlchemyTechnicalVolumeRepository,
    SqlAlchemyTypeWellRepository,
    SqlServerWriteStrategy,
    chunked_ids,
    chunked_insert,
    sqlserver_safe_chunk_size,
    strip_fixed_char,
)


def _mssql_init(cls):
    def __init__(self, session_factory: Optional[Callable[[], Session]] = None) -> None:
        super(cls, self).__init__(session_factory=session_factory, write_strategy=SqlServerWriteStrategy())
    cls.__init__ = __init__
    return cls


@_mssql_init
class SqlServerReleaseRepository(SqlAlchemyReleaseRepository):
    pass


@_mssql_init
class SqlServerPivotRepository(SqlAlchemyPivotRepository):
    pass


@_mssql_init
class SqlServerInventoryRepository(SqlAlchemyInventoryRepository):
    pass


@_mssql_init
class SqlServerTypeWellRepository(SqlAlchemyTypeWellRepository):
    pass


@_mssql_init
class SqlServerTechnicalVolumeRepository(SqlAlchemyTechnicalVolumeRepository):
    pass


@_mssql_init
class SqlServerResRecRepository(SqlAlchemyResRecRepository):
    pass


@_mssql_init
class SqlServerPaRepository(SqlAlchemyPaRepository):
    pass


@_mssql_init
class SqlServerKmzRepository(SqlAlchemyKmzRepository):
    pass


@_mssql_init
class SqlServerConfigRepository(SqlAlchemyConfigRepository):
    pass


__all__ = [
    "SQLSERVER_MAX_PARAMS",
    "SQLSERVER_MERGE_APP_CONFIG_SQL",
    "SqlServerConfigRepository",
    "SqlServerInventoryRepository",
    "SqlServerKmzRepository",
    "SqlServerPaRepository",
    "SqlServerPivotRepository",
    "SqlServerReleaseRepository",
    "SqlServerResRecRepository",
    "SqlServerTechnicalVolumeRepository",
    "SqlServerTypeWellRepository",
    "chunked_ids",
    "chunked_insert",
    "sqlserver_safe_chunk_size",
    "strip_fixed_char",
]
