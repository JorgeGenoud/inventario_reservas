"""Router agregador del pipeline de maestros (UC-01 a UC-19)."""
from __future__ import annotations

from fastapi import APIRouter

from src.interfaces.http.analytics_router import router as analytics_router
from src.interfaces.http.export_router import router as export_router
from src.interfaces.http.inventory_router import router as inventory_router
from src.interfaces.http.kmz_pa_router import router as kmz_pa_router
from src.interfaces.http.pozos_tipo_router import router as pozos_tipo_router
from src.interfaces.http.resrec_router import router as resrec_router
from src.interfaces.http.tecnicos_router import router as tecnicos_router

router = APIRouter(tags=["masters-pipeline"])
router.include_router(inventory_router)
router.include_router(pozos_tipo_router)
router.include_router(tecnicos_router)
router.include_router(resrec_router)
router.include_router(kmz_pa_router)
router.include_router(analytics_router)
router.include_router(export_router)
