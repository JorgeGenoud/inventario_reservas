from streamlit.testing.v1 import AppTest


FLUID_KPIS_APP = """
import pandas as pd
import streamlit as st

from src.ui.sections.resrec_volumes import render_resrec_fluid_kpis

dataframe = pd.DataFrame(
    {
        "Fluido": [
            "Gas Libre",
            "Gas Libre",
            "Condensado",
            "Gasolina",
            "NGL",
        ],
        "BOE Gross": [2.0, 1.25, 0.005, 0.004, 0.004],
        "BOE Net": [0.002, 0.003, 0.0049, 0.01, 0.005],
        "Operador": ["Operador A", "Operador B", "Operador A", "Operador A", "Operador A"],
        "Participación": [0.5, 0.5, 0.5, 0.5, 0.5],
    }
)


def order_products(products):
    product_order = [
        "Condensado",
        "Gas Libre",
        "Gasolina",
        "NGL",
        "Oil",
        "Gas",
        "Líquido",
        "Liquido",
        "G",
    ]
    order = {product: index for index, product in enumerate(product_order)}
    return sorted(products, key=lambda product: (order.get(product, 9999), product))


def infer_operator(source):
    values = source["Operador"].dropna().astype(str).str.strip().unique().tolist()
    return values[0] if len(values) == 1 else "Múltiples"


def infer_participacion(source):
    values = source["Participación"].dropna().astype(float).unique().tolist()
    if len(values) != 1:
        return "Múltiples"
    return f"{values[0]:.1%}"


def unit_for_product(volume_label, product):
    if "BOE" in volume_label.upper():
        return "KBOE"
    is_gas = "GAS" in product.upper() and "GASOLINA" not in product.upper()
    return "Mm3" if is_gas else "Km3"


def render_kpi_row(kpis, columns=None):
    st.session_state.setdefault("rendered_kpis", []).append((kpis, columns))


dependencies = {
    "order_products": order_products,
    "infer_operator": infer_operator,
    "infer_participacion": infer_participacion,
    "unit_for_product": unit_for_product,
    "render_kpi_row": render_kpi_row,
}

render_resrec_fluid_kpis(
    dataframe,
    "BOE Gross",
    "Volumen Métrico Gross",
    "GROSS",
    **dependencies,
)
render_resrec_fluid_kpis(
    dataframe,
    "BOE Net",
    "Volumen BOE Net",
    "NET",
    **dependencies,
)
"""

VOLUME_CHARTS_APP = """
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.ui.sections.resrec_volumes import render_resrec_volume_charts

grouped = pd.DataFrame(
    {
        "__adr__": ["Área A", "Área A", "Área A"],
        "__resrec__": ["Res", "Rec", "Res"],
        "__cat__": ["Probadas", "Probables", "Probadas"],
        "__product__": ["Gas Libre", "Gas Libre", "Condensado"],
        "__volume__": [1.0, 0.5, 0.25],
    }
)


def order_products(products):
    order = {"Condensado": 0, "Gas Libre": 1}
    return sorted(products, key=lambda product: order.get(product, 9999))


def build_stacked_bar(dataframe, volume_label, chart_title):
    st.session_state["stacked_context"] = (volume_label, chart_title)
    return go.Figure(go.Bar(x=["Probadas"], y=[1.0]))


def build_waterfall(dataframe, volume_label, product, chart_title):
    st.session_state["waterfall_context"] = (
        volume_label,
        product,
        chart_title,
    )
    return go.Figure(go.Bar(x=["Res", "Rec"], y=[1.0, 0.5]))


render_resrec_volume_charts(
    grouped,
    "Volumen Métrico Gross",
    "Volumenes GROSS",
    order_products=order_products,
    build_stacked_bar=build_stacked_bar,
    build_waterfall=build_waterfall,
)
"""

EMPTY_VOLUME_CHARTS_APP = """
import pandas as pd
import streamlit as st

from src.ui.sections.resrec_volumes import render_resrec_volume_charts


def unused_builder(*args):
    st.session_state["builder_called"] = True
    return None


render_resrec_volume_charts(
    pd.DataFrame(),
    "Volumen Métrico Gross",
    "Volumenes GROSS",
    order_products=list,
    build_stacked_bar=unused_builder,
    build_waterfall=unused_builder,
)
"""

EMPTY_FLUID_KPIS_APP = """
import pandas as pd
import streamlit as st

from src.ui.sections.resrec_volumes import render_resrec_fluid_kpis


def no_products(products):
    return products


def infer_value(dataframe):
    return None


def unit_for_product(volume_label, product):
    return ""


def render_kpi_row(kpis, columns=None):
    st.session_state["rendered_kpis"] = kpis


dependencies = {
    "order_products": no_products,
    "infer_operator": infer_value,
    "infer_participacion": infer_value,
    "unit_for_product": unit_for_product,
    "render_kpi_row": render_kpi_row,
}

render_resrec_fluid_kpis(pd.DataFrame(), "BOE Gross", "Gross", "GROSS", **dependencies)
render_resrec_fluid_kpis(
    pd.DataFrame({"Fluido": ["Oil"]}),
    "BOE Gross",
    "Gross",
    "GROSS",
    **dependencies,
)
render_resrec_fluid_kpis(
    pd.DataFrame({"BOE Gross": [1.0]}),
    "BOE Gross",
    "Gross",
    "GROSS",
    **dependencies,
)
"""


CONTEXT_HEADER_APP = """
import pandas as pd
import streamlit as st

from src.ui.sections.resrec_volumes import render_resrec_context_header

filtered_df = pd.DataFrame(
    {
        "AdR": ["AdR inferida", "AdR inferida"],
        "Area": ["Área inferida", "Área inferida"],
    }
)
resrec_df = pd.DataFrame({"placeholder": [1]})


def infer_unique_text(dataframe, column):
    values = dataframe[column].dropna().astype(str).str.strip().unique().tolist()
    return values[0] if len(values) == 1 else None


def format_unique_date(dataframe, column, empty_value="N/D"):
    return "31/12/2030"


def infer_operator(dataframe):
    return "Operador 1"


def infer_participacion(dataframe):
    return "50.0%"


def render_context_subtitles(line_1, line_2, line_3):
    st.session_state["rendered_context"] = (line_1, line_2, line_3)


render_resrec_context_header(
    filtered_df,
    resrec_df,
    adr_selection=st.session_state.get("adr_sel", []),
    areas_selection=st.session_state.get("areas_sel", []),
    infer_unique_text=infer_unique_text,
    format_unique_date=format_unique_date,
    infer_operator=infer_operator,
    infer_participacion=infer_participacion,
    render_context_subtitles=render_context_subtitles,
)
"""

EMPTY_SOURCE_APP = """
import pandas as pd
from src.ui.sections.resrec_volumes import render_resrec_source_file

render_resrec_source_file(pd.DataFrame())
"""

MISSING_SOURCE_COLUMN_APP = """
import pandas as pd
from src.ui.sections.resrec_volumes import render_resrec_source_file

render_resrec_source_file(pd.DataFrame({"Archivo": ["source.xlsx"]}))
"""

SOURCE_FILES_APP = """
import pandas as pd
from src.ui.sections.resrec_volumes import render_resrec_source_file

render_resrec_source_file(
    pd.DataFrame(
        {
            "Archivo_Origen_RESREC": [
                "z.xlsx",
                "<script>alert(1)</script>.xlsx",
                "z.xlsx",
                "",
                None,
            ]
        }
    )
)
"""


def test_resrec_volume_charts_render_and_preserve_waterfall_selection() -> None:
    app = AppTest.from_string(VOLUME_CHARTS_APP).run(timeout=10)

    assert not app.exception
    assert len(app.get("plotly_chart")) == 2
    assert app.selectbox(
        key="resrec_waterfall_product_Volumenes GROSS"
    ).value == "Condensado"
    assert app.session_state["stacked_context"] == (
        "Volumen Métrico Gross",
        "Volumenes GROSS - Barras apiladas por fluido y categoría",
    )
    assert app.session_state["waterfall_context"] == (
        "Volumen Métrico Gross",
        "Condensado",
        "Volumenes GROSS - Waterfall Res a Rec - Condensado",
    )

    app.selectbox(
        key="resrec_waterfall_product_Volumenes GROSS"
    ).select("Gas Libre").run(timeout=10)

    assert not app.exception
    assert len(app.get("plotly_chart")) == 2
    assert app.session_state["waterfall_context"][1] == "Gas Libre"


def test_resrec_volume_charts_skip_empty_data() -> None:
    app = AppTest.from_string(EMPTY_VOLUME_CHARTS_APP).run(timeout=10)

    assert not app.exception
    assert not app.get("plotly_chart")
    assert "builder_called" not in app.session_state


def test_resrec_fluid_kpis_aggregate_gross_and_net_with_order_and_units() -> None:
    app = AppTest.from_string(FLUID_KPIS_APP).run()

    assert not app.exception
    assert app.session_state["rendered_kpis"] == [
        (
            [
                (
                    "Operador",
                    "Múltiples",
                    "Operador detectado en la base RES-REC filtrada. Si hay más de uno, se muestra 'Múltiples'.",
                ),
                (
                    "Participación",
                    "50.0%",
                    "Valor tomado de la columna Participacion de la base RES-REC filtrada.",
                ),
                (
                    "GROSS - Condensado [Km3]",
                    "0.01",
                    "Total GROSS para Condensado, usando Volumen Métrico Gross.",
                ),
                (
                    "GROSS - Gas Libre [Mm3]",
                    "3.25",
                    "Total GROSS para Gas Libre, usando Volumen Métrico Gross.",
                ),
            ],
            4,
        ),
        (
            [
                (
                    "Operador",
                    "Múltiples",
                    "Operador detectado en la base RES-REC filtrada. Si hay más de uno, se muestra 'Múltiples'.",
                ),
                (
                    "Participación",
                    "50.0%",
                    "Valor tomado de la columna Participacion de la base RES-REC filtrada.",
                ),
                (
                    "NET - Gas Libre [KBOE]",
                    "0.01",
                    "Total NET para Gas Libre, usando Volumen BOE Net.",
                ),
                (
                    "NET - Gasolina [KBOE]",
                    "0.01",
                    "Total NET para Gasolina, usando Volumen BOE Net.",
                ),
                (
                    "NET - NGL [KBOE]",
                    "0.01",
                    "Total NET para NGL, usando Volumen BOE Net.",
                ),
            ],
            4,
        ),
    ]


def test_resrec_fluid_kpis_skip_empty_input_or_missing_columns() -> None:
    app = AppTest.from_string(EMPTY_FLUID_KPIS_APP).run()

    assert not app.exception
    assert "rendered_kpis" not in app.session_state


def test_resrec_context_header_stays_hidden_without_a_unique_selection() -> None:
    app = AppTest.from_string(CONTEXT_HEADER_APP).run()

    assert not app.exception
    assert "rendered_context" not in app.session_state


def test_resrec_context_header_uses_selected_adr_and_inferred_area() -> None:
    app = AppTest.from_string(CONTEXT_HEADER_APP)
    app.session_state["adr_sel"] = ["AdR seleccionada"]
    app.run()

    assert not app.exception
    assert app.session_state["rendered_context"] == (
        [
            ("Área de Reserva (AdR):", "AdR seleccionada"),
            ("Fin de Concesión:", "31/12/2030"),
        ],
        [("Área:", "Área inferida")],
        [
            ("Operador:", "Operador 1"),
            ("Participación:", "50.0%"),
        ],
    )


def test_resrec_context_header_uses_selected_area_and_inferred_adr() -> None:
    app = AppTest.from_string(CONTEXT_HEADER_APP)
    app.session_state["areas_sel"] = ["Área seleccionada"]
    app.run()

    assert not app.exception
    assert app.session_state["rendered_context"] == (
        [
            ("Área de Reserva (AdR):", "AdR inferida"),
            ("Fin de Concesión:", "31/12/2030"),
        ],
        [("Área:", "Área seleccionada")],
        [
            ("Operador:", "Operador 1"),
            ("Participación:", "50.0%"),
        ],
    )


def test_resrec_source_file_displays_na_for_empty_dataframe() -> None:
    app = AppTest.from_string(EMPTY_SOURCE_APP).run()

    assert not app.exception
    assert len(app.markdown) == 1
    assert "N/D" in app.markdown[0].value


def test_resrec_source_file_displays_na_when_column_is_missing() -> None:
    app = AppTest.from_string(MISSING_SOURCE_COLUMN_APP).run()

    assert not app.exception
    assert len(app.markdown) == 1
    assert "N/D" in app.markdown[0].value


def test_resrec_source_file_sorts_deduplicates_and_escapes_names() -> None:
    app = AppTest.from_string(SOURCE_FILES_APP).run()

    assert not app.exception
    rendered_html = app.markdown[0].value
    assert "&lt;script&gt;alert(1)&lt;/script&gt;.xlsx, z.xlsx" in rendered_html
    assert "<script>" not in rendered_html
