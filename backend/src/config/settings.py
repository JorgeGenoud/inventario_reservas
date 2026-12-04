"""Configuración de la aplicación Mapeo Inventario Reservas usando Pydantic Settings.

Responsabilidad Única (SRP):
  - Leer y validar las variables del archivo .env.
  - Exponer `DatabaseCredentials` hacia la capa de Dominio/Infraestructura.
  - Delegar la construcción de URLs y opciones de motor al puerto `IDatabaseDialectStrategy` (DIP/OCP).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, List, Optional, Union

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from src.domain.ports.database_port import (
    DatabaseCredentials,
    DatabasePassword,
    IDatabaseDialectStrategy,
)
from src.infrastructure.config.database_dialects import default_dialect_registry

# Localizar el archivo .env tanto en backend/ como en la raíz del proyecto
_env_paths = [
    Path(__file__).resolve().parent.parent.parent / ".env",          # backend/.env
    Path(__file__).resolve().parent.parent.parent.parent / ".env",   # root .env
]
_env_file = next((str(p) for p in _env_paths if p.exists()), ".env")


class Settings(BaseSettings):
    """Configuración cargada desde variables de entorno y archivo .env."""

    model_config = SettingsConfigDict(
        env_file=_env_file,
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Entorno
    app_env: str = "development"
    debug: bool = Field(default=False)
    sqlalchemy_echo: bool = Field(default=False, alias="SQLALCHEMY_ECHO")
    log_level: str = "INFO"

    # Selector de motor desde .env: SQL_SERVER="TRUE" o DBMS="sqlserver"|"mariadb"
    dbms: str = Field(default="mariadb", alias="DBMS")
    sql_server: Union[bool, str] = Field(default=False, alias="SQL_SERVER")

    # Credenciales MariaDB (por defecto)
    database_host: str = "127.0.0.1"
    database_port: int = 3306
    database_name: str = "mapeo_inventario"
    database_user: str = "mapeo_user"
    database_password: str = Field(default="", alias="DATABASE_PASSWORD")

    # Credenciales SQL Server (usadas cuando SQL_SERVER="TRUE")
    sql_database_host: Optional[str] = Field(default=None, alias="SQL_DATABASE_HOST")
    sql_database_port: Optional[int] = Field(default=None, alias="SQL_DATABASE_PORT")
    sql_database_name: Optional[str] = Field(default=None, alias="SQL_DATABASE_NAME")
    sql_database_user: Optional[str] = Field(default=None, alias="SQL_DATABASE_USER")
    sql_database_password: Optional[str] = Field(default=None, alias="SQL_DATABASE_PASSWORD")

    # Overrides URL completa (toma precedencia si se define explícitamente)
    database_url: Optional[str] = Field(default=None, alias="DATABASE_URL")
    database_url_async_override: Optional[str] = Field(default=None, alias="DATABASE_URL_ASYNC")

    # Opciones SQL Server ODBC
    database_driver: str = "ODBC Driver 18 for SQL Server"
    database_trusted_connection: bool = False
    database_encrypt: bool = True
    database_trust_server_certificate: bool = True
    database_application_name: str = "MapeoInventarioAPI"

    @property
    def is_sqlserver(self) -> bool:
        """Retorna True si SQL_SERVER='TRUE' en .env o DBMS='sqlserver'."""
        if isinstance(self.sql_server, bool):
            sql_flag = self.sql_server
        else:
            sql_flag = str(self.sql_server).strip().strip('"').strip("'").upper() in ("TRUE", "1", "YES", "SI")
        return sql_flag or self.dbms.strip().lower() == "sqlserver"

    @property
    def active_dbms(self) -> str:
        return "sqlserver" if self.is_sqlserver else self.dbms.strip().lower()

    def to_database_credentials(self, force_dbms: Optional[str] = None) -> DatabaseCredentials:
        """Construye el Value Object inmutable `DatabaseCredentials` desde .env."""
        target = (force_dbms or self.active_dbms).strip().lower()
        use_sql = target == "sqlserver"
        raw_password = (
            self.sql_database_password
            if use_sql and self.sql_database_password is not None
            else self.database_password
        )
        return DatabaseCredentials(
            host=(self.sql_database_host or self.database_host) if use_sql else self.database_host,
            port=(self.sql_database_port if self.sql_database_port is not None else 1433) if use_sql else self.database_port,
            database=(self.sql_database_name or self.database_name) if use_sql else self.database_name,
            user=(self.sql_database_user or self.database_user) if use_sql else self.database_user,
            password=DatabasePassword.from_raw(raw_password),
            driver=self.database_driver,
            trusted_connection=self.database_trusted_connection,
            encrypt=self.database_encrypt,
            trust_server_certificate=self.database_trust_server_certificate,
            application_name=self.database_application_name,
        )

    @property
    def database_strategy(self) -> IDatabaseDialectStrategy:
        return default_dialect_registry.resolve(self.active_dbms)

    @property
    def database_url_sync_object(self) -> Any:
        """Retorna `sqlalchemy.engine.URL` (vía `URL.create`) o el override explícito `DATABASE_URL`."""
        if self.database_url:
            return self.database_url
        return self.database_strategy.build_sync_url_object(self.to_database_credentials())

    @property
    def database_url_async_object(self) -> Any:
        """Retorna `sqlalchemy.engine.URL` (vía `URL.create`) o el override explícito `DATABASE_URL_ASYNC`."""
        if self.database_url_async_override:
            return self.database_url_async_override
        return self.database_strategy.build_async_url_object(self.to_database_credentials())

    @property
    def database_url_sync(self) -> str:
        if self.database_url:
            return self.database_url
        return self.database_strategy.build_sync_url(self.to_database_credentials())

    @property
    def database_url_async(self) -> str:
        if self.database_url_async_override:
            return self.database_url_async_override
        return self.database_strategy.build_async_url(self.to_database_credentials())

    # Servidor
    host: str = "127.0.0.1"
    port: int = 8000
    reload: bool = True

    # CORS
    cors_origins: Union[List[str], str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
        "http://localhost:3000",
    ]

    def get_cors_origins(self) -> List[str]:
        """Retorna los orígenes permitidos como lista."""
        if isinstance(self.cors_origins, list):
            return self.cors_origins
        if isinstance(self.cors_origins, str):
            try:
                parsed = json.loads(self.cors_origins)
                if isinstance(parsed, list):
                    return parsed
            except Exception:
                pass
            return [o.strip() for o in self.cors_origins.split(",") if o.strip()]
        return ["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:5174", "http://127.0.0.1:5174"]


# Instancia global de settings
settings = Settings()
