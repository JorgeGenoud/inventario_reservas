from streamlit.testing.v1 import AppTest


CATEGORY_BALANCE_APP_SCRIPT = """
import pandas as pd
import streamlit as st

from src.ui.sections.category_balance import render_category_balance_section


def render_kpi_row(kpis, columns=None):
    st.caption(", ".join(label for label, *_ in kpis))


filtered_df = pd.DataFrame(
    {
        "CatRes_Previa": ["CND", "CND", "PRO", "PRO"],
        "CatRes_Nueva": ["CND", "PRO", "CND", "PRO"],
        "Area": ["A", "A", "B", "B"],
        "AdR": ["R1", "R1", "R2", "R2"],
        "Nivel": ["N1", "N2", "N1", "N2"],
        "Pad": ["P1", "P2", "P3", "P4"],
        "Pozo DBU": ["W1", "W2", "W3", "W4"],
        "P Tipo": ["T1", "T2", "T3", "T4"],
        "Archivo_Origen": ["source.xlsx"] * 4,
    }
)

render_category_balance_section(
    filtered_df,
    "SEC",
    render_kpi_row=render_kpi_row,
)
"""


def test_category_balance_is_disabled_by_default() -> None:
    app = AppTest.from_string(CATEGORY_BALANCE_APP_SCRIPT).run()

    assert not app.exception
    assert not app.toggle(key="calculate_category_balance").value
    assert not app.get("plotly_chart")


def test_category_balance_renders_detail_when_enabled() -> None:
    app = AppTest.from_string(CATEGORY_BALANCE_APP_SCRIPT)
    app.session_state["calculate_category_balance"] = True
    app.run()

    assert not app.exception
    assert app.toggle(key="calculate_category_balance").value
    assert app.selectbox(key="category_balance_target").value == "CND"
    assert len(app.get("plotly_chart")) == 1
    assert len(app.dataframe) >= 1

    app.selectbox(key="category_balance_target").select("PRO").run()

    assert not app.exception
    assert app.selectbox(key="category_balance_target").value == "PRO"
