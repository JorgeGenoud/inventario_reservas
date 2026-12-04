"""Puertos de Dominio: Interfaces para validación de ingesta y especificaciones QA/QC.

Arquitectura Hexagonal (DIP): El Dominio define qué necesita, la Infraestructura lo implementa.
"""
from __future__ import annotations

from pathlib import Path
from typing import List, Protocol, Tuple

import polars as pl

from src.domain.entities.validation_results import (
    IngestionValidationReport,
    QaqcAnomalyItem,
    QaqcAuditSummary,
    SourceMasterType,
)


class IIngestionFileValidatorPort(Protocol):
    """Puerto para validar la estructura, integridad y contenido de planillas maestras."""

    def validate_file(self, file_path: Path, source_type: SourceMasterType) -> IngestionValidationReport:
        """Valida formato, hojas, columnas requeridas y contenido Nivel 1."""
        ...


class IQaqcSpecification(Protocol):
    """Puerto / Protocolo para reglas de calidad QA/QC según el patrón Specification."""

    @property
    def rule_code(self) -> str:
        ...

    def evaluate_polars(self, df: pl.DataFrame) -> List[QaqcAnomalyItem]:
        """Evalúa un DataFrame de Polars vectorizado y emite las anomalías halladas."""
        ...


class IQaqcEnginePort(Protocol):
    """Puerto para el motor completo de auditoría QA/QC (Nivel 2)."""

    def audit_inventory(self, df: pl.DataFrame) -> QaqcAuditSummary:
        """Ejecuta todas las reglas QA/QC sobre el dataset en memoria."""
        ...
