import pandas as pd
from pandas.testing import assert_frame_equal

from src.qa_qc.well_categories import (
    build_category_labels_by_well,
    count_categories_by_well,
)


def test_category_summaries_keep_distinct_valid_values_and_sort_labels() -> None:
    base_consistency = pd.DataFrame(
        {
            "Pozo DBU": [
                "W-2",
                "W-1",
                "W-1",
                "W-1",
                "W-2",
                "W-3",
                "W-3",
                "W-3",
                "W-3",
            ],
            "Categoría Nueva": [
                "B",
                "z",
                "A",
                "A",
                "B",
                "",
                "nan",
                "None",
                "<NA>",
            ],
        }
    )

    valid_categories, categories_by_well = build_category_labels_by_well(
        base_consistency,
        "Categoría Nueva",
    )
    counts_by_well = count_categories_by_well(
        valid_categories,
        "Categoría Nueva",
    )

    assert valid_categories["Categoría Nueva"].tolist() == ["B", "z", "A", "A", "B"]
    assert_frame_equal(
        categories_by_well,
        pd.DataFrame(
            {
                "Pozo DBU": ["W-1", "W-2"],
                "Categorías detectadas": ["A, z", "B"],
            }
        ),
    )
    assert_frame_equal(
        counts_by_well,
        pd.DataFrame(
            {
                "Pozo DBU": ["W-1", "W-2"],
                "N Categorías Nueva": [2, 1],
            }
        ),
    )


def test_category_summaries_return_empty_tables_when_no_category_is_valid() -> None:
    base_consistency = pd.DataFrame(
        {
            "Pozo DBU": ["W-1", "W-1", "W-1", "W-1"],
            "Categoría Nueva": ["", "NAN", "NONE", "<NA>"],
        }
    )

    valid_categories, categories_by_well = build_category_labels_by_well(
        base_consistency,
        "Categoría Nueva",
    )
    counts_by_well = count_categories_by_well(
        valid_categories,
        "Categoría Nueva",
    )

    assert valid_categories.empty
    assert list(categories_by_well.columns) == [
        "Pozo DBU",
        "Categorías detectadas",
    ]
    assert categories_by_well.empty
    assert list(counts_by_well.columns) == [
        "Pozo DBU",
        "N Categorías Nueva",
    ]
    assert counts_by_well.empty
