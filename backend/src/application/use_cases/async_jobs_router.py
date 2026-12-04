"""Compatibilidad retroactiva — router movido a `src.interfaces.http.async_jobs_router`."""
from src.interfaces.http.async_jobs_router import router

__all__ = ["router"]
