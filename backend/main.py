"""FastAPI Application - Mapeo de Inventario Reservas.

Backend API con arquitectura modular y MariaDB.
Endpoint base: /api/v1/
"""

import sys
from pathlib import Path

# FORZAR backend al índice 0 absoluto de sys.path para que 'src' siempre
# resuelva a 'backend/src' y nunca sea ensombrecido por la raíz del proyecto.
_backend_dir = str(Path(__file__).resolve().parent)
while _backend_dir in sys.path:
    sys.path.remove(_backend_dir)
sys.path.insert(0, _backend_dir)

# Purgar cualquier 'src' importado previamente desde fuera de backend
for mod in list(sys.modules.keys()):
    if mod == "src" or mod.startswith("src."):
        del sys.modules[mod]

from contextlib import asynccontextmanager
import threading
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from src.config.settings import settings
from src.config.app_config import App_config
from src.interfaces.http.rate_limiter import limiter
from src.interfaces.http.load_inventory_router import router as load_inventory_router
from src.interfaces.http.promote_router import router as promote_inventory_router
from src.interfaces.http.export_data_router import router as export_data_router
from src.interfaces.http.filter_data_router import router as filter_data_router
from src.interfaces.http.inventory_data_router import router as inventory_data_router
from src.interfaces.http.masters_router import router as masters_pipeline_router
from src.interfaces.http.async_jobs_router import router as async_jobs_router
from src.interfaces.http.validation_router import router as validation_router
from src.interfaces.http.config_router import router as config_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Cargar Singleton App_config desde el DBMS activo (MariaDB / SQL Server) al arrancar
    App_config.cargar()
    from src.bootstrap.container import init_app_container
    container = init_app_container(app)
    print(f"[BOOTSTRAP] App_config cargado ({settings.active_dbms}). q_actual = '{App_config.q_actual}'")

    def _prewarm() -> None:
        try:
            container.load_enriched_inventory(mode="ACTUAL")
        except Exception:
            pass

    threading.Thread(target=_prewarm, name="mapeo-prewarm", daemon=True).start()
    yield

# Crear la aplicación FastAPI
app = FastAPI(
    title="Mapeo de Inventario Reservas API",
    version="1.0.0",
    description="API para gestión de inventario de reservas (MariaDB / SQL Server)",
    docs_url="/docs",
    redoc_url="/redoc",
    default_response_class=JSONResponse,
    lifespan=lifespan,
)

# Rate limiting liviano (solo endpoints decorados explícitamente, nunca ingesta admin)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Compresión GZip para payloads JSON grandes (ADR-037)
app.add_middleware(GZipMiddleware, minimum_size=1024, compresslevel=5)

# Configurar CORS usando settings desde .env
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.get_cors_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# Endpoints base y de salud
# ============================================================

@app.get("/", tags=["root"])
async def root():
    """Raíz de la API."""
    return {
        "message": "Mapeo de Inventario Reservas API",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
    }


@app.get("/health", include_in_schema=False)
@app.get("/api/v1/health", tags=["health"], summary="Health check endpoint")
async def health_check():
    """Health check - verifica que la API y la BD estén funcionando."""
    from src.config.database import check_db_connection

    db_ok = await check_db_connection()
    creds = settings.to_database_credentials()

    return {
        "status": "ok" if db_ok else "db_warning",
        "service": "mapeo-inventario-api",
        "database_connected": db_ok,
        "dbms": settings.active_dbms,
        "database": creds.database,
        "environment": settings.app_env,
    }


@app.get("/api/v1/", tags=["root"], summary="API root endpoint")
async def api_root():
    """Endpoint raíz de la API versionada."""
    return {
        "message": "Mapeo de Inventario Reservas API v1",
        "version": "1.0.0",
        "base_path": "/api/v1",
        "endpoints": {
            "health": "/api/v1/health",
            "documentation": "/docs",
            "load_inventory": "/api/v1/load-inventory",
            "filter": "/api/v1/filter",
            "filter_keys": "/api/v1/filter/keys",
            "export_excel": "/api/v1/export/excel/{format_type}",
            "export_txt": "/api/v1/export/txt/{format_type}",
        },
    }


# ============================================================
# Routers de casos de uso
# ============================================================

app.include_router(load_inventory_router, prefix="/api/v1")
app.include_router(promote_inventory_router, prefix="/api/v1")
app.include_router(export_data_router, prefix="/api/v1")
app.include_router(filter_data_router, prefix="/api/v1")
app.include_router(inventory_data_router, prefix="/api/v1")
app.include_router(masters_pipeline_router, prefix="/api/v1")
app.include_router(async_jobs_router, prefix="/api/v1")
app.include_router(validation_router, prefix="/api/v1")
app.include_router(config_router, prefix="/api/v1")


@app.get("/api/v1/test", tags=["test"])
async def api_test():
    """Endpoint de prueba para verificar que la API carga."""
    return {"status": "ok", "message": "API v1 funcionando correctamente"}


# ============================================================
# Entrada principal
# ============================================================

if __name__ == "__main__":
    import uvicorn

    creds = settings.to_database_credentials()
    print("Starting Mapeo Inventario Reservas API")
    print(f"   Server:  http://{settings.host}:{settings.port}")
    print(f"   API:     http://{settings.host}:{settings.port}/api/v1/")
    print(f"   Docs:    http://{settings.host}:{settings.port}/docs")
    print(f"   DBMS:    {settings.active_dbms}")
    print(f"   DB:      {creds.database} ({creds.host}:{creds.port})")
    print()

    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.reload,
        log_level=settings.log_level.lower(),
    )
