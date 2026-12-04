import pandas as pd
import plotly.graph_objects as go
DEFAULT_GUN_LANDING_ORDER = ['BerrS', 'COC', 'COC_2', 'OS1']
DEFAULT_CATEGORY_COLORS = {'PD':'#6DF000','PDNP':'#00B050','PND':'#7030A0','PRO':'#FFC000','POS':'#5B9BD5','C1':'#A5A5A5','C2':'#7F6000','C3':'#4472C4','UPS':'#9E480E'}
DEFAULT_LANDING_COLORS = {'BerrS':'#92D050','COC':'#F4B183','COC_2':'#9DC3E6','OS1':'#FFD966'}
FALLBACK_COLORS = ['#4472C4', '#ED7D31', '#A5A5A5', '#FFC000', '#70AD47']

def _build_color_map(values, mode):
    unique_values=[v for v in pd.Series(values).dropna().unique().tolist()]
    base_map=DEFAULT_CATEGORY_COLORS.copy() if mode.upper()=='CAT_RES' else DEFAULT_LANDING_COLORS.copy()
    color_map={}; idx=0
    for value in unique_values:
        if value in base_map: color_map[value]=base_map[value]
        else:
            color_map[value]=FALLBACK_COLORS[idx % len(FALLBACK_COLORS)]
            idx += 1
    return color_map

def build_band_map(landing_order):
    band_map={}
    for i, landing in enumerate(landing_order, start=1):
        band_map[landing]=i*15 + 15*(i-1)
    return band_map

def build_gun_barrel_figure(wells_df, landing_order, color_mode='LANDING', label_mode='PAD', label_size=10, point_size=12, show_grid=True, highlight_changes=True):
    fig=go.Figure()
    df=wells_df.copy()
    if not landing_order: landing_order = DEFAULT_GUN_LANDING_ORDER.copy()
    df=df[df['Nivel'].isin(landing_order)].copy()
    if df.empty:
        fig.update_layout(template='plotly_white', height=620, margin=dict(l=20,r=20,t=20,b=20), showlegend=False)
        fig.add_annotation(text='Sin datos para Gun Barrel con los filtros actuales', showarrow=False, x=0.5, y=0.5, xref='paper', yref='paper')
        return fig
    band_map=build_band_map(landing_order)
    df['GunY']=df['Nivel'].map(band_map)
    if label_mode.upper()=='PAD': df['GunLabel']=df['Pad'].astype(str)
    elif label_mode.upper()=='POZO': df['GunLabel']=df['Pozo DBU'].astype(str)
    else: df['GunLabel']=''
    df['ColorGroup']=df['Categoria_Activa'] if color_mode.upper()=='CAT_RES' else df['Nivel']
    color_map=_build_color_map(df['ColorGroup'], color_mode)
    for landing in landing_order:
        if landing in band_map:
            fig.add_hline(y=band_map[landing], line_width=1, line_dash='dot', line_color='lightgray')
    for group_name in df['ColorGroup'].dropna().astype(str).unique().tolist():
        sub=df[df['ColorGroup'].astype(str)==str(group_name)].copy()
        fig.add_trace(go.Scatter(
            x=sub['Coord_E-O_LP'], y=sub['GunY'],
            mode='markers+text' if label_mode.upper()!='NINGUNA' else 'markers',
            text=sub['GunLabel'] if label_mode.upper()!='NINGUNA' else None,
            textposition='top center', textfont=dict(size=label_size),
            marker=dict(size=point_size, color=color_map.get(group_name, '#4472C4'), line=dict(width=1, color='white')),
            hovertext=[f"Pozo: {r['Pozo DBU']} | Pad: {r['Pad']} | Landing: {r['Nivel']} | Cat: {r['Categoria_Activa']} | Zona: {r['Zona']} | Año: {r['Año']} | Cambio: {r['CambioDetalle']}" for _, r in sub.iterrows()],
            hovertemplate='%{hovertext}<extra></extra>',
            name=str(group_name), showlegend=True))
    if highlight_changes:
        chg=df[df['CambioFlag']==True].copy()
        if not chg.empty:
            fig.add_trace(go.Scatter(x=chg['Coord_E-O_LP'], y=chg['GunY'], mode='markers', marker=dict(size=point_size+5, color='rgba(0,0,0,0)', line=dict(color='#111111', width=2.3)), hoverinfo='skip', showlegend=False))
    x_vals=pd.to_numeric(df['Coord_E-O_LP'], errors='coerce').dropna()
    x_pad=max((x_vals.max()-x_vals.min())*0.03, 50) if len(x_vals)>1 else 100
    x_range=[x_vals.min()-x_pad, x_vals.max()+x_pad] if not x_vals.empty else None
    y_vals=[band_map[x] for x in landing_order if x in band_map]
    y_range=[min(y_vals)-15, max(y_vals)+15] if y_vals else None
    fig.update_layout(template='plotly_white', height=720, margin=dict(l=20,r=20,t=20,b=20), legend_title='Leyenda', legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='left', x=0, bgcolor='rgba(255,255,255,0.75)'), showlegend=True)
    fig.update_xaxes(title='Coord_E-O_LP', showgrid=show_grid, gridcolor='rgba(180, 180, 180, 0.30)', range=x_range)
    fig.update_yaxes(title='Bandas LANDING', tickmode='array', tickvals=y_vals, ticktext=[x for x in landing_order if x in band_map], showgrid=False, zeroline=False, range=y_range)
    return fig
