"""Database connection and session management."""

from contextlib import asynccontextmanager, contextmanager
from typing import AsyncGenerator, Generator

from sqlalchemy import create_engine, Engine
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, AsyncEngine, async_sessionmaker
from sqlalchemy.orm import sessionmaker, Session

from src.settings import settings

# Async database connection
async_db_url = settings.database_url
async_engine: AsyncEngine = create_async_engine(
    async_db_url,
    echo=False,
    future=True,
    pool_pre_ping=True,
    pool_recycle=300,
)
AsyncSessionLocal: sessionmaker = async_sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

# Sync database connection (for migrations)
sync_db_url = async_db_url.replace("postgresql+asyncpg", "postgresql")
sync_engine: Engine = create_engine(
    sync_db_url,
    echo=False,
    pool_pre_ping=True,
    pool_recycle=300,
)
SessionLocal: sessionmaker = sessionmaker(
    bind=sync_engine,
    class_=Session,
    expire_on_commit=False,
)


async def get_db_depends() -> AsyncGenerator[AsyncSession, None]:
    """Async session dependency for FastAPI routes."""
    if AsyncSessionLocal is None:
        raise RuntimeError("Database is not initialized")

    async with AsyncSessionLocal() as db:
        try:
            yield db
        except Exception:
            await db.rollback()
            raise
        finally:
            await db.close()


@asynccontextmanager
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Async database session context manager."""
    if AsyncSessionLocal is None:
        raise RuntimeError("Database is not initialized")

    async with AsyncSessionLocal() as db:
        yield db


@contextmanager
def get_db_sync() -> Generator[Session, None, None]:
    """Sync database session context manager (for migrations)."""
    if SessionLocal is None:
        raise RuntimeError("Database is not initialized")

    with SessionLocal() as db:
        yield db
