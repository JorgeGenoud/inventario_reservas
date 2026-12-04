"""Caso de uso de Aplicación: Provisión de esquema DDL (Hexagonal + SOLID).

Depende exclusivamente de `ISchemaProvisionerPort` (DIP), sin importar SQLAlchemy,
drivers ODBC ni Pydantic Settings.
"""
from __future__ import annotations

from typing import Any, Dict, List

from src.domain.ports.database_port import ISchemaProvisionerPort


class ProvisionSchemaUseCase:
    """Orquesta verificación de conexión, creación de tablas y auditoría del esquema."""

    def __init__(self, provisioner: ISchemaProvisionerPort) -> None:
        self._provisioner = provisioner

    def execute(self) -> Dict[str, Any]:
        self._provisioner.test_connection()
        expected: List[str] = sorted(self._provisioner.expected_tables())
        self._provisioner.create_schema()
        actual: List[str] = sorted(self._provisioner.inspect_existing_tables())

        expected_set = set(expected)
        actual_set = set(actual)

        return {
            "expected_tables": expected,
            "actual_tables": actual,
            "missing_tables": sorted(expected_set - actual_set),
            "extra_tables": sorted(actual_set - expected_set),
            "in_sync": expected_set == actual_set,
        }
