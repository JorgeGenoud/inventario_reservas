"""Bindings MariaDB sobre los repositorios SQLAlchemy unificados (cero duplicación)."""
from __future__ import annotations

from typing import Callable, Optional

from sqlalchemy.orm import Session

from src.infrastructure.persistence.sqlalchemy_repositories import (
    MariaDbWriteStrategy,
    SqlAlchemyConfigRepository,
    SqlAlchemyInventoryRepository,
    SqlAlchemyKmzRepository,
    SqlAlchemyPaRepository,
    SqlAlchemyPivotRepository,
    SqlAlchemyReleaseRepository,
    SqlAlchemyResRecRepository,
    SqlAlchemyTechnicalVolumeRepository,
    SqlAlchemyTypeWellRepository,
)


def _mdb_init(cls):
    def __init__(self, session_factory: Optional[Callable[[], Session]] = None) -> None:
        super(cls, self).__init__(session_factory=session_factory, write_strategy=MariaDbWriteStrategy())
    cls.__init__ = __init__
    return cls


@_mdb_init
class MariaDbReleaseRepository(SqlAlchemyReleaseRepository):
    pass


@_mdb_init
class MariaDbPivotMasterRepository(SqlAlchemyPivotRepository):
    pass


@_mdb_init
class MariaDbInventoryRepository(SqlAlchemyInventoryRepository):
    pass


@_mdb_init
class MariaDbTypeWellRepository(SqlAlchemyTypeWellRepository):
    pass


@_mdb_init
class MariaDbTechnicalVolumeRepository(SqlAlchemyTechnicalVolumeRepository):
    pass


@_mdb_init
class MariaDbResRecRepository(SqlAlchemyResRecRepository):
    pass


@_mdb_init
class MariaDbAnnualPlanRepository(SqlAlchemyPaRepository):
    pass


@_mdb_init
class MariaDbKmzLayerRepository(SqlAlchemyKmzRepository):
    pass


@_mdb_init
class MariaDbConfigRepository(SqlAlchemyConfigRepository):
    pass


__all__ = [
    "MariaDbAnnualPlanRepository",
    "MariaDbConfigRepository",
    "MariaDbInventoryRepository",
    "MariaDbKmzLayerRepository",
    "MariaDbPivotMasterRepository",
    "MariaDbReleaseRepository",
    "MariaDbResRecRepository",
    "MariaDbTechnicalVolumeRepository",
    "MariaDbTypeWellRepository",
]
