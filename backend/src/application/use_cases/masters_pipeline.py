"""Compatibilidad retroactiva — movido a `src.bootstrap.container` y `src.interfaces.http.*`."""
from src.bootstrap.container import (
    DataFoldersConfig,
    MastersDependencyContainer,
    get_container,
)
from src.interfaces.http.masters_router import router
from src.interfaces.http.masters_schemas import (
    DomainVersionSelectionDto,
    MultiFilterInventoryRequest,
    SourceVersionsContextDto,
    TecnicosQueryRequest,
    _apply_multi_filters,
    _parse_version_tuple,
)

__all__ = [
    "DataFoldersConfig",
    "DomainVersionSelectionDto",
    "MastersDependencyContainer",
    "MultiFilterInventoryRequest",
    "SourceVersionsContextDto",
    "TecnicosQueryRequest",
    "_apply_multi_filters",
    "_parse_version_tuple",
    "get_container",
    "router",
]
