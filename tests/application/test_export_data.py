"""Tests unitarios para ExportDataUseCase."""

import pytest
from unittest.mock import MagicMock

from src.application.use_cases.export_data import ExportDataUseCase
from src.domain.value_objects.export_format import ExportFormat


class TestExportDataUseCase:
    """Tests para ExportDataUseCase."""

    @pytest.fixture
    def use_case(self):
        """Fixture para crear el caso de uso."""
        # Crear adaptadores mock que retornan dicts esperados
        excel_adapter = MagicMock()
        excel_adapter.export.return_value = {
            "status": "success",
            "format": ExportFormat.datos,
            "filepath": "/tmp/test.xlsx",
            "size_bytes": 1024,
            "records_exported": 10,
        }

        txt_adapter = MagicMock()
        txt_adapter.export.return_value = {
            "status": "success",
            "format": ExportFormat.tabulado,
            "filepath": "/tmp/test.txt",
            "size_bytes": 512,
            "records_exported": 10,
        }

        return ExportDataUseCase(excel_adapter=excel_adapter, txt_adapter=txt_adapter)

    def test_export_excel_format(self, use_case):
        """Test exportación formato Excel."""
        # Arrange
        export_request = type(
            "obj",
            (object,),
            {
                "format": ExportFormat.datos,
                "source_id": "test_source",
                "filters": {},
                "scenario": "P50",
                "units": "métrico",
            },
        )()

        # Act
        result = use_case.execute(export_request)

        # Assert
        assert result["status"] == "success"
        assert result["format"] == ExportFormat.datos

    def test_export_txt_format(self, use_case):
        """Test exportación formato TXT."""
        # Arrange
        export_request = type(
            "obj",
            (object,),
            {
                "format": ExportFormat.tabulado,
                "source_id": "test_source",
                "filters": {},
            },
        )()

        # Act
        result = use_case.execute(export_request)

        # Assert
        assert result["status"] == "success"
        assert result["format"] == ExportFormat.tabulado

    def test_export_invalid_format(self, use_case):
        """Test exportación con formato no soportado."""
        # Arrange
        export_request = type(
            "obj",
            (object,),
            {
                "format": "formato_inexistente",
                "source_id": "test_source",
                "filters": {},
            },
        )()

        # Act & Assert
        try:
            use_case.execute(export_request)
            assert False, "Debería haber lanzado excepcion"
        except ValueError as e:
            assert "no soportado" in str(e).lower()