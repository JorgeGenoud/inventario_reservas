"""Infraestructura: Implementación concreta del servicio de deduplicación.

Responsable de consultar la BD y determinar si un archivo ya fue cargado.
Implementa el IDeduplicationService definido en el dominio.
"""

import hashlib
from typing import Callable, Optional

from sqlalchemy import select, func
from sqlalchemy.orm import Session

from src.config.database import SyncSessionLocal
from src.domain.ports.deduplication_port import IDeduplicationService
from src.infrastructure.persistence.models import DatasetReleaseModel


class Sha256DeduplicationService(IDeduplicationService):
    """Servicio de deduplicación basado en hash SHA256 del archivo.
    
    Este es el mecanismo "100% solid" a nivel de base de datos:
    - Calcula SHA256 del archivo entrante
    - Verifica si ya existe un release con ese hash para el mismo período
    - Si existe, retorna el release_id (no crear duplicados)
    - Si no existe, permite el nuevo upload
    """

    def __init__(self, session_factory: Optional[Callable[[], Session]] = None) -> None:
        self._SessionLocal = session_factory or SyncSessionLocal

    def is_duplicate(
        self,
        file_sha256: str,
        domain_code: str,
        marco_code: str,
        ejercicio_anio: int,
        quarter_code: str,
    ) -> bool:
        """Check if a file with given hash is a duplicate for the specified period."""
        with self._SessionLocal() as db:
            exists = db.execute(
                select(func.count()).select_from(DatasetReleaseModel).where(
                    DatasetReleaseModel.domain_code == domain_code.upper(),
                    DatasetReleaseModel.marco_code == marco_code.upper(),
                    DatasetReleaseModel.ejercicio_anio == ejercicio_anio,
                    DatasetReleaseModel.quarter_code == quarter_code.upper(),
                    DatasetReleaseModel.sha256_manifest == file_sha256,
                    DatasetReleaseModel.status_code.notin_(("DRAFT", "REJECTED")),
                )
            ).scalar_one() > 0
            return bool(exists)
    
    def get_existing_release(
        self,
        domain_code: str,
        marco_code: str,
        ejercicio_anio: int,
        quarter_code: str,
        file_sha256: str,
    ) -> Optional[int]:
        """Get existing release_id if the same file was already uploaded."""
        with self._SessionLocal() as db:
            result = db.execute(
                select(DatasetReleaseModel.release_id).where(
                    DatasetReleaseModel.domain_code == domain_code.upper(),
                    DatasetReleaseModel.marco_code == marco_code.upper(),
                    DatasetReleaseModel.ejercicio_anio == ejercicio_anio,
                    DatasetReleaseModel.quarter_code == quarter_code.upper(),
                    DatasetReleaseModel.sha256_manifest == file_sha256,
                    DatasetReleaseModel.status_code.notin_(("DRAFT", "REJECTED")),
                )
            ).scalar_one_or_none()
            return int(result) if result else None
    
    @staticmethod
    def compute_sha256(file_path: str) -> str:
        """Compute SHA256 hash of a file. Utility method for callers."""
        h = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                h.update(chunk)
        return h.hexdigest()