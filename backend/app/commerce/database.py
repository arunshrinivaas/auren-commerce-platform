"""Async SQLAlchemy engine, session factory, and base for AUREN commerce."""

from collections.abc import AsyncGenerator

from sqlalchemy import event
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.core.config import get_settings


class CommerceBase(DeclarativeBase):
    """Declarative base strictly for AUREN commerce tables."""


settings = get_settings()
_IS_SQLITE = settings.commerce_database_url.startswith("sqlite")

if _IS_SQLITE:
    engine = create_async_engine(
        settings.commerce_database_url,
        echo=settings.sql_echo,
        future=True,
    )

    @event.listens_for(engine.sync_engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _connection_record) -> None:
        """Configure SQLite foreign keys, WAL journal mode, and busy timeout."""
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA busy_timeout=5000")
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA synchronous=NORMAL")
        cursor.close()
else:
    engine = create_async_engine(
        settings.commerce_database_url,
        echo=settings.sql_echo,
        future=True,
        pool_pre_ping=True,
        pool_size=10,
        max_overflow=20,
        pool_recycle=1800,
    )


AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def get_commerce_db() -> AsyncGenerator[AsyncSession, None]:
    """Yield an async SQLAlchemy session for AUREN commerce requests."""
    async with AsyncSessionLocal() as session:
        yield session


async def init_commerce_db() -> None:
    """Run versioned migrations first, then ensure any new ORM tables exist."""
    import app.commerce.models  # noqa: F401
    from app.commerce.migrations import run_commerce_migrations

    if _IS_SQLITE:
        run_commerce_migrations(settings.commerce_database_url)

    async with engine.begin() as conn:
        await conn.run_sync(CommerceBase.metadata.create_all)
