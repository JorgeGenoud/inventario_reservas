"""Instancia compartida de rate limiting liviano (slowapi) para endpoints de exportación masiva.

Regla operativa (PLAN_AREA_3_CONCURRENCIA_RENDIMIENTO):
  - Sin límite global por defecto (`default_limits=[]`) para no afectar lotes secuenciales
    de ~140 archivos del único operador `admin`.
  - Aplicado únicamente sobre endpoints de exportación pesada (`mapeo-frontend`).
"""
from __future__ import annotations

from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address, default_limits=[])
