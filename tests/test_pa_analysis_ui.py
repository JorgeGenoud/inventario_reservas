from pathlib import Path

from streamlit.testing.v1 import AppTest


def _pa_app_script(data_dir: Path) -> str:
    return f"""
import pandas as pd
import streamlit as st
from pathlib import Path

from src.pa.analysis import build_pa_universe as prepare_pa_universe
from src.ui.sections.pa_analysis import render_pa_inline_section

data_dir = Path({str(data_dir)!r})
pa_rows = pd.DataFrame(
    {{
        "__pa_dbu__": ["D1", "D2", ""],
        "POZO PA": ["Well 1", "Well 2", "Unmatched well"],
        "FECHA_PEM_PA": pd.to_datetime(
            ["2025-01-15", "2026-06-01", "2026-08-01"]
        ),
        "Año PEM": [2025, 2026, 2026],
        "Días a PEM": [10, 100, 20],
        "Estado cruce": ["UMR ID + Pozo DBU", "Pozo DBU", "No encontrado"],
        "INV_Pozo DBU": ["D1", "D2", pd.NA],
        "INV_UMR ID": ["UMR1", "UMR2", pd.NA],
        "INV_AdR": ["AdR1", "AdR2", pd.NA],
        "INV_Area": ["Area A", "Area B", pd.NA],
        "INV_Pad": ["P1", "P2", pd.NA],
        "INV_CatRes_Nueva": ["PRO", "UPS", ""],
        "INV_CatRes_PRMS_Nueva": ["2P", "UPS", ""],
        "INV_Fluido Principal": ["Oil", "Gas", "Oil"],
        "INV_Nivel": ["N1", "N2", pd.NA],
    }}
)


def build_pa_universe(inventory_df, filtered_inventory_df, marco, years=None):
    st.session_state["pa_builder_years"] = years
    return prepare_pa_universe(
        pa_rows,
        {{"loaded": True, "message": "OK", "rows": len(pa_rows)}},
        marco,
        years,
    )


def render_kpi_row(kpis, columns=None):
    st.caption(", ".join(label for label, *_ in kpis))


render_pa_inline_section(
    pd.DataFrame(),
    pd.DataFrame(),
    "SEC",
    data_dir=data_dir,
    build_pa_universe=build_pa_universe,
    render_kpi_row=render_kpi_row,
)
"""


def _create_pa_data_marker(data_dir: Path) -> None:
    pa_folder = data_dir / "05-PA"
    pa_folder.mkdir(parents=True)
    (pa_folder / "DATOS PA.xlsx").touch()


def test_pa_dashboard_stays_lazy_by_default(tmp_path: Path) -> None:
    _create_pa_data_marker(tmp_path)

    app = AppTest.from_string(_pa_app_script(tmp_path)).run(timeout=10)

    assert not app.exception
    assert app.toggle(key="calculate_pa_inline").value is False
    assert "pa_builder_years" not in app.session_state
    assert not app.get("plotly_chart")


def test_pa_dashboard_renders_and_keeps_map_controls_in_sync(
    tmp_path: Path,
) -> None:
    _create_pa_data_marker(tmp_path)
    app = AppTest.from_string(_pa_app_script(tmp_path))
    app.session_state["calculate_pa_inline"] = True
    app.run(timeout=10)

    assert not app.exception
    assert app.toggle(key="calculate_pa_inline").value
    assert app.multiselect(key="pa_inline_years").value == [2025, 2026]
    assert app.session_state["pa_builder_years"] == [2025, 2026]
    assert len(app.get("plotly_chart")) >= 2
    assert len(app.dataframe) >= 1

    app.multiselect(key="pa_inline_years").set_value([2026]).run(timeout=10)

    assert not app.exception
    assert app.session_state["pa_builder_years"] == [2026]

    app.toggle(key="show_pa_on_main_map").set_value(True).run(timeout=10)

    assert not app.exception
    assert app.session_state["show_pa_on_main_map"] is True
