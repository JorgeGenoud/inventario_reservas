"""Adaptador de Infraestructura: SqlAlchemyUnitOfWork (ACID multi-repositorio sin cambios DDL).

Comparte una única `Session` SQLAlchemy entre `uow.releases` y `uow.config` mediante
`_SharedSessionProxy` (que mapea `with db.begin():` internos de los repositorios a
savepoints `begin_nested()` sin cerrar la sesión externa). Así, si falla `config.save_config()`
luego de `releases.rollover_drafts_to_actual()`, el `rollback()` revierte toda la operación.
"""
from __future__ import annotations

from typing import Any, Callable, Optional

from sqlalchemy.orm import Session

from src.config.database import SyncSessionLocal
from src.config.settings import settings
from src.infrastructure.persistence.sqlserver_container import build_repository


class _NoOpSubTransaction:
    """Context manager subordinado a la transacción raíz del UnitOfWork (flush en salida normal)."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def __enter__(self) -> "_NoOpSubTransaction":
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        if exc_type is None:
            self._session.flush()
        return None


class _SharedSessionProxy:
    """Proxy transparente sobre una `Session` abierta para ejecutar repositorios dentro del UoW."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def __enter__(self) -> "_SharedSessionProxy":
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        # No cierra la sesión compartida; el ciclo de vida pertenece al UnitOfWork.
        return None

    def begin(self) -> Any:
        # Subordina los bloques `with db.begin():` internos de cada repositorio
        # a la única transacción ACID del UnitOfWork (commit/rollback único).
        return _NoOpSubTransaction(self._session)

    def commit(self) -> None:
        self._session.flush()

    def close(self) -> None:
        return None

    def __getattr__(self, name: str) -> Any:
        return getattr(self._session, name)


class SqlAlchemyUnitOfWork:
    """Implementa `IUnitOfWork` sobre MariaDB, SQL Server o SQLite (tests)."""

    def __init__(
        self,
        session_factory: Optional[Callable[[], Session]] = None,
        dbms: Optional[str] = None,
    ) -> None:
        self._session_factory = session_factory or SyncSessionLocal
        self._dbms = (dbms or settings.active_dbms).strip().lower()
        self._session: Optional[Session] = None
        self._committed: bool = False
        self.releases: Any = None
        self.config: Any = None

    def __enter__(self) -> "SqlAlchemyUnitOfWork":
        self._session = self._session_factory()
        self._committed = False
        if not self._session.in_transaction():
            self._session.begin()

        shared_factory = lambda: _SharedSessionProxy(self._session)  # type: ignore[arg-type]
        self.releases = build_repository(self._dbms, "release", session_factory=shared_factory)
        self.config = build_repository(self._dbms, "config", session_factory=shared_factory)
        return self

    def commit(self) -> None:
        if self._session is not None:
            self._session.commit()
            self._committed = True

    def rollback(self) -> None:
        if self._session is not None:
            self._session.rollback()

    def __exit__(self, exc_type: Optional[type], exc: Optional[BaseException], tb: Any) -> None:
        if self._session is None:
            return
        try:
            if exc_type is not None:
                self.rollback()
            elif not self._committed:
                self.commit()
        finally:
            self._session.close()
            self._session = None
