"""Repositorios SQLAlchemy unificados (MariaDB + SQL Server via IDialectWriteStrategy)."""
from src.infrastructure.persistence.sqlalchemy_repositories._base import (
    SQLSERVER_MAX_PARAMS,
    SqlAlchemyRepositoryBase,
    chunked_ids,
    chunked_insert,
    sqlserver_safe_chunk_size,
    strip_fixed_char,
)
from src.infrastructure.persistence.sqlalchemy_repositories.config_repository import (
    MARIADB_UPSERT_APP_CONFIG_SQL,
    SQLSERVER_MERGE_APP_CONFIG_SQL,
    SqlAlchemyConfigRepository,
)
from src.infrastructure.persistence.sqlalchemy_repositories.dialect_strategy import (
    IDialectWriteStrategy,
    MariaDbWriteStrategy,
    SqlServerWriteStrategy,
)
from src.infrastructure.persistence.sqlalchemy_repositories.inventory_repository import (
    SqlAlchemyInventoryRepository,
)
from src.infrastructure.persistence.sqlalchemy_repositories.kmz_repository import (
    SqlAlchemyKmzRepository,
)
from src.infrastructure.persistence.sqlalchemy_repositories.pa_repository import (
    SqlAlchemyPaRepository,
)
from src.infrastructure.persistence.sqlalchemy_repositories.pivot_repository import (
    SqlAlchemyPivotRepository,
)
from src.infrastructure.persistence.sqlalchemy_repositories.release_repository import (
    SqlAlchemyReleaseRepository,
)
from src.infrastructure.persistence.sqlalchemy_repositories.resrec_repository import (
    SqlAlchemyResRecRepository,
)
from src.infrastructure.persistence.sqlalchemy_repositories.technical_volume_repository import (
    SqlAlchemyTechnicalVolumeRepository,
)
from src.infrastructure.persistence.sqlalchemy_repositories.type_well_repository import (
    SqlAlchemyTypeWellRepository,
)

__all__ = [
    "IDialectWriteStrategy",
    "MARIADB_UPSERT_APP_CONFIG_SQL",
    "MariaDbWriteStrategy",
    "SQLSERVER_MAX_PARAMS",
    "SQLSERVER_MERGE_APP_CONFIG_SQL",
    "SqlAlchemyConfigRepository",
    "SqlAlchemyInventoryRepository",
    "SqlAlchemyKmzRepository",
    "SqlAlchemyPaRepository",
    "SqlAlchemyPivotRepository",
    "SqlAlchemyReleaseRepository",
    "SqlAlchemyRepositoryBase",
    "SqlAlchemyResRecRepository",
    "SqlAlchemyTechnicalVolumeRepository",
    "SqlAlchemyTypeWellRepository",
    "SqlServerWriteStrategy",
    "chunked_ids",
    "chunked_insert",
    "sqlserver_safe_chunk_size",
    "strip_fixed_char",
]
