# -*- coding: utf-8 -*-
"""
map_enhancements.py
=====================================================================
MEJORAS DE MAPA · App FINAL   (v1.4)
=====================================================================
Mejoras tomadas de la sección temporal de la versión preliminar,
SIN incorporar ese módulo:

1. Etiquetas de AdR "Destacadas": fondo #156082, texto blanco, flecha hacia
   la mediana de los landing points y hover con cantidad de pozos.
   Se aplican a todos los mapas que usan la Etiqueta grupal.
2. Barra de capas rápidas encima del mapa principal: Áreas KMZ, nombres de
   AdR vecinas, Fluidos KMZ, Etiquetas AdR, Landing points y Sólo rama.
   Comparte el estado con la barra lateral (no duplica configuración).
   - Sólo rama (v1.2): atajo de "Geometría a mostrar = Rama Landing → Ending".
3. Reproducción automática por Año (Acumulado / Solo ese año) con rango,
   Nivel propio, etiquetas AdR, polígonos de Áreas y botones
   ⏮ ▶ ⏸ ⏭ mejorados, más descarga GIF / PPTX / ZIP de PNG.
   - v1.3: los pozos SIN Año (existentes, p. ej. CDEP) ya no se pierden:
     en modo Acumulado aparecen desde el primer cuadro como "Existentes".
     Se agrega un control de conciliación mapa vs animación.
   - v1.4: interruptor "Landing points" (mostrar/ocultar el puntito) y
     control "Grosor de línea". Ambos se aplican también a GIF/PPTX/ZIP.
4. v1.5: mapa principal en modo estable (SVG). Evita el "mapa en blanco"
   cuando el navegador se queda sin contextos WebGL (muchos mapas en la página).

Desmontable: borrar este archivo y los bloques "MEJORAS MAPA (n/8)" de app.py.
"""
from __future__ import annotations

import hashlib
import html as html_lib
import re
import time
from io import BytesIO

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

MAP_ENH_VERSION = "v1.5"

PRIMARY = "#156082"
PRIMARY_BG = "#EAF3F6"
PRIMARY_BORDER = "#8FB6C3"

GROUP_LABEL_STYLES = ["Destacado (nuevo)", "Clásico"]
GROUP_LABEL_STYLE_DEFAULT = GROUP_LABEL_STYLES[0]

# Valores EXACTOS del selectbox "Geometría a mostrar" de app.py.
GEOMETRY_FULL = "Todo completo"
GEOMETRY_BRANCH = "Rama Landing → Ending"

X_LP, Y_LP = "Coord_E-O_LP", "Coord_N-S_LP"
X_EP, Y_EP = "Coord_E-O_EP", "Coord_N-S_EP"
X_BO, Y_BO = "Coord_E-O_Boca", "Coord_N-S_Boca"

EMPTY_GROUPS = {"", "NAN", "NONE", "<NA>", "(VACÍO)", "(VACIO)", "SIN CORRESPONDENCIA", "(SIN ADR)"}

# Año interno para pozos sin Año (existentes): queda antes de cualquier año real.
EXISTING_YEAR = 0

# Grosor de línea de la animación (Plotly, en px).
ANIM_LINE_WIDTH_DEFAULT = 2.0
ANIM_LINE_WIDTH_MIN = 0.5
ANIM_LINE_WIDTH_MAX = 6.0

SS = "map_enh"


# =====================================================================
# UTILIDADES
# =====================================================================
def _hash(obj) -> str:
    return hashlib.md5(repr(obj).encode("utf-8")).hexdigest()


def _darken(hex_color: str, factor: float = 0.55) -> str:
    h = str(hex_color or "").lstrip("#")
    if len(h) != 6:
        return "#444444"
    try:
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    except ValueError:
        return "#444444"
    return "#{:02X}{:02X}{:02X}".format(int(r * factor), int(g * factor), int(b * factor))


def _is_hex(color) -> bool:
    return bool(re.fullmatch(r"#[0-9A-Fa-f]{6}", str(color or "")))


def _pick_xy(df):
    for x_col, y_col in [(X_LP, Y_LP), (X_EP, Y_EP), (X_BO, Y_BO)]:
        if x_col in df.columns and y_col in df.columns:
            return x_col, y_col
    return None, None


def _prep_state(key, default):
    """Restaura valores persistentes antes de crear el widget."""
    if key not in st.session_state:
        st.session_state[key] = st.session_state.get(f"{key}__keep", default)


def _keep_state(*keys):
    for key in keys:
        if key in st.session_state:
            st.session_state[f"{key}__keep"] = st.session_state[key]


def trace_color_map(fig) -> dict:
    """Nombre de traza -> color realmente usado en el mapa."""
    out = {}
    if fig is None:
        return out
    for trace in fig.data:
        name = str(getattr(trace, "name", "") or "").strip()
        if not name or name in out:
            continue
        color = None
        try:
            color = trace.line.color
        except Exception:
            pass
        if not isinstance(color, str):
            try:
                color = trace.marker.color
            except Exception:
                color = None
        if isinstance(color, str) and color.strip():
            out[name] = color
    return out


# =====================================================================
# 1) ETIQUETAS DE AdR DESTACADAS
# =====================================================================
def group_label_style_is_highlight() -> bool:
    return str(st.session_state.get("map_group_label_style", GROUP_LABEL_STYLE_DEFAULT)).startswith("Destacado")


def _group_centers(df, group_col):
    if df is None or df.empty or group_col not in df.columns:
        return pd.DataFrame(columns=["x", "y", "n"])
    x_col, y_col = _pick_xy(df)
    if not x_col:
        return pd.DataFrame(columns=["x", "y", "n"])
    cols = [group_col, x_col, y_col] + (["Pozo DBU"] if "Pozo DBU" in df.columns else [])
    tmp = df[cols].copy()
    tmp[group_col] = tmp[group_col].fillna("").astype(str).str.strip()
    tmp = tmp.loc[~tmp[group_col].str.upper().isin(EMPTY_GROUPS)]
    tmp[x_col] = pd.to_numeric(tmp[x_col], errors="coerce")
    tmp[y_col] = pd.to_numeric(tmp[y_col], errors="coerce")
    tmp = tmp.dropna(subset=[x_col, y_col])
    if tmp.empty:
        return pd.DataFrame(columns=["x", "y", "n"])
    count_col = "Pozo DBU" if "Pozo DBU" in tmp.columns else x_col
    return tmp.groupby(group_col).agg(
        x=(x_col, "median"), y=(y_col, "median"),
        n=(count_col, "nunique" if count_col == "Pozo DBU" else "size"),
    )


def adr_annotations(df, group_col="AdR", label_word="AdR", font_size=12, arrow_len=34):
    """Lista de anotaciones Plotly (sirve para mapas y para frames de animación)."""
    notes = []
    for name, row in _group_centers(df, group_col).iterrows():
        safe = html_lib.escape(str(name))
        notes.append(dict(
            x=float(row["x"]), y=float(row["y"]), xref="x", yref="y",
            text=f"<b>{safe}</b>",
            showarrow=True, arrowhead=2, arrowsize=1, arrowwidth=1.6,
            arrowcolor=PRIMARY, ax=0, ay=-arrow_len,
            bgcolor=PRIMARY, bordercolor="#FFFFFF", borderwidth=1.5, borderpad=4,
            font=dict(color="#FFFFFF", size=font_size, family="Arial"), opacity=0.96,
            hovertext=f"<b>{label_word}: {safe}</b><br>Pozos visibles: {int(row['n']):,}",
            hoverlabel=dict(bgcolor="#FFFFFF", font=dict(color="#111827")),
        ))
    return notes


def add_highlight_group_labels(fig, df_plot, group_col):
    """Reemplazo 'Destacado' de la etiqueta grupal clásica (AdR o Área)."""
    if fig is None or df_plot is None or df_plot.empty:
        return fig
    word = "AdR" if group_col == "AdR" else "Área"
    for note in adr_annotations(df_plot, group_col, word):
        fig.add_annotation(**note)
    return fig


# =====================================================================
# 2) BARRA DE CAPAS RÁPIDAS (comparte estado con la barra lateral)
# =====================================================================
_QUICK_BOOL = [
    ("qb_areas", "show_area_polygons_kmz", "🗺️ Áreas KMZ"),
    ("qb_neighbors", "show_neighbor_adr_names", "🏷️ AdR vecinas"),
    ("qb_fluids", "show_fluidos_polygons_kmz", "💧 Fluidos KMZ"),
    ("qb_landing", "map_show_landing_points", "📍 Landing points"),
]


def _sync_from_quick(quick_key, state_key):
    st.session_state[state_key] = bool(st.session_state.get(quick_key, False))


def _sync_label_from_quick():
    st.session_state["map_group_label_mode"] = "AdR" if st.session_state.get("qb_adr_labels") else "Ninguna"


def _sync_branch_from_quick():
    """
    Sólo rama = atajo de 'Geometría a mostrar = Rama Landing → Ending'.
    Escribe en la MISMA clave del selectbox lateral (map_geometry_mode).
    Al apagarlo, se restaura la geometría que estaba elegida antes.
    """
    current = st.session_state.get("map_geometry_mode", GEOMETRY_FULL)
    if st.session_state.get("qb_branch_only"):
        if current != GEOMETRY_BRANCH:
            st.session_state["map_geometry_mode_prev"] = current
        st.session_state["map_geometry_mode"] = GEOMETRY_BRANCH
    else:
        previous = st.session_state.get("map_geometry_mode_prev", GEOMETRY_FULL)
        st.session_state["map_geometry_mode"] = (
            previous if previous != GEOMETRY_BRANCH else GEOMETRY_FULL
        )


def render_quick_layer_bar():
    """
    Interruptores rápidos encima del mapa. Escriben en las MISMAS claves que la
    barra lateral, por eso el caché de figuras sigue funcionando igual.
    """
    st.session_state.setdefault("map_show_landing_points", False)
    for quick_key, state_key, _label in _QUICK_BOOL:
        st.session_state[quick_key] = bool(st.session_state.get(state_key, False))
    st.session_state["qb_adr_labels"] = (
        str(st.session_state.get("map_group_label_mode", "Ninguna")).strip().upper() == "ADR"
    )
    st.session_state["qb_branch_only"] = (
        str(st.session_state.get("map_geometry_mode", GEOMETRY_FULL)) == GEOMETRY_BRANCH
    )

    with st.container(border=True):
        cols = st.columns([1.0, 1.0, 1.0, 1.05, 1.1, 1.0], gap="small")
        with cols[0]:
            st.toggle(_QUICK_BOOL[0][2], key="qb_areas", on_change=_sync_from_quick,
                      args=("qb_areas", "show_area_polygons_kmz"))
        with cols[1]:
            st.toggle(_QUICK_BOOL[1][2], key="qb_neighbors", on_change=_sync_from_quick,
                      args=("qb_neighbors", "show_neighbor_adr_names"),
                      disabled=not st.session_state.get("show_area_polygons_kmz", False),
                      help="Requiere Áreas KMZ activas.")
        with cols[2]:
            st.toggle(_QUICK_BOOL[2][2], key="qb_fluids", on_change=_sync_from_quick,
                      args=("qb_fluids", "show_fluidos_polygons_kmz"))
        with cols[3]:
            st.toggle("🔵 Etiquetas AdR", key="qb_adr_labels", on_change=_sync_label_from_quick,
                      help="Atajo de 'Etiqueta grupal en mapa = AdR'. Estilo en Configuración MAPA.")
        with cols[4]:
            st.toggle(_QUICK_BOOL[3][2], key="qb_landing", on_change=_sync_from_quick,
                      args=("qb_landing", "map_show_landing_points"),
                      help="Dibuja un punto en el landing point de cada pozo, con el color de su grupo.")
        with cols[5]:
            st.toggle("〰️ Sólo rama", key="qb_branch_only", on_change=_sync_branch_from_quick,
                      help=(
                          "Grafica solo la rama horizontal (Landing → Ending), sin el tramo "
                          "Boca → Landing. Es el atajo de 'Geometría a mostrar = Rama Landing → Ending'. "
                          "Al apagarlo vuelve a la geometría anterior."
                      ))


def add_landing_points(fig, df, fallback_colors=None, marker_size=6):
    """Marcadores en el landing point, con el mismo color que la rama del pozo."""
    if fig is None or df is None or df.empty or X_LP not in df.columns or Y_LP not in df.columns:
        return fig
    if "GrupoColor" not in df.columns:
        return fig
    colors = dict(fallback_colors or {})
    colors.update(trace_color_map(fig))
    work = df[[c for c in ["GrupoColor", X_LP, Y_LP, "Pozo DBU", "Pad", "AdR", "Nivel"] if c in df.columns]].copy()
    work[X_LP] = pd.to_numeric(work[X_LP], errors="coerce")
    work[Y_LP] = pd.to_numeric(work[Y_LP], errors="coerce")
    work = work.dropna(subset=[X_LP, Y_LP])
    if work.empty:
        return fig
    work["GrupoColor"] = work["GrupoColor"].fillna("SIN_DATO").astype(str).str.strip()

    def _txt(col):
        return work[col].fillna("").astype(str) if col in work.columns else pd.Series("", index=work.index)

    work["_hover"] = (
        "<b>" + _txt("Pozo DBU") + "</b><br>Pad: " + _txt("Pad")
        + "<br>AdR: " + _txt("AdR") + "<br>Nivel: " + _txt("Nivel")
        + "<br>" + work["GrupoColor"] + "<br><i>Landing point</i>"
    )
    for group, g in work.groupby("GrupoColor", sort=False):
        color = colors.get(group, "#6B7280")
        fig.add_trace(go.Scattergl(
            x=g[X_LP], y=g[Y_LP], mode="markers", name=f"LP · {group}", showlegend=False,
            marker=dict(size=marker_size, color=color,
                        line=dict(color=_darken(color) if _is_hex(color) else "#374151", width=0.8)),
            hovertext=g["_hover"], hovertemplate="%{hovertext}<extra></extra>",
        ))
    return fig


# =====================================================================
# 3) REPRODUCCIÓN AUTOMÁTICA POR AÑO
# =====================================================================
ANIM_SPEEDS = {"Lenta": 1500, "Normal": 900, "Rápida": 450}
ANIM_MODES = ["Acumulado", "Solo ese año"]
EXPORT_FORMATS = {
    "GIF animado (para insertar en PowerPoint)": "gif",
    "PowerPoint .pptx (GIF + 1 diapositiva por año)": "pptx",
    "ZIP de imágenes PNG (1 por año)": "zip",
}
ANIM_BUTTON_STYLE = dict(
    bgcolor=PRIMARY, bordercolor="#0E405A", borderwidth=1.5,
    font=dict(color="#FFFFFF", size=13, family="Arial Black"),
)


def _anim_base(df, year_col, group_col, include_no_year=True):
    """
    Base liviana: una fila por pozo con coordenadas, año y grupo de color.
    Devuelve (base, stats).
    - Pozos sin Año (existentes): si include_no_year=True quedan con
      _year = EXISTING_YEAR y aparecen desde el primer cuadro en modo Acumulado.
    - Pozos sin coordenadas LP/EP completas: no se pueden dibujar (se informan).
    """
    stats = {"total": 0, "sin_coord": 0, "sin_anio": 0}
    need = [group_col, X_LP, Y_LP, X_EP, Y_EP]
    if df is None or df.empty or any(c not in df.columns for c in need):
        return pd.DataFrame(), stats
    cols = need + [c for c in [year_col, "Pozo DBU", "AdR", "Nivel", "Pad"] if c in df.columns]
    work = df[list(dict.fromkeys(cols))].copy()
    if "Pozo DBU" in work.columns:
        work = work.drop_duplicates(subset=["Pozo DBU"], keep="first")
    stats["total"] = int(len(work))
    for c in [X_LP, Y_LP, X_EP, Y_EP]:
        work[c] = pd.to_numeric(work[c], errors="coerce")
    coord_ok = work[[X_LP, Y_LP, X_EP, Y_EP]].notna().all(axis=1)
    stats["sin_coord"] = int((~coord_ok).sum())
    work = work.loc[coord_ok].copy()
    work["_year"] = (
        pd.to_numeric(work[year_col], errors="coerce") if year_col in work.columns
        else pd.Series(np.nan, index=work.index)
    )
    work["_sin_anio"] = work["_year"].isna()
    stats["sin_anio"] = int(work["_sin_anio"].sum())
    if include_no_year:
        work["_year"] = work["_year"].fillna(EXISTING_YEAR)
    else:
        work = work.loc[~work["_sin_anio"]].copy()
    work["_year"] = work["_year"].astype(int)
    work["_group"] = work[group_col].fillna("SIN_DATO").astype(str).str.strip()
    return work, stats


def _year_slice(base, year, mode):
    if mode == "Acumulado":
        return base.loc[base["_year"] <= year]
    return base.loc[base["_year"] == year]


def _ranges(base, margin=0.06):
    if base is None or base.empty:
        return None, None
    xs = pd.concat([base[X_LP], base[X_EP]])
    ys = pd.concat([base[Y_LP], base[Y_EP]])
    x0, x1, y0, y1 = float(xs.min()), float(xs.max()), float(ys.min()), float(ys.max())
    dx, dy = max(x1 - x0, 1.0), max(y1 - y0, 1.0)
    px_, py_ = max(dx * margin, 300.0), max(dy * margin, 300.0)
    return [x0 - px_, x1 + px_], [y0 - py_, y1 + py_]


def _range_base(base, years, mode):
    if mode == "Acumulado":
        return base.loc[base["_year"] <= years[-1]]
    return base.loc[base["_year"].isin(years)]


def _branch_xy(g):
    n = len(g)
    xs, ys = [None] * (3 * n), [None] * (3 * n)
    xs[0::3], xs[1::3] = g[X_LP].tolist(), g[X_EP].tolist()
    ys[0::3], ys[1::3] = g[Y_LP].tolist(), g[Y_EP].tolist()
    return xs, ys


def _year_text(g):
    """Texto de Año para hover: 'Existente' cuando el pozo no tiene Año."""
    years = g["_year"].astype(str)
    if "_sin_anio" in g.columns:
        years = years.where(~g["_sin_anio"], "Existente (sin Año)")
    return years


def _build_animation(base, groups, colors, years, mode, title_prefix, show_adr, nivel_txt,
                     area_geoms, area_drawer, area_opts, speed_ms, repeats,
                     line_width=ANIM_LINE_WIDTH_DEFAULT, show_lp=True):
    fig = go.Figure()
    if area_geoms and area_drawer is not None:
        fig = area_drawer(
            fig, area_geoms, line_color="#808080", fill_color="rgba(0,0,0,0)",
            line_width=float(area_opts.get("line_width", 1.0)), show_labels=False,
            expand_axis_range=False, max_points_per_polygon=int(area_opts.get("max_points", 1000)),
            force_color=True, max_labels=0,
        )
    n_static = len(fig.data)
    per_year = {y: _year_slice(base, y, mode) for y in years}
    line_width = float(line_width)
    # El punto del landing escala con la línea para mantener la proporción.
    lp_size = max(4.0, line_width * 3.0)

    def _traces(y):
        v = per_year[y]
        out = []
        for grp in groups:
            g = v.loc[v["_group"] == grp]
            n = int(len(g))
            color = colors.get(grp, "#A5A5A5")
            xs, ys = _branch_xy(g) if n else ([], [])
            out.append(go.Scatter(
                x=xs, y=ys, mode="lines", line=dict(color=color, width=line_width),
                name=f"{grp}  ({n:,})", legendgroup=grp, hoverinfo="skip",
            ))
            hover = (
                ("<b>" + g["Pozo DBU"].astype(str) + "</b><br>AdR: "
                 + g.get("AdR", pd.Series("", index=g.index)).astype(str)
                 + "<br>Año: " + _year_text(g)).tolist()
                if n and "Pozo DBU" in g.columns else []
            )
            # La traza de puntos siempre existe (los frames necesitan la misma
            # cantidad de trazas). Sin Landing points queda invisible, pero
            # conserva el hover sobre el inicio de la rama.
            out.append(go.Scatter(
                x=g[X_LP].tolist() if n else [], y=g[Y_LP].tolist() if n else [],
                mode="markers", showlegend=False, legendgroup=grp,
                marker=dict(
                    size=lp_size if show_lp else max(8.0, line_width * 3.0),
                    color=color,
                    opacity=1.0 if show_lp else 0.0,
                    line=dict(color=_darken(color) if _is_hex(color) else "#374151",
                              width=0.7 if show_lp else 0),
                ),
                hovertext=hover, hovertemplate=f"%{{hovertext}}<br>{html_lib.escape(grp)}<extra></extra>",
            ))
        return out

    def _title(y):
        n = int(len(per_year[y]))
        lbl = "acumulado a" if mode == "Acumulado" else "con año"
        return f"<b>{title_prefix} · {lbl} {y}</b> — {n:,} pozos · Nivel: {html_lib.escape(nivel_txt)}"

    def _notes(y):
        return adr_annotations(per_year[y], "AdR", "AdR") if show_adr else []

    for tr in _traces(years[0]):
        fig.add_trace(tr)
    anim_idx = list(range(n_static, len(fig.data)))

    frames, names = [], []
    for rep in range(max(1, int(repeats))):
        for y in years:
            name = str(y) if rep == 0 else f"{y}·{rep + 1}"
            names.append(name)
            frames.append(go.Frame(name=name, data=_traces(y), traces=anim_idx,
                                   layout=go.Layout(title_text=_title(y), annotations=_notes(y))))
    fig.frames = frames

    xr, yr = _ranges(_range_base(base, years, mode))
    play = dict(frame=dict(duration=speed_ms, redraw=True), transition=dict(duration=0),
                fromcurrent=True, mode="immediate")
    jump = dict(frame=dict(duration=0, redraw=True), transition=dict(duration=0), mode="immediate")

    fig.update_layout(
        template="plotly_white", height=760, dragmode="pan", hovermode="closest",
        title=dict(text=_title(years[0]), x=0.01, y=0.985, font=dict(size=15, color=PRIMARY)),
        annotations=_notes(years[0]),
        margin=dict(l=10, r=210, t=50, b=105),
        legend=dict(orientation="v", x=1.01, xanchor="left", y=1, yanchor="top",
                    bgcolor="rgba(255,255,255,0.88)", bordercolor="#C8D8DF", borderwidth=1,
                    title=dict(text="<b>Grupo de color</b>"), itemsizing="constant"),
        updatemenus=[dict(
            type="buttons", direction="left", x=0.0, xanchor="left", y=-0.035, yanchor="top",
            pad=dict(r=10, t=6, l=4, b=4), showactive=False, **ANIM_BUTTON_STYLE,
            buttons=[
                dict(label="⏮ Inicio", method="animate", args=[[names[0]], jump]),
                dict(label="▶ Reproducir", method="animate", args=[None, play]),
                dict(label="⏸ Pausa", method="animate",
                     args=[[None], dict(frame=dict(duration=0, redraw=False), mode="immediate")]),
                dict(label="⏭ Fin", method="animate", args=[[str(years[-1])], jump]),
            ],
        )],
        sliders=[dict(
            active=0, x=0.36, len=0.64, y=-0.035, yanchor="top", pad=dict(t=8),
            bgcolor=PRIMARY_BG, bordercolor=PRIMARY_BORDER, activebgcolor=PRIMARY, tickcolor=PRIMARY,
            currentvalue=dict(prefix="Año: ", font=dict(size=18, color=PRIMARY, family="Arial Black")),
            font=dict(size=11, color="#374151"),
            steps=[dict(label=str(y), method="animate", args=[[str(y)], jump]) for y in years],
        )],
    )
    fig.update_xaxes(range=xr, showgrid=True, gridcolor="#EEF2F5", zeroline=False, tickformat=",.0f", title=None)
    fig.update_yaxes(range=yr, showgrid=True, gridcolor="#EEF2F5", zeroline=False, tickformat=",.0f",
                     title=None, scaleanchor="x", scaleratio=1)
    return fig


# ---------------------------------------------------------------------
# Exportación para PowerPoint (matplotlib + Pillow; python-pptx opcional)
# ---------------------------------------------------------------------
def _export_frames(base, groups, colors, years, mode, title_prefix, show_adr, nivel_txt, area_geoms,
                   dpi=120, line_width=ANIM_LINE_WIDTH_DEFAULT, show_lp=True):
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.collections import LineCollection
    from matplotlib.lines import Line2D
    from matplotlib.ticker import FuncFormatter

    def _mpl_color(c):
        return c if _is_hex(c) else "#A5A5A5"

    # px de Plotly -> puntos de matplotlib (aprox. 0.8).
    mpl_lw = max(0.4, float(line_width) * 0.8)
    mpl_s = max(8.0, (float(line_width) * 2.2) ** 2)

    fig = Figure(figsize=(13.333, 7.5), dpi=dpi, facecolor="white")
    FigureCanvasAgg(fig)
    ax = fig.add_axes([0.035, 0.05, 0.78, 0.83])
    ax.set_aspect("equal", adjustable="datalim")
    ax.grid(True, color="#EEF2F5", linewidth=0.8, zorder=0)
    fmt = FuncFormatter(lambda v, _p: f"{v:,.0f}")
    ax.xaxis.set_major_formatter(fmt)
    ax.yaxis.set_major_formatter(fmt)
    ax.tick_params(labelsize=8, colors="#6B7280")
    for sp in ax.spines.values():
        sp.set_color("#C8D8DF")

    for poly in area_geoms or []:
        if len(poly.get("x", [])) >= 2:
            ax.plot(poly["x"], poly["y"], color="#808080", linewidth=0.8, zorder=1)
        for hole in poly.get("holes_xy", []) or []:
            if len(hole.get("x", [])) >= 2:
                ax.plot(hole["x"], hole["y"], color="#A0A0A0", linewidth=0.6, zorder=1)

    xr, yr = _ranges(_range_base(base, years, mode))
    if xr:
        ax.set_xlim(*xr)
        ax.set_ylim(*yr)

    frames = []
    for idx, y in enumerate(years):
        v = _year_slice(base, y, mode)
        dyn, handles = [], []
        for grp in groups:
            g = v.loc[v["_group"] == grp]
            color = _mpl_color(colors.get(grp, "#A5A5A5"))
            if len(g):
                segs = list(zip(zip(g[X_LP], g[Y_LP]), zip(g[X_EP], g[Y_EP])))
                dyn.append(ax.add_collection(LineCollection(segs, colors=color, linewidths=mpl_lw, zorder=3)))
                if show_lp:
                    dyn.append(ax.scatter(g[X_LP], g[Y_LP], s=mpl_s, c=color, edgecolors=_darken(color),
                                          linewidths=0.5, zorder=4))
            handles.append(Line2D([0], [0], color=color, linewidth=4, label=f"{grp}  ({len(g):,})"))
        if show_adr:
            for name, row in _group_centers(v, "AdR").iterrows():
                dyn.append(ax.annotate(
                    str(name), xy=(row["x"], row["y"]), xytext=(0, 26), textcoords="offset points",
                    ha="center", va="bottom", fontsize=9, fontweight="bold", color="white", zorder=6,
                    bbox=dict(boxstyle="round,pad=0.3", fc=PRIMARY, ec="white", lw=1.2),
                    arrowprops=dict(arrowstyle="-|>", color=PRIMARY, lw=1.4),
                ))
        lbl = "acumulado a" if mode == "Acumulado" else "con año"
        dyn.append(fig.text(0.035, 0.955, f"{title_prefix} · Actividad por año ({mode.lower()})",
                            fontsize=17, fontweight="bold", color=PRIMARY))
        dyn.append(fig.text(0.035, 0.912, f"{len(v):,} pozos {lbl} {y} · Nivel: {nivel_txt} · "
                                          f"Período {years[0]}–{years[-1]}", fontsize=11, color="#4B5563"))
        dyn.append(fig.text(0.815, 0.955, str(y), fontsize=34, fontweight="bold", color=PRIMARY,
                            ha="right", va="top"))
        dyn.append(fig.legend(handles=handles[:18], loc="upper left", bbox_to_anchor=(0.83, 0.88),
                              fontsize=10, title="Grupo de color", title_fontsize=10,
                              frameon=True, edgecolor="#C8D8DF"))
        dyn.append(fig.text(0.83, 0.06, f"Año {idx + 1} de {len(years)}", fontsize=10, color="#6B7280"))
        buf = BytesIO()
        fig.savefig(buf, format="png", dpi=dpi, facecolor="white")
        frames.append((y, buf.getvalue()))
        for artist in dyn:
            artist.remove()
    return frames


# ---------------------------------------------------------------------
# Render SIN matplotlib: solo Pillow (viene siempre con Streamlit).
# ---------------------------------------------------------------------
def _matplotlib_available():
    try:
        import matplotlib  # noqa: F401
        return True
    except Exception:
        return False


def _pil_font(size, bold=False):
    from PIL import ImageFont
    names = (["arialbd.ttf", "Arial Bold.ttf", "DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"] if bold
             else ["arial.ttf", "Arial.ttf", "DejaVuSans.ttf", "LiberationSans-Regular.ttf"])
    for name in names:
        try:
            return ImageFont.truetype(name, size)
        except Exception:
            continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def _rgb(color, default=(165, 165, 165)):
    h = str(color or "").lstrip("#")
    if len(h) == 6:
        try:
            return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
        except ValueError:
            return default
    m = re.match(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)", str(color or ""))
    return tuple(int(v) for v in m.groups()) if m else default


def _export_frames_pil(base, groups, colors, years, mode, title_prefix, show_adr, nivel_txt, area_geoms,
                       line_width=ANIM_LINE_WIDTH_DEFAULT, show_lp=True):
    from PIL import Image, ImageDraw

    W, H = 1600, 900
    L, T, R, B = 95, 130, 1290, 860  # zona del mapa
    f_title, f_sub = _pil_font(30, True), _pil_font(19)
    f_year, f_leg = _pil_font(60, True), _pil_font(17)
    f_leg_t, f_lbl, f_tick = _pil_font(18, True), _pil_font(15, True), _pil_font(13)

    # La imagen exportada es más grande que el mapa en pantalla: se escala el grosor.
    pil_lw = max(1, int(round(float(line_width) * 1.5)))
    pil_r = max(3, int(round(float(line_width) * 2.0)))

    xr, yr = _ranges(_range_base(base, years, mode))
    if not xr:
        return []
    dx, dy = xr[1] - xr[0], yr[1] - yr[0]
    scale = min((R - L) / dx, (B - T) / dy)          # escala 1:1 (igual que el mapa)
    ox = L + ((R - L) - dx * scale) / 2
    oy = T + ((B - T) - dy * scale) / 2

    def px(x, y):
        return ox + (x - xr[0]) * scale, oy + (yr[1] - y) * scale

    # Fondo estático: marco, grilla y polígonos de Áreas.
    static = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(static)
    d.rectangle([L, T, R, B], outline=(200, 216, 223), width=2)
    step = 10 ** max(0, len(str(int(max(dx, dy) / 6))) - 1) * 5
    gx = (int(xr[0] // step) + 1) * step
    while gx < xr[1]:
        x, _ = px(gx, yr[0])
        d.line([(x, T), (x, B)], fill=(238, 242, 245), width=1)
        d.text((x, B + 6), f"{gx:,.0f}", fill=(107, 114, 128), font=f_tick, anchor="mt")
        gx += step
    gy = (int(yr[0] // step) + 1) * step
    while gy < yr[1]:
        _, y = px(xr[0], gy)
        d.line([(L, y), (R, y)], fill=(238, 242, 245), width=1)
        d.text((L - 6, y), f"{gy:,.0f}", fill=(107, 114, 128), font=f_tick, anchor="rm")
        gy += step
    for poly in area_geoms or []:
        rings = [(poly.get("x", []), poly.get("y", []))] + [
            (h.get("x", []), h.get("y", [])) for h in (poly.get("holes_xy", []) or [])
        ]
        for xs, ys in rings:
            pts = [px(x, y) for x, y in zip(xs, ys) if x is not None and y is not None]
            if len(pts) >= 2:
                d.line(pts, fill=(128, 128, 128), width=1)

    frames = []
    for idx, yv in enumerate(years):
        img = static.copy()
        d = ImageDraw.Draw(img)
        v = _year_slice(base, yv, mode)
        legend = []
        for grp in groups:
            g = v.loc[v["_group"] == grp]
            col = _rgb(colors.get(grp, "#A5A5A5"))
            dark = _rgb(_darken("#%02X%02X%02X" % col))
            for x1, y1, x2, y2 in zip(g[X_LP], g[Y_LP], g[X_EP], g[Y_EP]):
                d.line([px(x1, y1), px(x2, y2)], fill=col, width=pil_lw)
            if show_lp:
                for x1, y1 in zip(g[X_LP], g[Y_LP]):
                    cx, cy = px(x1, y1)
                    d.ellipse([cx - pil_r, cy - pil_r, cx + pil_r, cy + pil_r], fill=col, outline=dark)
            legend.append((grp, col, len(g)))

        if show_adr:
            for name, row in _group_centers(v, "AdR").iterrows():
                cx, cy = px(row["x"], row["y"])
                txt = str(name)
                tw = d.textlength(txt, font=f_lbl)
                box = [cx - tw / 2 - 8, cy - 52, cx + tw / 2 + 8, cy - 26]
                d.line([(cx, cy - 26), (cx, cy - 4)], fill=_rgb(PRIMARY), width=2)
                d.polygon([(cx - 5, cy - 11), (cx + 5, cy - 11), (cx, cy - 3)], fill=_rgb(PRIMARY))
                d.rounded_rectangle(box, radius=5, fill=_rgb(PRIMARY), outline="white", width=2)
                d.text((cx, (box[1] + box[3]) / 2), txt, fill="white", font=f_lbl, anchor="mm")

        lbl = "acumulado a" if mode == "Acumulado" else "con año"
        d.text((L, 28), f"{title_prefix} · Actividad por año ({mode.lower()})", fill=_rgb(PRIMARY), font=f_title)
        d.text((L, 74), f"{len(v):,} pozos {lbl} {yv} · Nivel: {nivel_txt} · Período {years[0]}–{years[-1]}",
               fill=(75, 85, 99), font=f_sub)
        d.text((R, 22), str(yv), fill=_rgb(PRIMARY), font=f_year, anchor="ra")
        lx, ly = R + 25, T
        rows = legend[:22]
        d.rounded_rectangle([lx - 10, ly - 10, W - 15, ly + 40 + 28 * len(rows)], radius=8,
                            fill="white", outline=(200, 216, 223), width=2)
        d.text((lx, ly), "Grupo de color", fill=(17, 24, 39), font=f_leg_t)
        for i, (grp, col, n) in enumerate(rows):
            yy = ly + 38 + 28 * i
            d.line([(lx, yy + 9), (lx + 30, yy + 9)], fill=col, width=7)
            name = grp if len(grp) <= 16 else grp[:15] + "…"
            d.text((lx + 40, yy), f"{name} ({n:,})", fill=(17, 24, 39), font=f_leg)
        d.text((R + 25, B - 10), f"Año {idx + 1} de {len(years)}", fill=(107, 114, 128), font=f_sub)

        buf = BytesIO()
        img.save(buf, format="PNG", optimize=True)
        frames.append((yv, buf.getvalue()))
    return frames


def _frames_to_gif(frames, speed_ms):
    from PIL import Image
    imgs = [Image.open(BytesIO(png)).convert("RGB") for _, png in frames]
    pal = [im.quantize(colors=128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for im in imgs]
    durations = [speed_ms] * len(pal)
    durations[-1] = max(speed_ms * 3, 2500)
    out = BytesIO()
    pal[0].save(out, format="GIF", save_all=True, append_images=pal[1:], duration=durations,
                loop=0, optimize=True, disposal=2)
    return out.getvalue()


def _frames_to_zip(frames, prefix):
    import zipfile
    out = BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        for y, png in frames:
            zf.writestr(f"{prefix}_{y}.png", png)
    return out.getvalue()


def _frames_to_pptx(frames, gif_bytes, notes_txt):
    from pptx import Presentation
    from pptx.util import Inches
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    blank = prs.slide_layouts[6]
    s = prs.slides.add_slide(blank)
    s.shapes.add_picture(BytesIO(gif_bytes), 0, 0, width=prs.slide_width, height=prs.slide_height)
    s.notes_slide.notes_text_frame.text = f"{notes_txt}. El GIF se reproduce en modo presentación (F5)."
    for y, png in frames:
        s = prs.slides.add_slide(blank)
        s.shapes.add_picture(BytesIO(png), 0, 0, width=prs.slide_width, height=prs.slide_height)
        s.notes_slide.notes_text_frame.text = f"{notes_txt} · {y}"
    out = BytesIO()
    prs.save(out)
    return out.getvalue()


def _pptx_available():
    try:
        import pptx  # noqa: F401
        return True
    except Exception:
        return False


def _render_export(anim_key, base, groups, colors, years, mode, title_prefix, show_adr, nivel_txt,
                   area_geoms, speed_ms, line_width=ANIM_LINE_WIDTH_DEFAULT, show_lp=True):
    st.markdown("##### 💾 Descargar animación para PowerPoint")
    formats = dict(EXPORT_FORMATS)
    if not _pptx_available():
        formats.pop("PowerPoint .pptx (GIF + 1 diapositiva por año)")
    k_fmt = f"{SS}_anim_export_fmt"
    _prep_state(k_fmt, list(formats)[0])
    if st.session_state.get(k_fmt) not in formats:
        st.session_state[k_fmt] = list(formats)[0]

    c1, c2, c3 = st.columns([2.2, 1.1, 1.3])
    with c1:
        fmt_label = st.selectbox("Formato", list(formats), key=k_fmt, label_visibility="collapsed")
    _keep_state(k_fmt)
    fmt = formats[fmt_label]
    exp_key = (anim_key, fmt)
    cache = st.session_state.setdefault(f"{SS}_anim_export", {})

    with c2:
        prepare = st.button("⚙️ Preparar archivo", key=f"{SS}_anim_export_btn", width="stretch")
    if prepare and exp_key not in cache:
        t0 = time.perf_counter()
        with st.spinner(f"Generando {len(years)} imágenes ({fmt.upper()})..."):
            try:
                if _matplotlib_available():
                    frames = _export_frames(base, groups, colors, years, mode, title_prefix, show_adr,
                                            nivel_txt, area_geoms, line_width=line_width, show_lp=show_lp)
                else:
                    frames = _export_frames_pil(base, groups, colors, years, mode, title_prefix, show_adr,
                                                nivel_txt, area_geoms, line_width=line_width, show_lp=show_lp)
            except Exception as exc:
                st.error(f"No se pudo generar el archivo: {exc}")
                return
            if not frames:
                st.warning("No hay datos con coordenadas para exportar.")
                return
            if fmt == "gif":
                payload = _frames_to_gif(frames, speed_ms)
            elif fmt == "zip":
                payload = _frames_to_zip(frames, "actividad")
            else:
                payload = _frames_to_pptx(frames, _frames_to_gif(frames, speed_ms),
                                          f"{title_prefix} · {mode} · Nivel: {nivel_txt}")
        cache.clear()
        cache[exp_key] = (payload, round(time.perf_counter() - t0, 1))

    entry = cache.get(exp_key)
    with c3:
        if entry is None:
            st.button("⬇️ Descargar", key=f"{SS}_anim_dl_disabled", width="stretch", disabled=True)
        else:
            mime = {"gif": "image/gif", "zip": "application/zip",
                    "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation"}[fmt]
            tag = re.sub(r"[^A-Za-z0-9]+", "", nivel_txt)[:30] or "Todos"
            st.download_button(
                f"⬇️ Descargar {fmt.upper()}", data=entry[0],
                file_name=f"actividad_{mode.replace(' ', '')}_{years[0]}-{years[-1]}_{tag}.{fmt}",
                mime=mime, key=f"{SS}_anim_dl", width="stretch", type="primary",
            )
    if entry is not None:
        st.caption(f"✅ Archivo listo ({len(entry[0]) / 1e6:.1f} MB, generado en {entry[1]} s).")
    else:
        st.caption("Pulsá **Preparar archivo**. Si cambiás años, Nivel, grosor, landing points o filtros, "
                   "hay que prepararlo de nuevo.")
    st.caption("En PowerPoint: *Insertar → Imágenes → Este dispositivo* y elegí el GIF. Se reproduce en F5.")


def _render_anim_reconciliation(stats, n_animados, include_no_year, mode):
    """Conciliación: pozos del mapa vs pozos que entran en la animación."""
    partes = [f"Mapa: <b>{stats['total']:,}</b> pozos", f"Animación: <b>{n_animados:,}</b>"]
    if stats["sin_anio"]:
        if include_no_year and mode == "Acumulado":
            partes.append(f"{stats['sin_anio']:,} sin Año incluidos como <b>Existentes</b> desde el inicio")
        elif include_no_year:
            partes.append(f"{stats['sin_anio']:,} sin Año no se ven en 'Solo ese año'")
        else:
            partes.append(f"{stats['sin_anio']:,} sin Año <b>excluidos</b>")
    if stats["sin_coord"]:
        partes.append(f"{stats['sin_coord']:,} sin coordenadas LP/EP (no se pueden dibujar)")
    faltan = stats["total"] - n_animados
    tone = ("#FFF4E5", "#E67E22") if faltan > 0 else ("#EAF7EA", "#2E7D32")
    st.markdown(
        f"<div style='margin:0.2rem 0 0.6rem 0;padding:0.45rem 0.7rem;border-left:4px solid {tone[1]};"
        f"background:{tone[0]};border-radius:6px;font-size:0.85rem;color:#1F2937;'>"
        f"{'⚠️' if faltan > 0 else '✅'} " + " · ".join(partes) + "</div>",
        unsafe_allow_html=True,
    )


def _anim_body(df, color_df, fig_ref, fallback_colors, sort_key, nivel_order_fn, title_prefix,
               kmz_loader, area_drawer, area_kmz_path):
    with st.expander("▶️ Reproducción automática por Año (para presentar)", expanded=False):
        st.caption(
            "Recorre la columna **Año** del inventario filtrado. "
            "**Acumulado** muestra cómo se va desarrollando el campo; **Solo ese año** muestra la actividad anual. "
            "Usa los mismos colores que el mapa principal."
        )
        k = {n: f"{SS}_anim_{n}" for n in
             ["on", "mode", "speed", "from", "to", "niv", "adr", "areas", "rep", "exist", "lp", "lw"]}
        _prep_state(k["exist"], True)
        include_no_year = bool(st.session_state[k["exist"]])

        base_all, stats = _anim_base(color_df, "Año", "GrupoColor", include_no_year=include_no_year)
        years_all = (
            sorted(int(y) for y in base_all["_year"].unique() if int(y) != EXISTING_YEAR)
            if not base_all.empty else []
        )
        if base_all.empty or not years_all:
            st.info("No hay pozos con Año y coordenadas LP/EP completas en la selección actual.")
            _render_anim_reconciliation(stats, 0, include_no_year, "Acumulado")
            return

        niveles_all = base_all["Nivel"].dropna().astype(str).unique().tolist() if "Nivel" in base_all.columns else []
        try:
            niveles_all = sorted(niveles_all, key=lambda v: (nivel_order_fn(v), str(v))) if nivel_order_fn else sorted(niveles_all)
        except Exception:
            niveles_all = sorted(niveles_all)

        _prep_state(k["on"], False)
        _prep_state(k["mode"], ANIM_MODES[0])
        _prep_state(k["speed"], "Normal")
        _prep_state(k["from"], years_all[0])
        _prep_state(k["to"], years_all[-1])
        _prep_state(k["niv"], [])
        _prep_state(k["adr"], True)
        _prep_state(k["areas"], True)
        _prep_state(k["rep"], 1)
        _prep_state(k["lp"], True)
        _prep_state(k["lw"], ANIM_LINE_WIDTH_DEFAULT)
        if st.session_state[k["from"]] not in years_all:
            st.session_state[k["from"]] = years_all[0]
        if st.session_state[k["to"]] not in years_all:
            st.session_state[k["to"]] = years_all[-1]
        st.session_state[k["niv"]] = [n for n in st.session_state[k["niv"]] if n in niveles_all]
        if st.session_state[k["mode"]] not in ANIM_MODES:
            st.session_state[k["mode"]] = ANIM_MODES[0]
        if st.session_state[k["speed"]] not in ANIM_SPEEDS:
            st.session_state[k["speed"]] = "Normal"
        try:
            lw_now = float(st.session_state[k["lw"]])
        except Exception:
            lw_now = ANIM_LINE_WIDTH_DEFAULT
        st.session_state[k["lw"]] = min(max(lw_now, ANIM_LINE_WIDTH_MIN), ANIM_LINE_WIDTH_MAX)

        r1 = st.columns([1.1, 1.2, 1.0, 1.0, 1.0])
        with r1[0]:
            on = st.toggle("Generar animación", key=k["on"],
                           help="Se arma una sola vez y se reproduce en el navegador, sin recalcular la app.")
        with r1[1]:
            mode = st.radio("Modo", ANIM_MODES, key=k["mode"], horizontal=True)
        with r1[2]:
            speed = st.selectbox("Velocidad", list(ANIM_SPEEDS), key=k["speed"])
        with r1[3]:
            y_from = st.selectbox("Desde año", years_all, key=k["from"])
        with r1[4]:
            y_to = st.selectbox("Hasta año", years_all, key=k["to"])

        r2 = st.columns([2.2, 1.1, 0.95, 0.95, 0.9])
        with r2[0]:
            niveles = st.multiselect("Nivel de la animación", niveles_all, key=k["niv"],
                                     placeholder="Todos los niveles")
        with r2[1]:
            st.markdown("<div style='height:1.75rem'></div>", unsafe_allow_html=True)
            st.toggle("Incluir existentes (sin Año)", key=k["exist"],
                      help=(
                          "Pozos sin Año (p. ej. CDEP / ya desarrollados). En modo Acumulado "
                          "aparecen desde el primer cuadro, así el último año coincide con el mapa."
                      ))
        with r2[2]:
            st.markdown("<div style='height:1.75rem'></div>", unsafe_allow_html=True)
            show_adr = st.toggle("Nombre del AdR", key=k["adr"])
        with r2[3]:
            st.markdown("<div style='height:1.75rem'></div>", unsafe_allow_html=True)
            show_areas = st.toggle("Polígonos Áreas", key=k["areas"])
        with r2[4]:
            repeats = st.selectbox("Repetir", [1, 2, 3], key=k["rep"],
                                   format_func=lambda n: "1 vez" if n == 1 else f"{n} veces")

        # Fila 3: estilo de las ramas.
        r3 = st.columns([1.1, 2.4, 2.5])
        with r3[0]:
            st.markdown("<div style='height:1.75rem'></div>", unsafe_allow_html=True)
            show_lp = st.toggle("📍 Landing points", key=k["lp"],
                                help="Muestra u oculta el puntito al inicio de cada rama (landing point).")
        with r3[1]:
            line_width = st.slider("Grosor de línea", ANIM_LINE_WIDTH_MIN, ANIM_LINE_WIDTH_MAX,
                                   step=0.5, key=k["lw"],
                                   help="Grosor de las ramas en la animación y en GIF / PPTX / ZIP.")
        _keep_state(*k.values())

        if y_from > y_to:
            y_from, y_to = y_to, y_from
            st.caption("ℹ️ Rango invertido: se ordenó automáticamente.")
        years = [y for y in years_all if y_from <= y <= y_to]
        base = base_all if not niveles else base_all.loc[base_all["Nivel"].astype(str).isin(niveles)]
        nivel_txt = ", ".join(niveles) if niveles else "Todos"

        n_animados = int(len(_year_slice(base, years[-1], mode))) if years else 0
        if mode == "Acumulado" and not niveles:
            _render_anim_reconciliation(stats, n_animados, include_no_year, mode)

        if not on:
            st.caption(f"Se reproducirán {len(years)} años ({y_from}–{y_to}) · Nivel: {nivel_txt} · "
                       f"modo {mode.lower()}. Activá **Generar animación**.")
            return
        if base.empty or not years:
            st.warning("Sin pozos para el rango y Nivel elegidos.")
            return

        colors = dict(fallback_colors or {})
        colors.update(trace_color_map(fig_ref))
        groups = sorted(base["_group"].unique().tolist(), key=sort_key or str)

        area_geoms, area_opts = [], {
            "line_width": float(st.session_state.get("area_polygons_line_width", 1.0)),
            "max_points": int(st.session_state.get("area_polygons_max_points", 1000)),
        }
        if show_areas and kmz_loader is not None and area_kmz_path is not None:
            try:
                geoms, msg = kmz_loader(str(area_kmz_path), st.session_state.get("area_polygons_target_epsg", "EPSG:22182"))
                if msg:
                    st.warning(f"Áreas KMZ: {msg}")
                else:
                    area_geoms = geoms or []
            except Exception as exc:
                st.warning(f"Áreas KMZ: {exc}")

        speed_ms = ANIM_SPEEDS[speed]
        anim_key = _hash((len(base), tuple(base["Pozo DBU"].astype(str).head(5000)) if "Pozo DBU" in base.columns else len(base),
                          tuple(groups), tuple(sorted(colors.items())), tuple(years), mode, speed_ms, repeats,
                          bool(show_adr), len(area_geoms), area_opts["line_width"], nivel_txt,
                          include_no_year, bool(show_lp), float(line_width)))
        cache = st.session_state.setdefault(f"{SS}_anim_cache", {})
        fig = cache.get(anim_key)
        if fig is None:
            with st.spinner(f"Armando animación de {len(years)} años..."):
                fig = _build_animation(base, groups, colors, years, mode, title_prefix, bool(show_adr),
                                       nivel_txt, area_geoms, area_drawer, area_opts, speed_ms, repeats,
                                       line_width=float(line_width), show_lp=bool(show_lp))
            cache.clear()
            cache[anim_key] = fig

        st.plotly_chart(fig, width="stretch", key=f"{SS}_anim_chart",
                        config={"scrollZoom": True, "displaylogo": False})
        st.caption(f"{y_from}–{y_to} · {mode} · Nivel: {nivel_txt} · {len(base):,} pozos animables. "
                   "Tip: F11 para pantalla completa.")

        _render_export(anim_key, base, groups, colors, years, mode, title_prefix, bool(show_adr),
                       nivel_txt, area_geoms, speed_ms,
                       line_width=float(line_width), show_lp=bool(show_lp))


_ANIM_RUNNER = st.fragment(_anim_body) if hasattr(st, "fragment") else _anim_body


def render_year_animation(df, color_df, fig_ref=None, fallback_colors=None, sort_key=None,
                          nivel_order_fn=None, title_prefix="Inventario", kmz_loader=None,
                          area_drawer=None, area_kmz_path=None):
    """Punto de entrada. Corre como fragmento: sus controles no recalculan la app."""
    _ANIM_RUNNER(df, color_df, fig_ref, fallback_colors, sort_key, nivel_order_fn, title_prefix,
                 kmz_loader, area_drawer, area_kmz_path)


# =====================================================================
# 4) MODO ESTABLE: SCATTERGL -> SCATTER (SVG)
# =====================================================================
# El navegador permite ~16 contextos WebGL por página. La app dibuja muchos
# mapas con Scattergl (Mapa, Gun Barrel, EUR, GOR, EUR PoTi...). Cuando se
# supera el límite, el navegador "apaga" los más viejos: el mapa queda en
# blanco aunque los ejes y las etiquetas (SVG) se sigan viendo.
SVG_MAX_POINTS = 250_000


def _trace_points(trace):
    try:
        x = getattr(trace, "x", None)
        return len(x) if x is not None else 0
    except Exception:
        return 0


def force_svg_traces(fig, max_points=SVG_MAX_POINTS):
    """
    Convierte las trazas Scattergl (WebGL) en Scatter (SVG).
    No cambia colores, hover ni datos. Si la figura es enorme
    (más de max_points puntos), la deja como está para no perder velocidad.
    """
    if fig is None or not getattr(fig, "data", None):
        return fig
    if not st.session_state.get("map_render_svg", True):
        return fig
    if not any(getattr(t, "type", "") == "scattergl" for t in fig.data):
        return fig
    if sum(_trace_points(t) for t in fig.data) > int(max_points):
        return fig
    new_data = []
    for trace in fig.data:
        if getattr(trace, "type", "") == "scattergl":
            props = trace.to_plotly_json()
            props.pop("type", None)
            props.pop("uid", None)
            try:
                new_data.append(go.Scatter(**props))
            except Exception:
                new_data.append(trace)
        else:
            new_data.append(trace)
    return go.Figure(data=new_data, layout=fig.layout, frames=fig.frames)


# =====================================================================
# ENTORNO / VERSIÓN
# =====================================================================
def render_environment_caption():
    import sys

    def _ok(mod):
        try:
            __import__(mod)
            return "✅"
        except Exception:
            return "—"

    st.caption(
        f"Mejoras de mapa {MAP_ENH_VERSION} · Python {sys.version.split()[0]} · "
        f"pyproj {_ok('pyproj')} · matplotlib {_ok('matplotlib')} (opcional) · python-pptx {_ok('pptx')}"
    )
