import plotly.graph_objects as go
import pandas as pd
import numpy as np

# =====================================================
# PALETAS BASE
# =====================================================
DEFAULT_CATEGORY_COLORS = {
    "PD": "#6DF000",
    "PDNP": "#00B050",
    "PND": "#7030A0",
    "PRO": "#FFC000",
    "POS": "#5B9BD5",
    "C1": "#A5A5A5",
    "C2": "#7F6000",
    "C3": "#4472C4",
    "UPS": "#9E480E",
}

DEFAULT_LANDING_COLORS = {
    "BerrS": "#92D050",
    "COC": "#F4B183",
    "COC_2": "#9DC3E6",
    "OS1": "#FFD966",
}

FALLBACK_COLORS = [
    "#4472C4",
    "#ED7D31",
    "#A5A5A5",
    "#FFC000",
    "#70AD47",
    "#5B9BD5",
    "#C00000",
    "#7030A0",
    "#00B0F0",
    "#548235",
]

COORD_X_COLS = ["Coord_E-O_Boca", "Coord_E-O_LP", "Coord_E-O_EP"]
COORD_Y_COLS = ["Coord_N-S_Boca", "Coord_N-S_LP", "Coord_N-S_EP"]

HOVER_COLS = [
    "Pozo DBU",
    "Pad",
    "CatRes_Previa",
    "CatRes_Nueva",
    "Categoria_Activa",
    "Nivel",
    "Zona",
    "Año",
    "CambioDetalle",
]


# =====================================================
# HELPERS
# =====================================================
def _build_color_map(values, mode):
    """Construye mapa de colores manteniendo compatibilidad con app.py."""
    unique_values = (
        pd.Series(values)
        .dropna()
        .astype(str)
        .str.strip()
        .replace("", pd.NA)
        .dropna()
        .unique()
        .tolist()
    )

    if str(mode).upper() == "CAT_RES":
        base_map = DEFAULT_CATEGORY_COLORS.copy()
    elif str(mode).upper() == "LANDING":
        base_map = DEFAULT_LANDING_COLORS.copy()
    else:
        base_map = {}

    color_map = {}
    idx = 0
    for value in unique_values:
        if value in base_map:
            color_map[value] = base_map[value]
        else:
            color_map[value] = FALLBACK_COLORS[idx % len(FALLBACK_COLORS)]
            idx += 1
    return color_map


def _apply_label_density(df, density):
    """
    Marca qué registros deberían mostrar etiqueta.
    Se mantiene la lógica original, pero evitando copias profundas innecesarias.
    """
    if df is None or df.empty:
        out = df.copy() if df is not None else pd.DataFrame()
        out["MostrarEtiqueta"] = False
        return out

    try:
        density = int(density)
    except Exception:
        density = 4

    out = df.copy()

    if density <= 1:
        out["MostrarEtiqueta"] = True
        return out

    sort_cols = [c for c in ["Coord_N-S_EP", "Coord_E-O_EP"] if c in out.columns]
    if sort_cols:
        out = out.sort_values(sort_cols, ascending=[False, True][: len(sort_cols)]).reset_index(drop=True)
    else:
        out = out.reset_index(drop=True)

    out["MostrarEtiqueta"] = (out.index % density == 0)
    return out


def _compute_axis_ranges(df, polygon_df, padding_meters):
    """Calcula rangos del mapa de manera vectorizada y robusta."""
    x_values = []
    y_values = []

    if df is not None and not df.empty:
        for col in COORD_X_COLS:
            if col in df.columns:
                x_values.append(pd.to_numeric(df[col], errors="coerce"))
        for col in COORD_Y_COLS:
            if col in df.columns:
                y_values.append(pd.to_numeric(df[col], errors="coerce"))

    if polygon_df is not None and not polygon_df.empty and "X" in polygon_df.columns and "Y" in polygon_df.columns:
        x_values.append(pd.to_numeric(polygon_df["X"], errors="coerce"))
        y_values.append(pd.to_numeric(polygon_df["Y"], errors="coerce"))

    if not x_values or not y_values:
        return None, None

    x_all = pd.concat(x_values, ignore_index=True).dropna()
    y_all = pd.concat(y_values, ignore_index=True).dropna()

    if x_all.empty or y_all.empty:
        return None, None

    try:
        padding_meters = float(padding_meters)
    except Exception:
        padding_meters = 1000.0

    return [float(x_all.min()) - padding_meters, float(x_all.max()) + padding_meters], [
        float(y_all.min()) - padding_meters,
        float(y_all.max()) + padding_meters,
    ]


def _ensure_columns(df, columns, default=""):
    """Asegura columnas requeridas sin romper si faltan."""
    for col in columns:
        if col not in df.columns:
            df[col] = default
    return df


def _prepare_plot_dataframe(wells_df, label_density):
    """
    Prepara tipos mínimos para graficar.
    Importante: la app principal ya hace mucho procesamiento;
    acá sólo aseguramos columnas y coordenadas para Plotly.
    """
    plot_df = _apply_label_density(wells_df, label_density)

    _ensure_columns(plot_df, ["GrupoColor", "CambioFlag", "TextoEtiqueta", "Grosor"] + HOVER_COLS)

    plot_df["GrupoColor"] = plot_df["GrupoColor"].fillna("SIN_DATO").astype(str).str.strip()
    plot_df.loc[plot_df["GrupoColor"].eq(""), "GrupoColor"] = "SIN_DATO"

    plot_df["TextoEtiqueta"] = plot_df["TextoEtiqueta"].fillna("").astype(str)

    for col in COORD_X_COLS + COORD_Y_COLS:
        if col in plot_df.columns:
            plot_df[col] = pd.to_numeric(plot_df[col], errors="coerce")

    plot_df["Grosor"] = pd.to_numeric(plot_df["Grosor"], errors="coerce").fillna(2.5)

    # CambioFlag robusto: acepta bool, 1/0, texto.
    cambio = plot_df["CambioFlag"]
    if cambio.dtype == bool:
        plot_df["__is_changed__"] = cambio.fillna(False)
    else:
        cambio_txt = cambio.fillna(False).astype(str).str.strip().str.upper()
        plot_df["__is_changed__"] = cambio_txt.isin(["TRUE", "VERDADERO", "1", "SI", "SÍ", "YES", "Y", "X"])

    return plot_df


def _build_hovertemplate(custom_cols):
    """Hovertemplate basado en customdata para evitar strings por fila."""
    labels = {
        "Pozo DBU": "Pozo",
        "Pad": "Pad",
        "CatRes_Previa": "Cat. previa",
        "CatRes_Nueva": "Cat. nueva",
        "Categoria_Activa": "Categoría activa",
        "Nivel": "Landing",
        "Zona": "Zona",
        "Año": "Año",
        "CambioDetalle": "Cambio",
    }

    lines = []
    for i, col in enumerate(custom_cols):
        lines.append(f"<b>{labels.get(col, col)}:</b> %{{customdata[{i}]}}")
    return "<br>".join(lines) + "<extra></extra>"


def _add_polygon_trace(fig, polygon_df):
    if polygon_df is None or polygon_df.empty:
        return fig
    if "X" not in polygon_df.columns or "Y" not in polygon_df.columns:
        return fig

    fig.add_trace(
        go.Scattergl(
            x=polygon_df["X"],
            y=polygon_df["Y"],
            mode="lines",
            name="Polígono área",
            line=dict(color="black", width=1.8, dash="dash"),
            hoverinfo="skip",
            showlegend=True,
        )
    )
    return fig


def _add_grouped_line_trace(fig, sub, group_name, color, line_width, opacity, custom_cols):
    """
    Agrega una única traza por grupo/color.
    Cada pozo se separa con None para que Plotly dibuje múltiples polilíneas en una sola traza.
    """
    n = len(sub)
    if n == 0:
        return fig

    # Matrices n x 4: Boca, LP, EP, None
    xs = np.empty(n * 4, dtype=object)
    ys = np.empty(n * 4, dtype=object)

    xs[0::4] = sub["Coord_E-O_Boca"].to_numpy(dtype=object)
    xs[1::4] = sub["Coord_E-O_LP"].to_numpy(dtype=object)
    xs[2::4] = sub["Coord_E-O_EP"].to_numpy(dtype=object)
    xs[3::4] = None

    ys[0::4] = sub["Coord_N-S_Boca"].to_numpy(dtype=object)
    ys[1::4] = sub["Coord_N-S_LP"].to_numpy(dtype=object)
    ys[2::4] = sub["Coord_N-S_EP"].to_numpy(dtype=object)
    ys[3::4] = None

    if custom_cols:
        base_custom = sub[custom_cols].fillna("").astype(str).to_numpy(dtype=object)
        customdata = np.empty((n * 4, len(custom_cols)), dtype=object)
        customdata[0::4, :] = base_custom
        customdata[1::4, :] = base_custom
        customdata[2::4, :] = base_custom
        customdata[3::4, :] = ""
        hovertemplate = _build_hovertemplate(custom_cols)
    else:
        customdata = None
        hovertemplate = None

    fig.add_trace(
        go.Scattergl(
            x=xs,
            y=ys,
            mode="lines",
            name=str(group_name),
            line=dict(color=color, width=line_width),
            opacity=opacity,
            customdata=customdata,
            hovertemplate=hovertemplate,
            showlegend=False,
        )
    )
    return fig


def _add_label_trace(fig, label_df, label_size, resaltar_cambios):
    if label_df.empty:
        return fig

    label_color = "#111111" if resaltar_cambios else "black"
    label_size_eff = int(label_size) + 2 if resaltar_cambios else int(label_size)

    fig.add_trace(
        go.Scattergl(
            x=label_df["Coord_E-O_EP"],
            y=label_df["Coord_N-S_EP"],
            mode="text",
            text=label_df["TextoEtiqueta"].astype(str),
            textposition="middle right",
            textfont=dict(size=label_size_eff, color=label_color),
            hoverinfo="skip",
            showlegend=False,
            name="Etiquetas",
            opacity=0.95,
        )
    )
    return fig


def _add_legend_dummy_traces(fig, color_map):
    for group_name, color in color_map.items():
        fig.add_trace(
            go.Scattergl(
                x=[None],
                y=[None],
                mode="lines",
                name=str(group_name),
                line=dict(color=color, width=4),
                showlegend=True,
                hoverinfo="skip",
            )
        )
    return fig


# =====================================================
# FIGURA PRINCIPAL OPTIMIZADA
# =====================================================
def build_map_figure(
    wells_df,
    polygon_df,
    color_mode,
    label_size=10,
    label_density=4,
    highlight_changes=True,
    label_mode="PAD",
    show_polygon=True,
    show_grid=True,
    line_width_multiplier=1.0,
    padding_meters=1000,
    resaltar_cambios=False,
    base_opacity=1.0,
):
    """
    Mapa optimizado para inventarios grandes.

    Cambio principal respecto a la versión original:
    - Antes: 1 traza Plotly por pozo.
    - Ahora: 1 traza Plotly por grupo/color, separando cada pozo con None.

    Esto reduce drásticamente la cantidad de trazas con 10k+ pozos.
    Mantiene la firma original para no romper app.py.
    """
    fig = go.Figure()

    if show_polygon:
        fig = _add_polygon_trace(fig, polygon_df)

    if wells_df is None or wells_df.empty:
        x_range, y_range = _compute_axis_ranges(
            wells_df,
            polygon_df if show_polygon else pd.DataFrame(),
            padding_meters,
        )
        fig.update_layout(
            template="plotly_white",
            height=820,
            margin=dict(l=14, r=14, t=12, b=12),
            showlegend=True,
        )
        fig.update_yaxes(
            scaleanchor="x",
            scaleratio=1,
            showgrid=show_grid,
            gridcolor="rgba(180, 180, 180, 0.30)",
            zeroline=False,
            title="Coordenada Y",
            range=y_range,
        )
        fig.update_xaxes(
            showgrid=show_grid,
            gridcolor="rgba(180, 180, 180, 0.30)",
            zeroline=False,
            title="Coordenada X",
            range=x_range,
        )
        return fig

    plot_df = _prepare_plot_dataframe(wells_df, label_density)

    # Eliminar registros sin geometría mínima.
    required = COORD_X_COLS + COORD_Y_COLS
    plot_df = plot_df.dropna(subset=required).copy()

    if plot_df.empty:
        x_range, y_range = _compute_axis_ranges(
            wells_df,
            polygon_df if show_polygon else pd.DataFrame(),
            padding_meters,
        )
        fig.update_layout(template="plotly_white", height=820, margin=dict(l=14, r=14, t=12, b=12))
        fig.update_yaxes(scaleanchor="x", scaleratio=1, showgrid=show_grid, title="Coordenada Y", range=y_range)
        fig.update_xaxes(showgrid=show_grid, title="Coordenada X", range=x_range)
        return fig

    color_map = _build_color_map(plot_df["GrupoColor"], color_mode)
    custom_cols = [c for c in HOVER_COLS if c in plot_df.columns]

    try:
        line_width_multiplier = float(line_width_multiplier)
    except Exception:
        line_width_multiplier = 1.0

    try:
        base_opacity = float(base_opacity)
    except Exception:
        base_opacity = 1.0

    # -------------------------------------------------
    # TRAZAS AGRUPADAS POR COLOR
    # -------------------------------------------------
    for group_name in plot_df["GrupoColor"].dropna().astype(str).unique().tolist():
        group_df = plot_df[plot_df["GrupoColor"].astype(str) == str(group_name)]
        color = color_map.get(str(group_name), "#4472C4")

        if resaltar_cambios:
            base_df = group_df[~group_df["__is_changed__"]]
            chg_df = group_df[group_df["__is_changed__"]]

            if not base_df.empty:
                base_width = float(base_df["Grosor"].median()) if "Grosor" in base_df.columns else 2.5
                draw_width = max(base_width * line_width_multiplier * 0.55, 0.9)
                draw_opacity = max(min(base_opacity * 0.35, 0.55), 0.14)
                fig = _add_grouped_line_trace(fig, base_df, group_name, color, draw_width, draw_opacity, custom_cols)

            if not chg_df.empty:
                chg_width = float(chg_df["Grosor"].median()) if "Grosor" in chg_df.columns else 2.5
                draw_width = max(chg_width * line_width_multiplier * 2.2, 2.0)
                fig = _add_grouped_line_trace(fig, chg_df, group_name, color, draw_width, 1.0, custom_cols)
        else:
            base_width = float(group_df["Grosor"].median()) if "Grosor" in group_df.columns else 2.5
            draw_width = base_width * line_width_multiplier

            # Para mantener el comportamiento original de highlight_changes,
            # agregamos una traza adicional para cambios en borde más grueso.
            fig = _add_grouped_line_trace(fig, group_df, group_name, color, draw_width, base_opacity, custom_cols)

            if highlight_changes and "__is_changed__" in group_df.columns:
                chg_df = group_df[group_df["__is_changed__"]]
                if not chg_df.empty:
                    fig = _add_grouped_line_trace(
                        fig,
                        chg_df,
                        f"{group_name} - cambio",
                        color,
                        max(draw_width * 1.8, 2.0),
                        min(1.0, max(base_opacity, 0.85)),
                        custom_cols,
                    )

    # -------------------------------------------------
    # ETIQUETAS COMO TEXT TRACE, NO COMO ANNOTATIONS
    # -------------------------------------------------
    label_mode_norm = str(label_mode).upper()
    if label_mode_norm != "NINGUNA" and "TextoEtiqueta" in plot_df.columns:
        label_df = plot_df[
            plot_df["MostrarEtiqueta"].fillna(False)
            & plot_df["TextoEtiqueta"].astype(str).str.strip().ne("")
        ]

        # Si está activo Resaltar cambios, replicamos la lógica original:
        # etiquetas sólo para pozos cambiados.
        if resaltar_cambios:
            label_df = label_df[label_df["__is_changed__"]]

        # Seguridad adicional: si por alguna razón quedan demasiadas etiquetas,
        # se submuestrea para proteger la interacción.
        max_labels = 2500
        if len(label_df) > max_labels:
            step = int(np.ceil(len(label_df) / max_labels))
            label_df = label_df.iloc[::step]

        fig = _add_label_trace(fig, label_df, label_size, resaltar_cambios)

    # -------------------------------------------------
    # LEYENDA DUMMY POR GRUPO
    # -------------------------------------------------
    fig = _add_legend_dummy_traces(fig, color_map)

    x_range, y_range = _compute_axis_ranges(
        plot_df,
        polygon_df if show_polygon else pd.DataFrame(),
        padding_meters,
    )

    fig.update_layout(
        template="plotly_white",
        height=820,
        margin=dict(l=14, r=14, t=12, b=12),
        showlegend=True,
        legend_title="Leyenda",
        legend=dict(
            bgcolor="rgba(255,255,255,0.75)",
            bordercolor="rgba(0,0,0,0.08)",
            borderwidth=1,
        ),
    )

    fig.update_yaxes(
        scaleanchor="x",
        scaleratio=1,
        showgrid=show_grid,
        gridcolor="rgba(180, 180, 180, 0.30)",
        zeroline=False,
        title="Coordenada Y",
        range=y_range,
    )

    fig.update_xaxes(
        showgrid=show_grid,
        gridcolor="rgba(180, 180, 180, 0.30)",
        zeroline=False,
        title="Coordenada X",
        range=x_range,
    )

    return fig
