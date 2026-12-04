from io import BytesIO

import pandas as pd
import plotly.graph_objects as go
from openpyxl import load_workbook

from src.utils.export_helpers import dataframe_to_excel_bytes
from src.visualization.pa_dashboard import _dim_non_pa_traces, _pa_legend_counts


def test_pa_legend_counts_unique_wells_and_omits_ups() -> None:
    pa_unique = pd.DataFrame(
        {
            "__dbu_key__": ["D1", "D1", "D2"],
            "Fluido": ["Oil", "Oil", "Gas"],
            "Categoría": ["PRO", "PRO", "UPS"],
            "Es UPS": [False, False, True],
        }
    )

    counts = _pa_legend_counts(pa_unique)

    assert counts["Oil"]["PRO"] == 1
    assert counts["Oil"]["Oil | PRO"] == 1
    assert counts["Gas"] == {}


def test_dim_non_pa_traces_preserves_exempt_traces_and_existing_lower_opacity() -> None:
    figure = go.Figure()
    figure.add_scatter(name="Pozo DBU")
    figure.add_scatter(name="KMZ boundary", opacity=0.9)
    figure.add_scatter(name="Other low opacity", opacity=0.1)

    result = _dim_non_pa_traces(figure, opacity=0.18)

    assert result is figure
    assert figure.data[0].opacity == 0.18
    assert figure.data[1].opacity == 0.9
    assert figure.data[2].opacity == 0.1


def test_dataframe_excel_export_truncates_sheet_name_to_excel_limit() -> None:
    sheet_name = "PA dashboard details beyond thirty-one"
    payload = dataframe_to_excel_bytes(
        pd.DataFrame({"Pozo": ["D1"]}),
        sheet_name=sheet_name,
    )
    workbook = load_workbook(BytesIO(payload), read_only=True)

    assert workbook.sheetnames == [sheet_name[:31]]
    assert list(workbook.active.values) == [("Pozo",), ("D1",)]
