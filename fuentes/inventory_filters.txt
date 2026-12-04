import pandas as pd


def apply_inventory_filters(
    df,
    areas=None,
    ejercicios=None,
    fluidos=None,
    archivo_fuente=None,
    trimestres=None,
    niveles=None,
    categorias=None,
    pads=None,
    pozos=None,
    anios=None,
    zonas=None,
    cambios=None,
    solo_con_cambio=False,
):
    """
    Aplica filtros sobre el dataframe del inventario.
    """

    if df is None or df.empty:
        return df

    filtered = df.copy()

    if areas and "Area" in filtered.columns:
        filtered = filtered[
            filtered["Area"].astype(str).isin(map(str, areas))
        ]

    if ejercicios and "Ejercicio" in filtered.columns:
        filtered = filtered[
            filtered["Ejercicio"].astype(str).isin(map(str, ejercicios))
        ]

    if fluidos and "Fluido Principal" in filtered.columns:
        filtered = filtered[
            filtered["Fluido Principal"].astype(str).isin(map(str, fluidos))
        ]

    if archivo_fuente and "Archivo_Origen" in filtered.columns:
        filtered = filtered[
            filtered["Archivo_Origen"].astype(str).isin(map(str, archivo_fuente))
        ]

    if trimestres and "Trimestre" in filtered.columns:
        filtered = filtered[
            filtered["Trimestre"].astype(str).isin(map(str, trimestres))
        ]

    if niveles and "Nivel" in filtered.columns:
        filtered = filtered[
            filtered["Nivel"].astype(str).isin(map(str, niveles))
        ]

    if categorias and "Categoria_Activa" in filtered.columns:
        filtered = filtered[
            filtered["Categoria_Activa"].astype(str).isin(map(str, categorias))
        ]

    if pads and "Pad" in filtered.columns:
        filtered = filtered[
            filtered["Pad"].astype(str).isin(map(str, pads))
        ]

    if pozos and "Pozo DBU" in filtered.columns:
        filtered = filtered[
            filtered["Pozo DBU"].astype(str).isin(map(str, pozos))
        ]

    if anios and "Año" in filtered.columns:
        anios_norm = pd.to_numeric(pd.Series(anios), errors="coerce").dropna().astype(int).tolist()

        filtered = filtered[
            pd.to_numeric(filtered["Año"], errors="coerce")
            .astype("Int64")
            .isin(anios_norm)
        ]

    if zonas and "Zona" in filtered.columns:
        filtered = filtered[
            filtered["Zona"].astype(str).isin(map(str, zonas))
        ]

    if cambios and "CambioDetalle" in filtered.columns:
        filtered = filtered[
            filtered["CambioDetalle"].astype(str).isin(map(str, cambios))
        ]

    return filtered