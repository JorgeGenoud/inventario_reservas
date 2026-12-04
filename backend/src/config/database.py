"""Database configuration portable: MariaDB / SQL Server — engine, session, Base and health check."""
from __future__ import annotations

import logging
from typing import AsyncGenerator, Generator

import anyio
from sqlalchemy import MetaData, create_engine, text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from src.config.settings import settings

logger = logging.getLogger(__name__)

NAMING_CONVENTION = {
    "ix": "IX_%(table_name)s_%(column_0_name)s",
    "uq": "UQ_%(table_name)s_%(column_0_name)s",
    "ck": "CK_%(table_name)s_%(constraint_name)s",
    "fk": "FK_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "PK_%(table_name)s",
}


class Base(DeclarativeBase):
    """Base declarativa única para todos los modelos ORM y Alembic."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)


# Estrategia de dialecto resuelta vía DIP desde .env (MariaDB o SQL Server)
_strategy = settings.database_strategy
_echo = settings.app_env == "development"
_engine_kwargs = _strategy.engine_kwargs(echo=_echo, driver=settings.database_driver)

# Engine síncrono portable (recibe objeto `URL` construido con `URL.create`)
_sync_url = settings.database_url_sync_object
sync_engine = create_engine(_sync_url, **_engine_kwargs)

SyncSessionLocal = sessionmaker(
    bind=sync_engine,
    autoflush=False,
    expire_on_commit=False,
    class_=Session,
)

# Engine asíncrono portable (SQLAlchemy 2.x usa AsyncAdaptedQueuePool por defecto;
# excluye kwargs exclusivos de drivers síncronos como poolclass=QueuePool y fast_executemany)
_async_url = settings.database_url_async_object
_async_engine_kwargs = {
    k: v for k, v in _engine_kwargs.items() if k not in ("poolclass", "fast_executemany")
}

try:
    async_engine: AsyncEngine | None = create_async_engine(_async_url, **_async_engine_kwargs)
    AsyncSessionLocal = async_sessionmaker(
        bind=async_engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )
except Exception as exc:
    logger.warning(
        "[database] No se pudo inicializar async_engine (%s): %s. Usando sync_engine en threadpool.",
        settings.active_dbms,
        exc,
    )
    async_engine = None
    AsyncSessionLocal = None


def get_db() -> Generator[Session, None, None]:
    """Dependencia FastAPI para sesiones síncronas de base de datos."""
    db = SyncSessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


async def get_async_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependencia FastAPI para sesiones asíncronas de base de datos."""
    if AsyncSessionLocal is None:
        raise RuntimeError("Async engine no está configurado.")
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


def _ping_sync_db() -> bool:
    with sync_engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return True


async def check_db_connection() -> bool:
    """Verifica la conectividad con la base de datos sin bloquear el event loop."""
    try:
        if async_engine is not None:
            async with async_engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
            return True
        return await anyio.to_thread.run_sync(_ping_sync_db)
    except Exception as exc:
        logger.warning("[database] Fallo en check_db_connection (%s): %s", settings.active_dbms, exc)
        return False
