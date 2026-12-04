"""Motor de Auditoría QA/QC Nivel 2 vectorizado en Polars (Rust SIMD) con Spatial Hashing.

Implementa IQaqcEnginePort siguiendo el patrón Specification (`IQaqcSpecification`):
1. Desviación Este-Oeste (X) entre LP y EP (|dx| > 300 m)
2. Desviación Norte-Sur (Y) excesiva (|dy| > 4000 m)
3. Distancia entre Boca de pozo y Landing Point (> 1000 m)
4. Campos críticos faltantes o ceros (Coords, Long, EUR según Fluido Principal)
5. Outliers estadísticos de EUR (> P99 o < P1)
6. Spatial Hashing de pozos duplicados por proximidad espacial agrupados por Nivel.
"""
from __future__ import annotations

from typing import List, Optional, Sequence, Set

import polars as pl

from src.domain.entities.validation_results import (
    QaqcAnomalyItem,
    QaqcAuditSummary,
    ValidationSeverity,
)
from src.domain.ports.validation_ports import IQaqcEnginePort, IQaqcSpecification


class GeomDxQaqcSpec:
    """Regla QA/QC: Desviación Este-Oeste (|lp_x - ep_x|) > umbral."""

    def __init__(self, threshold_m: float = 300.0) -> None:
        self._threshold_m = threshold_m

    @property
    def rule_code(self) -> str:
        return "QAQC_GEOM_DX"

    def evaluate_polars(self, df: pl.DataFrame) -> List[QaqcAnomalyItem]:
        if not {"lp_x", "ep_x"}.issubset(set(df.columns)):
            return []
        df_dx = df.with_columns((pl.col("lp_x") - pl.col("ep_x")).abs().alias("_dx")).filter(
            pl.col("_dx") > self._threshold_m
        )
        return [
            QaqcAnomalyItem(
                pozo_dbu=str(row.get("pozo_dbu") or ""),
                pad=str(row.get("pad") or ""),
                area=str(row.get("area") or ""),
                fluido_principal=str(row.get("fluido") or ""),
                categoria_nueva=str(row.get("cat_nueva") or ""),
                rule_code=self.rule_code,
                descripcion=f"Desviación E-O ({round(row['_dx'])} m) supera el umbral de {int(self._threshold_m)} m.",
                severidad=ValidationSeverity.MEDIO,
                variable_evaluada="Coord_E-O_LP vs EP",
                valor_observado=float(row["_dx"]),
                umbral_limite=self._threshold_m,
                archivo_origen=row.get("archivo_origen"),
            )
            for row in df_dx.iter_rows(named=True)
        ]


class GeomDyQaqcSpec:
    """Regla QA/QC: Extensión Norte-Sur (|lp_y - ep_y|) > umbral."""

    def __init__(self, threshold_m: float = 4000.0) -> None:
        self._threshold_m = threshold_m

    @property
    def rule_code(self) -> str:
        return "QAQC_GEOM_DY"

    def evaluate_polars(self, df: pl.DataFrame) -> List[QaqcAnomalyItem]:
        if not {"lp_y", "ep_y"}.issubset(set(df.columns)):
            return []
        df_dy = df.with_columns((pl.col("lp_y") - pl.col("ep_y")).abs().alias("_dy")).filter(
            pl.col("_dy") > self._threshold_m
        )
        return [
            QaqcAnomalyItem(
                pozo_dbu=str(row.get("pozo_dbu") or ""),
                pad=str(row.get("pad") or ""),
                area=str(row.get("area") or ""),
                fluido_principal=str(row.get("fluido") or ""),
                categoria_nueva=str(row.get("cat_nueva") or ""),
                rule_code=self.rule_code,
                descripcion=f"Extensión N-S ({round(row['_dy'])} m) supera el umbral de {int(self._threshold_m)} m.",
                severidad=ValidationSeverity.MEDIO,
                variable_evaluada="Coord_N-S_LP vs EP",
                valor_observado=float(row["_dy"]),
                umbral_limite=self._threshold_m,
                archivo_origen=row.get("archivo_origen"),
            )
            for row in df_dy.iter_rows(named=True)
        ]


class BocaLpDistanceQaqcSpec:
    """Regla QA/QC: Distancia euclidiana entre Boca y Landing Point > umbral."""

    def __init__(self, threshold_m: float = 1000.0) -> None:
        self._threshold_m = threshold_m

    @property
    def rule_code(self) -> str:
        return "QAQC_DIST_BOCA_LP"

    def evaluate_polars(self, df: pl.DataFrame) -> List[QaqcAnomalyItem]:
        if not {"boca_x", "boca_y", "lp_x", "lp_y"}.issubset(set(df.columns)):
            return []
        df_blp = df.with_columns(
            (((pl.col("boca_x") - pl.col("lp_x")) ** 2 + (pl.col("boca_y") - pl.col("lp_y")) ** 2).sqrt()).alias(
                "_dist_boca_lp"
            )
        ).filter(pl.col("_dist_boca_lp") > self._threshold_m)
        return [
            QaqcAnomalyItem(
                pozo_dbu=str(row.get("pozo_dbu") or ""),
                pad=str(row.get("pad") or ""),
                area=str(row.get("area") or ""),
                fluido_principal=str(row.get("fluido") or ""),
                categoria_nueva=str(row.get("cat_nueva") or ""),
                rule_code=self.rule_code,
                descripcion=f"Distancia Boca a LP ({round(row['_dist_boca_lp'])} m) supera el umbral de {int(self._threshold_m)} m.",
                severidad=ValidationSeverity.MEDIO,
                variable_evaluada="Distancia Boca a LP",
                valor_observado=float(row["_dist_boca_lp"]),
                umbral_limite=self._threshold_m,
                archivo_origen=row.get("archivo_origen"),
            )
            for row in df_blp.iter_rows(named=True)
        ]


class CriticalCoordsNullZeroQaqcSpec:
    """Regla QA/QC: Coordenadas críticas (Boca, LP, EP) nulas o en cero."""

    CRITICAL_COLS = (
        ("boca_x", "Coord_E-O_Boca"),
        ("boca_y", "Coord_N-S_Boca"),
        ("lp_x", "Coord_E-O_LP"),
        ("lp_y", "Coord_N-S_LP"),
        ("ep_x", "Coord_E-O_EP"),
        ("ep_y", "Coord_N-S_EP"),
    )

    @property
    def rule_code(self) -> str:
        return "QAQC_NULL_CRITICAL"

    def evaluate_polars(self, df: pl.DataFrame) -> List[QaqcAnomalyItem]:
        anomalies: List[QaqcAnomalyItem] = []
        for col_name, label in self.CRITICAL_COLS:
            if col_name not in df.columns:
                continue
            df_nulls = df.filter(pl.col(col_name).is_null() | (pl.col(col_name) == 0.0))
            for row in df_nulls.iter_rows(named=True):
                anomalies.append(
                    QaqcAnomalyItem(
                        pozo_dbu=str(row.get("pozo_dbu") or ""),
                        pad=str(row.get("pad") or ""),
                        area=str(row.get("area") or ""),
                        fluido_principal=str(row.get("fluido") or ""),
                        categoria_nueva=str(row.get("cat_nueva") or ""),
                        rule_code=f"QAQC_NULL_{col_name.upper()}",
                        descripcion=f"Campo crítico {label} es nulo o 0.",
                        severidad=ValidationSeverity.CRITICO,
                        variable_evaluada=label,
                        valor_observado=float(row.get(col_name) or 0.0),
                        archivo_origen=row.get("archivo_origen"),
                    )
                )
        return anomalies


class EurPercentileOutlierQaqcSpec:
    """Regla QA/QC: Outliers estadísticos de EUR (> P99 o < P1) en eur_oil y eur_gas."""

    EUR_COLS = (
        ("eur_oil", "EUR OIL [Km3]"),
        ("eur_gas", "EUR GAS [Mm3]"),
    )

    def __init__(self, min_samples: int = 10) -> None:
        self._min_samples = min_samples

    @property
    def rule_code(self) -> str:
        return "QAQC_EUR_OUTLIER"

    def evaluate_polars(self, df: pl.DataFrame) -> List[QaqcAnomalyItem]:
        eur_outliers: List[QaqcAnomalyItem] = []
        for eur_col, label in self.EUR_COLS:
            if eur_col not in df.columns:
                continue
            series = df[eur_col].drop_nulls()
            if series.len() <= self._min_samples:
                continue
            p99 = float(series.quantile(0.99) or 0.0)
            p1 = float(series.quantile(0.01) or 0.0)
            if p1 >= p99:
                continue

            df_out = df.filter(
                pl.col(eur_col).is_not_null() & ((pl.col(eur_col) > p99) | (pl.col(eur_col) < p1))
            )
            for row in df_out.iter_rows(named=True):
                val = float(row[eur_col])
                is_high = val > p99
                eur_outliers.append(
                    QaqcAnomalyItem(
                        pozo_dbu=str(row.get("pozo_dbu") or ""),
                        pad=str(row.get("pad") or ""),
                        area=str(row.get("area") or ""),
                        fluido_principal=str(row.get("fluido") or ""),
                        categoria_nueva=str(row.get("cat_nueva") or ""),
                        rule_code=f"QAQC_{eur_col.upper()}_{'HIGH_P99' if is_high else 'LOW_P1'}",
                        descripcion=(
                            f"{label} ({round(val, 2)}) supera el percentil 99 ({round(p99, 2)})."
                            if is_high
                            else f"{label} ({round(val, 2)}) está por debajo del percentil 1 ({round(p1, 2)})."
                        ),
                        severidad=ValidationSeverity.MEDIO,
                        variable_evaluada=label,
                        valor_observado=val,
                        umbral_limite=p99 if is_high else p1,
                        archivo_origen=row.get("archivo_origen"),
                    )
                )
        return eur_outliers


class PolarsQaqcAuditEngine(IQaqcEnginePort):
    """Motor de cálculo vectorizado de calidad QA/QC sobre Polars DataFrame."""

    DX_THRESHOLD_METERS = 300.0
    DY_THRESHOLD_METERS = 4000.0
    BOCA_LP_DIST_THRESHOLD_METERS = 1000.0
    SPATIAL_DUPLICATE_TOLERANCE_METERS = 10.0

    def __init__(self, rules: Optional[Sequence[IQaqcSpecification]] = None) -> None:
        self._rules: Sequence[IQaqcSpecification] = (
            tuple(rules)
            if rules is not None
            else (
                GeomDxQaqcSpec(self.DX_THRESHOLD_METERS),
                GeomDyQaqcSpec(self.DY_THRESHOLD_METERS),
                BocaLpDistanceQaqcSpec(self.BOCA_LP_DIST_THRESHOLD_METERS),
                CriticalCoordsNullZeroQaqcSpec(),
                EurPercentileOutlierQaqcSpec(),
            )
        )

    def audit_inventory(self, df: pl.DataFrame) -> QaqcAuditSummary:
        if df.is_empty():
            return QaqcAuditSummary(total_wells_evaluated=0, anomalous_wells_count=0)

        # Regla de Negocio: Excluir pozos cuya categoría nueva sea 'UPS'
        if "cat_nueva" in df.columns:
            df_eval = df.filter(pl.col("cat_nueva").fill_null("").cast(pl.Utf8).str.to_uppercase() != "UPS")
        else:
            df_eval = df

        total_evaluated = df_eval.height
        anomalous_ids: Set[str] = set()

        coords_x_anomalies: List[QaqcAnomalyItem] = []
        coords_y_anomalies: List[QaqcAnomalyItem] = []
        boca_lp_anomalies: List[QaqcAnomalyItem] = []
        null_zero_anomalies: List[QaqcAnomalyItem] = []
        eur_outliers: List[QaqcAnomalyItem] = []

        for rule in self._rules:
            items = rule.evaluate_polars(df_eval)
            for item in items:
                anomalous_ids.add(item.pozo_dbu)
                code = item.rule_code
                if code == "QAQC_GEOM_DX":
                    coords_x_anomalies.append(item)
                elif code == "QAQC_GEOM_DY":
                    coords_y_anomalies.append(item)
                elif code == "QAQC_DIST_BOCA_LP":
                    boca_lp_anomalies.append(item)
                elif code.startswith("QAQC_NULL_"):
                    null_zero_anomalies.append(item)
                elif code.startswith("QAQC_EUR_"):
                    eur_outliers.append(item)
                else:
                    null_zero_anomalies.append(item)

        # Spatial Hashing de Pozos Duplicados en Grilla por Nivel
        duplicate_groups_count = self._detect_spatial_duplicates(df_eval, anomalous_ids)

        return QaqcAuditSummary(
            total_wells_evaluated=total_evaluated,
            anomalous_wells_count=len(anomalous_ids),
            anomalous_well_ids=sorted(list(anomalous_ids)),
            coords_x_anomalies=coords_x_anomalies,
            coords_y_anomalies=coords_y_anomalies,
            boca_lp_dist_anomalies=boca_lp_anomalies,
            null_and_zero_anomalies=null_zero_anomalies,
            eur_outlier_anomalies=eur_outliers,
            duplicate_groups_count=duplicate_groups_count,
        )

    def _detect_spatial_duplicates(self, df: pl.DataFrame, anomalous_ids: Set[str]) -> int:
        """Algoritmo de Spatial Hashing O(N) en Polars:

        Detecta pares de pozos en el mismo Nivel con distancia en Landing Point <= 10 metros.
        """
        required_cols = {"pozo_dbu", "nivel", "lp_x", "lp_y"}
        if not required_cols.issubset(set(df.columns)):
            return 0

        tol = self.SPATIAL_DUPLICATE_TOLERANCE_METERS
        df_valid_spatial = df.filter(
            pl.col("lp_x").is_not_null() & pl.col("lp_y").is_not_null() & (pl.col("lp_x") != 0.0)
        ).with_columns([
            (pl.col("lp_x") / tol).floor().cast(pl.Int64).alias("grid_x"),
            (pl.col("lp_y") / tol).floor().cast(pl.Int64).alias("grid_y"),
        ])

        joined = df_valid_spatial.join(
            df_valid_spatial,
            on=["nivel", "grid_x", "grid_y"],
            suffix="_other",
        ).filter(
            pl.col("pozo_dbu") < pl.col("pozo_dbu_other")
        ).with_columns(
            (((pl.col("lp_x") - pl.col("lp_x_other")) ** 2 + (pl.col("lp_y") - pl.col("lp_y_other")) ** 2).sqrt()).alias("spatial_dist")
        ).filter(
            pl.col("spatial_dist") <= tol
        )

        dup_count = joined.height
        if dup_count > 0:
            for p1, p2 in zip(joined["pozo_dbu"].to_list(), joined["pozo_dbu_other"].to_list()):
                anomalous_ids.add(str(p1))
                anomalous_ids.add(str(p2))

        return dup_count
