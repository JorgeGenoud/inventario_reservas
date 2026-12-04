"""Pruebas unitarias para el artefacto reutilizable de URLs/passwords (`URL.create`).

Valida:
  - Value Object `DatabasePassword` (enmascaramiento y escape ODBC).
  - Adaptador reutilizable `SqlAlchemyUrlBuilder` con cualquier motor y password especial.
  - Estrategias `MariaDbDialectStrategy` y `SqlServerDialectStrategy` (DIP/OCP).
  - Integración con `Settings` para `DATABASE_PASSWORD` y `SQL_DATABASE_PASSWORD`.
"""
from __future__ import annotations

import pytest
from sqlalchemy.engine import URL

from src.config.settings import Settings
from src.domain.ports.database_port import (
    ConnectionSpec,
    DatabaseCredentials,
    DatabasePassword,
)
from src.infrastructure.config.database_dialects import (
    MariaDbDialectStrategy,
    SqlServerDialectStrategy,
)
from src.infrastructure.config.sqlalchemy_url_builder import SqlAlchemyUrlBuilder


TRICKY_PASSWORDS = [
    "Example-Pass-123!",
    "p@ss:w/rd?#%+=&",
    "abc;def}ghi{jkl",
    " pass with spaces ",
    "cl@ve%20con:barras/y?query#hash",
]


def test_database_password_masks_in_str_and_repr():
    secret = DatabasePassword.from_raw("S3cr3t@Pass!")
    assert str(secret) == "***"
    assert repr(secret) == "DatabasePassword(***)"
    assert "S3cr3t" not in str(secret)
    assert "S3cr3t" not in repr(secret)
    assert secret.reveal() == "S3cr3t@Pass!"


def test_database_password_odbc_escaping():
    assert DatabasePassword.from_raw("SimplePass123!").odbc_escaped() == "SimplePass123!"
    assert DatabasePassword.from_raw("a;b").odbc_escaped() == "{a;b}"
    assert DatabasePassword.from_raw("a}b;c").odbc_escaped() == "{a}}b;c}"
    assert DatabasePassword.from_raw(" padded ").odbc_escaped() == "{ padded }"


def test_database_credentials_masks_password_in_repr():
    creds = DatabaseCredentials(
        host="localhost",
        port=3306,
        database="mapeo",
        user="admin",
        password="Ultra@Secret:Password!",
    )
    assert isinstance(creds.password, DatabasePassword)
    assert "Ultra@Secret" not in repr(creds)
    assert creds.secret_password.reveal() == "Ultra@Secret:Password!"


@pytest.mark.parametrize("raw_password", TRICKY_PASSWORDS)
def test_sqlalchemy_url_builder_handles_any_password_and_engine(raw_password: str):
    builder = SqlAlchemyUrlBuilder()
    url = builder.build_from_raw(
        drivername="postgresql+psycopg",
        username="pg_user",
        password=raw_password,
        host="db.internal",
        port=5432,
        database="analytics",
        query={"sslmode": "require"},
    )

    assert isinstance(url, URL)
    assert url.drivername == "postgresql+psycopg"
    assert url.password == raw_password
    assert raw_password not in str(url)
    assert "***" in str(url)

    rendered = url.render_as_string(hide_password=False)
    assert rendered.startswith("postgresql+psycopg://pg_user:")
    assert "@db.internal:5432/analytics?sslmode=require" in rendered


def test_sqlalchemy_url_builder_odbc_connect_escapes_semicolon_and_braces():
    builder = SqlAlchemyUrlBuilder()
    secret = DatabasePassword.from_raw("p@ss;word}123")
    url = builder.build_odbc_connect(
        drivername="mssql+pyodbc",
        odbc_params={
            "DRIVER": "{ODBC Driver 18 for SQL Server}",
            "SERVER": "10.0.0.5,1433",
            "DATABASE": "mapeo_sql",
            "UID": "sa",
        },
        password=secret,
    )

    assert isinstance(url, URL)
    assert url.drivername == "mssql+pyodbc"
    assert "PWD={p@ss;word}}123}" in url.query["odbc_connect"]


@pytest.mark.parametrize("raw_password", TRICKY_PASSWORDS)
def test_mariadb_dialect_uses_url_create_for_sync_and_async(raw_password: str):
    strategy = MariaDbDialectStrategy()
    creds = DatabaseCredentials(
        host="127.0.0.1",
        port=3306,
        database="mapeo_inventario",
        user="mapeo_user",
        password=raw_password,
    )

    sync_url = strategy.build_sync_url_object(creds)
    async_url = strategy.build_async_url_object(creds)

    assert isinstance(sync_url, URL)
    assert isinstance(async_url, URL)
    assert sync_url.drivername == "mysql+pymysql"
    assert async_url.drivername == "mysql+asyncmy"
    assert sync_url.password == raw_password
    assert async_url.password == raw_password
    assert sync_url.query["charset"] == "utf8mb4"
    assert strategy.build_sync_url(creds) == sync_url.render_as_string(hide_password=False)
    assert strategy.build_async_url(creds) == async_url.render_as_string(hide_password=False)


@pytest.mark.parametrize("raw_password", TRICKY_PASSWORDS)
def test_sqlserver_dialect_uses_url_create_for_sync_async_and_odbc(raw_password: str):
    strategy = SqlServerDialectStrategy()
    creds = DatabaseCredentials(
        host="sql.local",
        port=1433,
        database="mapeo_sql",
        user="sql_user",
        password=raw_password,
        driver="ODBC Driver 18 for SQL Server",
    )

    sync_url = strategy.build_sync_url_object(creds)
    async_url = strategy.build_async_url_object(creds)
    odbc_url = strategy.build_odbc_connect_url_object(creds)

    assert isinstance(sync_url, URL)
    assert isinstance(async_url, URL)
    assert isinstance(odbc_url, URL)
    assert sync_url.drivername == "mssql+pyodbc"
    assert async_url.drivername == "mssql+aioodbc"
    assert sync_url.password == raw_password
    assert async_url.password == raw_password
    assert "odbc_connect" in odbc_url.query


def test_sqlserver_trusted_connection_omits_password():
    strategy = SqlServerDialectStrategy()
    creds = DatabaseCredentials(
        host="sql.local",
        port=1433,
        database="mapeo_sql",
        user="ignored_user",
        password="ignored_password",
        trusted_connection=True,
    )

    sync_url = strategy.build_sync_url_object(creds)
    assert sync_url.username is None
    assert sync_url.password is None
    assert sync_url.query.get("Trusted_Connection") == "yes"


def test_database_password_default_is_empty(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("DATABASE_PASSWORD", raising=False)

    settings = Settings(_env_file=None)

    assert settings.database_password == ""


def test_settings_processes_database_password_and_sql_database_password(monkeypatch: pytest.MonkeyPatch):
    # Limpiar overrides de URL completa si existieran en el entorno
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("DATABASE_URL_ASYNC", raising=False)

    # 1. MariaDB con DATABASE_PASSWORD especial
    mariadb_pass = "M@ria:Pass/2026?#%"
    s_maria = Settings(
        _env_file=None,
        DBMS="mariadb",
        SQL_SERVER=False,
        DATABASE_PASSWORD=mariadb_pass,
    )
    maria_url = s_maria.database_url_sync_object
    assert isinstance(maria_url, URL)
    assert maria_url.drivername == "mysql+pymysql"
    assert maria_url.password == mariadb_pass

    # 2. SQL Server con SQL_DATABASE_PASSWORD especial
    sql_pass = "Sql@Server:2026;Pass}!"
    s_sql = Settings(
        _env_file=None,
        SQL_SERVER="TRUE",
        SQL_DATABASE_HOST="10.1.2.3",
        SQL_DATABASE_PORT=1433,
        SQL_DATABASE_NAME="mapeo_prod",
        SQL_DATABASE_USER="svc_mapeo",
        SQL_DATABASE_PASSWORD=sql_pass,
        DATABASE_PASSWORD=mariadb_pass,
    )
    sql_url = s_sql.database_url_sync_object
    sql_async_url = s_sql.database_url_async_object
    assert isinstance(sql_url, URL)
    assert isinstance(sql_async_url, URL)
    assert sql_url.drivername == "mssql+pyodbc"
    assert sql_async_url.drivername == "mssql+aioodbc"
    assert sql_url.password == sql_pass
    assert sql_async_url.password == sql_pass
    assert sql_url.host == "10.1.2.3"


def test_dialect_strategy_respects_dip_custom_url_builder():
    calls = []

    class FakeBuilder:
        def build(self, spec: ConnectionSpec):
            calls.append(("build", spec))
            return "fake://url"

        def render(self, spec: ConnectionSpec, *, hide_password: bool = False) -> str:
            calls.append(("render", spec, hide_password))
            return "fake://url"

        def build_odbc_connect(self, drivername, odbc_params, password=None, *, password_key="PWD"):
            return "fake://odbc"

    strategy = MariaDbDialectStrategy(url_builder=FakeBuilder())
    creds = DatabaseCredentials("h", 3306, "db", "u", "p@ss")
    assert strategy.build_sync_url_object(creds) == "fake://url"
    assert strategy.build_sync_url(creds) == "fake://url"
    assert len(calls) == 2
    assert calls[0][1].password.reveal() == "p@ss"
