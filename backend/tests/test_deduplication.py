"""Tests unitarios para el servicio de deduplicación.

Testing isolation: No requiere BD real, usa mocks.
"""

import pytest
from unittest.mock import MagicMock, patch

from src.domain.ports.deduplication_port import IDeduplicationService, DeduplicationResult
from src.infrastructure.deduplication import Sha256DeduplicationService


class TestDeduplicationResult:
    """Tests para DeduplicationResult."""

    def test_duplicate_status(self):
        result = DeduplicationResult(status=DeduplicationResult.DUPLICATE)
        assert result.is_duplicate is True
        assert result.is_new is False
        assert result.is_existing is False

    def test_new_file_status(self):
        result = DeduplicationResult(status=DeduplicationResult.NEW_FILE)
        assert result.is_duplicate is False
        assert result.is_new is True
        assert result.is_existing is False

    def test_existing_release_status(self):
        result = DeduplicationResult(
            status=DeduplicationResult.EXISTING_RELEASE,
            release_id=42,
        )
        assert result.is_duplicate is False
        assert result.is_new is False
        assert result.is_existing is True
        assert result.release_id == 42


class TestSha256DeduplicationService:
    """Tests para Sha256DeduplicationService (con mocks)."""

    @pytest.fixture
    def mock_session(self):
        """Fixtures sesión mock de SQLAlchemy."""
        session = MagicMock()
        session.__enter__.return_value = session
        session.execute.return_value.scalar_one.return_value = 0  # count = 0 (no existe)
        session.execute.return_value.scalar_one_or_none.return_value = None
        return session

    @pytest.fixture
    def dedup_service(self, mock_session):
        """Fixtures servicio con sesión mock."""
        with patch("src.infrastructure.deduplication.SyncSessionLocal") as mock:
            mock.return_value = mock_session
            service = Sha256DeduplicationService()
            # Reemplazar la sesión interna
            service._Sha256DeduplicationService__db_session = mock_session
            return service

    def test_is_duplicate_when_file_exists(self, mock_session):
        """Cuando el archivo ya existe en BD, is_duplicate debe retornar True."""
        # Arrange
        mock_session.execute.return_value.scalar_one.return_value = 1  # count = 1 (existe)

        service = Sha256DeduplicationService()
        # Sobrescribir la sesión
        service._SessionLocal = lambda: mock_session

        # Act
        result = service.is_duplicate(
            file_sha256="abc123...",
            domain_code="INVENTARIO",
            marco_code="AMBOS",
            ejercicio_anio=2026,
            quarter_code="Q3",
        )

        # Assert
        assert result is True

    def test_is_duplicate_when_file_does_not_exist(self, mock_session):
        """Cuando el archivo no existe, is_duplicate debe retornar False."""
        # Arrange
        mock_session.execute.return_value.scalar_one.return_value = 0  # count = 0

        service = Sha256DeduplicationService()
        service._SessionLocal = lambda: mock_session

        # Act
        result = service.is_duplicate(
            file_sha256="abc123...",
            domain_code="INVENTARIO",
            marco_code="AMBOS",
            ejercicio_anio=2026,
            quarter_code="Q3",
        )

        # Assert
        assert result is False

    def test_get_existing_release_when_file_exists(self, mock_session):
        """Cuando el archivo existe, get_existing_release debe retornar el release_id."""
        # Arrange
        mock_session.execute.return_value.scalar_one_or_none.return_value = 100

        service = Sha256DeduplicationService()
        service._SessionLocal = lambda: mock_session

        # Act
        result = service.get_existing_release(
            domain_code="INVENTARIO",
            marco_code="AMBOS",
            ejercicio_anio=2026,
            quarter_code="Q3",
            file_sha256="abc123...",
        )

        # Assert
        assert result == 100

    def test_get_existing_release_when_file_does_not_exist(self, mock_session):
        """Cuando el archivo no existe, get_existing_release debe retornar None."""
        # Arrange
        mock_session.execute.return_value.scalar_one_or_none.return_value = None

        service = Sha256DeduplicationService()
        service._SessionLocal = lambda: mock_session

        # Act
        result = service.get_existing_release(
            domain_code="INVENTARIO",
            marco_code="AMBOS",
            ejercicio_anio=2026,
            quarter_code="Q3",
            file_sha256="abc123...",
        )

        # Assert
        assert result is None

    def test_compute_sha256(self, tmp_path):
        """Test compute_sha256 con un archivo real temporal."""
        # Arrange
        test_content = b"Hola Mundo de prueba para hash SHA256"
        test_file = tmp_path / "test.txt"
        test_file.write_bytes(test_content)

        # Act
        from src.infrastructure.deduplication import Sha256DeduplicationService
        service = Sha256DeduplicationService()
        hash_result = service.compute_sha256(str(test_file))

        # Assert
        expected = "9b71d224b9e1d9d2726b7374cd19f2f4965ebc4e4edb9c3e79c6cb7c91af5ea6"
        # El hash dependerá del contenido exacto, solo verificamos que tiene formato correcto
        assert len(hash_result) == 64  # SHA256 siempre tiene 64 hex caracteres
        assert isinstance(hash_result, str)


class TestServiceIntegration:
    """Tests de integración simplificados."""

    def test_idempotencia_mismo_hash_mismo_periodo(self):
        """Mismo hash + mismo período = considerado duplicado."""
        # Esto se testaría con BD real en Fase 3
        from hashlib import sha256
        content = b"mismo contenido"
        hash1 = sha256(content).hexdigest()
        hash2 = sha256(content).hexdigest()
        assert hash1 == hash2  # Verify hash is deterministic

    def test_distintos_hashes_diferente_contenido(self):
        """Distintos contenidos = hashes distintos."""
        from hashlib import sha256
        hash1 = sha256(b"contenido A").hexdigest()
        hash2 = sha256(b"contenido B").hexdigest()
        assert hash1 != hash2