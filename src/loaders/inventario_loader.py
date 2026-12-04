from pathlib import Path
import pandas as pd
import re
import warnings
from functools import lru_cache

# ==========================================================
# CONFIGURACION
# ==========================================================
MULTI_SHEET_NAME = "Inventario-Crono"
MULTI_HEADER_ROW = 1  # fila 2 en Excel (0-based en pandas)

LEGACY_SHEET_NAME = "DATOS"
INICIO_SHEET_NAME = "Inicio"

REQUIRED_COLUMNS = [
    "Pozo DBU",
    "Pad",
    "Nivel",
    "Zona",
    "CatRes_Previa",
    "CatRes_Nueva",
    "Año",
    "Coord_E-O_Boca",
    "Coord_N-S_Boca",
    "Coord_E-O_LP",
    "Coord_N-S_LP",
    "Coord_E-O_EP",
    "Coord_N-S_EP",
]

OPTIONAL_COLUMNS = [
    "PEM",
    "Grosor",
    "Area",
    "UMR ID",
    "Ejercicio",
    "Fluido Principal",
    "Trimestre",
    "Archivo_Origen",
    "CatRes_PRMS_Previa",
    "CatRes_PRMS_Nueva",
    "AdR",
    "Fin de Concesión",
]


def _is_excel_file(path):
    path = Path(path)
    if not path.is_file():
        return False
    if path.name.startswith("~$"):
        return False
    return path.suffix.lower() in [".xlsx", ".xlsm"]


def _list_excel_files(folder_or_file):
    p = Path(folder_or_file)
    if p.is_file():
        return [p] if _is_excel_file(p) else []
    if p.is_dir():
        files = []
        for ext in ("*.xlsx", "*.xlsm"):
            files.extend(p.glob(ext))
        return [f for f in files if _is_excel_file(f)]
    return []


def _safe_read_excel(*args, **kwargs):
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", category=UserWarning, module="openpyxl")
        return pd.read_excel(*args, **kwargs)


def _safe_excel_file(excel_path):
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", category=UserWarning, module="openpyxl")
        return pd.ExcelFile(excel_path, engine="openpyxl")


def _excel_col_letter_to_index(col_letter):
    col_letter = str(col_letter).strip().upper()
    idx = 0
    for char in col_letter:
        idx = idx * 26 + (ord(char) - ord("A") + 1)
    return idx - 1


@lru_cache(maxsize=256)
def _get_workbook_info(excel_path_str):
    excel_path = Path(excel_path_str)
    info = {
        "sheet_names": [],
        "Area": None,
        "Fluido Principal": None,
        "Trimestre": None,
        "UMR ID": None,
        "AdR": None,
        "Fin de Concesión": None,
    }

    try:
        xl = _safe_excel_file(excel_path)
        info["sheet_names"] = xl.sheet_names

        if INICIO_SHEET_NAME in xl.sheet_names:
            inicio_info_df = _safe_read_excel(
                excel_path,
                sheet_name=INICIO_SHEET_NAME,
                header=None,
                usecols="B:D",
                nrows=4,
                engine="openpyxl",
            )

            # B1: Area
            if len(inicio_info_df) >= 1:
                val = inicio_info_df.iloc[0, 0]
                if pd.notna(val):
                    val = str(val).strip()
                    info["Area"] = val if val else None

            # B2: Fluido Principal
            if len(inicio_info_df) >= 2:
                val = inicio_info_df.iloc[1, 0]
                if pd.notna(val):
                    val = str(val).strip()
                    info["Fluido Principal"] = val if val else None

            # B3: Trimestre
            if len(inicio_info_df) >= 3:
                val = inicio_info_df.iloc[2, 0]
                if pd.notna(val):
                    val = str(val).strip()
                    info["Trimestre"] = val if val else None

            # D4: UMR ID
            if len(inicio_info_df) >= 4 and inicio_info_df.shape[1] >= 3:
                val = inicio_info_df.iloc[3, 2]
                if pd.notna(val):
                    val = str(val).strip()
                    info["UMR ID"] = val if val else None

            area_lookup = info["Area"]
            if area_lookup:
                x_idx = _excel_col_letter_to_index("X")
                v_idx = _excel_col_letter_to_index("V")
                y_idx = _excel_col_letter_to_index("Y")
                max_idx = max(v_idx, x_idx, y_idx)

                lookup_df = _safe_read_excel(
                    excel_path,
                    sheet_name=INICIO_SHEET_NAME,
                    header=None,
                    usecols=range(0, max_idx + 1),
                    engine="openpyxl",
                )

                if not lookup_df.empty and x_idx in lookup_df.columns:
                    x_series = (
                        lookup_df.iloc[:, x_idx]
                        .astype(str)
                        .str.strip()
                        .replace({"nan": None, "None": None, "": None})
                    )
                    mask = x_series == str(area_lookup).strip()

                    if mask.any():
                        first_idx = mask[mask].index[0]
                        adr_val = lookup_df.iloc[first_idx, v_idx] if v_idx < lookup_df.shape[1] else None
                        fin_val = lookup_df.iloc[first_idx, y_idx] if y_idx < lookup_df.shape[1] else None

                        if pd.notna(adr_val):
                            adr_text = str(adr_val).strip()
                            info["AdR"] = adr_text if adr_text else None

                        if pd.notna(fin_val):
                            fin_dt = pd.to_datetime(fin_val, errors="coerce")
                            info["Fin de Concesión"] = fin_dt if pd.notna(fin_dt) else str(fin_val).strip()
    except Exception:
        pass

    return info


def _has_sheet(excel_path, sheet_name):
    return sheet_name in _get_workbook_info(str(Path(excel_path)))["sheet_names"]


def _read_area_from_inicio(excel_path):
    return _get_workbook_info(str(Path(excel_path)))["Area"]


def _read_fluido_principal_from_inicio(excel_path):
    return _get_workbook_info(str(Path(excel_path)))["Fluido Principal"]


def _read_trimestre_from_inicio(excel_path):
    return _get_workbook_info(str(Path(excel_path)))["Trimestre"]

def _read_umr_id_from_inicio(excel_path):
    return _get_workbook_info(str(Path(excel_path)))["UMR ID"]

def _read_adr_from_inicio(excel_path):
    return _get_workbook_info(str(Path(excel_path)))["AdR"]


def _read_fin_concesion_from_inicio(excel_path):
    return _get_workbook_info(str(Path(excel_path)))["Fin de Concesión"]


def _extract_ejercicio_from_filename(excel_path):
    stem = Path(excel_path).stem
    match = re.search(r"(Q.*)$", stem, flags=re.IGNORECASE)
    if match:
        return match.group(1).strip()
    return None


def _compute_grosor(df):
    if "Nivel" not in df.columns:
        df["Grosor"] = 2.8
        return df

    niveles = sorted([
        str(v).strip() for v in df["Nivel"].dropna().astype(str).unique().tolist() if str(v).strip() != ""
    ])
    escala_base = [2.2, 2.8, 3.4, 4.0, 4.6, 5.2, 5.8, 6.4]
    grosor_map = {}
    for i, nivel in enumerate(niveles):
        grosor_map[nivel] = escala_base[i] if i < len(escala_base) else escala_base[-1] + 0.5 * (i - len(escala_base) + 1)

    df["Grosor"] = df["Nivel"].astype(str).str.strip().map(grosor_map).fillna(2.8)
    return df


def _normalize_dataframe(
    df,
    source_file,
    area_value=None,
    ejercicio_value=None,
    fluido_principal_value=None,
    trimestre_value=None,
    umr_id_value=None,
    adr_value=None,
    fin_concesion_value=None
):
    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]

    for col in REQUIRED_COLUMNS:
        if col not in df.columns:
            df[col] = None
    for col in OPTIONAL_COLUMNS:
        if col not in df.columns:
            df[col] = None

    if area_value is not None:
        df["Area"] = df["Area"].fillna(area_value)
    if ejercicio_value is not None:
        df["Ejercicio"] = df["Ejercicio"].fillna(ejercicio_value)
    if fluido_principal_value is not None:
        df["Fluido Principal"] = df["Fluido Principal"].fillna(fluido_principal_value)
    if trimestre_value is not None:
        df["Trimestre"] = df["Trimestre"].fillna(trimestre_value)
    if umr_id_value is not None:
        df["UMR ID"] = df["UMR ID"].fillna(umr_id_value)
    if adr_value is not None:
        df["AdR"] = df["AdR"].fillna(adr_value)
    if fin_concesion_value is not None:
        df["Fin de Concesión"] = df["Fin de Concesión"].fillna(fin_concesion_value)

    text_cols = [
        "Pozo DBU", "Pad", "Nivel", "Zona", "CatRes_Previa", "CatRes_Nueva",
        "CatRes_PRMS_Previa", "CatRes_PRMS_Nueva", "Area", "UMR ID", "Ejercicio",
        "Fluido Principal", "Trimestre", "AdR",
    ]
    for col in text_cols:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip().replace({"nan": None, "None": None, "": None})

    if "Fin de Concesión" in df.columns:
        df["Fin de Concesión"] = pd.to_datetime(df["Fin de Concesión"], errors="coerce")

    numeric_cols = [
        "Año", "Coord_E-O_Boca", "Coord_N-S_Boca", "Coord_E-O_LP",
        "Coord_N-S_LP", "Coord_E-O_EP", "Coord_N-S_EP",
    ]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    if "PEM" in df.columns:
        df["PEM"] = pd.to_datetime(df["PEM"], errors="coerce")
    if "Año" in df.columns and "PEM" in df.columns:
        df["Año"] = df["Año"].fillna(df["PEM"].dt.year)

    df = _compute_grosor(df)
    df["Archivo_Origen"] = source_file
    df["CambioFlag"] = df["CatRes_Previa"].fillna("") != df["CatRes_Nueva"].fillna("")
    df["CambioDetalle"] = df["CatRes_Previa"].fillna("(vacío)") + " > " + df["CatRes_Nueva"].fillna("(vacío)")

    coord_cols = ["Coord_E-O_Boca", "Coord_N-S_Boca", "Coord_E-O_LP", "Coord_N-S_LP", "Coord_E-O_EP", "Coord_N-S_EP"]
    df = df.dropna(subset=["Pozo DBU"] + coord_cols).copy()
    return df.reset_index(drop=True)


def _read_inventory_sheet(excel_path):
    if not _has_sheet(excel_path, MULTI_SHEET_NAME):
        return None
    try:
        df = _safe_read_excel(excel_path, sheet_name=MULTI_SHEET_NAME, header=MULTI_HEADER_ROW, engine="openpyxl")
        return _normalize_dataframe(
            df=df,
            source_file=Path(excel_path).name,
            area_value=_read_area_from_inicio(excel_path),
            ejercicio_value=_extract_ejercicio_from_filename(excel_path),
            fluido_principal_value=_read_fluido_principal_from_inicio(excel_path),
            trimestre_value=_read_trimestre_from_inicio(excel_path),
            umr_id_value=_read_umr_id_from_inicio(excel_path),
            adr_value=_read_adr_from_inicio(excel_path),
            fin_concesion_value=_read_fin_concesion_from_inicio(excel_path),
        )
    except Exception:
        return None


def _read_legacy_file(excel_path):
    wells_df = _safe_read_excel(excel_path, sheet_name=LEGACY_SHEET_NAME, engine="openpyxl", usecols="A:R")
    wells_df = _normalize_dataframe(
        df=wells_df,
        source_file=Path(excel_path).name,
        area_value=_read_area_from_inicio(excel_path),
        ejercicio_value=_extract_ejercicio_from_filename(excel_path),
        fluido_principal_value=_read_fluido_principal_from_inicio(excel_path),
        trimestre_value=_read_trimestre_from_inicio(excel_path),
        adr_value=_read_adr_from_inicio(excel_path),
        fin_concesion_value=_read_fin_concesion_from_inicio(excel_path),
    )

    polygon_df = _safe_read_excel(excel_path, sheet_name=LEGACY_SHEET_NAME, engine="openpyxl", usecols="T:U")
    polygon_df.columns = ["X_raw", "Y_raw"]
    polygon_df["X"] = pd.to_numeric(polygon_df["X_raw"], errors="coerce")
    polygon_df["Y"] = pd.to_numeric(polygon_df["Y_raw"], errors="coerce")
    polygon_df = polygon_df.dropna(subset=["X", "Y"]).copy()[["X", "Y"]].reset_index(drop=True)
    return wells_df.reset_index(drop=True), polygon_df


def load_inventory_data(folder_or_file):
    p = Path(folder_or_file)
    if p.is_file():
        if not _is_excel_file(p):
            raise FileNotFoundError(f"El archivo no es un Excel válido: {p}")
        if _has_sheet(p, LEGACY_SHEET_NAME):
            return _read_legacy_file(p)
        df = _read_inventory_sheet(p)
        if df is not None and not df.empty:
            return df.reset_index(drop=True), pd.DataFrame(columns=["X", "Y"])
        raise ValueError(f"No se encontraron datos válidos ni en hoja '{LEGACY_SHEET_NAME}' ni en hoja '{MULTI_SHEET_NAME}' en: {p}")

    if p.is_dir():
        sources = _list_excel_files(p)
        if not sources:
            raise FileNotFoundError(f"No se encontraron archivos Excel válidos en: {p}")
        frames = []
        for excel_path in sources:
            df = _read_inventory_sheet(excel_path)
            if df is not None and not df.empty:
                frames.append(df)
        if not frames:
            raise ValueError(f"No se encontraron datos válidos con hoja '{MULTI_SHEET_NAME}' en: {p}")
        wells_df = pd.concat(frames, ignore_index=True)
        return wells_df.reset_index(drop=True), pd.DataFrame(columns=["X", "Y"])

    raise FileNotFoundError(f"La ruta no existe: {folder_or_file}")


def build_view_dataframe(wells_df, category_mode, color_mode, label_mode, clasificacion_mode="SEC"):
    df = wells_df.copy()
    if str(clasificacion_mode).upper() == "PRMS":
        previa_col = "CatRes_PRMS_Previa"
        nueva_col = "CatRes_PRMS_Nueva"
    else:
        previa_col = "CatRes_Previa"
        nueva_col = "CatRes_Nueva"
    if previa_col not in df.columns:
        df[previa_col] = None
    if nueva_col not in df.columns:
        df[nueva_col] = None
    df["Categoria_Activa"] = df[nueva_col] if str(category_mode).upper() == "NUEVA" else df[previa_col]
    df["GrupoColor"] = df["Categoria_Activa"] if str(color_mode).upper() == "CAT_RES" else df["Nivel"]
    if str(label_mode).upper() == "PAD":
        df["TextoEtiqueta"] = df["Pad"].astype(str)
    elif str(label_mode).upper() == "POZO":
        df["TextoEtiqueta"] = df["Pozo DBU"].astype(str)
    else:
        df["TextoEtiqueta"] = ""
    return df
