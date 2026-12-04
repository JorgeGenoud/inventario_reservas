"""Repositorio SQLAlchemy unificado para `app_config` (MariaDB + SQL Server via IDialectWriteStrategy)."""
from __future__ import annotations

import json
from typing import Any, Dict, Optional

from sqlalchemy import select

from src.infrastructure.persistence.models import AppConfigModel
from src.infrastructure.persistence.sqlalchemy_repositories._base import SqlAlchemyRepositoryBase
from src.infrastructure.persistence.sqlalchemy_repositories.dialect_strategy import (
    MARIADB_UPSERT_APP_CONFIG_SQL,
    SQLSERVER_MERGE_APP_CONFIG_SQL,
)


class SqlAlchemyConfigRepository(SqlAlchemyRepositoryBase):
    """Persistencia parametrizada por dialecto para la tabla `app_config`."""

    def load_config(self, nombre: str = "App_config") -> Optional[Dict[str, Any]]:
        key = str(nombre).strip()[:50]
        with self._open_session() as db:
            row = db.execute(select(AppConfigModel).where(AppConfigModel.nombre == key)).scalar_one_or_none()
            if row is None or not row.datos:
                return None
            return json.loads(row.datos) if isinstance(row.datos, str) else dict(row.datos)

    def get_config(self, nombre: str = "App_config") -> Optional[Dict[str, Any]]:
        return self.load_config(nombre=nombre)

    def save_config(self, datos: Dict[str, Any], nombre: str = "App_config") -> None:
        with self._open_session() as db:
            with db.begin():
                self._write_strategy.upsert_app_config(db, nombre, datos)

    def upsert_config(self, nombre: str, datos: Dict[str, Any]) -> None:
        self.save_config(datos=datos, nombre=nombre)


__all__ = [
    "MARIADB_UPSERT_APP_CONFIG_SQL",
    "SQLSERVER_MERGE_APP_CONFIG_SQL",
    "SqlAlchemyConfigRepository",
]
