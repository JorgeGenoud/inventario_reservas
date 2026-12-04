import streamlit as st
from pathlib import Path
import pandas as pd
import plotly.graph_objects as go

# ==========================================================
# EQUIVALENCIAS NIVEL / LANDING
# ==========================================================
NIVEL_EQUIV_ROWS = [
    {"Nivel_Valido": "2DACOCINA", "Nivel": "2dacocina", "Nivel_Orden": 1},
    {"Nivel_Valido": "BERRIAS", "Nivel": "Berrias", "Nivel_Orden": 2},
    {"Nivel_Valido": "BERR INF", "Nivel": "Berr Inf", "Nivel_Orden": 3},
    {"Nivel_Valido": "BERR SUP", "Nivel": "Berrias sup", "Nivel_Orden": 4},
    {"Nivel_Valido": "OSUP3", "Nivel": "OSup3", "Nivel_Orden": 5},
    {"Nivel_Valido": "OSUP2", "Nivel": "OSup2", "Nivel_Orden": 6},
    {"Nivel_Valido": "OSUP1", "Nivel": "OSup1", "Nivel_Orden": 7},
    {"Nivel_Valido": "OSUP", "Nivel": "OSup", "Nivel_Orden": 8},
    {"Nivel_Valido": "OMED1", "Nivel": "OMed1", "Nivel_Orden": 9},
    {"Nivel_Valido": "OMED", "Nivel": "OMed", "Nivel_Orden": 10},
    {"Nivel_Valido": "OINF", "Nivel": "OInf", "Nivel_Orden": 11},
    {"Nivel_Valido": "OINF B", "Nivel": "OIB", "Nivel_Orden": 12},
    {"Nivel_Valido": "OSUP A", "Nivel": "OSA", "Nivel_Orden": 13},
    {"Nivel_Valido": "OMED A", "Nivel": "OMA", "Nivel_Orden": 14},
    {"Nivel_Valido": "OINF A", "Nivel": "OIA", "Nivel_Orden": 15},
    {"Nivel_Valido": "COCINA3", "Nivel": "Cocina3", "Nivel_Orden": 16},
    {"Nivel_Valido": "COCINA2", "Nivel": "Cocina2", "Nivel_Orden": 17},
    {"Nivel_Valido": "COCINA1", "Nivel": "Cocina1", "Nivel_Orden": 18},
    {"Nivel_Valido": "COCINA", "Nivel": "Cocina", "Nivel_Orden": 19},
]



def _norm_nivel_key(x):
    if pd.isna(x):
        return ""

    txt = str(x).strip().upper()
    txt = txt.replace("_", "")
    txt = txt.replace("-", "")
    txt = txt.replace(" ", "")

    return txt


NIVEL_EQUIV_MAP = {}

for row in NIVEL_EQUIV_ROWS:
    for alias in [row["Nivel_Valido"], row["Nivel"]]:
        NIVEL_EQUIV_MAP[_norm_nivel_key(alias)] = row


def _aplicar_equivalencia_nivel(df: pd.DataFrame):
    if df is None or df.empty or "Nivel" not in df.columns:
        return df

    out = df.copy()

    if "Nivel_Original" not in out.columns:
        out["Nivel_Original"] = out["Nivel"]

    def _get_nivel_valido(x):
        key = _norm_nivel_key(x)
        row = NIVEL_EQUIV_MAP.get(key)

        if row:
            return row["Nivel_Valido"]

        return str(x).strip() if pd.notna(x) else ""

    def _get_nivel_orden(x):
        key = _norm_nivel_key(x)
        row = NIVEL_EQUIV_MAP.get(key)

        if row:
            return row["Nivel_Orden"]

        return 999999

    out["Nivel_Valido"] = out["Nivel"].apply(_get_nivel_valido)
    out["Nivel_Orden"] = out["Nivel"].apply(_get_nivel_orden)
    out["Nivel"] = out["Nivel_Valido"]

    return out

# ==========================================================
# CONFIG
# ==========================================================
st.set_page_config(
    page_title="Gun Barrel Inventario",
    page_icon="🎯",
    layout="wide",
)

st.title("🎯 Gun Barrel de Inventario")

# ==========================================================
# LOAD DATA
# ==========================================================
@st.cache_data
def load_excel(path):
    df = pd.read_excel(path, sheet_name="DATOS", engine="openpyxl", usecols="A:R")
    df.columns = df.columns.str.strip()

    df["Nivel"] = df["Nivel"].astype(str)
    df["Pad"] = df["Pad"].astype(str)
    df["Pozo DBU"] = df["Pozo DBU"].astype(str)

    df["Año"] = pd.to_numeric(df["Año"], errors="coerce")

    df["CambioFlag"] = df["CatRes_Previa"] != df["CatRes_Nueva"]

    return df


# ==========================================================
# PATH
# ==========================================================
excel_default = Path(__file__).resolve().parent / "Mapeo_Inventario_v4.2.xlsm"

if "excel_path" not in st.session_state:
    st.session_state["excel_path"] = str(excel_default)

excel_path = Path(st.session_state["excel_path"])

if not excel_path.exists():
    st.error("No se encontró el Excel")
    st.stop()

df = load_excel(excel_path)

df = _aplicar_equivalencia_nivel(df)

# ==========================================================
# FILTROS SIMPLES (mínimos)
# ==========================================================
with st.sidebar:

    niveles_sel = st.multiselect(
        "Nivel",
        sorted(df["Nivel"].dropna().unique()),
        key="niveles"
    )

    pads_sel = st.multiselect(
        "PAD",
        sorted(df["Pad"].dropna().unique()),
        key="pads"
    )

    solo_cambio = st.checkbox("Solo cambios", key="solo")

# aplicar filtros
filtered = df.copy()

if niveles_sel:
    filtered = filtered[filtered["Nivel"].isin(niveles_sel)]

if pads_sel:
    filtered = filtered[filtered["Pad"].isin(pads_sel)]

if solo_cambio:
    filtered = filtered[filtered["CambioFlag"]]


# ==========================================================
# ✅ DEBUG (CLAVE)
# ==========================================================
c1, c2, c3 = st.columns(3)
c1.metric("Registros", len(filtered))
c2.metric("LP válidos", filtered["Coord_E-O_LP"].notna().sum())
c3.metric("Landings", filtered["Nivel"].nunique())

# ==========================================================
# BANDAS (CORE DEL GUN BARREL)
# ==========================================================
landing_order_df = (
    filtered[["Nivel", "Nivel_Orden"]]
    .dropna(subset=["Nivel"])
    .drop_duplicates()
    .copy()
)

landing_order_df["Nivel_Orden"] = pd.to_numeric(
    landing_order_df["Nivel_Orden"],
    errors="coerce"
).fillna(999999)

landing_order = (
    landing_order_df
    .sort_values(
        ["Nivel_Orden", "Nivel"],
        ascending=[False, True]
    )["Nivel"]
    .astype(str)
    .tolist()
)

band_map = {
    landing: i * 30
    for i, landing in enumerate(landing_order, start=1)
}

st.write("**Orden LANDING:**", landing_order)
st.write("**Bandas Y:**", band_map)

# ==========================================================
# FIGURA
# ==========================================================
fig = go.Figure()

if filtered.empty:
    st.warning("Sin datos después de filtros")
else:

    for landing in landing_order:
        sub = filtered[filtered["Nivel"] == landing]

        if sub.empty:
            continue

        fig.add_trace(
            go.Scatter(
                x=sub["Coord_E-O_LP"],
                y=[band_map[landing]] * len(sub),
                mode="markers",
                marker=dict(size=10),
                name=landing,
                text=sub["Pad"],
                hovertemplate="Pad: %{text}<extra></extra>",
            )
        )

    # líneas de bandas
    for l in landing_order:
        fig.add_hline(
            y=band_map[l],
            line_dash="dot",
            line_color="gray"
        )

    fig.update_layout(
        height=600,
        template="plotly_white",
        showlegend=True
    )

    fig.update_yaxes(
        tickmode="array",
        tickvals=[band_map[x] for x in landing_order],
        ticktext=landing_order,
        title="Landing"
    )

    fig.update_xaxes(title="Coord_E-O_LP")

    st.plotly_chart(fig, use_container_width=True)