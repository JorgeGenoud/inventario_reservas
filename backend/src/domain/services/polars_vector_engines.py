"""Vectorized Domain Calculation & Join Engines powered by Polars (Rust / Apache Arrow).

Replaces Pandas and Python row-by-row loops with SIMD multi-threaded Polars expressions
(`pl.DataFrame`, `pl.LazyFrame`, `pl.col`, `pl.when`, `pl.coalesce`, hash-joins O(1))
as specified in `performance_excel_report.md` (ADR-003 & ADR-008).
Zero dependencies on Pandas, FastAPI, or database drivers.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

import polars as pl

from src.domain.entities.masters import (
    DIAS_PROMEDIO_MES,
    FACTOR_M3_A_BBL,
    InventoryWellEntity,
    ResRecVolumeRecord,
    TechnicalVolumeRecord,
    TypeWellCurveEntity,
)
from src.domain.services.join_engines import normalize_file_key, normalize_key


class PolarsDomainConverter:
    """Convierte colecciones de entidades del dominio a Polars DataFrames columnares (Apache Arrow)."""

    @staticmethod
    def wells_to_polars(
        wells: List[InventoryWellEntity],
        marco: str = "SEC",
        category_mode: str = "NUEVA",
        type_wells: Optional[List[TypeWellCurveEntity]] = None,
        escenario: str = "P50",
    ) -> pl.DataFrame:
        if not wells:
            return pl.DataFrame(
                schema={
                    "pozo_dbu": pl.Utf8,
                    "pozo_dbu_norm": pl.Utf8,
                    "pad": pl.Utf8,
                    "hub": pl.Utf8,
                    "tipo_area": pl.Utf8,
                    "adr": pl.Utf8,
                    "area": pl.Utf8,
                    "fluido": pl.Utf8,
                    "archivo_origen": pl.Utf8,
                    "archivo_key": pl.Utf8,
                    "tipo_inventario": pl.Utf8,
                    "umr_id": pl.Utf8,
                    "umr_key": pl.Utf8,
                    "trimestre": pl.Utf8,
                    "nivel": pl.Utf8,
                    "nivel_original": pl.Utf8,
                    "p_tipo": pl.Utf8,
                    "p_tipo_key": pl.Utf8,
                    "cat_previa": pl.Utf8,
                    "cat_nueva": pl.Utf8,
                    "cat_activa": pl.Utf8,
                    "is_ups": pl.Boolean,
                    "anio": pl.Int64,
                    "zona": pl.Utf8,
                    "long_m": pl.Float64,
                    "gor": pl.Float64,
                    "boca_x": pl.Float64,
                    "boca_y": pl.Float64,
                    "lp_x": pl.Float64,
                    "lp_y": pl.Float64,
                    "ep_x": pl.Float64,
                    "ep_y": pl.Float64,
                    "eur_oil": pl.Float64,
                    "eur_gas": pl.Float64,
                }
            )

        eur_by_poti_and_file: Dict[Tuple[str, str], Tuple[float, float]] = {}
        eur_by_poti: Dict[str, Tuple[float, float]] = {}
        if type_wells:
            for c in type_wells:
                p_key = normalize_key(c.p_tipo)
                if not p_key:
                    continue
                totals = c.compute_eur_totals(escenario)
                pair = (float(totals["eur_oil_km3"]), float(totals["eur_gas_mm3"]))
                f_key = normalize_file_key(c.archivo)
                if f_key and (p_key, f_key) not in eur_by_poti_and_file:
                    eur_by_poti_and_file[(p_key, f_key)] = pair
                if p_key not in eur_by_poti:
                    eur_by_poti[p_key] = pair

        rows = []
        for w in wells:
            cat_prev = w.active_category(marco, "PREVIA")
            cat_new = w.active_category(marco, "NUEVA")
            cat_act = w.active_category(marco, category_mode)
            archivo_key = normalize_file_key(w.archivo_origen)
            p_tipo_key = normalize_key(w.p_tipo)

            eur_oil_val = getattr(w, "eur_oil", None)
            eur_gas_val = getattr(w, "eur_gas", None)
            if eur_oil_val is None and eur_gas_val is None and p_tipo_key:
                hit = eur_by_poti_and_file.get((p_tipo_key, archivo_key)) or eur_by_poti.get(p_tipo_key)
                if hit is not None:
                    eur_oil_val, eur_gas_val = hit

            rows.append({
                "pozo_dbu": w.pozo_dbu,
                "pozo_dbu_norm": normalize_key(w.pozo_dbu),
                "pad": w.pad or "",
                "hub": w.hub or "",
                "tipo_area": w.tipo_area or "",
                "adr": w.adr or "",
                "area": w.area or "",
                "fluido": "Gas" if "GAS" in (w.fluido_principal or "").upper() else "Oil",
                "archivo_origen": w.archivo_origen or "",
                "archivo_key": archivo_key,
                "tipo_inventario": w.tipo_inventario or "",
                "umr_id": w.umr_id or "",
                "umr_key": normalize_key(w.umr_id),
                "trimestre": w.trimestre or "",
                "nivel": w.nivel or "",
                "nivel_original": w.nivel_original or "",
                "p_tipo": w.p_tipo or "",
                "p_tipo_key": p_tipo_key,
                "cat_previa": cat_prev,
                "cat_nueva": cat_new,
                "cat_activa": cat_act,
                "is_ups": w.is_ups_in_framework(marco),
                "anio": int(w.anio) if w.anio is not None else None,
                "zona": w.zona or "",
                "long_m": float(w.long_m if (w.long_m is not None and w.long_m > 0) else w.trajectory.horizontal_branch_length_m),
                "gor": float(w.gor) if w.gor is not None else None,
                "boca_x": float(w.trajectory.boca_x),
                "boca_y": float(w.trajectory.boca_y),
                "lp_x": float(w.trajectory.lp_x),
                "lp_y": float(w.trajectory.lp_y),
                "ep_x": float(w.trajectory.ep_x),
                "ep_y": float(w.trajectory.ep_y),
                "eur_oil": float(eur_oil_val) if eur_oil_val is not None else None,
                "eur_gas": float(eur_gas_val) if eur_gas_val is not None else None,
            })
        return pl.DataFrame(
            rows,
            schema_overrides={
                "anio": pl.Int64,
                "long_m": pl.Float64,
                "gor": pl.Float64,
                "boca_x": pl.Float64,
                "boca_y": pl.Float64,
                "lp_x": pl.Float64,
                "lp_y": pl.Float64,
                "ep_x": pl.Float64,
                "ep_y": pl.Float64,
                "eur_oil": pl.Float64,
                "eur_gas": pl.Float64,
            },
            infer_schema_length=None,
        )


class PolarsVectorizedCalculationService:
    """Motor de cómputo vectorial en Polars (Rust, SIMD multihilo, sin GIL)."""

    @staticmethod
    def compute_kpis_vectorized(df: pl.DataFrame, marco: str = "SEC") -> Dict[str, Any]:
        """Calcula Pozos, Pads, Landings y Longitud Promedio Ponderada por mediana de Pozo DBU en Polars."""
        if df.is_empty():
            return {
                "marco": marco,
                "engine": "polars-rust-simd",
                "total_pozos": 0,
                "total_pads": 0,
                "total_landings": 0,
                "pozos_con_longitud": 0,
                "longitud_promedio_ponderada": None,
            }

        visible = df.filter(~pl.col("is_ups"))
        if visible.is_empty():
            return {
                "marco": marco,
                "engine": "polars-rust-simd",
                "total_pozos": 0,
                "total_pads": 0,
                "total_landings": 0,
                "pozos_con_longitud": 0,
                "longitud_promedio_ponderada": None,
            }

        stats = visible.select([
            pl.col("pozo_dbu_norm").filter(pl.col("pozo_dbu_norm") != "").n_unique().alias("total_pozos"),
            pl.col("pad").filter(pl.col("pad") != "").n_unique().alias("total_pads"),
            pl.col("nivel").filter(pl.col("nivel") != "").n_unique().alias("total_landings"),
        ]).row(0, named=True)

        # Mediana de Long por cada Pozo DBU único y luego promedio aritmético
        long_df = (
            visible.lazy()
            .filter((pl.col("pozo_dbu_norm") != "") & (pl.col("long_m") > 0))
            .group_by("pozo_dbu_norm")
            .agg(pl.col("long_m").median().alias("median_long"))
            .select([
                pl.len().alias("pozos_con_longitud"),
                pl.col("median_long").mean().round(0).alias("avg_long"),
            ])
            .collect()
        )
        long_row = long_df.row(0, named=True) if not long_df.is_empty() else {"pozos_con_longitud": 0, "avg_long": None}

        return {
            "marco": marco.upper(),
            "engine": "polars-rust-simd",
            "total_pozos": int(stats["total_pozos"]),
            "total_pads": int(stats["total_pads"]),
            "total_landings": int(stats["total_landings"]),
            "pozos_con_longitud": int(long_row["pozos_con_longitud"]),
            "longitud_promedio_ponderada": float(long_row["avg_long"]) if long_row["avg_long"] is not None else None,
        }

    @staticmethod
    def compute_group_centroids_vectorized(
        df: pl.DataFrame, group_by: str = "AdR", marco: str = "SEC"
    ) -> Dict[str, Any]:
        """Calcula centroides espaciales (mediana X_LP, Y_LP) por AdR o Área con Polars group_by."""
        col_name = "area" if group_by.strip().upper() in ("AREA", "ÁREA") else "adr"
        if df.is_empty():
            return {"group_by": group_by, "engine": "polars-rust-simd", "count": 0, "centroids": []}

        agg_df = (
            df.lazy()
            .filter((~pl.col("is_ups")) & (pl.col(col_name) != ""))
            .group_by(col_name)
            .agg([
                pl.col("lp_x").median().round(2).alias("median_lp_x"),
                pl.col("lp_y").median().round(2).alias("median_lp_y"),
                pl.col("pozo_dbu_norm").n_unique().alias("pozos_count"),
                pl.col("pad").filter(pl.col("pad") != "").n_unique().alias("pads_count"),
            ])
            .sort(col_name)
            .collect()
        )

        centroids = [
            {
                "group_name": r[col_name],
                "group_type": "Area" if col_name == "area" else "AdR",
                "median_lp_x": float(r["median_lp_x"]),
                "median_lp_y": float(r["median_lp_y"]),
                "pozos_count": int(r["pozos_count"]),
                "pads_count": int(r["pads_count"]),
            }
            for r in agg_df.iter_rows(named=True)
        ]
        return {
            "group_by": group_by,
            "engine": "polars-rust-simd",
            "count": len(centroids),
            "centroids": centroids,
        }

    @staticmethod
    def aggregate_resrec_vectorized(
        records: List[ResRecVolumeRecord],
        active_umr_ids: Optional[set[str]] = None,
    ) -> Dict[str, Any]:
        """Agrupa y pivotea balances 03-RES-REC con Polars LazyFrame en < 5 ms."""
        empty_scope = {
            "metric_gross": {},
            "imperial_gross": {},
            "boe_gross": {},
            "metric_net": {},
            "imperial_net": {},
            "boe_net": {},
        }
        if not records:
            return {
                "engine": "polars-rust-simd",
                "total_records_aggregated": 0,
                "source_file": "",
                "operadores": [],
                "participaciones": [],
                "scopes_data": {
                    "Ambos": {k: {} for k in empty_scope},
                    "Res": {k: {} for k in empty_scope},
                    "Rec": {k: {} for k in empty_scope},
                },
                "pivot_records": [],
                "base_rows_count": 0,
                "base_rows": [],
                "by_categoria": [],
                "by_umr_id": [],
            }

        df = pl.DataFrame([
            {
                "archivo": r.archivo or "",
                "umr_id": r.umr_id,
                "umr_key": normalize_key(r.umr_id),
                "adr": r.adr or "",
                "concesion": r.concesion or "",
                "operador": r.operador or "",
                "participacion": float(r.participacion or 0.0),
                "resrec": (r.resrec or "Res").strip() or "Res",
                "categoria": r.categoria or "N/D",
                "fluido": r.fluido or "N/D",
                "oil_mmbbl": float(r.volumen_oil_mmbbl),
                "gas_bcf": float(r.volumen_gas_bcf),
                "boe_mmboe": float(r.volumen_boe_mmboe),
                "vol_metrico_gross": float(r.vol_metrico_gross or 0.0),
                "vol_imperial_gross": float(r.vol_imperial_gross or 0.0),
                "vol_boe_gross": float(r.vol_boe_gross or r.volumen_boe_mmboe or 0.0),
                "vol_metrico_net": float(r.vol_metrico_net or 0.0),
                "vol_imperial_net": float(r.vol_imperial_net or 0.0),
                "vol_boe_net": float(r.vol_boe_net or 0.0),
            }
            for r in records
        ])

        if active_umr_ids:
            filtered = df.filter(pl.col("umr_key").is_in(list(active_umr_ids)))
            if not filtered.is_empty():
                df = filtered

        by_cat = (
            df.lazy()
            .group_by("categoria")
            .agg([
                pl.len().alias("registros"),
                pl.col("oil_mmbbl").sum().round(3),
                pl.col("gas_bcf").sum().round(3),
                pl.col("boe_mmboe").sum().round(3),
            ])
            .sort("categoria")
            .collect()
        )

        by_umr = (
            df.lazy()
            .group_by("umr_id")
            .agg([
                pl.len().alias("registros"),
                pl.col("oil_mmbbl").sum().round(3),
                pl.col("gas_bcf").sum().round(3),
                pl.col("boe_mmboe").sum().round(3),
            ])
            .sort("umr_id")
            .limit(100)
            .collect()
        )

        # Agregaciones para ResRecTab (scopes_data, pivot_records, base_rows)
        vol_cols = (
            ("metric_gross", "vol_metrico_gross"),
            ("imperial_gross", "vol_imperial_gross"),
            ("boe_gross", "vol_boe_gross"),
            ("metric_net", "vol_metrico_net"),
            ("imperial_net", "vol_imperial_net"),
            ("boe_net", "vol_boe_net"),
        )

        def _scope_totals(sub_df: pl.DataFrame) -> Dict[str, Dict[str, float]]:
            out = {k: {} for k, _ in vol_cols}
            if sub_df.is_empty():
                return out
            grouped = (
                sub_df.lazy()
                .group_by("fluido")
                .agg([pl.col(c).sum().round(4).alias(k) for k, c in vol_cols])
                .collect()
            )
            for row in grouped.iter_rows(named=True):
                fl = str(row["fluido"])
                for k, _ in vol_cols:
                    out[k][fl] = float(row[k] or 0.0)
            return out

        df_res = df.filter(pl.col("resrec").str.to_uppercase() == "RES")
        df_rec = df.filter(pl.col("resrec").str.to_uppercase() == "REC")
        scopes_data = {
            "Ambos": _scope_totals(df),
            "Res": _scope_totals(df_res),
            "Rec": _scope_totals(df_rec),
        }

        piv_df = (
            df.lazy()
            .group_by(["adr", "resrec", "categoria", "fluido"])
            .agg([pl.col(c).sum().round(4).alias(k) for k, c in vol_cols])
            .sort(["adr", "resrec", "categoria", "fluido"])
            .collect()
        )
        pivot_map: Dict[Tuple[str, str, str], Dict[str, Any]] = {}
        for row in piv_df.iter_rows(named=True):
            pkey = (str(row["adr"]), str(row["resrec"]), str(row["categoria"]))
            entry = pivot_map.get(pkey)
            if entry is None:
                entry = {
                    "adr": pkey[0],
                    "resrec": pkey[1],
                    "categoria": pkey[2],
                    **{k: {} for k, _ in vol_cols},
                }
                pivot_map[pkey] = entry
            fl = str(row["fluido"])
            for k, _ in vol_cols:
                entry[k][fl] = float(row[k] or 0.0)

        source_files = [s for s in df["archivo"].unique().to_list() if s]
        operadores = sorted({str(op).strip() for op in df["operador"].unique().to_list() if op and str(op).strip()})
        participaciones = sorted({round(float(p), 6) for p in df["participacion"].unique().to_list() if p is not None})

        base_rows = (
            df.select([
                "umr_id",
                "adr",
                "concesion",
                "operador",
                "participacion",
                "resrec",
                "categoria",
                "fluido",
                "vol_metrico_gross",
                "vol_imperial_gross",
                "vol_boe_gross",
                "vol_metrico_net",
                "vol_imperial_net",
                "vol_boe_net",
            ])
            .head(2000)
            .to_dicts()
        )

        return {
            "engine": "polars-rust-simd",
            "total_records_aggregated": df.height,
            "source_file": source_files[0] if source_files else "",
            "operadores": operadores,
            "participaciones": participaciones,
            "scopes_data": scopes_data,
            "pivot_records": list(pivot_map.values()),
            "base_rows_count": df.height,
            "base_rows": base_rows,
            "by_categoria": by_cat.to_dicts(),
            "by_umr_id": by_umr.to_dicts(),
        }

    @staticmethod
    def aggregate_tecnicos_vectorized(
        records: List[TechnicalVolumeRecord],
        active_umr_ids: Optional[set[str]] = None,
    ) -> Dict[str, Any]:
        """Agrupa los 3.6M de registros de Salida_Inventario con Polars LazyFrame SIMD."""
        if not records:
            return {
                "engine": "polars-rust-simd",
                "total_records_aggregated": 0,
                "annual_profile_by_category": [],
                "by_umr_id": [],
            }

        df = pl.DataFrame({
            "umr_id": [r.umr_id for r in records],
            "umr_key": [normalize_key(r.umr_id) for r in records],
            "categoria": [r.categoria or "N/D" for r in records],
            "anio": [int(r.anio) for r in records],
            "oil_m3_d": [float(r.oil_m3_d) for r in records],
            "gas_km3_d": [float(r.gas_km3_d) for r in records],
        })

        if active_umr_ids:
            filtered = df.filter(pl.col("umr_key").is_in(list(active_umr_ids)))
            if not filtered.is_empty():
                df = filtered

        annual_profile = (
            df.lazy()
            .group_by(["anio", "categoria"])
            .agg([
                pl.len().alias("registros"),
                pl.col("oil_m3_d").sum().round(2),
                pl.col("gas_km3_d").sum().round(2),
            ])
            .sort(["anio", "categoria"])
            .limit(200)
            .collect()
        )

        by_umr = (
            df.lazy()
            .group_by("umr_id")
            .agg([
                pl.len().alias("registros"),
                pl.col("oil_m3_d").sum().round(2),
                pl.col("gas_km3_d").sum().round(2),
            ])
            .sort("umr_id")
            .limit(100)
            .collect()
        )

        return {
            "engine": "polars-rust-simd",
            "total_records_aggregated": df.height,
            "annual_profile_by_category": annual_profile.to_dicts(),
            "by_umr_id": by_umr.to_dicts(),
        }

    @staticmethod
    def compute_well_eur_join_vectorized(
        wells_df: pl.DataFrame,
        curves: List[TypeWellCurveEntity],
        escenario: str = "P50",
    ) -> Dict[str, Any]:
        """Hash-Join O(1) en Polars entre Pozos del Inventario y Curvas PozosTipo + estadísticas por fluido."""
        if wells_df.is_empty() or not curves:
            return {
                "engine": "polars-rust-simd",
                "escenario": escenario,
                "matched_wells_with_curve": 0,
                "eur_by_fluid_analytics": {},
                "gor_by_poti_analytics": [],
                "wells_eur": [],
            }

        visible = wells_df.filter(~pl.col("is_ups"))

        curve_rows = []
        for c in curves:
            totals = c.compute_eur_totals(escenario)
            gas_mm3 = totals["eur_gas_mm3"]
            fasb_f = c.factor_fasb_bdp if c.factor_fasb_bdp is not None else 1.0
            ngl_f = c.factor_ngl_bdp or 0.0
            gasol_f = c.factor_gasol_bdp or 0.0
            curve_rows.append({
                "archivo_key": c.archivo_key,
                "p_tipo_key": c.p_tipo_key,
                "eur_oil_km3": float(totals["eur_oil_km3"]),
                "eur_oil_kbbl": float(totals["eur_oil_kbbl"]),
                "eur_gas_mm3": float(gas_mm3),
                "eur_gas_kboe": float(totals["eur_gas_kboe"]),
                "eur_fasb_mm3": round(float(gas_mm3 * fasb_f), 3),
                "eur_ngl_m3": round(float(gas_mm3 * ngl_f), 2),
                "eur_gasol_m3": round(float(gas_mm3 * gasol_f), 2),
            })

        curves_df = pl.DataFrame(curve_rows).unique(subset=["p_tipo_key"], keep="first")

        # Hash-Join O(1) en Polars por p_tipo_key
        joined = visible.join(curves_df.drop("archivo_key"), on="p_tipo_key", how="inner")

        # Estadísticas vectorizadas de EUR por Fluido
        eur_stats_df = (
            joined.lazy()
            .group_by("fluido")
            .agg([
                pl.len().alias("count"),
                pl.col("eur_oil_kbbl").mean().round(2).alias("oil_mean"),
                pl.col("eur_oil_kbbl").median().round(2).alias("oil_median"),
                pl.col("eur_oil_kbbl").min().round(2).alias("oil_min"),
                pl.col("eur_oil_kbbl").max().round(2).alias("oil_max"),
                pl.col("eur_oil_kbbl").sum().round(2).alias("oil_sum"),
                pl.col("eur_gas_mm3").mean().round(2).alias("gas_mean"),
                pl.col("eur_gas_mm3").median().round(2).alias("gas_median"),
                pl.col("eur_gas_mm3").min().round(2).alias("gas_min"),
                pl.col("eur_gas_mm3").max().round(2).alias("gas_max"),
                pl.col("eur_gas_mm3").sum().round(2).alias("gas_sum"),
            ])
            .collect()
        )

        eur_by_fluid = {
            r["fluido"]: {
                "eur_oil_kbbl": {
                    "count": int(r["count"]),
                    "mean": float(r["oil_mean"] or 0.0),
                    "median": float(r["oil_median"] or 0.0),
                    "min": float(r["oil_min"] or 0.0),
                    "max": float(r["oil_max"] or 0.0),
                    "sum": float(r["oil_sum"] or 0.0),
                },
                "eur_gas_mm3": {
                    "count": int(r["count"]),
                    "mean": float(r["gas_mean"] or 0.0),
                    "median": float(r["gas_median"] or 0.0),
                    "min": float(r["gas_min"] or 0.0),
                    "max": float(r["gas_max"] or 0.0),
                    "sum": float(r["gas_sum"] or 0.0),
                },
            }
            for r in eur_stats_df.iter_rows(named=True)
        }

        # Estadísticas vectorizadas de GOR por Pozo Tipo
        gor_df = (
            visible.lazy()
            .filter(pl.col("gor").is_not_null() & (pl.col("p_tipo") != ""))
            .group_by("p_tipo")
            .agg([
                pl.len().alias("count"),
                pl.col("gor").mean().round(2).alias("mean"),
                pl.col("gor").median().round(2).alias("median"),
                pl.col("gor").min().round(2).alias("min"),
                pl.col("gor").max().round(2).alias("max"),
            ])
            .sort("p_tipo")
            .collect()
        )

        return {
            "engine": "polars-rust-simd",
            "escenario": escenario,
            "matched_wells_with_curve": joined.height,
            "eur_by_fluid_analytics": eur_by_fluid,
            "gor_by_poti_analytics": gor_df.to_dicts(),
            "wells_eur": joined.select([
                "pozo_dbu", "area", "fluido", "nivel", "p_tipo", "gor",
                "eur_oil_km3", "eur_oil_kbbl", "eur_gas_mm3", "eur_gas_kboe",
                "eur_fasb_mm3", "eur_ngl_m3", "eur_gasol_m3",
            ]).head(300).to_dicts(),
        }
