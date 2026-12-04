"""Tests unitarios para LoadInventoryUseCase."""

from unittest.mock import MagicMock

import pytest

from src.application.use_cases.load_inventory import LoadInventoryUseCase
from src.domain.exceptions import InventoryUploadValidationError
from src.domain.value_objects import FilterConfig


class TestLoadInventoryUseCase:
    """Tests para LoadInventoryUseCase."""

    @pytest.fixture
    def use_case(self):
        """Fixture para crear el caso de uso con mocks."""
        mock_repo = MagicMock()
        mock_validator = MagicMock()
        mock_validator.validate.return_value = MagicMock(
            valid=True,
            missing_columns=[],
            fingerprint="abc123",
        )
        return LoadInventoryUseCase(repository=mock_repo, validator=mock_validator)

    def test_load_success(self, use_case):
        """Test carga exitosa."""
        # Arrange - mock the InventoryRecord.from_excel
        from src.domain.entities import InventoryRecord
        original_from_excel = InventoryRecord.from_excel

        def mock_from_excel(cls, source_path, filters):
            record = MagicMock()
            record.rows = [{"data": "test"}]  # 1 row
            record.source_id = "test_source"
            return record

        InventoryRecord.from_excel = classmethod(mock_from_excel)

        try:
            # Act
            result = use_case.execute("path/to/file.xlsx", FilterConfig())

            # Assert
            assert result["status"] == "success"
            assert result["records"] == 1
            assert result["fingerprint"] == "abc123"
            assert result["source_id"] == "test_source"
        finally:
            InventoryRecord.from_excel = original_from_excel

    def test_load_invalid_format(self, use_case):
        """Test carga con formato inválido."""
        # Arrange
        mock_validator = MagicMock()
        mock_validator.validate.return_value = MagicMock(
            valid=False,
            missing_columns=["Pozo DBU", "Coord_E-O_Boca"],
            fingerprint="",
        )

        use_case_invalid = LoadInventoryUseCase(
            repository=MagicMock(),
            validator=mock_validator,
        )

        # Act & Assert
        try:
            use_case_invalid.execute("path/to/file.xlsx", FilterConfig())
            assert False, "Debería haber lanzado excepcion"
        except InventoryUploadValidationError as e:
            assert any(col in str(e) for col in ["Pozo DBU", "Coord_E-O_Boca"])