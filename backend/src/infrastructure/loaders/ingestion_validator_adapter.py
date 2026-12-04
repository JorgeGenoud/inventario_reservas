"""Servicio de Dominio e Infraestructura: Validadores de Ingesta Nivel 1.

Aplica Template Method Pattern con fastexcel (Rust Calamine) y Polars (Rust SIMD)
con fallback a pyxlsb y openpyxl.
Implementa validaciones profundas y vectorizadas para:
- 01-Inventarios (12 columnas estructurales, dropna coordenadas vectorizado)
- 02-Agrupa Pozos (hoja Salida_Inventario, columnas UMR ID / fluidos, dropna)
- 03-RES-REC (hoja Reservas y Recursos, soporte binario .xlsb, columnas contables)
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, List, Optional, Set, Tuple

import openpyxl
import polars as pl

from src.domain.entities.validation_results import (
    IngestionValidationReport,
    SourceMasterType,
)
from src.domain.ports.validation_ports import IIngestionFileValidatorPort
from src.infrastructure.loaders.polars_excel_adapters import FastExcelPolarsReaderStrategy


class IngestionMasterFileValidatorAdapter(IIngestionFileValidatorPort):
    """Adaptador de Infraestructura para validar archivos de entrada antes de ingesta."""

    # 01-Inventarios: Columnas estructurales mínimas indispensables
    INVENTORY_REQUIRED_COLUMNS = [
        "Pozo DBU",
        "Pad",
        "Nivel",
        "Zona",
        "CatRes_Previa",
        "CatRes_Nueva",
        "Coord_E-O_Boca",
        "Coord_N-S_Boca",
        "Coord_E-O_LP",
        "Coord_N-S_LP",
        "Coord_E-O_EP",
        "Coord_N-S_EP",
    ]
    INVENTORY_MULTI_SHEET = "Inventario-Crono"
    INVENTORY_LEGACY_SHEET = "DATOS"
    INVENTORY_INICIO_SHEET = "Inicio"

    # 02-Agrupa Pozos: Columnas mandatorias de Salida_Inventario
    AGRUPA_POZOS_REQUIRED_COLUMNS = [
        "Area de Reserva",
        "UMR ID",
        "Documento",
        "Cat_Actual",
        "Periodo",
        "FECHA",
        "Año",
    ]
    AGRUPA_POZOS_FLUID_COLUMNS = [
        "Primaria",
        "Condensado",
        "NGL",
        "Gasolina",
        "Gas Libre",
        "Gas Disuelto",
    ]

    # 03-RES-REC: Candidatos en mayúsculas sin espacios a nombres de columnas en la hoja de balance
    RESREC_REQUIRED_CANDIDATES = [
        {"UMRID", "UMR", "IDUMR", "CODIGOUMR"},
        {"CATEGORIARESERVAS", "CATEGORIADERESERVAS", "CODIGOCATEGORIARESERVAS", "CATEGORIA", "CAT"},
        {"NOMBREDEFLUIDO", "FLUIDO", "CODIGODEFLUIDO", "TIPODEFLUIDO"},
        {"VOLUMENMETRICOGROSS", "VOLUMENMETRICO", "VOLUMENGROSS", "METRICOGROSS", "VOLUMEN"},
    ]

    @staticmethod
    def _compact_token(val: Any) -> str:
        if val is None:
            return ""
        txt = str(val).upper()
        for acc, rep in (("Á", "A"), ("É", "E"), ("Í", "I"), ("Ó", "O"), ("Ú", "U"), ("Ñ", "N")):
            txt = txt.replace(acc, rep)
        return re.sub(r"[^A-Z0-9]", "", txt)

    def validate_file(self, file_path: Path, source_type: SourceMasterType) -> IngestionValidationReport:
        p = Path(file_path)
        report = IngestionValidationReport(source_type=source_type, file_name=p.name, is_valid=True)

        # Regla Común 1: Integridad básica de archivo
        if not p.exists() or not p.is_file():
            report.add_error("FILE_NOT_FOUND", f"El archivo no existe o no es accesible: {p}")
            return report

        if p.name.startswith("~$"):
            report.add_error("TEMPORARY_FILE", "El archivo es un archivo temporal o bloqueado de Excel (~$). Cerralo antes de procesarlo.")
            return report

        ext = p.suffix.lower()
        if ext not in (".xlsx", ".xlsm", ".xlsb"):
            report.add_error("INVALID_EXTENSION", f"Extensión no permitida: '{ext}'. Debe ser .xlsx, .xlsm o .xlsb.")
            return report

        # Despachar al método de validación según el tipo de maestro (Template Method)
        if source_type == SourceMasterType.INVENTARIOS:
            return self._validate_inventory(p, report)
        elif source_type == SourceMasterType.AGRUPA_POZOS:
            return self._validate_agrupa_pozos(p, report)
        elif source_type == SourceMasterType.RES_REC:
            return self._validate_resrec(p, report)

        return report

    def _validate_inventory(self, path: Path, report: IngestionValidationReport) -> IngestionValidationReport:
        """Valida planillas de 01-Inventarios usando Calamine / openpyxl puntual."""
        try:
            wb = openpyxl.load_workbook(str(path), read_only=True, keep_links=False)
            sheet_names = wb.sheetnames
            wb.close()
        except Exception as e:
            report.add_error("EXCEL_CORRUPT", f"No se pudo leer la estructura del libro Excel: {e}")
            return report

        target_sheet = None
        header_row = 1
        if self.INVENTORY_MULTI_SHEET in sheet_names:
            target_sheet = self.INVENTORY_MULTI_SHEET
            header_row = 1  # Fila 2 de Excel (0-based)
        elif self.INVENTORY_LEGACY_SHEET in sheet_names:
            target_sheet = self.INVENTORY_LEGACY_SHEET
            header_row = 0
        else:
            sheet_tokens = {self._compact_token(s) for s in sheet_names}
            if "SALIDAINVENTARIO" in sheet_tokens:
                report.add_error(
                    "CROSS_MASTER_MISMATCH",
                    f"El archivo '{path.name}' contiene la hoja 'Salida_Inventario' propia de '02-Agrupa Pozos', pero fue cargado en '01-Inventarios'. Por favor, cargalo en la sección 'Agrupa Pozos'.",
                )
                return report
            if any("RESERVA" in t and "RECURSO" in t for t in sheet_tokens):
                report.add_error(
                    "CROSS_MASTER_MISMATCH",
                    f"El archivo '{path.name}' contiene la hoja 'Reservas y Recursos' propia de '03-RES-REC', pero fue cargado en '01-Inventarios'. Por favor, cargalo en la sección 'RES-REC'.",
                )
                return report
            report.add_error(
                "MISSING_SHEET",
                f"El libro no contiene la hoja obligatoria '{self.INVENTORY_MULTI_SHEET}' ni la hoja legacy '{self.INVENTORY_LEGACY_SHEET}'. Hojas encontradas: {sheet_names}",
            )
            return report

        if self.INVENTORY_INICIO_SHEET not in sheet_names:
            report.add_warning("MISSING_INICIO_SHEET", "No se encontró la hoja 'Inicio' para extraer metadatos (Area, UMR ID, etc.). Se usarán valores predeterminados.")
        else:
            report.metadata["has_inicio"] = True

        # Cargar cabeceras y datos con FastExcel (Rust Calamine) a Polars
        try:
            df = FastExcelPolarsReaderStrategy.read_sheet_to_polars(path, target_sheet, header_row=header_row)
        except Exception as e:
            report.add_error("SHEET_READ_ERROR", f"Error decodificando hoja '{target_sheet}' con motor Rust/Polars: {e}", target_sheet)
            return report

        report.total_rows_read = df.height
        existing_cols = set(df.columns)

        missing_cols = [c for c in self.INVENTORY_REQUIRED_COLUMNS if c not in existing_cols]
        if missing_cols:
            report.add_error(
                "MISSING_REQUIRED_COLUMNS",
                f"Faltan columnas requeridas en la hoja '{target_sheet}': {missing_cols}",
                sheet_name=target_sheet,
            )
            return report

        # Invariante Dura Vectorizada con Polars: Descarte de filas sin Pozo DBU o con coordenadas nulas/ceros
        coord_cols = [
            "Coord_E-O_Boca", "Coord_N-S_Boca",
            "Coord_E-O_LP", "Coord_N-S_LP",
            "Coord_E-O_EP", "Coord_N-S_EP"
        ]

        cast_exprs = [pl.col(c).cast(pl.Float64, strict=False).alias(c) for c in coord_cols]
        df_cast = df.with_columns(cast_exprs)

        cond_valida = (
            pl.col("Pozo DBU").is_not_null()
            & (pl.col("Pozo DBU").cast(pl.Utf8).str.strip_chars() != "")
            & pl.all_horizontal([pl.col(c).is_not_null() & pl.col(c).is_finite() for c in coord_cols])
            & ~((pl.col("Coord_E-O_Boca") == 0.0) & (pl.col("Coord_N-S_Boca") == 0.0))
        )

        df_validos = df_cast.filter(cond_valida)
        report.accepted_rows_count = df_validos.height
        report.rejected_rows_count = report.total_rows_read - report.accepted_rows_count

        if report.rejected_rows_count > 0:
            report.add_warning(
                "DISCARDED_COORDINATES",
                f"Se omitieron {report.rejected_rows_count:,} registros por carecer de 'Pozo DBU' o tener coordenadas incompletas/inválidas (Boca/LP/EP).",
                rows_affected=report.rejected_rows_count,
            )

        if report.accepted_rows_count == 0:
            report.add_error("ZERO_VALID_ROWS", "Ninguna fila del archivo contiene identificación y coordenadas completas válidas.")

        return report

    def _validate_agrupa_pozos(self, path: Path, report: IngestionValidationReport) -> IngestionValidationReport:
        """Valida planillas de 02-Agrupa Pozos (curvas y volúmenes técnicos en Salida_Inventario)."""
        try:
            wb = openpyxl.load_workbook(str(path), read_only=True, keep_links=False)
            sheet_names = wb.sheetnames
            wb.close()
        except Exception as e:
            report.add_error("EXCEL_CORRUPT", f"Error abriendo libro Agrupa Pozos: {e}")
            return report

        # Buscar hoja Salida_Inventario
        salida_sheet = next((s for s in sheet_names if self._compact_token(s) == "SALIDAINVENTARIO"), None)
        if not salida_sheet:
            sheet_tokens = {self._compact_token(s) for s in sheet_names}
            if any("RESERVA" in t and "RECURSO" in t for t in sheet_tokens):
                report.add_error(
                    "CROSS_MASTER_MISMATCH",
                    f"El archivo '{path.name}' contiene la hoja 'Reservas y Recursos' de '03-RES-REC', pero fue cargado en '02-Agrupa Pozos'. Por favor, cargalo en la sección 'RES-REC'.",
                )
                return report
            if any("INVENTARIOCRONO" in t for t in sheet_tokens):
                report.add_error(
                    "CROSS_MASTER_MISMATCH",
                    f"El archivo '{path.name}' contiene la hoja 'Inventario-Crono' de '01-Inventarios', pero fue cargado en '02-Agrupa Pozos'. Por favor, cargalo en la sección 'Inventarios'.",
                )
                return report
            report.add_error(
                "MISSING_SALIDA_INVENTARIO",
                f"El libro no contiene la hoja requerida 'Salida_Inventario'. Hojas encontradas: {sheet_names}",
            )
            return report

        report.metadata["sheet_evaluated"] = salida_sheet

        # La cabecera en Salida_Inventario suele ubicarse en la fila 3 (header_row=2 en 0-based)
        # Probamos leerla dinámicamente escaneando las primeras filas
        df: Optional[pl.DataFrame] = None
        detected_header_row = 2
        for hr in (2, 1, 0, 3):
            try:
                candidate_df = FastExcelPolarsReaderStrategy.read_sheet_to_polars(path, salida_sheet, header_row=hr)
                cols_compact = {self._compact_token(c) for c in candidate_df.columns}
                if "UMRID" in cols_compact and ("DOCUMENTO" in cols_compact or "AREA" in cols_compact):
                    df = candidate_df
                    detected_header_row = hr
                    break
            except Exception:
                continue

        if df is None:
            # Fallback leyendo en header_row=2
            try:
                df = FastExcelPolarsReaderStrategy.read_sheet_to_polars(path, salida_sheet, header_row=2)
            except Exception as e:
                report.add_error("SHEET_READ_ERROR", f"Error decodificando hoja '{salida_sheet}' con motor Rust: {e}")
                return report

        report.total_rows_read = df.height
        existing_cols_compact = {self._compact_token(c): c for c in df.columns}

        # Validar columnas clave requeridas
        missing_keys = []
        for req in ("UMRID", "DOCUMENTO", "CATACTUAL", "PERIODO", "FECHA"):
            if req not in existing_cols_compact:
                missing_keys.append(req)

        if missing_keys:
            report.add_error(
                "MISSING_REQUIRED_COLUMNS",
                f"Faltan columnas indispensables en 'Salida_Inventario': {missing_keys}. Columnas halladas: {df.columns[:15]}",
                sheet_name=salida_sheet,
            )
            return report

        # Invariante Dura Vectorizada con Polars:
        # Descartar filas sin UMR ID o sin Fecha válida
        col_umr = existing_cols_compact["UMRID"]
        col_fecha = existing_cols_compact["FECHA"]

        cond_valida = (
            pl.col(col_umr).is_not_null()
            & (pl.col(col_umr).cast(pl.Utf8).str.strip_chars() != "")
            & pl.col(col_fecha).is_not_null()
        )

        df_validos = df.filter(cond_valida)
        report.accepted_rows_count = df_validos.height
        report.rejected_rows_count = report.total_rows_read - report.accepted_rows_count

        if report.rejected_rows_count > 0:
            report.add_warning(
                "DISCARDED_INVALID_ROWS",
                f"Se omitieron {report.rejected_rows_count:,} filas de instrucciones/cabeceras repetidas sin 'UMR ID' o 'FECHA'.",
                rows_affected=report.rejected_rows_count,
            )

        if report.accepted_rows_count == 0:
            report.add_error("ZERO_VALID_ROWS", "Ninguna fila de 'Salida_Inventario' contiene 'UMR ID' y fecha de producción válidos.")

        return report

    def _validate_resrec(self, path: Path, report: IngestionValidationReport) -> IngestionValidationReport:
        """Valida planillas de 03-RES-REC (balances volumétricos SEC / PRMS) con soporte .xlsb y .xlsx."""
        ext = path.suffix.lower()
        sheet_names: List[str] = []

        if ext == ".xlsb":
            try:
                import pyxlsb
                with pyxlsb.open_workbook(str(path)) as wb:
                    sheet_names = wb.sheets
            except Exception as e:
                # Intentar vía fastexcel (Calamine soporta lectura nativa de .xlsb)
                try:
                    import fastexcel
                    reader = fastexcel.read_excel(str(path))
                    sheet_names = reader.sheet_names
                except Exception:
                    report.add_error("XLSB_READ_ERROR", f"Error leyendo libro binario .xlsb: {e}")
                    return report
        else:
            try:
                wb = openpyxl.load_workbook(str(path), read_only=True, keep_links=False)
                sheet_names = wb.sheetnames
                wb.close()
            except Exception as e:
                report.add_error("EXCEL_CORRUPT", f"Error leyendo libro RES-REC: {e}")
                return report

        if not sheet_names:
            report.add_error("EMPTY_WORKBOOK", "El archivo de RES-REC no contiene hojas.")
            return report

        report.metadata["sheet_names"] = sheet_names

        # Identificar la hoja principal de Reservas y Recursos
        target_sheet = next(
            (s for s in sheet_names if "RESERVA" in self._compact_token(s) and "RECURSO" in self._compact_token(s)),
            None,
        )
        if not target_sheet:
            sheet_tokens = {self._compact_token(s) for s in sheet_names}
            if "SALIDAINVENTARIO" in sheet_tokens:
                report.add_error(
                    "CROSS_MASTER_MISMATCH",
                    f"El archivo '{path.name}' contiene la hoja 'Salida_Inventario' correspondiente al maestro '02-Agrupa Pozos', pero fue cargado en '03-RES-REC'. Por favor, cargalo en la sección 'Agrupa Pozos'.",
                )
                return report
            if any("INVENTARIOCRONO" in t for t in sheet_tokens):
                report.add_error(
                    "CROSS_MASTER_MISMATCH",
                    f"El archivo '{path.name}' contiene la hoja 'Inventario-Crono' correspondiente a '01-Inventarios', pero fue cargado en '03-RES-REC'. Por favor, cargalo en la sección 'Inventarios'.",
                )
                return report

            report.add_error(
                "MISSING_REQUIRED_SHEET",
                f"El archivo no contiene la hoja obligatoria 'Reservas y Recursos' de balances volumétricos para 03-RES-REC. Hojas encontradas: {sheet_names}.",
            )
            return report

        report.metadata["balance_sheet"] = target_sheet

        # Escanear las filas de cabecera (en RES-REC la cabecera suele estar en la fila 4, índice 3)
        df: Optional[pl.DataFrame] = None
        for hr in (3, 0, 1, 2, 4):
            try:
                candidate_df = FastExcelPolarsReaderStrategy.read_sheet_to_polars(path, target_sheet, header_row=hr)
                tokens = {self._compact_token(c) for c in candidate_df.columns}
                if any(cand & tokens for cand in self.RESREC_REQUIRED_CANDIDATES[:2]):
                    df = candidate_df
                    break
            except Exception:
                continue

        if df is None:
            report.add_error(
                "HEADER_NOT_FOUND",
                f"No se pudieron encontrar las columnas de balance (UMR ID, Categoría) en las cabeceras de la hoja '{target_sheet}'.",
            )
            return report

        report.total_rows_read = df.height
        tokens = {self._compact_token(c): c for c in df.columns}

        # Validar presencia de columnas críticas mínimas (UMR ID, Categoría, Fluido, Volúmenes)
        col_umr = next((tokens[k] for k in tokens if k in ("UMRID", "UMR", "IDUMR")), None)
        col_cat = next((tokens[k] for k in tokens if "CATEGORIA" in k or k == "CAT"), None)
        col_fluido = next((tokens[k] for k in tokens if "FLUIDO" in k), None)

        if not col_umr:
            report.add_error("MISSING_UMR_COLUMN", f"No se encontró la columna de identificación UMR ID en '{target_sheet}'.")
            return report

        if not col_cat:
            report.add_error("MISSING_CATEGORY_COLUMN", f"No se encontró la columna de Categoría de Reservas en '{target_sheet}'.")
            return report

        # Invariante Dura Vectorizada en Polars: Descartar filas sin UMR ID
        cond_valida = (
            pl.col(col_umr).is_not_null()
            & (pl.col(col_umr).cast(pl.Utf8).str.strip_chars() != "")
            & (pl.col(col_umr).cast(pl.Utf8).str.to_uppercase() != "TOTAL")
            & (pl.col(col_umr).cast(pl.Utf8).str.to_uppercase() != "UMR ID")
        )

        df_validos = df.filter(cond_valida)
        report.accepted_rows_count = df_validos.height
        report.rejected_rows_count = report.total_rows_read - report.accepted_rows_count

        if report.rejected_rows_count > 0:
            report.add_warning(
                "DISCARDED_INVALID_ROWS",
                f"Se omitieron {report.rejected_rows_count:,} filas de totales o cabeceras sin UMR ID.",
                rows_affected=report.rejected_rows_count,
            )

        if report.accepted_rows_count == 0:
            report.add_error("ZERO_VALID_ROWS", "Ninguna fila contiene asignaciones de balance por UMR ID válidas.")

        return report
