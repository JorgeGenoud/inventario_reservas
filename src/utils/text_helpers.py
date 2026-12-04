import pandas as pd


def build_dynamic_title(
    df: pd.DataFrame,
    color_mode: str,
    category_mode: str
) -> str:
    """
    Título dinámico:
    - incluye Área si hay una sola
    - incluye Fluido Principal si hay uno solo
    - incluye Trimestre si hay uno solo
    - incluye Ejercicio si hay uno solo
    - incluye Nivel si hay uno solo
    - siempre agrega Categoría y Color por
    """
    parts = []

    if not df.empty:
        if "Area" in df.columns:
            areas = df["Area"].dropna().astype(str).unique().tolist()
            if len(areas) == 1:
                parts.append(f"Área: {areas[0]}")

        if "Fluido Principal" in df.columns:
            fluidos = df["Fluido Principal"].dropna().astype(str).unique().tolist()
            if len(fluidos) == 1:
                parts.append(f"Fluido Principal: {fluidos[0]}")

        if "Trimestre" in df.columns:
            trimestres = df["Trimestre"].dropna().astype(str).unique().tolist()
            if len(trimestres) == 1:
                parts.append(f"Trimestre: {trimestres[0]}")

        if "Ejercicio" in df.columns:
            ejercicios = df["Ejercicio"].dropna().astype(str).unique().tolist()
            if len(ejercicios) == 1:
                parts.append(f"Ejercicio: {ejercicios[0]}")

        if "Nivel" in df.columns:
            niveles = df["Nivel"].dropna().astype(str).unique().tolist()
            if len(niveles) == 1:
                parts.append(f"Nivel: {niveles[0]}")

    parts.append(f"Categoría: {category_mode}")
    parts.append(f"Color por: {color_mode}")

    return " | ".join(parts)