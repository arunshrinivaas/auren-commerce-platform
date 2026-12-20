"""Production-readiness, observability, and security regression tests."""

import asyncio
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.commerce.database import _set_sqlite_pragma, get_commerce_db
from app.core.config import get_settings
from app.core.rate_limit import reset_rate_limits
from app.main import create_app


@pytest.fixture(autouse=True)
def _clear_global_rate_limits():
    reset_rate_limits()
    yield
    reset_rate_limits()


@pytest.mark.asyncio
async def test_health_ready_and_correlation_id(client: AsyncClient) -> None:
    health = await client.get(
        "/api/v1/health",
        headers={"X-Correlation-ID": "corr-test-12345"},
    )
    assert health.status_code == 200
    assert health.headers.get("X-Correlation-ID") == "corr-test-12345"
    assert health.json()["status"] == "ok"

    ready = await client.get("/api/v1/ready")
    assert ready.status_code == 200
    assert ready.headers.get("X-Correlation-ID")
    assert ready.json()["status"] == "ready"
    assert ready.json()["schema_version"] in (
        "orm-metadata",
        "013_concierge_memory",
    )


@pytest.mark.asyncio
async def test_ready_failure_modes(tmp_path: Path, monkeypatch) -> None:
    app = create_app()

    # 1. Database unavailable -> 503
    class _BrokenSession:
        async def execute(self, *_args, **_kwargs):
            raise RuntimeError("DB connection lost")

    async def _broken_db():
        yield _BrokenSession()

    app.dependency_overrides[get_commerce_db] = _broken_db
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as ac:
        res_unavail = await ac.get("/api/v1/ready")
        assert res_unavail.status_code == 503

    # 2. Migration mismatch -> 503
    db_file = tmp_path / "mismatch.db"
    eng = create_async_engine(f"sqlite+aiosqlite:///{db_file}", future=True)
    async with eng.begin() as conn:
        await conn.execute(
            text(
                "CREATE TABLE schema_migrations "
                "(version VARCHAR(80) PRIMARY KEY, description VARCHAR(255), checksum VARCHAR(64), applied_at TEXT)"
            )
        )
        await conn.execute(
            text(
                "INSERT INTO schema_migrations VALUES "
                "('001_phase1_reference_and_spec_tables', 'old', 'abc', '2026-01-01')"
            )
        )
    sf = async_sessionmaker(bind=eng, class_=AsyncSession, expire_on_commit=False)

    async def _mismatch_db():
        async with sf() as session:
            yield session

    app.dependency_overrides[get_commerce_db] = _mismatch_db
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as ac:
        res_mismatch = await ac.get("/api/v1/ready")
        assert res_mismatch.status_code == 503
    await eng.dispose()
    app.dependency_overrides.clear()

    # 3. Missing critical configuration in production -> fail-closed
    get_settings.cache_clear()
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.delenv("JWT_SECRET_KEY", raising=False)
    monkeypatch.delenv("AUREN_MEASUREMENT_KEY", raising=False)
    try:
        with pytest.raises(RuntimeError, match="JWT_SECRET_KEY"):
            get_settings()
    finally:
        monkeypatch.delenv("ENVIRONMENT", raising=False)
        get_settings.cache_clear()
        get_settings()


@pytest.mark.asyncio
async def test_structured_error_responses_include_correlation_id(
    client: AsyncClient,
) -> None:
    not_found = await client.get("/api/v1/products/does-not-exist-xyz")
    assert not_found.status_code == 404
    assert not_found.headers.get("X-Correlation-ID")
    assert not_found.json()["correlation_id"] == not_found.headers.get("X-Correlation-ID")

    bad_req = await client.post("/api/v1/auth/login", json={"email": "not-an-email"})
    assert bad_req.status_code == 422
    assert bad_req.json()["correlation_id"]


@pytest.mark.asyncio
async def test_auth_rate_limiting_and_spoofed_proxy_headers(
    client: AsyncClient,
) -> None:
    # Spoofing X-Forwarded-For must NOT bypass login rate limiting
    for idx in range(30):
        res = await client.post(
            "/api/v1/auth/login",
            json={"email": "nobody@example.com", "password": "WrongPassword123!"},
            headers={"X-Forwarded-For": f"203.0.113.{idx + 1}"},
        )
        assert res.status_code == 401

    limited_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@example.com", "password": "WrongPassword123!"},
        headers={"X-Forwarded-For": "198.51.100.99"},
    )
    assert limited_login.status_code == 429

    # Registration rate limit (20/60s) also ignores spoofed X-Forwarded-For
    for idx in range(20):
        reg = await client.post(
            "/api/v1/auth/register",
            json={
                "email": f"rl_reg_{idx}@example.com",
                "password": "StrongPassword123!",
                "first_name": "Rate",
                "last_name": "Limit",
            },
            headers={"X-Forwarded-For": f"192.0.2.{idx + 1}"},
        )
        assert reg.status_code == 201

    limited_reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "rl_reg_overflow@example.com",
            "password": "StrongPassword123!",
            "first_name": "Rate",
            "last_name": "Limit",
        },
        headers={"X-Forwarded-For": "192.0.2.250"},
    )
    assert limited_reg.status_code == 429


@pytest.mark.asyncio
async def test_sqlite_wal_busy_timeout_fk_concurrent_rw_and_shutdown(
    tmp_path: Path,
) -> None:
    db_file = tmp_path / "wal_concurrency.db"
    eng = create_async_engine(f"sqlite+aiosqlite:///{db_file}", future=True)
    event.listen(eng.sync_engine, "connect", _set_sqlite_pragma)

    async with eng.begin() as conn:
        await conn.execute(
            text("CREATE TABLE kv (id INTEGER PRIMARY KEY, val TEXT NOT NULL)")
        )
        jm = (await conn.execute(text("PRAGMA journal_mode"))).scalar_one()
        bt = (await conn.execute(text("PRAGMA busy_timeout"))).scalar_one()
        fk = (await conn.execute(text("PRAGMA foreign_keys"))).scalar_one()
        assert jm.lower() == "wal"
        assert bt >= 5000
        assert fk == 1

    sf = async_sessionmaker(bind=eng, class_=AsyncSession, expire_on_commit=False)

    async def _writer(i: int) -> None:
        async with sf() as session:
            await session.execute(
                text("INSERT INTO kv (id, val) VALUES (:i, :v)"),
                {"i": i, "v": f"row-{i}"},
            )
            await session.commit()

    async def _reader() -> int:
        async with sf() as session:
            res = await session.execute(text("SELECT COUNT(*) FROM kv"))
            return int(res.scalar_one())

    # Concurrent readers + writers under WAL + busy_timeout
    await asyncio.gather(
        *[_writer(i) for i in range(1, 16)],
        *[_reader() for _ in range(10)],
    )
    final_count = await _reader()
    assert final_count == 15

    # Graceful engine shutdown
    await eng.dispose()
