"""Artefacto reutilizable de Infraestructura: construcción segura de URLs vía `URL.create`.

Aplica arquitectura Hexagonal y SOLID:
  - SRP: Única responsabilidad de construir y renderizar URLs seguras para cualquier BD/password.
  - OCP: Funciona con cualquier motor soportado por SQLAlchemy (MariaDB, SQL Server, PostgreSQL, etc.).
  - DIP: Implementa el puerto de dominio `IDatabaseUrlBuilder`.
"""
from __future__ import annotations

from typing import Mapping, Optional, Union

from sqlalchemy.engine import URL

from src.domain.ports.database_port import ConnectionSpec, DatabasePassword


class SqlAlchemyUrlBuilder:
    """Adaptador reutilizable que procesa cualquier `DatabasePassword` con `URL.create`."""

    def build(self, spec: ConnectionSpec) -> URL:
        """Construye un objeto inmutable `sqlalchemy.engine.URL` escapando credenciales y query."""
        raw_password = spec.password.reveal() if spec.password is not None else None
        query = dict(spec.query) if spec.query else {}
        return URL.create(
            drivername=spec.drivername,
            username=spec.username,
            password=raw_password,
            host=spec.host,
            port=spec.port,
            database=spec.database,
            query=query,
        )

    def render(self, spec: ConnectionSpec, *, hide_password: bool = False) -> str:
        """Serializa el `ConnectionSpec` a string seguro usando `URL.create`."""
        return self.build(spec).render_as_string(hide_password=hide_password)

    def build_odbc_connect(
        self,
        drivername: str,
        odbc_params: Mapping[str, str],
        password: Optional[DatabasePassword] = None,
        *,
        password_key: str = "PWD",
    ) -> URL:
        """Construye un `URL` con parámetro `odbc_connect` escapando el password según estándar ODBC."""
        params = dict(odbc_params)
        if password is not None:
            params[password_key] = password.odbc_escaped()
        odbc_str = ";".join(f"{k}={v}" for k, v in params.items())
        return URL.create(
            drivername=drivername,
            query={"odbc_connect": odbc_str},
        )

    def build_from_raw(
        self,
        *,
        drivername: str,
        username: Optional[str] = None,
        password: Union[str, DatabasePassword, None] = None,
        host: Optional[str] = None,
        port: Optional[int] = None,
        database: Optional[str] = None,
        query: Optional[Mapping[str, str]] = None,
    ) -> URL:
        """Atajo reutilizable para construir un `URL` desde parámetros primitivos de cualquier BD."""
        secret = DatabasePassword.from_raw(password) if password is not None else None
        spec = ConnectionSpec(
            drivername=drivername,
            username=username,
            password=secret,
            host=host,
            port=port,
            database=database,
            query=query or {},
        )
        return self.build(spec)


default_url_builder = SqlAlchemyUrlBuilder()
