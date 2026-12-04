"""Puerto de Dominio: Unit of Work para transacciones ACID multi-repositorio."""
from __future__ import annotations

from typing import Any, Optional, Protocol

from src.domain.ports.master_repositories import IReleaseRepositoryPort
from src.domain.ports.repository_port import IAppConfigRepositoryPort


class IUnitOfWork(Protocol):
    """Coordina múltiples repositorios bajo una única transacción ACID."""

    releases: IReleaseRepositoryPort
    config: IAppConfigRepositoryPort

    def __enter__(self) -> "IUnitOfWork":
        ...

    def __exit__(self, exc_type: Optional[type], exc: Optional[BaseException], tb: Any) -> None:
        ...

    def commit(self) -> None:
        ...

    def rollback(self) -> None:
        ...
