"""Infrastructure Adapters for DBMS Dialect Strategies (MariaDB & SQL Server).

Applies:
  - SRP: Each strategy handles only one DBMS dialect and delegates URL assembly to `IDatabaseUrlBuilder`.
  - OCP: New dialects can be registered in DatabaseDialectRegistry without modifying Settings.
  - DIP: Implements IDatabaseDialectStrategy and depends on `IDatabaseUrlBuilder` abstraction.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from sqlalchemy.engine import URL
from sqlalchemy.pool import QueuePool

from src.domain.ports.database_port import (
    ConnectionSpec,
    DatabaseCredentials,
    IDatabaseDialectStrategy,
    IDatabaseUrlBuilder,
)
from src.infrastructure.config.sqlalchemy_url_builder import default_url_builder


class MariaDbDialectStrategy:
    """Estrategia de conexión para MariaDB / MySQL."""

    def __init__(self, url_builder: Optional[IDatabaseUrlBuilder] = None) -> None:
        self._url_builder: IDatabaseUrlBuilder = url_builder or default_url_builder

    @property
    def dialect_name(self) -> str:
        return "mariadb"

    @staticmethod
    def _spec(drivername: str, creds: DatabaseCredentials) -> ConnectionSpec:
        return ConnectionSpec(
            drivername=drivername,
            username=creds.user,
            password=creds.secret_password,
            host=creds.host,
            port=creds.port,
            database=creds.database,
            query={"charset": "utf8mb4"},
        )

    def build_sync_url_object(self, creds: DatabaseCredentials) -> URL:
        return self._url_builder.build(self._spec("mysql+pymysql", creds))

    def build_async_url_object(self, creds: DatabaseCredentials) -> URL:
        return self._url_builder.build(self._spec("mysql+asyncmy", creds))

    def build_sync_url(self, creds: DatabaseCredentials) -> str:
        return self._url_builder.render(self._spec("mysql+pymysql", creds), hide_password=False)

    def build_async_url(self, creds: DatabaseCredentials) -> str:
        return self._url_builder.render(self._spec("mysql+asyncmy", creds), hide_password=False)

    def engine_kwargs(self, echo: bool = False, driver: Optional[str] = None) -> Dict[str, Any]:
        return {
            "echo": echo,
            "pool_size": 10,
            "max_overflow": 20,
            "pool_pre_ping": True,
            "pool_recycle": 3600,
        }


class SqlServerDialectStrategy:
    """Estrategia de conexión para Microsoft SQL Server (pyodbc / aioodbc)."""

    def __init__(self, url_builder: Optional[IDatabaseUrlBuilder] = None) -> None:
        self._url_builder: IDatabaseUrlBuilder = url_builder or default_url_builder

    @property
    def dialect_name(self) -> str:
        return "sqlserver"

    @staticmethod
    def _resolve_installed_driver(preferred: str) -> str:
        """Retorna el driver solicitado si está instalado, o el mejor driver SQL Server disponible."""
        try:
            import pyodbc

            installed = set(pyodbc.drivers())
        except Exception:
            return preferred

        if preferred in installed:
            return preferred
        for candidate in (
            "ODBC Driver 18 for SQL Server",
            "ODBC Driver 17 for SQL Server",
            "SQL Server",
        ):
            if candidate in installed:
                return candidate
        return preferred

    @staticmethod
    def _supports_modern_tls_attrs(driver_name: str) -> bool:
        return "ODBC Driver 1" in (driver_name or "")

    @classmethod
    def _query_params(cls, creds: DatabaseCredentials) -> Dict[str, str]:
        driver = cls._resolve_installed_driver(creds.driver)
        params: Dict[str, str] = {
            "driver": driver,
            "Application_Name": creds.application_name,
        }
        if creds.trusted_connection:
            params["Trusted_Connection"] = "yes"
        if cls._supports_modern_tls_attrs(driver):
            params["TrustServerCertificate"] = "yes" if creds.trust_server_certificate else "no"
            params["Encrypt"] = "yes" if creds.encrypt else "no"
        return params

    @classmethod
    def _spec(cls, drivername: str, creds: DatabaseCredentials) -> ConnectionSpec:
        return ConnectionSpec(
            drivername=drivername,
            username=None if creds.trusted_connection else creds.user,
            password=None if creds.trusted_connection else creds.secret_password,
            host=creds.host,
            port=creds.port,
            database=creds.database,
            query=cls._query_params(creds),
        )

    def build_sync_url_object(self, creds: DatabaseCredentials) -> URL:
        return self._url_builder.build(self._spec("mssql+pyodbc", creds))

    def build_async_url_object(self, creds: DatabaseCredentials) -> URL:
        return self._url_builder.build(self._spec("mssql+aioodbc", creds))

    def build_sync_url(self, creds: DatabaseCredentials) -> str:
        return self._url_builder.render(self._spec("mssql+pyodbc", creds), hide_password=False)

    def build_async_url(self, creds: DatabaseCredentials) -> str:
        return self._url_builder.render(self._spec("mssql+aioodbc", creds), hide_password=False)

    @classmethod
    def build_odbc_connect_url_object(
        cls,
        creds: DatabaseCredentials,
        url_builder: Optional[IDatabaseUrlBuilder] = None,
    ) -> URL:
        """Construye `URL` con `odbc_connect` vía `URL.create` para scripts DDL."""
        builder = url_builder or default_url_builder
        driver = cls._resolve_installed_driver(creds.driver)
        odbc_params: Dict[str, str] = {
            "DRIVER": f"{{{driver}}}",
            "SERVER": f"{creds.host},{creds.port}",
            "DATABASE": creds.database,
        }
        if creds.trusted_connection:
            odbc_params["Trusted_Connection"] = "yes"
            secret = None
        else:
            odbc_params["UID"] = creds.user
            secret = creds.secret_password

        if cls._supports_modern_tls_attrs(driver):
            if creds.encrypt:
                odbc_params["Encrypt"] = "yes"
            if creds.trust_server_certificate is not None:
                odbc_params["TrustServerCertificate"] = "yes" if creds.trust_server_certificate else "no"

        return builder.build_odbc_connect(
            drivername="mssql+pyodbc",
            odbc_params=odbc_params,
            password=secret,
        )

    @classmethod
    def build_odbc_connect_url(
        cls,
        creds: DatabaseCredentials,
        url_builder: Optional[IDatabaseUrlBuilder] = None,
    ) -> str:
        """Construye URL string `odbc_connect` vía `URL.create` (compatibilidad hacia atrás)."""
        return cls.build_odbc_connect_url_object(creds, url_builder=url_builder).render_as_string(
            hide_password=False
        )

    def engine_kwargs(self, echo: bool = False, driver: Optional[str] = None) -> Dict[str, Any]:
        resolved_driver = self._resolve_installed_driver(driver or "ODBC Driver 18 for SQL Server")
        kwargs: Dict[str, Any] = {
            "echo": echo,
            "poolclass": QueuePool,
            "pool_size": 10,
            "max_overflow": 20,
            "pool_pre_ping": True,
            "pool_recycle": 1800,
            "fast_executemany": True,
        }
        if not self._supports_modern_tls_attrs(resolved_driver):
            kwargs["use_setinputsizes"] = False
        return kwargs


class DatabaseDialectRegistry:
    """Registro extensible (OCP) de estrategias de base de datos."""

    def __init__(self) -> None:
        self._strategies: Dict[str, IDatabaseDialectStrategy] = {}

    def register(self, strategy: IDatabaseDialectStrategy) -> None:
        self._strategies[strategy.dialect_name.strip().lower()] = strategy

    def resolve(self, dialect_name: str) -> IDatabaseDialectStrategy:
        key = (dialect_name or "mariadb").strip().lower()
        if key not in self._strategies:
            raise ValueError(
                f"Dialecto de base de datos no soportado '{dialect_name}'. "
                f"Registrados: {', '.join(sorted(self._strategies.keys()))}"
            )
        return self._strategies[key]


default_dialect_registry = DatabaseDialectRegistry()
default_dialect_registry.register(MariaDbDialectStrategy())
default_dialect_registry.register(SqlServerDialectStrategy())
