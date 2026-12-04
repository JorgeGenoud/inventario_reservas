"""Adaptador de Infraestructura: Provisión DDL vía SQLAlchemy (implementa ISchemaProvisionerPort)."""
from __future__ import annotations

from dataclasses import replace
from typing import List

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import Engine

from src.domain.ports.database_port import DatabaseCredentials, IDatabaseDialectStrategy
from src.infrastructure.config.database_dialects import SqlServerDialectStrategy


class SqlAlchemySchemaProvisioner:
    """Implementa ISchemaProvisionerPort usando una estrategia IDatabaseDialectStrategy."""

    def __init__(
        self,
        credentials: DatabaseCredentials,
        strategy: IDatabaseDialectStrategy,
    ) -> None:
        self._credentials = credentials
        self._strategy = strategy
        self._engine: Engine | None = None

    def _build_url(self):
        if isinstance(self._strategy, SqlServerDialectStrategy):
            return self._strategy.build_odbc_connect_url_object(self._credentials)
        return self._strategy.build_sync_url_object(self._credentials)

    def _get_engine(self) -> Engine:
        if self._engine is None:
            kwargs = self._strategy.engine_kwargs(echo=False)
            self._engine = create_engine(self._build_url(), future=True, **kwargs)
        return self._engine

    @staticmethod
    def _load_orm_metadata():
        from src.infrastructure.persistence.models import (  # noqa: F401
            AgrupaPozosArchivoModel,
            AgrupaPozosCurvaMesModel,
            AgrupaPozosCurvaModel,
            AgrupaPozosVolumenResumenModel,
            AgrupaPozosVolumenTecnicoModel,
            AppConfigModel,
            ArchivoPivotEquivalenciaNivelesModel,
            ArchivoPivotGorPotiModel,
            ArchivoPivotHubAdrModel,
            ArchivoPivotPozosPdRefModel,
            AuditoriaPromocionLoteModel,
            Base,
            InventarioLibroModel,
            InventarioPoligonoLibroModel,
            InventarioPozoModel,
            LoteCargaMaestroModel,
            PaPozoModel,
            PoligonoKmzCapaModel,
            PoligonoKmzVerticeModel,
            ResRecBalanceModel,
        )

        return Base.metadata

    def _ensure_sqlserver_database(self) -> None:
        """Crea la base de datos destino en SQL Server si aún no existe."""
        if not isinstance(self._strategy, SqlServerDialectStrategy):
            return
        master_creds = replace(self._credentials, database="master")
        master_url = self._strategy.build_odbc_connect_url_object(master_creds)
        master_engine = create_engine(master_url, future=True, isolation_level="AUTOCOMMIT", **self._strategy.engine_kwargs(echo=False))
        try:
            db_name = self._credentials.database.replace("]", "]]")
            with master_engine.connect() as conn:
                conn.execute(
                    text(f"IF DB_ID(N'{db_name}') IS NULL CREATE DATABASE [{db_name}]")
                )
        finally:
            master_engine.dispose()

    def test_connection(self) -> None:
        try:
            with self._get_engine().connect() as conn:
                conn.execute(text("SELECT 1"))
        except Exception:
            if isinstance(self._strategy, SqlServerDialectStrategy):
                self._ensure_sqlserver_database()
                with self._get_engine().connect() as conn:
                    conn.execute(text("SELECT 1"))
            else:
                raise

    def expected_tables(self) -> List[str]:
        metadata = self._load_orm_metadata()
        return sorted(metadata.tables.keys())

    def create_schema(self) -> List[str]:
        metadata = self._load_orm_metadata()
        metadata.create_all(self._get_engine())
        return sorted(metadata.tables.keys())

    def inspect_existing_tables(self) -> List[str]:
        inspector = inspect(self._get_engine())
        return sorted(inspector.get_table_names())
