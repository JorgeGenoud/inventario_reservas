"""Factory dinámica de Repositorios por DBMS con resolución lazy cacheada (MariaDB / SQL Server)."""
from __future__ import annotations

import threading
from typing import Any, Callable, Dict, Optional, Tuple

from sqlalchemy.orm import Session

from src.config.settings import settings
from src.infrastructure.persistence.sqlserver_container import (
    MARIADB_REPO_FACTORIES,
    SQLSERVER_REPO_FACTORIES,
    build_repository,
)

_REPO_CACHE_LOCK = threading.RLock()
_DEFAULT_REPO_CACHE: Dict[Tuple[str, str], Any] = {}


def _normalize_dbms(dbms: Optional[str]) -> str:
    target = (dbms or settings.active_dbms).strip().lower()
    if target == "sqlserver":
        return "sqlserver"
    if target in ("mariadb", "mysql"):
        return "mariadb"
    raise ValueError(
        f"DBMS no soportado para repositorios: '{target}'. Valores soportados: 'mariadb', 'sqlserver'."
    )


def get_repository(
    key: str,
    dbms: Optional[str] = None,
    session_factory: Optional[Callable[[], Session]] = None,
) -> Any:
    """Resuelve un único repositorio de forma lazy (cacheado por `(dbms, key)` si no hay `session_factory` custom)."""
    target = _normalize_dbms(dbms)
    if session_factory is not None:
        return build_repository(target, key, session_factory=session_factory)

    cache_key = (target, key)
    with _REPO_CACHE_LOCK:
        cached = _DEFAULT_REPO_CACHE.get(cache_key)
        if cached is not None:
            return cached
        instance = build_repository(target, key, session_factory=None)
        _DEFAULT_REPO_CACHE[cache_key] = instance
        return instance


def clear_repository_cache() -> None:
    """Limpia la caché de instancias stateless (útil en tests)."""
    with _REPO_CACHE_LOCK:
        _DEFAULT_REPO_CACHE.clear()


def get_repositories(
    dbms: Optional[str] = None,
    session_factory: Optional[Callable[[], Session]] = None,
) -> Dict[str, Any]:
    """Resuelve los 9 repositorios de persistencia según el DBMS activo en `.env`."""
    target = _normalize_dbms(dbms)
    keys = SQLSERVER_REPO_FACTORIES.keys() if target == "sqlserver" else MARIADB_REPO_FACTORIES.keys()
    return {k: get_repository(k, dbms=target, session_factory=session_factory) for k in keys}


def get_release_repository(
    dbms: Optional[str] = None,
    session_factory: Optional[Callable[[], Session]] = None,
):
    return get_repository("release", dbms=dbms, session_factory=session_factory)


def get_pivot_repository(
    dbms: Optional[str] = None,
    session_factory: Optional[Callable[[], Session]] = None,
):
    return get_repository("pivot", dbms=dbms, session_factory=session_factory)


def get_inventory_repository(
    dbms: Optional[str] = None,
    session_factory: Optional[Callable[[], Session]] = None,
):
    return get_repository("inventory", dbms=dbms, session_factory=session_factory)


def get_config_repository(
    dbms: Optional[str] = None,
    session_factory: Optional[Callable[[], Session]] = None,
):
    return get_repository("config", dbms=dbms, session_factory=session_factory)
