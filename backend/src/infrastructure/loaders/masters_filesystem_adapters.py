"""Fachada de compatibilidad para los loaders modulares en `src/infrastructure/loaders/`."""
from src.infrastructure.loaders.file_signature_cache import FileSignatureCacheDecorator
from src.infrastructure.loaders.inventory_excel_loader import ExcelInventoryLoaderAdapter
from src.infrastructure.loaders.pivot_excel_loader import ExcelPivotLoaderAdapter
from src.infrastructure.loaders.agrupa_pozos_excel_loader import ExcelAgrupaPozosLoaderAdapter
from src.infrastructure.loaders.resrec_excel_loader import ExcelResRecLoaderAdapter
from src.infrastructure.loaders.kmz_polygon_loader import KmzPolygonLoaderAdapter
from src.infrastructure.loaders.pa_excel_loader import ExcelAnnualPlanLoaderAdapter

__all__ = [
    "FileSignatureCacheDecorator",
    "ExcelInventoryLoaderAdapter",
    "ExcelPivotLoaderAdapter",
    "ExcelAgrupaPozosLoaderAdapter",
    "ExcelResRecLoaderAdapter",
    "KmzPolygonLoaderAdapter",
    "ExcelAnnualPlanLoaderAdapter",
]
