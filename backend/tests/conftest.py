"""Pytest fixtures providing an isolated SQLite commerce test database."""

from collections.abc import AsyncGenerator
from pathlib import Path

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.commerce.database import CommerceBase, get_commerce_db
from app.commerce.models import Category, Product, ProductVariant
from app.commerce.seed_auren import seed_auren_catalog
from app.core.rate_limit import reset_rate_limits
from app.main import create_app


@pytest.fixture(autouse=True)
def _reset_shared_rate_limits():
    reset_rate_limits()
    yield
    reset_rate_limits()


@pytest_asyncio.fixture
async def test_session_factory(tmp_path: Path):
    """Create an isolated temporary SQLite database for each test."""
    db_file = tmp_path / "test_auren_commerce.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_file}", future=True)

    @event.listens_for(engine.sync_engine, "connect")
    def _enable_fk(dbapi_conn, _record) -> None:
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA busy_timeout=5000")
        cursor.close()

    import app.commerce.models  # noqa: F401

    async with engine.begin() as conn:
        await conn.run_sync(CommerceBase.metadata.create_all)

    session_factory = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )

    async with session_factory() as session:
        await seed_auren_catalog(session)
        # Add a sub-2999 INR accessory to verify the INR 99 shipping threshold.
        acc_cat = await session.scalar(
            Category.__table__.select().where(Category.slug == "accessories")
        )
        if acc_cat is not None:
            pocket_square = Product(
                slug="linen-pocket-square",
                sku_prefix="AUR-AC-TEST",
                name="Linen Pocket Square",
                subtitle="Hand-rolled Belgian linen",
                description="Minimalist tonal linen pocket square.",
                fabric_and_care="100% linen. Dry clean.",
                fit_notes="32cm x 32cm.",
                price_paise=150000,  # INR 1,500 (<= INR 2,999)
                currency="INR",
                category_id=acc_cat,
                is_new_arrival=False,
                is_featured=False,
                is_active=True,
                approval_status="APPROVED",
            )
            session.add(pocket_square)
            await session.flush()
            session.add(
                ProductVariant(
                    product_id=pocket_square.id,
                    sku="AUR-AC-TEST-STO-OS",
                    color_name="Stone",
                    color_hex="#EAE8E2",
                    size="OS",
                    stock_quantity=5,
                    is_active=True,
                )
            )
            await session.commit()

    yield session_factory
    await engine.dispose()


@pytest_asyncio.fixture
async def client(test_session_factory) -> AsyncGenerator[AsyncClient, None]:
    """Provide an HTTPX AsyncClient wired to the isolated test DB."""
    app = create_app()

    async def _override_db() -> AsyncGenerator[AsyncSession, None]:
        async with test_session_factory() as session:
            yield session

    app.dependency_overrides[get_commerce_db] = _override_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac

    app.dependency_overrides.clear()
