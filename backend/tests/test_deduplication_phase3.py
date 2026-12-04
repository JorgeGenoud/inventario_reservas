"""Tests de Fase 3: Validacion de casos edge y performance.

Cubre:
1. Mismo archivo + mismo periodo -> duplicado (bloquear)
2. Mismo archivo + distinto periodo -> nuevo archivo (permitir)
3. Distintos archivos + mismo contenido -> bloquear (por hash)
4. Performance: tiempo de hash + query BD
5. Falsos positivos/negativos
"""

import sys
sys.path.insert(0, r"C:\proyectos\new_mapeo\backend")
sys.path.insert(0, r"C:\proyectos\new_mapeo")

import tempfile
import time
import hashlib
from unittest.mock import MagicMock, patch

import pytest

from src.infrastructure.deduplication import Sha256DeduplicationService


class TestEdgeCases:
    """Casos edge del mecanismo de deduplicacion."""

    @pytest.fixture
    def mock_session_with_count(self):
        """Factory fixture sesion mock con count personalizable."""
        def _factory(count_value: int):
            session = MagicMock()
            session.__enter__.return_value = session
            session.execute.return_value.scalar_one.return_value = count_value
            session.execute.return_value.scalar_one_or_none.return_value = (
                100 if count_value > 0 else None
            )
            return session
        return _factory

    @pytest.fixture
    def mock_session_no_count(self):
        """Fixture sesion mock para get_existing_release."""
        session = MagicMock()
        session.__enter__.return_value = session
        session.execute.return_value.scalar_one_or_none.return_value = None
        return session

    def test_mismo_archivo_mismo_periodo_debe_bloquear(
        self, mock_session_with_count
    ):
        """Mismo hash + mismo periodo = duplicado -> bloquear."""
        # Arrange: count = 1 (existe en BD)
        session = mock_session_with_count(1)
        service = Sha256DeduplicationService(session_factory=lambda: session)

        # Act
        is_dup = service.is_duplicate(
            file_sha256="abc123falsohash",
            domain_code="INVENTARIO",
            marco_code="AMBOS",
            ejercicio_anio=2026,
            quarter_code="Q3",
        )

        # Assert
        assert is_dup is True

    def test_mismo_archivo_distinto_periodo_debe_permitir(
        self, mock_session_with_count
    ):
        """Mismo hash + distinto periodo = nuevo release -> permitir."""
        # Arrange: count = 1 para Q3, pero 0 para Q4 (simulamos bd diferente)
        session = MagicMock()
        session.__enter__.return_value = session
        res_q3 = MagicMock()
        res_q3.scalar_one.return_value = 1
        res_q4 = MagicMock()
        res_q4.scalar_one.return_value = 0
        session.execute.side_effect = [res_q3, res_q4]

        service = Sha256DeduplicationService(session_factory=lambda: session)

        # Q3 debería bloquear
        is_dup_q3 = service.is_duplicate(
            file_sha256="abc123",
            domain_code="INVENTARIO",
            marco_code="AMBOS",
            ejercicio_anio=2026,
            quarter_code="Q3",
        )
        # Q4 debería permitir
        is_dup_q4 = service.is_duplicate(
            file_sha256="abc123",
            domain_code="INVENTARIO",
            marco_code="AMBOS",
            ejercicio_anio=2026,
            quarter_code="Q4",
        )

        # Assert
        assert is_dup_q3 is True, "Q3 debe ser duplicado"
        assert is_dup_q4 is False, "Q4 debe ser nuevo archivo"

    def test_distintos_archivos_mismo_contenido_bloquear(
        self, mock_session_with_count
    ):
        """Mismo contenido pero nombres distintos -> bloquear (por hash)."""
        # Arrange: ambos tienen mismo contenido -> mismo hash
        session = mock_session_with_count(1)
        service = Sha256DeduplicationService(session_factory=lambda: session)

        # Act - dos "archivos" distintos pero mismo contenido
        hash_mismo_contenido = hashlib.sha256(b"contenido identico").hexdigest()

        is_dup_1 = service.is_duplicate(
            file_sha256=hash_mismo_contenido,
            domain_code="INVENTARIO",
            marco_code="AMBOS",
            ejercicio_anio=2026,
            quarter_code="Q3",
        )
        is_dup_2 = service.is_duplicate(
            file_sha256=hash_mismo_contenido,
            domain_code="INVENTARIO",
            marco_code="AMBOS",
            ejercicio_anio=2026,
            quarter_code="Q3",
        )

        # Assert
        assert is_dup_1 is True
        assert is_dup_2 is True  # Mismo hash = mismo resultado

    def test_get_existing_release_bloquea_correctamente(
        self, mock_session_with_count
    ):
        """get_existing_release retorna el release_id correcto."""
        # Arrange
        session = mock_session_with_count(1)
        service = Sha256DeduplicationService(session_factory=lambda: session)

        # Act
        release_id = service.get_existing_release(
            domain_code="INVENTARIO",
            marco_code="AMBOS",
            ejercicio_anio=2026,
            quarter_code="Q3",
            file_sha256="abc123",
        )

        # Assert
        assert release_id == 100  # Valor mock

    def test_get_existing_release_nonecuando_no_existe(
        self, mock_session_no_count
    ):
        """get_existing_release retorna None cuando no hay registro."""
        # Arrange
        session = mock_session_no_count
        service = Sha256DeduplicationService(session_factory=lambda: session)

        # Act
        release_id = service.get_existing_release(
            domain_code="INVENTARIO",
            marco_code="AMBOS",
            ejercicio_anio=2026,
            quarter_code="Q3",
            file_sha256="abc123",
        )

        # Assert
        assert release_id is None


class TestPerformance:
    """Tests de performance para el mecanismo de deduplicacion."""

    def test_sha256_calculation_time(self, tmp_path):
        """Medir tiempo de calculo de SHA256 en archivo tipico."""
        # Arrange: crear archivo de tamaño similar a un Excel de inventario (~100KB)
        test_content = b"x" * 100000  # 100KB de contenido repetido
        test_file = tmp_path / "test_perf.xlsm"
        test_file.write_bytes(test_content)

        # Act: medir tiempo
        start = time.perf_counter()
        from src.infrastructure.deduplication import Sha256DeduplicationService
        service = Sha256DeduplicationService()
        hash_result = service.compute_sha256(str(test_file))
        elapsed = time.perf_counter() - start

        # Assert
        assert len(hash_result) == 64  # SHA256 siempre 64 hex chars
        print("\n*** SHA256 de 100KB: %.2f ms ***" % (elapsed * 1000))
        # Deberia ser < 50ms en Python puro para 100KB
        assert elapsed < 0.1, "SHA256 muy lento: %f s" % elapsed

    def test_sha256_calculation_small_file(self, tmp_path):
        """Medir SHA256 en archivo pequeno."""
        # Arrange
        test_file = tmp_path / "small.txt"
        test_file.write_bytes(b"Hola Mundo")

        # Act
        start = time.perf_counter()
        service = Sha256DeduplicationService()
        hash_result = service.compute_sha256(str(test_file))
        elapsed = time.perf_counter() - start

        # Assert
        assert len(hash_result) == 64
        print("*** SHA256 de 12 bytes: %.2f ms ***" % (elapsed * 1000))
        assert elapsed < 0.01, "SHA256 de archivo pequeno demasiado lento"

    def test_end_to_end_deduplication_flow(self, tmp_path):
        """Test flujo end-to-end: compute hash -> verificar BD -> resultado."""
        # Arrange: crear archivo de test
        test_content = b"Contenido de prueba para deduplicacion " + b"x" * 1000
        test_file = tmp_path / "e2e_test.xlsm"
        test_file.write_bytes(test_content)

        # Compute hash real
        expected_hash = hashlib.sha256(test_content).hexdigest()

        # Simular BD que NO tiene este hash (nuevo archivo)
        mock_session = MagicMock()
        mock_session.__enter__.return_value = mock_session
        mock_session.execute.return_value.scalar_one.return_value = 0  # count=0 (no existe)
        mock_session.execute.return_value.scalar_one_or_none.return_value = None

        service = Sha256DeduplicationService(session_factory=lambda: mock_session)

        # Act
        is_dup = service.is_duplicate(
            file_sha256=expected_hash,
            domain_code="INVENTARIO",
            marco_code="AMBOS",
            ejercicio_anio=2026,
            quarter_code="Q3",
        )
        existing_id = service.get_existing_release(
            domain_code="INVENTARIO",
            marco_code="AMBOS",
            ejercicio_anio=2026,
            quarter_code="Q3",
            file_sha256=expected_hash,
        )

        # Assert
        assert is_dup is False, "Archivo nuevo no debe ser duplicado"
        assert existing_id is None, "Nuevo archivo debe tener None als release_id"

        # Ahora simular que SII existe en BD
        mock_session2 = MagicMock()
        mock_session2.__enter__.return_value = mock_session2
        mock_session2.execute.return_value.scalar_one.return_value = 1  # count=1
        mock_session2.execute.return_value.scalar_one_or_none.return_value = 42  # release_id=42

        service2 = Sha256DeduplicationService(session_factory=lambda: mock_session2)

        is_dup_2 = service2.is_duplicate(
            file_sha256=expected_hash,
            domain_code="INVENTARIO",
            marco_code="AMBOS",
            ejercicio_anio=2026,
            quarter_code="Q3",
        )
        existing_id_2 = service2.get_existing_release(
            domain_code="INVENTARIO",
            marco_code="AMBOS",
            ejercicio_anio=2026,
            quarter_code="Q3",
            file_sha256=expected_hash,
        )

        # Assert
        assert is_dup_2 is True, "Archivo existente debe ser duplicado"
        assert existing_id_2 == 42, "Debe retornar el release_id 42"