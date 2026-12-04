"""Repository Containers for SQL Server and MariaDB (Hexagonal DI — FASE 4)."""
from __future__ import annotations

from typing import Any, Callable, Dict, Optional

from sqlalchemy.orm import Session

from src.infrastructure.persistence.mariadb_repositories import (
    MariaDbAnnualPlanRepository,
    MariaDbConfigRepository,
    MariaDbInventoryRepository,
    MariaDbKmzLayerRepository,
    MariaDbPivotMasterRepository,
    MariaDbReleaseRepository,
    MariaDbResRecRepository,
    MariaDbTechnicalVolumeRepository,
    MariaDbTypeWellRepository,
)
from src.infrastructure.persistence.sqlserver_repositories import (
    SqlServerConfigRepository,
    SqlServerInventoryRepository,
    SqlServerKmzRepository,
    SqlServerPaRepository,
    SqlServerPivotRepository,
    SqlServerReleaseRepository,
    SqlServerResRecRepository,
    SqlServerTechnicalVolumeRepository,
    SqlServerTypeWellRepository,
)

SQLSERVER_REPO_FACTORIES: Dict[str, Callable[..., Any]] = {
    "release": SqlServerReleaseRepository,
    "pivot": SqlServerPivotRepository,
    "inventory": SqlServerInventoryRepository,
    "type_well": SqlServerTypeWellRepository,
    "technical_volume": SqlServerTechnicalVolumeRepository,
    "resrec": SqlServerResRecRepository,
    "pa": SqlServerPaRepository,
    "kmz": SqlServerKmzRepository,
    "config": SqlServerConfigRepository,
}

MARIADB_REPO_FACTORIES: Dict[str, Callable[..., Any]] = {
    "release": MariaDbReleaseRepository,
    "pivot": MariaDbPivotMasterRepository,
    "inventory": MariaDbInventoryRepository,
    "type_well": MariaDbTypeWellRepository,
    "technical_volume": MariaDbTechnicalVolumeRepository,
    "resrec": MariaDbResRecRepository,
    "pa": MariaDbAnnualPlanRepository,
    "kmz": MariaDbKmzLayerRepository,
    "config": MariaDbConfigRepository,
}


def build_repository(
    dbms: str,
    key: str,
    session_factory: Optional[Callable[[], Session]] = None,
) -> Any:
    """Instancia únicamente el repositorio solicitado `key` para el dialecto indicado."""
    target = dbms.strip().lower()
    if target == "sqlserver":
        factories = SQLSERVER_REPO_FACTORIES
    elif target in ("mariadb", "mysql"):
        factories = MARIADB_REPO_FACTORIES
    else:
        raise ValueError(
            f"DBMS no soportado para repositorios: '{target}'. Valores soportados: 'mariadb', 'sqlserver'."
        )
    factory = factories.get(key)
    if factory is None:
        raise KeyError(f"Repositorio desconocido '{key}'. Disponibles: {', '.join(sorted(factories.keys()))}")
    return factory(session_factory=session_factory)


def get_sqlserver_repositories(
    session_factory: Optional[Callable[[], Session]] = None,
) -> Dict[str, Any]:
    """Construye el mapa completo de los 9 repositorios para Microsoft SQL Server."""
    return {key: cls(session_factory=session_factory) for key, cls in SQLSERVER_REPO_FACTORIES.items()}


def get_mariadb_repositories(
    session_factory: Optional[Callable[[], Session]] = None,
) -> Dict[str, Any]:
    """Construye el mapa completo de los 9 repositorios para MariaDB."""
    return {key: cls(session_factory=session_factory) for key, cls in MARIADB_REPO_FACTORIES.items()}
