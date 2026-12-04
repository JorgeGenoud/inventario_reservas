import inspect
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from openpyxl import load_workbook

from src.loaders.inventario_loader import load_inventory_data, build_view_dataframe

# =====================================================
# CONFIG
# =====================================================
PRIMARY_COLOR = "#156082"
PRIMARY_BG = "#EAF3F6"
PRIMARY_BORDER = "#8FB6C3"

st.set_page_config(page_title="Perfiles Debug", page_icon="🧪", layout="wide")

st.markdown(
    f"""
    <style>
    .stButton > button {{
        border-radius: 0.7rem !important;
        border: 1px solid {PRIMARY_BORDER} !important;
        background: {PRIMARY_BG} !important;
        color: {PRIMARY_COLOR} !important;
        font-weight: 700 !important;
    }}
    .stTabs [data-baseweb="tab-list"] {{
        gap: 10px;
        background: {PRIMARY_BG};
        padding: 6px;
        border-radius: 14px;
        border: 1px solid {PRIMARY_BORDER};
    }}
    .stTabs [data-baseweb="tab"] {{
        height: 44px;
        padding: 0 18px;
        border-radius: 10px !important;
        border: 1px solid {PRIMARY_BORDER} !important;
        background: {PRIMARY_BG};
        color: {PRIMARY_COLOR};
        font-weight: 700;
    }}
    .stTabs [aria-selected="true"] {{
        background: {PRIMARY_COLOR} !important;
        color: #FFFFFF !important;
    }}
    div[data-testid="stDataFrame"] [role="columnheader"] {{
        font-weight: 700 !important;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)


# =====================================================
# HELPERS
# =====================================================
@st.cache_data(show_spinner=False)
def _cached_load_inventory_data(path_like: str):
    return load_inventory_data(Path(path_like))


def _resolve_inventory_workbook_path(path_like: str | Path) -> Path:
    path_obj = Path(path_like)

    if path_obj.is_file():
        return path_obj

    if path_obj.is_dir():
        candidates = []
        for pattern in ("*.xlsm", "*.xlsx", "*.xltm", "*.xltx"):
            candidates.extend(path_obj.glob(pattern))
        if not candidates:
            raise FileNotFoundError(f"No se encontró ningún Excel válido en: {path_obj}")
        candidates = sorted(candidates, key=lambda p: p.stat().st_mtime, reverse=True)
        return candidates[0]

    raise FileNotFoundError(f"Ruta inválida: {path_obj}")


def _resolve_workbook_from_filtered_data(df: pd.DataFrame, base_path: str | Path) -> Path:
    base_path = Path(base_path)

    if "Archivo_Origen" not in df.columns or df.empty:
        return _resolve_inventory_workbook_path(base_path)

    archivos = (
        df["Archivo_Origen"]
        .astype(str)
        .str.strip()
        .replace("", pd.NA)
        .replace("nan", pd.NA)
        .replace("None", pd.NA)
        .dropna()
        .unique()
        .tolist()
    )

    if len(archivos) == 1:
        archivo_name = archivos[0]
        archivo_path = Path(archivo_name)
        if archivo_path.is_file():
            return archivo_path

        if base_path.is_dir():
            candidate = base_path / archivo_name
            if candidate.exists() and candidate.is_file():
                return candidate
            found = list(base_path.rglob(archivo_name))
            if found:
                return found[0]

    return _resolve_inventory_workbook_path(base_path)


def _find_col(df: pd.DataFrame, exact_candidates=None, contains_candidates=None):
    exact_candidates = exact_candidates or []
    contains_candidates = contains_candidates or []
    cols = list(df.columns)

    for cand in exact_candidates:
        if cand in cols:
            return cand

    for pattern in contains_candidates:
        pattern_up = str(pattern).upper()
        for c in cols:
            if pattern_up in str(c).upper():
                return c

    return None


def _normalize_pozo_key(series: pd.Series) -> pd.Series:
    return (
        series.astype(str)
        .str.strip()
        .str.upper()
        .str.replace(r"\s+", " ", regex=True)
    )


def _build_perfiles_base_table(df: pd.DataFrame, clasificacion_mode: str = "SEC"):
    if df.empty:
        return pd.DataFrame(columns=[
            "Pozo",
            "CatRes_Nueva",
            "P Tipo",
            "Ini_Prod_PS",
            "Inc_P50_Ltot/P90_Lmax",
            "Factor Escala*Riesgos",
            "GOR",
            "Nombre_CatRes",
        ])

    work = df.copy()

    pozo_col = _find_col(work, ["Pozo DBU", "Pozo"], ["POZO DBU", "POZO"])
    cat_sec_col = _find_col(work, ["CatRes_Nueva"], ["CATRES_NUEVA"])
    cat_prms_col = _find_col(work, ["CatRes_PRMS_Nueva"], ["CATRES_PRMS_NUEVA"])
    ptipo_col = _find_col(work, ["P Tipo"], ["P TIPO"])
    ini_prod_col = _find_col(work, ["Ini_Prod_PS"], ["INI_PROD_PS"])
    incr_col = _find_col(
        work,
        ["Incr_(P50Rsk_Lplan)/(P90Rsk_Lmax)", "Inc_P50_Ltot/P90_Lmax"],
        ["P50RSK_LPLAN", "P90RSK_LMAX", "INC_P50", "INCR_"]
    )
    factor_base_col = _find_col(
        work,
        ["Factor Esc PND_J('@Lmax)", "Factor Esc PND_J(@Lmax)", "Factor Esc PND(@Lmax)"],
        ["FACTOR ESC PND", "@LMAX"]
    )
    riesgo_mec_col = _find_col(work, ["Riesgo Mec", "Riesgo Mecánico"], ["RIESGO MEC"])
    parent_child_col = _find_col(work, ["Parent Child", "Parent-Child"], ["PARENT CHILD", "PARENT-CHILD"])
    gor_col = _find_col(work, ["GOR", "GOR (m3/m3)"], ["GOR"])
    nombre_catres_col = _find_col(work, ["Nombre_CatRes"], ["NOMBRE_CATRES"])

    cat_col = cat_prms_col if str(clasificacion_mode).upper() == "PRMS" and cat_prms_col is not None else cat_sec_col

    if incr_col is None:
        work["Inc_P50_Ltot/P90_Lmax"] = np.nan
    else:
        work["Inc_P50_Ltot/P90_Lmax"] = work[incr_col]

    if factor_base_col is None:
        work["Factor Escala*Riesgos"] = np.nan
    else:
        factor_base = pd.to_numeric(work[factor_base_col], errors="coerce").fillna(0)
        riesgo_mec = pd.to_numeric(work[riesgo_mec_col], errors="coerce").fillna(0) if riesgo_mec_col else 0
        parent_child = pd.to_numeric(work[parent_child_col], errors="coerce").fillna(0) if parent_child_col else 0
        work["Factor Escala*Riesgos"] = factor_base * (1 - riesgo_mec) * (1 - parent_child)

    ini_prod_series = work[ini_prod_col] if ini_prod_col is not None else pd.Series([pd.NaT] * len(work), index=work.index)
    ini_prod_dt = pd.to_datetime(ini_prod_series, errors="coerce")

    if ini_prod_dt.isna().all():
        ini_num = pd.to_numeric(ini_prod_series, errors="coerce")
        if ini_num.notna().any():
            med = ini_num.dropna().median()
            if med > 10**10:
                ini_prod_dt = pd.to_datetime(ini_num, unit="ms", errors="coerce")
            elif med > 20000:
                ini_prod_dt = pd.to_datetime("1899-12-30") + pd.to_timedelta(ini_num, unit="D")

    base = pd.DataFrame({
        "Pozo": work[pozo_col] if pozo_col is not None else np.nan,
        "CatRes_Nueva": work[cat_col] if cat_col is not None else np.nan,
        "P Tipo": work[ptipo_col] if ptipo_col is not None else np.nan,
        "Ini_Prod_PS": ini_prod_dt,
        "Inc_P50_Ltot/P90_Lmax": work["Inc_P50_Ltot/P90_Lmax"],
        "Factor Escala*Riesgos": work["Factor Escala*Riesgos"],
        "GOR": work[gor_col] if gor_col is not None else np.nan,
        "Nombre_CatRes": work[nombre_catres_col] if nombre_catres_col is not None else np.nan,
    })

    base = base[base["Pozo"].astype(str).str.strip().replace("", pd.NA).notna()].copy()
    base.reset_index(drop=True, inplace=True)
    return base


@st.cache_data(show_spinner=False)
def _load_perfiles_monthly_matrix(excel_path_str: str, sheet_name: str, horizon_months: int = 612):
    workbook_path = _resolve_inventory_workbook_path(excel_path_str)

    wb = load_workbook(
        filename=str(workbook_path),
        data_only=True,
        read_only=True,
        keep_vba=True
    )

    if "Inicio" not in wb.sheetnames or sheet_name not in wb.sheetnames:
        return pd.DataFrame(columns=["Pozo"])

    ws_inicio = wb["Inicio"]
    ws = wb[sheet_name]

    start_ref = pd.to_datetime(ws_inicio["L1"].value, errors="coerce")
    if pd.isna(start_ref):
        start_date = pd.Timestamp.today().replace(month=1, day=1)
    else:
        start_date = pd.Timestamp(year=start_ref.year, month=1, day=1)

    month_cols = [
        (start_date + pd.DateOffset(months=i)).strftime("%d/%m/%Y")
        for i in range(horizon_months)
    ]

    rows = []
    row = 18
    pozo_col = 2
    first_month_col = 12

    while True:
        pozo_val = ws.cell(row=row, column=pozo_col).value
        if pozo_val is None or str(pozo_val).strip() == "":
            break

        serie = []
        for i in range(horizon_months):
            val = ws.cell(row=row, column=first_month_col + i).value
            serie.append(pd.to_numeric(val, errors="coerce") if val is not None else np.nan)
        rows.append([pozo_val] + serie)
        row += 1

    return pd.DataFrame(rows, columns=["Pozo"] + month_cols)


def _get_perfiles_sheet_name(fluido: str):
    mapping = {
        "Gas_BdP": "Perfiles_pozo_Gas_BdP",
        "Oil": "Perfiles_pozo_Oil",
        "Fasb": "Perfiles_pozo_Fasb",
        "Gasol": "Perfiles_pozo_Gasol",
        "NGL": "Perfiles_pozo_NGL",
    }
    return mapping.get(fluido, "Perfiles_pozo_Gas_BdP")


def _safe_unique_options(series: pd.Series):
    return sorted(
        series.astype(str)
        .str.strip()
        .replace("", pd.NA)
        .dropna()
        .unique()
        .tolist()
    )


# =====================================================
# APP
# =====================================================
st.title("🧪 Perfiles Debug")
st.caption("Versión debug independiente - usa un único pozo y un único archivo origen")

excel_default = Path(r"C:\Users\ry08680\OneDrive - YPF\2-YPF\07-Análisis de Reservas\01-Info Util\07-TABLERO MAPEO\MAPEO PRELIMINAR\Inventarios")
excel_path_str = st.sidebar.text_input("Ruta Inventarios / Workbook", value=str(excel_default))
excel_path = Path(excel_path_str)

if not excel_path.exists():
    st.error("La ruta indicada no existe.")
    st.stop()

with st.spinner("Cargando inventario..."):
    wells_df, polygon_df = _cached_load_inventory_data(str(excel_path))

soporta_marco = "clasificacion_mode" in inspect.signature(build_view_dataframe).parameters
clasificacion_mode = st.sidebar.radio("Marco", ["SEC", "PRMS"], horizontal=True)

view_df = build_view_dataframe(
    wells_df=wells_df,
    category_mode="NUEVA",
    color_mode="CAT_RES",
    label_mode="PAD",
    **({"clasificacion_mode": clasificacion_mode} if soporta_marco else {}),
)

# -----------------------------------------------------
# Filtros simples y explícitos
# -----------------------------------------------------
adr_options = _safe_unique_options(view_df["AdR"]) if "AdR" in view_df.columns else []
adr_sel = st.sidebar.multiselect("AdR", adr_options)

work = view_df.copy()
if adr_sel and "AdR" in work.columns:
    work = work[work["AdR"].astype(str).isin(map(str, adr_sel))].copy()

area_options = _safe_unique_options(work["Area"]) if "Area" in work.columns else []
area_sel = st.sidebar.multiselect("Área", area_options)
if area_sel and "Area" in work.columns:
    work = work[work["Area"].astype(str).isin(map(str, area_sel))].copy()

fluido_options = _safe_unique_options(work["Fluido Principal"]) if "Fluido Principal" in work.columns else []
fluido_principal_sel = st.sidebar.multiselect("Fluido Principal", fluido_options)
if fluido_principal_sel and "Fluido Principal" in work.columns:
    work = work[work["Fluido Principal"].astype(str).isin(map(str, fluido_principal_sel))].copy()

pozo_options = _safe_unique_options(work["Pozo DBU"]) if "Pozo DBU" in work.columns else []
pozo_sel = st.sidebar.selectbox("Pozo DBU", [""] + pozo_options, index=0)
if pozo_sel and "Pozo DBU" in work.columns:
    work = work[work["Pozo DBU"].astype(str) == str(pozo_sel)].copy()

fluido_perfil = st.sidebar.selectbox("Fluido perfil", ["Gas_BdP", "Oil", "Fasb", "Gasol", "NGL"], index=0)
horizon_months = st.sidebar.number_input("Horizonte mensual", min_value=12, max_value=700, value=612, step=12)

st.write("### Estado de la selección")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Filas filtradas", len(work))
c2.metric("Pozos únicos", work["Pozo DBU"].nunique() if not work.empty and "Pozo DBU" in work.columns else 0)
c3.metric("Áreas únicas", work["Area"].nunique() if not work.empty and "Area" in work.columns else 0)
c4.metric("Archivos origen", work["Archivo_Origen"].nunique() if not work.empty and "Archivo_Origen" in work.columns else 0)

if work.empty:
    st.warning("La selección no devuelve datos.")
    st.stop()

if "Pozo DBU" not in work.columns or work["Pozo DBU"].nunique() != 1:
    st.warning("Seleccioná un único Pozo DBU en el panel izquierdo.")
    st.stop()

if "Archivo_Origen" not in work.columns or work["Archivo_Origen"].nunique() != 1:
    st.warning("La selección debe corresponder a un único Archivo_Origen.")
    if "Archivo_Origen" in work.columns:
        st.write("Archivos detectados:", work["Archivo_Origen"].astype(str).unique().tolist())
    st.stop()

pozo_objetivo = str(work["Pozo DBU"].iloc[0]).strip()
workbook_path = _resolve_workbook_from_filtered_data(work, str(excel_path))
sheet_name = _get_perfiles_sheet_name(fluido_perfil)

# Base en crudo desde wells_df cuando sea posible
raw_subset = wells_df.copy()
if "Pozo DBU" in raw_subset.columns:
    raw_subset = raw_subset[raw_subset["Pozo DBU"].astype(str).str.strip().str.upper() == pozo_objetivo.upper()].copy()
if raw_subset.empty:
    raw_subset = work.copy()

base_perfiles = _build_perfiles_base_table(raw_subset, clasificacion_mode)
perfiles_matrix = _load_perfiles_monthly_matrix(str(workbook_path), sheet_name, int(horizon_months))

base_aux = base_perfiles.copy()
base_aux["_PozoKey"] = _normalize_pozo_key(base_aux["Pozo"])

matrix_aux = perfiles_matrix.copy()
if "Pozo" not in matrix_aux.columns:
    st.error("La matriz mensual no contiene la columna 'Pozo'.")
    st.stop()

matrix_aux["_PozoKey"] = _normalize_pozo_key(matrix_aux["Pozo"])

perfiles_full = base_aux.merge(
    matrix_aux.drop(columns=["Pozo"], errors="ignore"),
    on="_PozoKey",
    how="left"
).drop(columns=["_PozoKey"], errors="ignore")

meta_cols = [
    "Pozo",
    "CatRes_Nueva",
    "P Tipo",
    "Ini_Prod_PS",
    "Inc_P50_Ltot/P90_Lmax",
    "Factor Escala*Riesgos",
    "GOR",
    "Nombre_CatRes",
]
month_only_cols = [c for c in perfiles_full.columns if c not in meta_cols]

st.write("### Debug")
with st.expander("🔍 Debug perfiles", expanded=True):
    st.write("Workbook leído:", str(workbook_path))
    st.write("Hoja leída:", sheet_name)
    st.write("Pozo objetivo:", pozo_objetivo)
    st.write("Archivo_Origen:", work["Archivo_Origen"].astype(str).unique().tolist())
    st.write("Filas base_perfiles:", len(base_perfiles))
    st.write("Filas perfiles_matrix:", len(perfiles_matrix))
    st.write("Columnas mensuales detectadas:", len(month_only_cols))
    if not base_perfiles.empty:
        st.write("base_perfiles:", base_perfiles.head(3))
    if not perfiles_matrix.empty:
        st.write("Primeros 10 pozos perfiles_matrix:", perfiles_matrix["Pozo"].astype(str).head(10).tolist())
    exists_matrix = perfiles_matrix["Pozo"].astype(str).str.strip().str.upper().eq(pozo_objetivo.upper()).any()
    st.write("Existe pozo en perfiles_matrix:", exists_matrix)

if perfiles_full.empty:
    st.warning("No se pudo construir la tabla final de perfiles para el pozo seleccionado.")
    st.stop()

row_sel = perfiles_full.iloc[0].copy()

if not month_only_cols:
    st.warning("No se detectaron columnas mensuales en la hoja seleccionada.")
    st.stop()

perfil_long = pd.DataFrame({
    "Fecha": pd.to_datetime(month_only_cols, format="%d/%m/%Y", errors="coerce"),
    "Valor": [pd.to_numeric(row_sel[c], errors="coerce") for c in month_only_cols]
}).dropna(subset=["Valor"]).copy()

tab1, tab2, tab3 = st.tabs(["Perfil mensual", "Tabla base", "Tabla completa"])

with tab1:
    st.write(f"#### Perfil mensual | Pozo: {pozo_objetivo} | Fluido: {fluido_perfil}")
    if perfil_long.empty:
        st.warning("El pozo existe, pero no tiene valores mensuales válidos en la hoja seleccionada.")
    else:
        g1, g2, g3 = st.columns(3)
        g1.metric("Meses con dato", len(perfil_long))
        g2.metric("Primer valor", f"{perfil_long['Valor'].iloc[0]:,.4f}")
        g3.metric("Último valor", f"{perfil_long['Valor'].iloc[-1]:,.4f}")

        st.dataframe(
            perfil_long.head(48),
            use_container_width=True,
            hide_index=True,
            height=360,
            column_config={
                "Fecha": st.column_config.DateColumn("Fecha", format="DD/MM/YYYY"),
                "Valor": st.column_config.NumberColumn("Valor", format="%,.4f"),
            }
        )

        fig = go.Figure()
        fig.add_trace(
            go.Scatter(
                x=perfil_long["Fecha"],
                y=perfil_long["Valor"],
                mode="lines",
                name=fluido_perfil,
            )
        )
        fig.update_layout(
            template="plotly_white",
            height=420,
            margin=dict(l=20, r=20, t=30, b=20),
            xaxis_title="Fecha",
            yaxis_title=fluido_perfil,
        )
        st.plotly_chart(fig, use_container_width=True)

with tab2:
    st.write("#### Tabla base")
    st.dataframe(
        base_perfiles,
        use_container_width=True,
        hide_index=True,
        height=240,
        column_config={
            "Ini_Prod_PS": st.column_config.DateColumn("Ini_Prod_PS", format="DD/MM/YYYY"),
            "Inc_P50_Ltot/P90_Lmax": st.column_config.NumberColumn("Inc_P50_Ltot/P90_Lmax", format="%,.4f"),
            "Factor Escala*Riesgos": st.column_config.NumberColumn("Factor Escala*Riesgos", format="%,.4f"),
            "GOR": st.column_config.NumberColumn("GOR", format="%,.2f"),
        }
    )

with tab3:
    st.write("#### Tabla completa (12 meses iniciales)")
    cols_show = meta_cols + month_only_cols[:12]
    cols_show = [c for c in cols_show if c in perfiles_full.columns]
    st.dataframe(
        perfiles_full[cols_show],
        use_container_width=True,
        hide_index=True,
        height=300,
        column_config={
            "Ini_Prod_PS": st.column_config.DateColumn("Ini_Prod_PS", format="DD/MM/YYYY"),
            "Inc_P50_Ltot/P90_Lmax": st.column_config.NumberColumn("Inc_P50_Ltot/P90_Lmax", format="%,.4f"),
            "Factor Escala*Riesgos": st.column_config.NumberColumn("Factor Escala*Riesgos", format="%,.4f"),
            "GOR": st.column_config.NumberColumn("GOR", format="%,.2f"),
        }
    )
