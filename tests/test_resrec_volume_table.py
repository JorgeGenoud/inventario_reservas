import re

import pandas as pd
import pytest

from src.ui.sections.resrec_volume_table import (
    build_resrec_volume_summary_html,
)


@pytest.fixture
def grouped_resrec() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "__adr__": "Área <Norte>",
                "__resrec__": "Rec",
                "__cat__": "Probables",
                "__product__": "Gas Libre",
                "__volume__": 5.0,
            },
            {
                "__adr__": "Área <Norte>",
                "__resrec__": "Res",
                "__cat__": "Probadas <script>",
                "__product__": "Gas Libre",
                "__volume__": 10.0,
            },
            {
                "__adr__": "Área <Norte>",
                "__resrec__": "Res",
                "__cat__": "Probadas <script>",
                "__product__": "Condensado",
                "__volume__": 2.0,
            },
        ]
    )


def _order_products(products: list[str]) -> list[str]:
    order = {"Condensado": 0, "Gas Libre": 1}
    return sorted(products, key=lambda product: (order.get(product, 9999), product))


def _resrec_group_sort_token(value: str) -> tuple[int, str]:
    order = {"Res": 0, "Rec": 1}
    return order.get(value, 99), value


def _category_sort_token(value: str) -> tuple[int, str]:
    order = {"Probadas <script>": 0, "Probables": 1}
    return order.get(value, 9999), value


def _unit_for_product(volume_label: str, product: str) -> str:
    if "BOE" in volume_label.upper():
        return "KBOE"
    return "Mm3" if product == "Gas Libre" else "Km3"


def _format_volume(value: object) -> str:
    numeric_value = float(value)
    if abs(numeric_value) < 0.005:
        return "-"
    return f"{numeric_value:,.2f}"


def _build_table(
    grouped: pd.DataFrame | None,
    title: str,
    volume_label: str,
) -> tuple[str, int]:
    return build_resrec_volume_summary_html(
        grouped,
        title,
        volume_label,
        order_products=_order_products,
        resrec_group_sort_token=_resrec_group_sort_token,
        category_sort_token=_category_sort_token,
        unit_for_product=_unit_for_product,
        format_volume=_format_volume,
    )


def test_volume_table_escapes_labels_and_preserves_row_and_product_order(
    grouped_resrec: pd.DataFrame,
) -> None:
    table_html, height = _build_table(
        grouped_resrec,
        "Gross <script>",
        "Volumen Métrico Gross",
    )

    assert "Gross &lt;script&gt;" in table_html
    assert "Área &lt;Norte&gt;" in table_html
    assert "Probadas &lt;script&gt;" in table_html
    assert "<script>" not in table_html
    assert table_html.index("Condensado [Km3]") < table_html.index("Gas Libre [Mm3]")
    assert table_html.index("▢ Res") < table_html.index("▢ Rec")
    assert "Total general [KBOE]" not in table_html
    assert "10.00" in table_html
    assert "5.00" in table_html
    assert height == 220


def test_volume_table_adds_boe_total_column_and_grand_total(
    grouped_resrec: pd.DataFrame,
) -> None:
    table_html, _height = _build_table(
        grouped_resrec,
        "Net summary",
        "Volumen BOE Net",
    )

    assert "Total general [KBOE]" in table_html
    assert re.search(
        r'<td class="grand-final">\s*17\.00\s*</td>',
        table_html,
    )
    assert "Gas Libre [KBOE]" in table_html
    assert "Condensado [KBOE]" in table_html


@pytest.mark.parametrize(
    ("grouped", "expected_html"),
    [
        pytest.param(
            None,
            "<p>Sin datos para mostrar.</p>",
            id="none-input",
        ),
        pytest.param(
            pd.DataFrame(),
            "<p>Sin datos para mostrar.</p>",
            id="empty-dataframe",
        ),
        pytest.param(
            pd.DataFrame(
                [
                    {
                        "__adr__": "Área A",
                        "__resrec__": "Res",
                        "__cat__": "Probadas",
                        "__product__": None,
                        "__volume__": 1.0,
                    }
                ]
            ),
            "<p>Sin productos para mostrar.</p>",
            id="missing-product-values",
        ),
    ],
)
def test_volume_table_returns_empty_state(
    grouped: pd.DataFrame | None,
    expected_html: str,
) -> None:
    table_html, height = _build_table(
        grouped,
        "Resumen",
        "Volumen Métrico Gross",
    )

    assert table_html == expected_html
    assert height == 90
