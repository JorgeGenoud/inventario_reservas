"""Composition Root del Backend (Bootstrap & Dependency Injection)."""
from src.bootstrap.container import (
    DataFoldersConfig,
    MastersDependencyContainer,
    get_container,
    init_app_container,
)

__all__ = [
    "DataFoldersConfig",
    "MastersDependencyContainer",
    "get_container",
    "init_app_container",
]
