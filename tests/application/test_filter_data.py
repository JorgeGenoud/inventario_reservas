"""Tests unitarios para FilterDataUseCase."""

import pytest
from unittest.mock import MagicMock

from src.application.use_cases.filter_data import FilterDataUseCase
from src.domain.value_objects.filter_config import FilterConfig


class TestFilterDataUseCase:
    """Tests para FilterDataUseCase."""

    @pytest.fixture
    def use_case(self):
        """Fixture para crear el caso de uso."""
        return FilterDataUseCase()

    def _make_record(self, **kwargs):
        """Helper para crear mock records con todos los atributos necesarios."""
        defaults = {
            "umr_id": "",
            "year": 0,
            "quarter": 0,
            "has_changes": False,
            "fluid": "petroleo",
            "pozu_db": "",
            "categoria": "",
            "descripcion": "",
            "framework": "",
            "vol_type": "",
            "unit": "",
            "horizon": "",
            "poti_scenario": "",
            "poti_units": "",
            "category_type": "",
            "is_active": True,
            "is_expired": False,
            "is_archived": False,
        }
        defaults.update(kwargs)
        return type("Record", (), defaults)()

    def test_filter_by_umr_id(self, use_case):
        """Test filtrar por UMR ID."""
        # Arrange
        filters = FilterConfig(umr_id_filter="UMR-001")

        # Arrange: records mock
        mock_records = [
            self._make_record(umr_id="UMR-001", year=2023),
            self._make_record(umr_id="UMR-002", year=2022),
        ]

        # Act
        result = use_case.execute(mock_records, filters)

        # Assert
        assert len(result) == 1
        assert result[0].umr_id == "UMR-001"

    def test_filter_by_year(self, use_case):
        """Test filtrar por año."""
        # Arrange
        filters = FilterConfig(year_filter=[2023])

        # Arrange: records mock
        mock_records = [
            self._make_record(umr_id="UMR-001", year=2023),
            self._make_record(umr_id="UMR-002", year=2022),
        ]

        # Act
        result = use_case.execute(mock_records, filters)

        # Assert
        assert len(result) == 1
        assert result[0].year == 2023

    def test_filter_show_only_changes(self, use_case):
        """Test filtrar mostrando solo cambios."""
        # Arrange
        filters = FilterConfig(show_only_changes=True)

        # Arrange: records mock
        mock_records = [
            self._make_record(has_changes=True, umr_id="UMR-001"),
            self._make_record(has_changes=False, umr_id="UMR-002"),
        ]

        # Act
        result = use_case.execute(mock_records, filters)

        # Assert
        assert len(result) == 1
        assert result[0].has_changes == True

    def test_filter_global_search(self, use_case):
        """Test filtrar por búsqueda global."""
        # Arrange
        filters = FilterConfig(global_search="poz")

        # Arrange: records mock
        mock_records = [
            self._make_record(umr_id="UMR-001", descripcion="Pozo Pozos"),
            self._make_record(umr_id="UMR-002", descripcion="Pozo Test"),
        ]

        # Act
        result = use_case.execute(mock_records, filters)

        # Assert
        assert len(result) >= 1  # Should contain the record with "poz" in description