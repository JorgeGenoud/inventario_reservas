import re
from pathlib import Path

import pandas as pd


PARAM_COLS = [
    "Incr_P50/P90",
    "Factor Fasb/BdP",
    "Factor NGL/BdP (m3/Mm3)",
    "Factor Gasol/BdP (m3/Mm3)",
]


def _normalizar_texto(x):
    if pd.isna(x):
        return ""
    return str(x).strip()


def _norm_key(x):
    if pd.isna(x):
        return ""
    return str(x).strip().upper()


def _norm_col_name(x):
    if pd.isna(x):
        return ""

    txt = str(x).replace("\n", " ").replace("\r", " ").strip().upper()
    txt = re.sub(r"\s+", " ", txt)

    return txt


def _compact(x):
    txt = _norm_col_name(x)

    for ch in [" ", "_", "-", "/", "\\", "(", ")", ".", ":"]:
        txt = txt.replace(ch, "")

    return txt


def _es_hoja_pozos_tipo(sheet_name):
    """
    Detecta hojas tipo PozosTipo aunque vengan como:
    PozosTipo, Pozos Tipo, Pozos_Tipo, etc.
    """
    s = str(sheet_name).upper()
    s = s.replace(" ", "").replace("_", "").replace("-", "")

    return "POZOSTIPO" in s or ("POZOS" in s and "TIPO" in s)


def _to_number_or_none(x):
    """
    Convierte a número.
    Si no puede convertir, devuelve None.
    """
    if pd.isna(x):
        return None

    val = pd.to_numeric(x, errors="coerce")

    if pd.isna(val):
        return None

    return float(val)


def _es_periodo_valido(x):
    """
    El periodo debe ser numérico.
    Esto evita traer encabezados como:
    Mes, Gas Km3/d, Oil m3/d, etc.
    """
    if pd.isna(x):
        return False

    val = pd.to_numeric(x, errors="coerce")

    return pd.notna(val)


def _buscar_nombre_curva(df, gas_col, oil_col, data_start_row):
    """
    Busca el nombre de la curva mirando hacia arriba desde la zona de datos.
    Prioriza la columna Gas. Si no encuentra en Gas, mira Oil.
    """
    textos_invalidos = {
        "",
        "NAN",
        "NONE",
        "MES",
        "PERIODO",
        "PERÍODO",
        "GAS",
        "OIL",
        "GAS KM3/D",
        "GAS KM3D",
        "OIL M3/D",
        "OIL M3D",
        "KM3/D",
        "M3/D",
        "LONG",
        "LONG REFERENCIA",
        "LONG REFERENCIA (M)",
        "LONG. REFERENCIA [M]",
        "LONG MAX PARA PND",
        "LONG. MAX PARA PND [M]",
        "REFERENCIA",
        "REFERENCIA (M)",
        "QI/QMÁX",
        "QI/QMAX",
        "T QMÁX",
        "T QMAX",
        "DEI (ANUAL)",
        "B",
        "T SWITCH (MES)",
        "DEF (ANUAL)",
    }

    candidatos = []
    max_row = min(data_start_row, len(df))

    for col in [gas_col, oil_col]:
        for row in range(0, max_row):
            txt = _normalizar_texto(df.iloc[row, col])
            txt_upper = txt.upper()

            if txt_upper in textos_invalidos:
                continue

            if txt == "":
                continue

            # Evitar tomar valores numéricos como nombres de curva
            if pd.notna(pd.to_numeric(txt, errors="coerce")):
                continue

            candidatos.append(txt)

    # Priorizar nombres que parezcan PT real
    for txt in candidatos:
        txt_upper = txt.upper()

        if (
            "PT" in txt_upper
            or "POZO_TIPO" in txt_upper
            or "POZO TIPO" in txt_upper
        ):
            return txt

    # Si no hay candidato con PT, usar el último texto válido antes de la data
    if candidatos:
        return candidatos[-1]

    return ""


def _find_col_by_keywords(columns, keywords_all):
    """
    Busca una columna cuyo nombre contenga todas las keywords,
    usando comparación compactada y tolerante.
    """
    for c in columns:
        name = _compact(c)

        if all(_compact(k) in name for k in keywords_all):
            return c

    return None


def _leer_parametros_pozos_tipo_desde_df(df_raw, file_name):
    """
    Lee la tabla P_Tipo_list de la hoja PozosTipo y devuelve parámetros
    por P Tipo + Archivo.

    Lee:
    - Incr_P50/P90
    - Factor Fasb/BdP
    - Factor NGL/BdP (m3/Mm3)
    - Factor Gasol/BdP (m3/Mm3)

    Importante:
    - Ignora líneas en blanco entre nombres de P Tipo.
    - No mezcla archivos: la clave queda Archivo + P Tipo.
    """
    if df_raw is None or df_raw.empty:
        return pd.DataFrame()

    header_row = None

    for i in range(min(len(df_raw), 120)):
        row_values = df_raw.iloc[i].dropna().astype(str).tolist()
        row_compact = " ".join(_compact(v) for v in row_values)

        has_ptipo = (
            "PTIPO" in row_compact
            or "PTIPOLIST" in row_compact
            or "PTIPOLISTA" in row_compact
        )

        has_incr = (
            "INCR" in row_compact
            and "P50" in row_compact
            and "P90" in row_compact
        )

        if has_ptipo and has_incr:
            header_row = i
            break

    if header_row is None:
        return pd.DataFrame()

    header = [
        _norm_col_name(c) if _norm_col_name(c) else f"COL_{j}"
        for j, c in enumerate(df_raw.iloc[header_row].tolist())
    ]

    df = df_raw.iloc[header_row + 1:].copy()
    df.columns = header

    col_ptipo = _find_col_by_keywords(df.columns, ["P", "TIPO"])

    if col_ptipo is None:
        col_ptipo = df.columns[0]

    col_incr = _find_col_by_keywords(df.columns, ["INCR", "P50", "P90"])
    col_fasb = _find_col_by_keywords(df.columns, ["FASB", "BDP"])
    col_ngl = _find_col_by_keywords(df.columns, ["NGL", "BDP"])
    col_gasol = _find_col_by_keywords(df.columns, ["GASOL", "BDP"])

    out = pd.DataFrame()
    out["P Tipo"] = df[col_ptipo].astype(str).str.strip()

    source_map = {
        "Incr_P50/P90": col_incr,
        "Factor Fasb/BdP": col_fasb,
        "Factor NGL/BdP (m3/Mm3)": col_ngl,
        "Factor Gasol/BdP (m3/Mm3)": col_gasol,
    }

    for target_col, source_col in source_map.items():
        if source_col is not None and source_col in df.columns:
            out[target_col] = pd.to_numeric(df[source_col], errors="coerce")
        else:
            out[target_col] = pd.NA

    # Ignorar líneas en blanco / basura entre P Tipo.
    p_txt = out["P Tipo"].fillna("").astype(str).str.strip()
    p_upper = p_txt.str.upper()

    valid_mask = (
        p_txt.ne("")
        & ~p_upper.isin(
            [
                "NAN",
                "NONE",
                "0",
                "P_TIPO_LIST",
                "P TIPO LIST",
                "P_TIPO",
            ]
        )
    )

    out = out.loc[valid_mask].copy()

    if out.empty:
        return pd.DataFrame()

    out["Archivo"] = Path(file_name).name
    out["P Tipo Key"] = out["P Tipo"].apply(_norm_key)
    out["Archivo Key"] = out["Archivo"].apply(
        lambda x: Path(str(x)).name.upper()
    )

    out = (
        out
        .drop_duplicates(
            subset=["Archivo Key", "P Tipo Key"],
            keep="first"
        )
        .reset_index(drop=True)
    )

    return out[
        [
            "Archivo",
            "Archivo Key",
            "P Tipo",
            "P Tipo Key",
            "Incr_P50/P90",
            "Factor Fasb/BdP",
            "Factor NGL/BdP (m3/Mm3)",
            "Factor Gasol/BdP (m3/Mm3)",
        ]
    ]


def consolidar_pozos_tipo_from_folder(folder_path):
    """
    Consolida curvas de PozosTipo desde una carpeta o desde un archivo.

    Layout asumido:
    I = Periodo / Mes
    J = Gas PT1
    K = Oil PT1
    L = Gas PT2
    M = Oil PT2
    N = Gas PT3
    O = Oil PT3
    etc.

    Además lee parámetros por P Tipo + Archivo:
    - Incr_P50/P90
    - Factor Fasb/BdP
    - Factor NGL/BdP (m3/Mm3)
    - Factor Gasol/BdP (m3/Mm3)
    """
    folder = Path(folder_path)

    all_data = []
    all_params = []

    # Si apunta a archivo, procesa ese archivo.
    # Si apunta a carpeta, busca Excel recursivamente.
    if folder.is_file():
        files = [folder]
    else:
        files = list(folder.rglob("*.xls*"))

    # Excluir archivos temporales de Excel
    files = [
        f for f in files
        if not f.name.startswith("~$")
    ]

    print("\n===================================")
    print("CONSOLIDANDO POZOS TIPO")
    print("Ruta:", folder)
    print("Archivos Excel encontrados:", len(files))
    print("===================================")

    for file in files:
        try:
            xls = pd.ExcelFile(file)

        except Exception as e:
            print("No pude abrir:", file.name, "| Error:", e)
            continue

        for sheet in xls.sheet_names:
            if not _es_hoja_pozos_tipo(sheet):
                continue

            print("\nArchivo:", file.name)
            print("Hoja utilizada:", sheet)

            try:
                df = pd.read_excel(
                    file,
                    sheet_name=sheet,
                    header=None
                )

            except Exception as e:
                print("Error leyendo hoja:", sheet, "|", e)
                continue

            if df.empty:
                continue

            # ==================================================
            # Leer parámetros P50/P90 y factores
            # ==================================================
            params_df = _leer_parametros_pozos_tipo_desde_df(
                df,
                file.name
            )

            if not params_df.empty:
                all_params.append(params_df)
                print("Parámetros P Tipo encontrados:", len(params_df))

            # ==================================================
            # Layout real de curvas
            # ==================================================
            MES_COL = 8          # Columna I
            FIRST_GAS_COL = 9    # Columna J

            n_cols = df.shape[1]

            if n_cols <= FIRST_GAS_COL:
                continue

            # Recorre pares:
            # J-K, L-M, N-O, P-Q...
            for gas_col in range(FIRST_GAS_COL, n_cols, 2):
                oil_col = gas_col + 1

                if oil_col >= n_cols:
                    continue

                filas_validas = []

                for row in range(0, len(df)):
                    periodo_raw = df.iloc[row, MES_COL]
                    gas_raw = df.iloc[row, gas_col]
                    oil_raw = df.iloc[row, oil_col]

                    # Periodo debe ser numérico.
                    # Esto elimina encabezados tipo Mes, Gas Km3/d, Oil m3/d.
                    if not _es_periodo_valido(periodo_raw):
                        continue

                    gas_num = _to_number_or_none(gas_raw)
                    oil_num = _to_number_or_none(oil_raw)

                    # Si Gas y Oil no tienen datos numéricos, no hay dato real.
                    if gas_num is None and oil_num is None:
                        continue

                    filas_validas.append(
                        {
                            "row": row,
                            "Periodo": int(float(periodo_raw)),
                            "Gas": gas_num,
                            "Oil": oil_num,
                        }
                    )

                # Si el par Gas/Oil completo está vacío, no genera curva
                if len(filas_validas) == 0:
                    continue

                data_start_row = min(v["row"] for v in filas_validas)

                curva_nombre = _buscar_nombre_curva(
                    df=df,
                    gas_col=gas_col,
                    oil_col=oil_col,
                    data_start_row=data_start_row
                )

                if curva_nombre == "":
                    curva_nombre = f"Curva_{gas_col + 1}_{oil_col + 1}"

                for v in filas_validas:
                    all_data.append(
                        {
                            "Archivo": file.name,
                            "Hoja": sheet,
                            "P Tipo": curva_nombre,
                            "Periodo": v["Periodo"],
                            "Gas": v["Gas"],
                            "Oil": v["Oil"],
                        }
                    )

                print(
                    f"Curva: {curva_nombre} | "
                    f"Filas: {len(filas_validas)} | "
                    f"Columnas Excel: {gas_col + 1}-{oil_col + 1}"
                )

    df_out = pd.DataFrame(all_data)

    if not df_out.empty:
        df_out["P Tipo Key"] = df_out["P Tipo"].apply(_norm_key)

        df_out["Archivo Key"] = df_out["Archivo"].apply(
            lambda x: Path(str(x)).name.upper()
        )

        if all_params:
            params_all = pd.concat(
                all_params,
                ignore_index=True
            )

            params_merge = (
                params_all[
                    ["Archivo Key", "P Tipo Key"] + PARAM_COLS
                ]
                .drop_duplicates(
                    subset=["Archivo Key", "P Tipo Key"]
                )
            )

            df_out = df_out.merge(
                params_merge,
                on=["Archivo Key", "P Tipo Key"],
                how="left"
            )

        for c in PARAM_COLS:
            if c not in df_out.columns:
                df_out[c] = pd.NA

    print("\n===================================")
    print("TOTAL FILAS CONSOLIDADAS:", len(df_out))

    if not df_out.empty:
        print("TOTAL CURVAS:", df_out["P Tipo"].nunique())

    print("===================================")

    return df_out


# Alias defensivo por si en algún lado quedó el nombre anterior
consolidar_pozos_tipo = consolidar_pozos_tipo_from_folder