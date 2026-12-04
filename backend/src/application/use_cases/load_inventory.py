"""Compatibilidad retroactiva — router movido a `src.interfaces.http.load_inventory_router`."""
from src.interfaces.http.load_inventory_router import (
    _process_uploaded_excel_high_perf,
    router,
)

__all__ = ["_process_uploaded_excel_high_perf", "router"]
