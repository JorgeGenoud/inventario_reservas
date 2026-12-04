"""AppConfig Repository Port (Hexagonal Architecture — ISP/DIP)."""
from __future__ import annotations

from typing import Any, Dict, Optional, Protocol, runtime_checkable


@runtime_checkable
class IAppConfigRepositoryPort(Protocol):
    """Puerto para persistencia JSON de configuración global (tabla app_config)."""

    def get_config(self, nombre: str = "App_config") -> Optional[Dict[str, Any]]:
        ...

    def save_config(self, datos: Dict[str, Any], nombre: str = "App_config") -> Dict[str, Any]:
        ...
