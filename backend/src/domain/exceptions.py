"""Excepciones de Dominio (desacopladas de FastAPI / HTTP).

Permite que los casos de uso reporten errores estructurados de negocio y validación
sin depender de `fastapi.HTTPException`, evitando degradación accidental a HTTP 500.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional


class DomainError(Exception):
    """Clase base para errores de negocio del dominio."""


class ValidationFailedError(DomainError):
    """Error estructurado de validación pre-flight / estructural (Nivel 1)."""

    def __init__(
        self,
        message: str,
        *,
        errors: Optional[List[str]] = None,
        warnings: Optional[List[str]] = None,
        total_rows_read: int = 0,
        accepted_rows_count: int = 0,
        filename: str = "",
    ) -> None:
        super().__init__(message)
        self.message = message
        self.errors: List[str] = list(errors or [])
        self.warnings: List[str] = list(warnings or [])
        self.total_rows_read = int(total_rows_read)
        self.accepted_rows_count = int(accepted_rows_count)
        self.filename = filename

    def to_dict(self) -> Dict[str, Any]:
        return {
            "message": self.message,
            "errors": self.errors,
            "warnings": self.warnings,
            "total_rows_read": self.total_rows_read,
            "accepted_rows_count": self.accepted_rows_count,
        }


class ReleaseConflictError(DomainError):
    """Conflicto de estado o transición inválida sobre lotes de carga."""
