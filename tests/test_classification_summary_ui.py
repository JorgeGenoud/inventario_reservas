from streamlit.testing.v1 import AppTest


SUMMARY_APP_SCRIPT = """
import pandas as pd
import streamlit as st

from src.ui.sections.classification_summary import render_classification_summary


def render_section_title(icon, title, subtitle=None):
    st.subheader(title)


def render_subsection_title(icon, title, subtitle=None):
    st.markdown(f"**{title}**")


def render_kpi_row(kpis, columns=None):
    st.caption(", ".join(label for label, *_ in kpis))


source_df = pd.DataFrame(
    {
        "CatRes_Nueva": ["CDEP", "CDNP", "CND", "PRO", "POS", "UPS"],
        "CatRes_PRMS_Nueva": ["C1-P", "C2-P", "C3-P", "U1", "C1-SD", "UPS"],
        "Fluido Principal": ["Oil", "Oil", "Gas", "Oil", "Gas", "Oil"],
        "Pozo DBU": ["W-1", "W-2", "W-3", "W-4", "W-5", "W-6"],
    }
)

render_classification_summary(
    source_df,
    st.session_state.get("classification_mode", "SEC"),
    "NUEVA",
    render_section_title=render_section_title,
    render_subsection_title=render_subsection_title,
    render_kpi_row=render_kpi_row,
)
"""


def _run_summary_app(classification_mode: str) -> AppTest:
    app = AppTest.from_string(SUMMARY_APP_SCRIPT)
    app.session_state["classification_mode"] = classification_mode
    return app.run()


def test_sec_summary_renders_controls_and_chart_outputs() -> None:
    app = _run_summary_app("SEC")

    assert not app.exception
    assert [element.value for element in app.subheader] == [
        "Resumen SEC de pozos por clasificación"
    ]
    assert app.checkbox(key="summary_include_proved_developed_SEC_NUEVA").value
    assert not app.checkbox(key="summary_open_proved_SEC_NUEVA").value
    assert len(app.get("plotly_chart")) >= 3

    app.checkbox(key="summary_open_proved_SEC_NUEVA").check().run()

    assert not app.exception
    assert app.checkbox(key="summary_open_proved_SEC_NUEVA").value


def test_prms_summary_renders_resource_sections() -> None:
    app = _run_summary_app("PRMS")
    rendered_markdown = [element.value for element in app.markdown]

    assert not app.exception
    assert any("Recursos contingentes" in value for value in rendered_markdown)
    assert any("Recursos prospectivos" in value for value in rendered_markdown)
    assert any("Fuera de proyecto" in value for value in rendered_markdown)
