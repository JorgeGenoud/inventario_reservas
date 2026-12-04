"""Tests unitarios para PromoteInventoryUseCase."""

from unittest.mock import MagicMock, patch

import pytest

from src.application.use_cases.promote_inventory import PromoteInventoryUseCase
from src.domain.entities import PromotionPlan


class TestPromoteInventoryUseCase:
    """Tests para PromoteInventoryUseCase."""

    @pytest.fixture
    def use_case(self):
        """Fixture para crear el caso de uso."""
        return PromoteInventoryUseCase()

    def test_build_plan_1_to_1_mapping_valid(self, use_case):
        """Test build plan con mapping 1:1 válido."""
        # Arrange
        mapping = {
            "historical_2023_1.xlsx": "actual_2023_1.xlsx",
            "historical_2023_2.xlsx": "actual_2023_2.xlsx",
        }
        keep = ["actual_2023_1.xlsx"]

        # Act
        plan = use_case.build_plan(
            source_id="test_2023",
            mapping=mapping,
            keep=keep,
        )

        # Assert
        assert plan.is_valid == True
        assert len(plan.conflicts) == 0
        assert plan.source_id == "test_2023"

    def test_build_plan_duplicate_names_invalid(self, use_case):
        """Test build plan con nombres repetidos case-insensitive."""
        # Arrange
        mapping = {
            "hist_1.xlsx": "actual_1.xlsx",
            "hist_2.xlsx": "actual_1.xlsx",  # Mismo nombre que arriba!
        }
        keep = []

        # Act
        plan = use_case.build_plan(
            source_id="test_2023",
            mapping=mapping,
            keep=keep,
        )

        # Assert
        assert plan.is_valid == False
        assert len(plan.conflicts) > 0
        assert any("repetido" in c for c in plan.conflicts)

    def test_build_plan_each_actual_replaced_once(self, use_case):
        """Test build plan validando que cada actual se reemplaza una sola vez."""
        # Arrange
        mapping = {
            "hist_1.xlsx": "actual_1.xlsx",
            "hist_2.xlsx": "actual_1.xlsx",  # actual_1 reemplazado 2 veces
            "hist_3.xlsx": "actual_1.xlsx",  # actual_1 reemplazado 3 veces
        }
        keep = []

        # Act
        plan = use_case.build_plan(
            source_id="test_2023",
            mapping=mapping,
            keep=keep,
        )

        # Assert
        assert plan.is_valid == False
        assert any("una sola vez" in c for c in plan.conflicts)

    def test_build_plan_valid_no_conflicts(self, use_case):
        """Test build plan sin conflictos."""
        # Arrange
        mapping = {
            "hist_1.xlsx": "actual_A.xlsx",
            "hist_2.xlsx": "actual_B.xlsx",
        }
        keep = ["actual_A.xlsx", "actual_B.xlsx"]

        # Act
        plan = use_case.build_plan(
            source_id="test_2023",
            mapping=mapping,
            keep=keep,
        )

        # Assert
        assert plan.is_valid == True
        assert len(plan.conflicts) == 0
        assert plan.source_id == "test_2023"

    def test_execute_success(self, use_case, mocker):
        """Test execute promoción exitosa."""
        # Arrange
        plan = PromotionPlan(
            source_id="test_2023",
            mapping={
                "historical_2023_1.xlsx": "actual_2023_1.xlsx",
            },
            keep=[],
            conflicts=[],
            is_valid=True,
            expected_hashes="abc123def456",
        )

        # Mockear _calculate_post_hashes para que retorne el hash esperado
        mocker.patch.object(use_case, "_calculate_post_hashes", return_value="abc123def456")

        # Act
        result = use_case.execute(plan)

        # Assert
        assert result["status"] == "success"
        assert result["promoted"] == 1
        assert result["new_hash"] == "abc123def456"

    def test_execute_sha256_mismatch(self, use_case, mocker):
        """Test execute cuando el SHA-256 no coincide."""
        # Arrange
        plan = PromotionPlan(
            source_id="test_2023",
            mapping={},
            keep=[],
            conflicts=[],
            is_valid=True,
            expected_hashes="diferente_hash",
        )

        # Mockear _calculate_post_hashes para que retorne hash diferente
        mocker.patch.object(use_case, "_calculate_post_hashes", return_value="hash_diferente")

        # Act & Assert
        from src.application.use_cases.promote_inventory import PromotionError
        try:
            use_case.execute(plan)
            assert False, "Debería haber lanzado excepcion"
        except PromotionError as e:
            assert "SHA-256" in str(e).lower() or "no coincide" in str(e).lower()