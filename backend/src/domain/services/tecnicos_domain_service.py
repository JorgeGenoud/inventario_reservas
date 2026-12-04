"""Domain Service for Volumenes TECNICOS (02-Agrupa Pozos).

Replicates the exact business rules from legacy `app.py` (Stages 1-4):
- Unit systems: Volumen Metrico (Km3/Mm3), Volumen Imperial (kbbl/MMscf), Volumen BOE (KBOE + Total general [KBOE])
- Horizons: FIN DE VIDA UTIL vs FIN DE CONCESION (Principal + POST FC split by Fin de Concesion)
- Cross-filtered options: Archivo fuente Agrupa Pozos, Pozo/Perfil (Documento), Cat_Actual, Mes-Anio range
- Corporate summary grouped by AdR + Cat_Actual + TOTAL
- Monthly / Daily profiles (total and by category)
"""
from __future__ import annotations

import calendar
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from src.domain.entities.masters import InventoryWellEntity, TechnicalVolumeRecord
from src.domain.services.join_engines import normalize_key

TECNICOS_KM3_TO_KBBL: float = 6.28935
TECNICOS_MM3_TO_MMSCF: float = 35.3146667
TECNICOS_MM3_TO_KBOE: float = 6.28935

TECNICOS_LIQUID_FLUIDS: Tuple[str, ...] = ("Primaria", "Condensado", "NGL", "Gasolina")
TECNICOS_GAS_FLUIDS: Tuple[str, ...] = ("Gas Libre", "Gas Disuelto")


@dataclass(frozen=True)
class UnitSystemSpec:
    token: str
    label: str
    liquid_unit: str
    gas_unit: str
    liquid_factor: float
    gas_factor: float
    include_total_boe: bool = False


UNIT_SYSTEM_STRATEGIES: Dict[str, UnitSystemSpec] = {
    "VOLUMEN METRICO": UnitSystemSpec(
        token="METRIC",
        label="Volumen Métrico",
        liquid_unit="Km3",
        gas_unit="Mm3",
        liquid_factor=1.0,
        gas_factor=1.0,
        include_total_boe=False,
    ),
    "VOLUMEN MÉTRICO": UnitSystemSpec(
        token="METRIC",
        label="Volumen Métrico",
        liquid_unit="Km3",
        gas_unit="Mm3",
        liquid_factor=1.0,
        gas_factor=1.0,
        include_total_boe=False,
    ),
    "VOLUMEN IMPERIAL": UnitSystemSpec(
        token="IMPERIAL",
        label="Volumen Imperial",
        liquid_unit="kbbl",
        gas_unit="MMscf",
        liquid_factor=TECNICOS_KM3_TO_KBBL,
        gas_factor=TECNICOS_MM3_TO_MMSCF,
        include_total_boe=False,
    ),
    "VOLUMEN BOE": UnitSystemSpec(
        token="BOE",
        label="Volumen BOE",
        liquid_unit="KBOE",
        gas_unit="KBOE",
        liquid_factor=TECNICOS_KM3_TO_KBBL,
        gas_factor=TECNICOS_MM3_TO_KBOE,
        include_total_boe=True,
    ),
}


@dataclass(frozen=True)
class TecnicosQueryCriteria:
    marco: str = "SEC"
    archivos: Tuple[str, ...] = field(default_factory=tuple)
    sistema_unidades: str = "Volumen Métrico"
    horizonte_tecnico: str = "FIN DE VIDA UTIL"
    documentos: Tuple[str, ...] = field(default_factory=tuple)
    categorias: Tuple[str, ...] = field(default_factory=tuple)
    inicio_mes: Optional[str] = None
    fin_mes: Optional[str] = None
    profile_rate_mode: str = "Volumen mensual"
    include_post_fc_profiles: bool = False
    include_full_data: bool = False


def _resolve_unit_spec(sistema_unidades: str) -> UnitSystemSpec:
    norm = (sistema_unidades or "Volumen Métrico").strip().upper()
    return UNIT_SYSTEM_STRATEGIES.get(norm, UNIT_SYSTEM_STRATEGIES["VOLUMEN METRICO"])


def _parse_fc_ym(raw_fc: Optional[str]) -> Optional[str]:
    if not raw_fc:
        return None
    s = str(raw_fc).strip()
    if not s:
        return None
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%Y/%m/%d", "%Y-%m"):
        try:
            dt = datetime.strptime(s[:10], fmt)
            return f"{dt.year:04d}-{dt.month:02d}"
        except Exception:
            continue
    return None


def _days_in_ym(ym: str) -> int:
    try:
        year_s, month_s = ym.split("-")
        return calendar.monthrange(int(year_s), int(month_s))[1]
    except Exception:
        return 30


@dataclass
class _ProjectedRow:
    umr_id: str
    archivo: str
    documento: str
    categoria: str
    adr: str
    area: str
    fluido_principal: str
    fin_concesion_ym: Optional[str]
    fecha_ym: str
    anio: int
    volumes: Dict[str, float]
    is_post_fc: bool
    has_valid_fc: bool


class TecnicosDomainService:
    """Pure domain engine for Volumenes TECNICOS calculations."""

    @staticmethod
    def _build_inventory_context(
        filtered_wells: Sequence[InventoryWellEntity],
    ) -> Dict[str, Dict[str, Optional[str]]]:
        context: Dict[str, Dict[str, Optional[str]]] = {}
        for w in filtered_wells:
            umr_k = normalize_key(w.umr_id)
            if not umr_k or umr_k in context:
                continue
            context[umr_k] = {
                "adr": (w.adr or "").strip() or "Sin AdR",
                "area": (w.area or "").strip() or "",
                "fluido": (w.fluido_principal or "").strip() or "",
                "fc_ym": _parse_fc_ym(w.fin_concesion),
            }
        return context

    @classmethod
    def _project_rows(
        cls,
        records: Sequence[TechnicalVolumeRecord],
        inventory_context: Dict[str, Dict[str, Optional[str]]],
        unit_spec: UnitSystemSpec,
    ) -> Tuple[List[_ProjectedRow], Dict[str, str]]:
        display_columns: Dict[str, str] = {}
        for fluid in TECNICOS_LIQUID_FLUIDS:
            display_columns[fluid] = f"{fluid} [{unit_spec.liquid_unit}]"
        for fluid in TECNICOS_GAS_FLUIDS:
            display_columns[fluid] = f"{fluid} [{unit_spec.gas_unit}]"

        use_umr_filter = bool(inventory_context)
        projected: List[_ProjectedRow] = []

        for rec in records:
            umr_k = normalize_key(rec.umr_id)
            if use_umr_filter and umr_k not in inventory_context:
                continue
            ctx = inventory_context.get(umr_k, {})
            fecha_ym = rec.fecha_ym or (f"{rec.anio:04d}-01" if rec.anio > 0 else "")
            fc_ym = ctx.get("fc_ym")
            has_valid_fc = bool(fecha_ym and fc_ym)
            is_post_fc = bool(has_valid_fc and fecha_ym > str(fc_ym))

            prim = (rec.primaria_km3 or rec.oil_m3_d or 0.0) * unit_spec.liquid_factor
            cond = (rec.condensado_km3 or 0.0) * unit_spec.liquid_factor
            ngl = (rec.ngl_km3 or 0.0) * unit_spec.liquid_factor
            gaso = (rec.gasolina_km3 or 0.0) * unit_spec.liquid_factor
            gas_libre = (rec.gas_libre_mm3 or rec.gas_km3_d or 0.0) * unit_spec.gas_factor
            gas_dis = (rec.gas_disuelto_mm3 or 0.0) * unit_spec.gas_factor

            vols: Dict[str, float] = {
                display_columns["Primaria"]: prim,
                display_columns["Condensado"]: cond,
                display_columns["NGL"]: ngl,
                display_columns["Gasolina"]: gaso,
                display_columns["Gas Libre"]: gas_libre,
                display_columns["Gas Disuelto"]: gas_dis,
            }
            if unit_spec.include_total_boe:
                vols["Total general [KBOE]"] = sum(vols.values())

            projected.append(
                _ProjectedRow(
                    umr_id=rec.umr_id,
                    archivo=rec.archivo,
                    documento=(rec.documento or "").strip() or rec.umr_id,
                    categoria=(rec.categoria or "N/D").strip() or "N/D",
                    adr=str(ctx.get("adr") or "Sin AdR"),
                    area=str(ctx.get("area") or ""),
                    fluido_principal=str(ctx.get("fluido") or ""),
                    fin_concesion_ym=fc_ym,
                    fecha_ym=fecha_ym,
                    anio=rec.anio or (int(fecha_ym[:4]) if len(fecha_ym) >= 4 and fecha_ym[:4].isdigit() else 0),
                    volumes=vols,
                    is_post_fc=is_post_fc,
                    has_valid_fc=has_valid_fc,
                )
            )
        return projected, display_columns

    @staticmethod
    def _build_summary(
        rows: Sequence[_ProjectedRow],
        volume_columns: Sequence[str],
    ) -> List[Dict[str, Any]]:
        if not rows or not volume_columns:
            return []

        grouped: Dict[Tuple[str, str], Dict[str, float]] = {}
        for row in rows:
            key = (row.adr, row.categoria)
            bucket = grouped.setdefault(key, {c: 0.0 for c in volume_columns})
            for col in volume_columns:
                bucket[col] += row.volumes.get(col, 0.0)

        result: List[Dict[str, Any]] = []
        totals = {c: 0.0 for c in volume_columns}
        for (adr, cat) in sorted(grouped.keys()):
            bucket = grouped[(adr, cat)]
            item: Dict[str, Any] = {"AdR": adr, "Cat_Actual": cat, "is_total": False}
            for col in volume_columns:
                val = round(bucket[col], 2)
                item[col] = val
                totals[col] += bucket[col]
            result.append(item)

        total_row: Dict[str, Any] = {"AdR": "Total general", "Cat_Actual": "", "is_total": True}
        for col in volume_columns:
            total_row[col] = round(totals[col], 2)
        result.append(total_row)
        return result

    @staticmethod
    def _build_monthly_profile(
        rows: Sequence[_ProjectedRow],
        display_columns: Dict[str, str],
        unit_spec: UnitSystemSpec,
        rate_mode: str,
    ) -> List[Dict[str, Any]]:
        if not rows:
            return []

        is_daily = (rate_mode or "").strip() == "Producción diaria" and unit_spec.token == "METRIC"
        vol_cols = list(display_columns.values())

        by_month_cat: Dict[Tuple[str, str], Dict[str, float]] = {}
        for row in rows:
            if not row.fecha_ym:
                continue
            key = (row.fecha_ym, row.categoria)
            bucket = by_month_cat.setdefault(key, {c: 0.0 for c in vol_cols})
            factor = 1000.0 / float(_days_in_ym(row.fecha_ym)) if is_daily else 1.0
            for col in vol_cols:
                bucket[col] += row.volumes.get(col, 0.0) * factor

        out: List[Dict[str, Any]] = []
        for (ym, cat) in sorted(by_month_cat.keys()):
            bucket = by_month_cat[(ym, cat)]
            entry: Dict[str, Any] = {"fecha_ym": ym, "categoria": cat}
            for fluid, col in display_columns.items():
                entry[fluid] = round(bucket.get(col, 0.0), 3)
            out.append(entry)
        return out

    @classmethod
    def evaluate(
        cls,
        records: Sequence[TechnicalVolumeRecord],
        filtered_wells: Sequence[InventoryWellEntity],
        criteria: TecnicosQueryCriteria,
    ) -> Dict[str, Any]:
        unit_spec = _resolve_unit_spec(criteria.sistema_unidades)
        inv_ctx = cls._build_inventory_context(filtered_wells)
        projected_all, display_columns = cls._project_rows(records, inv_ctx, unit_spec)

        archivos_options = sorted({r.archivo for r in projected_all if r.archivo})
        selected_archivos = {a.strip() for a in criteria.archivos if a.strip()}
        if selected_archivos:
            projected_arch = [r for r in projected_all if r.archivo in selected_archivos]
        else:
            projected_arch = projected_all

        selected_docs = {d.strip() for d in criteria.documentos if d.strip()}
        selected_cats = {c.strip() for c in criteria.categorias if c.strip()}

        # Opciones cruzadas idénticas a app.py L32565-32603
        doc_options = sorted(
            {
                r.documento
                for r in projected_arch
                if r.documento and (not selected_cats or r.categoria in selected_cats)
            }
        )
        cat_options = sorted(
            {
                r.categoria
                for r in projected_arch
                if r.categoria and (not selected_docs or r.documento in selected_docs)
            }
        )

        valid_docs = {d for d in selected_docs if d in set(doc_options)}
        valid_cats = {c for c in selected_cats if c in set(cat_options)}

        context_rows = [
            r
            for r in projected_arch
            if (not valid_docs or r.documento in valid_docs)
            and (not valid_cats or r.categoria in valid_cats)
        ]

        month_options = sorted({r.fecha_ym for r in context_rows if r.fecha_ym})
        min_month = month_options[0] if month_options else None
        max_month = month_options[-1] if month_options else None

        applied_inicio = criteria.inicio_mes if (criteria.inicio_mes in month_options) else min_month
        applied_fin = criteria.fin_mes if (criteria.fin_mes in month_options) else max_month
        invalid_range = bool(applied_inicio and applied_fin and applied_inicio > applied_fin)

        if invalid_range:
            ranged_rows: List[_ProjectedRow] = []
        else:
            ranged_rows = [
                r
                for r in context_rows
                if (not applied_inicio or not r.fecha_ym or r.fecha_ym >= applied_inicio)
                and (not applied_fin or not r.fecha_ym or r.fecha_ym <= applied_fin)
            ]

        horizonte_norm = (criteria.horizonte_tecnico or "FIN DE VIDA UTIL").strip().upper()
        if horizonte_norm == "FIN DE CONCESION":
            principal_rows = [r for r in ranged_rows if r.has_valid_fc and not r.is_post_fc]
            post_fc_rows = [r for r in ranged_rows if r.is_post_fc]
        else:
            principal_rows = ranged_rows
            post_fc_rows = []

        volume_cols = list(display_columns.values())
        if unit_spec.include_total_boe:
            volume_cols.append("Total general [KBOE]")

        summary_principal = cls._build_summary(principal_rows, volume_cols)
        summary_post_fc = cls._build_summary(post_fc_rows, volume_cols) if horizonte_norm == "FIN DE CONCESION" else []
        monthly_profiles = cls._build_monthly_profile(
            principal_rows, display_columns, unit_spec, criteria.profile_rate_mode
        )
        post_fc_profiles = (
            cls._build_monthly_profile(post_fc_rows, display_columns, unit_spec, criteria.profile_rate_mode)
            if (horizonte_norm == "FIN DE CONCESION" and criteria.include_post_fc_profiles)
            else []
        )

        # Compatibilidad con el perfil anual previo
        annual_map: Dict[Tuple[int, str], Dict[str, float]] = {}
        prim_col = display_columns["Primaria"]
        gas_l_col = display_columns["Gas Libre"]
        gas_d_col = display_columns["Gas Disuelto"]
        for r in principal_rows:
            k = (r.anio, r.categoria)
            cur = annual_map.setdefault(k, {"oil_m3_d": 0.0, "gas_km3_d": 0.0, "registros": 0})
            cur["oil_m3_d"] += r.volumes.get(prim_col, 0.0)
            cur["gas_km3_d"] += r.volumes.get(gas_l_col, 0.0) + r.volumes.get(gas_d_col, 0.0)
            cur["registros"] += 1

        annual_profile = [
            {
                "anio": yr,
                "categoria": cat,
                "registros": int(vals["registros"]),
                "oil_m3_d": round(vals["oil_m3_d"], 2),
                "gas_km3_d": round(vals["gas_km3_d"], 2),
            }
            for (yr, cat), vals in sorted(annual_map.items())
        ]

        full_data: List[Dict[str, Any]] = []
        if criteria.include_full_data:
            for r in principal_rows[:2000]:
                item: Dict[str, Any] = {
                    "UMR ID": r.umr_id,
                    "Archivo": r.archivo,
                    "Pozo/Perfil": r.documento,
                    "Cat_Actual": r.categoria,
                    "AdR": r.adr,
                    "Area": r.area,
                    "FECHA": r.fecha_ym,
                    "Fin de Concesión": r.fin_concesion_ym or "",
                }
                for col in volume_cols:
                    item[col] = round(r.volumes.get(col, 0.0), 3)
                full_data.append(item)

        return {
            "engine": "tecnicos-domain-service",
            "total_records_aggregated": len(principal_rows),
            "horizonte_tecnico": horizonte_norm,
            "sistema_unidades": unit_spec.label,
            "unit_meta": {
                "token": unit_spec.token,
                "liquid_unit": unit_spec.liquid_unit,
                "gas_unit": unit_spec.gas_unit,
                "include_total_boe": unit_spec.include_total_boe,
            },
            "display_columns": display_columns,
            "volume_columns": volume_cols,
            "options": {
                "archivos": archivos_options,
                "documentos": doc_options,
                "categorias": cat_options,
                "months": month_options,
            },
            "applied_range": {
                "min_month": min_month,
                "max_month": max_month,
                "inicio_mes": applied_inicio,
                "fin_mes": applied_fin,
                "invalid": invalid_range,
            },
            "summary_principal": summary_principal,
            "summary_post_fc": summary_post_fc,
            "monthly_profiles": monthly_profiles,
            "post_fc_profiles": post_fc_profiles,
            "annual_profile_by_category": annual_profile,
            "full_data": full_data,
            "full_data_total": len(principal_rows),
        }
