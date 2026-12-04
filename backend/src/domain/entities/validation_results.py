"""Dominio: Entidades y Value Objects de Validación de Ingesta y Calidad QA/QC.

Arquitectura Hexagonal: Capa de Dominio pura (sin dependencias externas).
Implementa principios SOLID y Clean Code para los maestros:
- 01-Inventarios
- 02-Agrupa Pozos
- 03-RES-REC
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class ValidationSeverity(str, Enum):
    """Niveles de severidad de validaciones y anomalías."""
    CRITICO = "Crítico"
    MEDIO = "Medio"
    INFORMATIVO = "Informativo"


class SourceMasterType(str, Enum):
    """Identificador de las carpetas maestras del proyecto."""
    INVENTARIOS = "01-Inventarios"
    AGRUPA_POZOS = "02-Agrupa Pozos"
    RES_REC = "03-RES-REC"
    ARCHIVOS_PIVOT = "00-Archivos_Pivot"
    POLIGONOS_KMZ = "04-Poligonos KMZ"
    PA = "05-PA"


@dataclass(frozen=True)
class IngestionValidationError:
    """Error de estructura o formato bloqueante al cargar un archivo."""
    source_type: SourceMasterType
    file_name: str
    rule_code: str
    message: str
    sheet_name: Optional[str] = None
    column_name: Optional[str] = None


@dataclass(frozen=True)
class IngestionValidationWarning:
    """Advertencia no bloqueante (ej. fila descartada por coordenadas incompletas)."""
    source_type: SourceMasterType
    file_name: str
    warning_code: str
    message: str
    rows_affected: int = 1


@dataclass
class IngestionValidationReport:
    """Reporte completo de validación Nivel 1 de un archivo o carpeta maestra."""
    source_type: SourceMasterType
    file_name: str
    is_valid: bool
    total_rows_read: int = 0
    accepted_rows_count: int = 0
    rejected_rows_count: int = 0
    errors: List[IngestionValidationError] = field(default_factory=list)
    warnings: List[IngestionValidationWarning] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def add_error(self, rule_code: str, message: str, sheet_name: Optional[str] = None, col_name: Optional[str] = None) -> None:
        self.errors.append(
            IngestionValidationError(
                source_type=self.source_type,
                file_name=self.file_name,
                rule_code=rule_code,
                message=message,
                sheet_name=sheet_name,
                column_name=col_name,
            )
        )
        self.is_valid = False

    def add_warning(self, warning_code: str, message: str, rows_affected: int = 1) -> None:
        self.warnings.append(
            IngestionValidationWarning(
                source_type=self.source_type,
                file_name=self.file_name,
                warning_code=warning_code,
                message=message,
                rows_affected=rows_affected,
            )
        )


@dataclass(frozen=True)
class QaqcAnomalyItem:
    """Item individual de anomalía de calidad QA/QC (Nivel 2)."""
    pozo_dbu: str
    pad: str
    area: str
    fluido_principal: str
    categoria_nueva: str
    rule_code: str
    descripcion: str
    severidad: ValidationSeverity
    variable_evaluada: str
    valor_observado: Optional[float] = None
    umbral_limite: Optional[float] = None
    archivo_origen: Optional[str] = None


@dataclass
class QaqcAuditSummary:
    """Resumen integral de auditoría QA/QC (Nivel 2) del dataset activo."""
    total_wells_evaluated: int
    anomalous_wells_count: int
    anomalous_well_ids: List[str] = field(default_factory=list)
    coords_x_anomalies: List[QaqcAnomalyItem] = field(default_factory=list)
    coords_y_anomalies: List[QaqcAnomalyItem] = field(default_factory=list)
    boca_lp_dist_anomalies: List[QaqcAnomalyItem] = field(default_factory=list)
    null_and_zero_anomalies: List[QaqcAnomalyItem] = field(default_factory=list)
    eur_outlier_anomalies: List[QaqcAnomalyItem] = field(default_factory=list)
    duplicate_groups_count: int = 0
