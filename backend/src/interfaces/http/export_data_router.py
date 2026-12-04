"""Export Data Use Case Router.

Handles export formats (Excel y TXT) specified in RELEVAMIENTO_export.md.
"""

from fastapi import APIRouter, HTTPException, Query, Depends
from typing import Optional, List
import io

router = APIRouter(tags=["export"])

# 14 formatos Excel
EXCEL_FORMATS = [
    "inventory_summary",
    "inventory_detailed",
    "inventory_by_category",
    "inventory_by_landing",
    "inventory_by_area",
    "inventory_by_PoTi",
    "inventory_by_year",
    "inventory_by_fluid",
    "promotion_report",
    "inventory_value",
    "stock_level",
    "inventory_turnover",
    "reserves_summary",
    "custom_report",
]

# 2 formatos TXT
TXT_FORMATS = ["summary", "detailed"]


@router.get("/export/excel/{format_type}", summary="Exportar a formato Excel")
async def export_excel(
    format_type: str,
    db_conn: str = Depends(lambda: "mapeo_inventario"),
):
    """Exportar datos a uno de los 14 formatos de Excel especificados."""
    if format_type not in EXCEL_FORMATS:
        raise HTTPException(
            status_code=400,
            detail=f"Formato no válido. Formatos Excel disponibles: {', '.join(EXCEL_FORMATS)}",
        )

    format_specs = {
        "inventory_summary": {
            "description": "Resumen ejecutivo de inventario",
            "columns": ["ID", "Boca", "LP", "EP", "Categoría", "Landing", "Total"],
            "filename": "inventario_resumen.xlsx",
        },
        "inventory_detailed": {
            "description": "Inventario detalle completo",
            "columns": ["ID", "Boca", "LP", "EP", "Categoría", "Landing", "Área", "PoTi", "Fecha", "Valor"],
            "filename": "inventario_detalle.xlsx",
        },
        "inventory_by_category": {
            "description": "Inventario por categoría/PoTi",
            "columns": ["Categoría", "Boca", "LP", "EP", "Cantidad", "Valor Unitario"],
            "filename": "inventario_por_categoria.xlsx",
        },
        "inventory_by_landing": {
            "description": "Inventario por área de aterrizaje",
            "columns": ["Landing", "Boca", "LP", "EP", "Total", "Última Actualización"],
            "filename": "inventario_por_landing.xlsx",
        },
        "inventory_by_area": {
            "description": "Inventario por área geográfica",
            "columns": ["Área", "Boca", "LP", "EP", "Cantidad", "Estado"],
            "filename": "inventario_por_area.xlsx",
        },
        "inventory_by_PoTi": {
            "description": "Inventario por Point of Interest",
            "columns": ["PoTi", "Boca", "LP", "EP", "Cantidad", "Prioridad"],
            "filename": "inventario_por_PoTi.xlsx",
        },
        "inventory_by_year": {
            "description": "Inventario por año/fiscal",
            "columns": ["Año", "Boca", "LP", "EP", "Total Ingresos", "Total Egresos"],
            "filename": "inventario_por_año.xlsx",
        },
        "inventory_by_fluid": {
            "description": "Inventario por fluido (Oil/Gas)",
            "columns": ["Fluido", "Categoría", "Boca", "LP", "EP", "Volumen"],
            "filename": "inventario_por_fluido.xlsx",
        },
        "promotion_report": {
            "description": "Reporte de promociones ACTUAL",
            "columns": ["ID", "Fecha Promoción", "Registro Anterior", "Nuevo Estado", "SHA-256", "Usuario"],
            "filename": "reporte_promociones.xlsx",
        },
        "inventory_value": {
            "description": "Valoración de inventario",
            "columns": ["ID", "Categoría", "Volumen", "Valor Unitario", "Valor Total", "Fecha"],
            "filename": "valoracion_inventario.xlsx",
        },
        "stock_level": {
            "description": "Niveles de stock",
            "columns": ["ID", "Ubicación", "Categoría", "Stock Actual", "Stock Mínimo", "Stock Máximo"],
            "filename": "niveles_stock.xlsx",
        },
        "inventory_turnover": {
            "description": "Rotación de inventario",
            "columns": ["ID", "Producto", "Fecha Entrada", "Fecha Salida", "Días en Inventario", "Velocidad"],
            "filename": "rotacion_inventario.xlsx",
        },
        "reserves_summary": {
            "description": "Resumen de reservas",
            "columns": ["ID", "Tipo Reserva", "Volumen", "Clasificación", "Fecha Certificación", "Estado"],
            "filename": "resumen_reservas.xlsx",
        },
        "custom_report": {
            "description": "Reporte personalizable",
            "columns": ["Campo 1", "Campo 2", "Campo 3", "Campo 4", "Campo 5", "Campo 6"],
            "filename": "reporte_personalizado.xlsx",
        },
    }

    spec = format_specs.get(format_type, {})

    return {
        "status": "format_info",
        "format_type": format_type,
        "description": spec.get("description", "Reporte personalizado"),
        "columns": spec.get("columns", []),
        "filename": spec.get("filename", "reporte.xlsx"),
        "message": "Solicitud de exportación recibida - generación de archivo lista para procesar.",
        "structural_spec": "Definido en RELEVAMIENTO_export.md - 14 formatos Excel con columnas específicas",
    }


@router.get("/export/txt/{format_type}", summary="Exportar a formato TXT")
async def export_txt(
    format_type: str,
    db_conn: str = Depends(lambda: "mapeo_inventario"),
):
    """Exportar datos a formato TXT (summary o detailed)."""
    if format_type not in TXT_FORMATS:
        raise HTTPException(
            status_code=400,
            detail=f"Formato TXT no válido. Use 'summary' o 'detailed'.",
        )

    format_descriptions = {
        "summary": "Resumen TXT con datos esenciales",
        "detailed": "Reporte detallado TXT con toda la información",
    }

    return {
        "status": "info",
        "format_type": format_type,
        "description": format_descriptions.get(format_type, "Resumen TXT"),
        "message": "Solicitud de exportación TXT recibida.",
        "structural_spec": "Definido en RELEVAMIENTO_export.md - 2 formatos TXT",
    }
