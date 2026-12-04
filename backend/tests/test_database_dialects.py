import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.application.use_cases.provision_schema import ProvisionSchemaUseCase
from src.config.settings import Settings
from src.domain.ports.database_port import DatabaseCredentials
from src.infrastructure.config.database_dialects import (
    DatabaseDialectRegistry,
    MariaDbDialectStrategy,
    SqlServerDialectStrategy,
)
from src.infrastructure.persistence.sqlalchemy_schema_provisioner import SqlAlchemySchemaProvisioner


def test_settings_switches_to_sqlserver_from_env():
    s = Settings(SQL_SERVER="TRUE")
    assert s.is_sqlserver is True
    assert s.active_dbms == "sqlserver"
    assert s.database_strategy.dialect_name == "sqlserver"
    assert s.database_url_sync.startswith("mssql+pyodbc://sa:")
    assert s.database_url_async.startswith("mssql+aioodbc://sa:")


def test_settings_switches_to_mariadb_when_sql_server_false():
    s = Settings(SQL_SERVER="FALSE")
    assert s.is_sqlserver is False
    assert s.active_dbms == "mariadb"
    assert s.database_strategy.dialect_name == "mariadb"
    assert s.database_url_sync.startswith("mysql+pymysql://mapeo_user:")
    assert s.database_url_async.startswith("mysql+asyncmy://mapeo_user:")


def test_dialect_registry_supports_ocp_extension():
    class CustomDialect:
        @property
        def dialect_name(self) -> str:
            return "sqlite"

        def build_sync_url(self, creds: DatabaseCredentials) -> str:
            return f"sqlite:///{creds.database}.db"

        def build_async_url(self, creds: DatabaseCredentials) -> str:
            return f"sqlite+aiosqlite:///{creds.database}.db"

        def engine_kwargs(self, echo: bool = False) -> dict:
            return {"echo": echo}

    reg = DatabaseDialectRegistry()
    reg.register(MariaDbDialectStrategy())
    reg.register(SqlServerDialectStrategy())
    reg.register(CustomDialect())

    creds = DatabaseCredentials(host="h", port=1, database="mydb", user="u", password="p")
    assert reg.resolve("sqlite").build_sync_url(creds) == "sqlite:///mydb.db"


def test_provision_schema_use_case_orchestration():
    class FakeProvisioner:
        def __init__(self) -> None:
            self.steps: list[str] = []

        def test_connection(self) -> None:
            self.steps.append("test_connection")

        def expected_tables(self) -> list[str]:
            self.steps.append("expected_tables")
            return ["b_table", "a_table"]

        def create_schema(self) -> list[str]:
            self.steps.append("create_schema")
            return ["a_table", "b_table"]

        def inspect_existing_tables(self) -> list[str]:
            self.steps.append("inspect_existing_tables")
            return ["a_table", "b_table", "extra_table"]

    prov = FakeProvisioner()
    res = ProvisionSchemaUseCase(prov).execute()

    assert prov.steps == ["test_connection", "expected_tables", "create_schema", "inspect_existing_tables"]
    assert res["expected_tables"] == ["a_table", "b_table"]
    assert res["missing_tables"] == []
    assert res["extra_tables"] == ["extra_table"]
    assert res["in_sync"] is False


def test_sqlalchemy_provisioner_loads_all_19_orm_tables():
    tables = SqlAlchemySchemaProvisioner._load_orm_metadata().tables
    assert len(tables) == 19
