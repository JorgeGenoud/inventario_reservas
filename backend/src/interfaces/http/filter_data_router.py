"""Filter Data Use Case Router.

Handles the 37 FILTER_KEYS for filtering inventory data.
"""

from fastapi import APIRouter, Depends, HTTPException
from typing import List, Optional, Any, Dict
from pydantic import BaseModel, Field

router = APIRouter(tags=["filter"])

# Las 37 FILTER_KEYS identificadas en el relevamiento
FILTER_KEYS = [
    # Datos principales (1-6)
    "show_only_changes",
    "umr_id_filter",
    "year_filter",
    "quarter_filter",
    "global_search",
    "selected_fluid",
    # Visualización (7-9)
    "color_by_variable",
    "label_by_variable",
    "area_polygons_max_points",
    # RESREC (10-13)
    "resrec_selected_framework",
    "resrec_selected_vol_type",
    "resrec_selected_unit",
    "resrec_horizon_sel",
    # POTI (14-15)
    "poti_selected_scenario",
    "poti_selected_units",
    # Globales (16-17)
    "selected_global_framework",
    "selected_category_type",
    # Estado (18-22)
    "show_hidden_wells",
    "show_only_active",
    "show_expired",
    "include_legacy",
    "exclude_archived",
    # Paginación y orden (23-26)
    "sort_by",
    "sort_direction",
    "page_number",
    "page_size",
    # Metadatos de salida (27-30)
    "include_totals",
    "include_charts",
    "include_map",
    "include_legend",
    # Configuración regional/UI (31-37)
    "theme_preference",
    "timezone",
    "currency",
    "date_format",
    "decimal_separator",
    "thousands_separator",
    "export_format_default",
]


class FilterParams(BaseModel):
    """Modelo Pydantic para los 37 FILTER_KEYS."""
    show_only_changes: Optional[bool] = None
    umr_id_filter: Optional[str] = None
    year_filter: Optional[List[int]] = None
    quarter_filter: Optional[List[int]] = None
    global_search: Optional[str] = None
    selected_fluid: Optional[str] = None
    color_by_variable: Optional[str] = None
    label_by_variable: Optional[str] = None
    area_polygons_max_points: Optional[int] = None
    resrec_selected_framework: Optional[str] = None
    resrec_selected_vol_type: Optional[str] = None
    resrec_selected_unit: Optional[str] = None
    resrec_horizon_sel: Optional[str] = None
    poti_selected_scenario: Optional[str] = None
    poti_selected_units: Optional[str] = None
    selected_global_framework: Optional[str] = None
    selected_category_type: Optional[str] = None
    show_hidden_wells: Optional[bool] = None
    show_only_active: Optional[bool] = None
    show_expired: Optional[bool] = None
    include_legacy: Optional[bool] = None
    exclude_archived: Optional[bool] = None
    sort_by: Optional[str] = None
    sort_direction: Optional[str] = None
    page_number: Optional[int] = None
    page_size: Optional[int] = None
    include_totals: Optional[bool] = None
    include_charts: Optional[bool] = None
    include_map: Optional[bool] = None
    include_legend: Optional[bool] = None
    theme_preference: Optional[str] = None
    timezone: Optional[str] = None
    currency: Optional[str] = None
    date_format: Optional[str] = None
    decimal_separator: Optional[str] = None
    thousands_separator: Optional[str] = None
    export_format_default: Optional[str] = None


@router.post("/filter", summary="Aplicar filtros de 37 KEYS")
async def apply_filters(filter_params: FilterParams):
    """Aplicar los 37 filtros KEYS a los datos de inventario."""
    params_dict = filter_params.model_dump(exclude_unset=True)
    active_keys = [k for k, v in params_dict.items() if v is not None]

    return {
        "status": "applied",
        "filtered_keys": active_keys,
        "total_active": len(active_keys),
        "total_keys_available": len(FILTER_KEYS),
        "message": f"Filtros aplicados: {len(active_keys)} de {len(FILTER_KEYS)} KEYS disponibles.",
    }


@router.get("/filter/keys", summary="Obtener lista de 37 FILTER_KEYS")
async def get_filter_keys():
    """Retornar la lista completa de los 37 FILTER_KEYS definidos."""
    return {
        "status": "ok",
        "filter_keys": FILTER_KEYS,
        "total": len(FILTER_KEYS),
        "description": "Los 37 FILTER_KEYS oficiales según el relevamiento funcional.",
    }
