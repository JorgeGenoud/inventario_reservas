"""Domain Ports for Deduplication Service.

Defines the interface that use cases must depend on.
Domain code depends only on this abstraction, not on concrete implementations.
"""

from abc import ABC, abstractmethod
from typing import Optional


class IDeduplicationService(ABC):
    """Interface for checking and preventing duplicate data uploads.
    
    Responsibility: Determine if an uploaded file/content is a duplicate
    of an existing record, based on content hash and release context.
    """
    
    @abstractmethod
    def is_duplicate(
        self,
        file_sha256: str,
        domain_code: str,
        marco_code: str,
        ejercicio_anio: int,
        quarter_code: str,
    ) -> bool:
        """Check if a file with given hash is a duplicate for the specified period.
        
        Args:
            file_sha256: SHA256 hash of the uploaded file
            domain_code: Inventory domain code (e.g., "INVENTARIO")
            marco_code: Marco code (e.g., "AMBOS")
            ejercicio_anio: Year of the inventory
            quarter_code: Quarter code (Q1, Q2, Q3, Q4)
            
        Returns:
            True if the file is a duplicate, False otherwise
        """
        pass
    
    @abstractmethod
    def get_existing_release(
        self,
        domain_code: str,
        marco_code: str,
        ejercicio_anio: int,
        quarter_code: str,
        file_sha256: str,
    ) -> Optional[int]:
        """Get existing release_id if the same file was already uploaded.
        
        Args:
            domain_code: Inventory domain code
            marco_code: Marco code
            ejercicio_anio: Year
            quarter_code: Quarter code
            file_sha256: SHA256 hash of the file
            
        Returns:
            release_id if found, None otherwise
        """
        pass


class DeduplicationResult:
    """Result of a deduplication check."""
    
    DUPLICATE = "duplicate"
    NEW_FILE = "new"
    EXISTING_RELEASE = "existing"
    
    def __init__(
        self,
        status: str,
        release_id: Optional[int] = None,
        message: str = "",
    ):
        self.status = status
        self.release_id = release_id
        self.message = message
    
    @property
    def is_duplicate(self) -> bool:
        return self.status == self.DUPLICATE
    
    @property
    def is_new(self) -> bool:
        return self.status == self.NEW_FILE
    
    @property
    def is_existing(self) -> bool:
        return self.status == self.EXISTING_RELEASE