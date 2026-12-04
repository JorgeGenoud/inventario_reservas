import pandas as pd
import pandas.testing as pdt

from src.filters.inventory_filters import apply_inventory_filters


def test_apply_inventory_filters_combines_criteria_without_mutating_input() -> None:
    inventory = pd.DataFrame(
        {
            "Area": ["A", "A", "B"],
            "Fluido Principal": ["Oil", "Gas", "Oil"],
            "Año": [2024, 2025, 2024],
            "Pozo DBU": ["W-1", "W-2", "W-3"],
        }
    )
    original = inventory.copy(deep=True)

    filtered = apply_inventory_filters(
        inventory,
        areas=["A"],
        fluidos=["Oil"],
        anios=["2024"],
    )

    assert filtered["Pozo DBU"].tolist() == ["W-1"]
    pdt.assert_frame_equal(inventory, original)


def test_apply_inventory_filters_returns_empty_input_unchanged() -> None:
    empty_inventory = pd.DataFrame(columns=["Pozo DBU", "Area"])

    filtered = apply_inventory_filters(empty_inventory, areas=["A"])

    assert filtered is empty_inventory
    assert filtered.empty
