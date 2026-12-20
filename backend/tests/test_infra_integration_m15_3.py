"""Live infrastructure integration tests (PostgreSQL 16, Redis 8, ObjectStorage)."""

from __future__ import annotations

import asyncio
import os
import subprocess
import uuid
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.commerce.database import CommerceBase
from app.commerce.infra.object_storage import ObjectStorageService, StorageValidationError
from app.commerce.infra.redis_client import RedisCacheClient
from app.commerce.models.department import Department

PG_URL = os.getenv("AUREN_PG_TEST_URL", "").strip()
REDIS_URL = os.getenv("AUREN_REDIS_TEST_URL", "").strip()
MINIO_URL = os.getenv("AUREN_MINIO_ENDPOINT_URL", "").strip()

pytestmark = pytest.mark.integration


@pytest.mark.asyncio
async def test_postgresql_schema_constraints_rollback_and_readiness() -> None:
    if not PG_URL:
        pytest.skip("AUREN_PG_TEST_URL not set")

    engine = create_async_engine(PG_URL, pool_pre_ping=True, pool_size=5, max_overflow=5)
    try:
        async with engine.begin() as conn:
            await conn.run_sync(CommerceBase.metadata.create_all)

        session_factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
        async with session_factory() as session:
            table_count = (
                await session.execute(
                    text("SELECT count(*) FROM information_schema.tables WHERE table_schema = 'public'")
                )
            ).scalar_one()
            assert int(table_count) >= 70

            dept_id = str(uuid.uuid4())
            slug = f"m153-dept-{uuid.uuid4().hex[:8]}"
            session.add(
                Department(
                    id=dept_id,
                    slug=slug,
                    name="M15.3 Test Dept",
                    tagline="Test",
                    description="Test",
                    display_order=99,
                    is_active=True,
                )
            )
            await session.commit()

            # Verify rollback on unique constraint violation
            session.add(
                Department(
                    id=str(uuid.uuid4()),
                    slug=slug,
                    name="Duplicate Slug",
                    tagline="Test",
                    description="Test",
                    display_order=100,
                    is_active=True,
                )
            )
            with pytest.raises(IntegrityError):
                await session.commit()
            await session.rollback()

            # Verify original row survived rollback and clean up
            found = (
                await session.execute(text("SELECT slug FROM departments WHERE id = :id"), {"id": dept_id})
            ).scalar_one_or_none()
            assert found == slug
            await session.execute(text("DELETE FROM departments WHERE id = :id"), {"id": dept_id})
            await session.commit()
    finally:
        await engine.dispose()


def test_postgresql_backup_and_isolated_restore(tmp_path: Path) -> None:
    if not PG_URL:
        pytest.skip("AUREN_PG_TEST_URL not set")

    # Parse host/port/user/db from postgresql+asyncpg://user@host:port/dbname
    from urllib.parse import urlparse

    parsed = urlparse(PG_URL.replace("postgresql+asyncpg://", "postgresql://"))
    host = parsed.hostname or "127.0.0.1"
    port = str(parsed.port or 5432)
    user = parsed.username or "auren"
    dbname = parsed.path.lstrip("/") or "auren_commerce"
    dump_file = tmp_path / "auren_pg_backup.dump"
    restore_db = f"auren_restore_{uuid.uuid4().hex[:8]}"

    subprocess.run(
        ["pg_dump", "-h", host, "-p", port, "-U", user, "-Fc", "-f", str(dump_file), dbname],
        check=True,
    )
    assert dump_file.exists() and dump_file.stat().st_size > 0

    subprocess.run(
        ["psql", "-h", host, "-p", port, "-U", user, "-d", "postgres", "-c", f"CREATE DATABASE {restore_db};"],
        check=True,
    )
    try:
        subprocess.run(
            ["pg_restore", "-h", host, "-p", port, "-U", user, "-d", restore_db, "--no-owner", str(dump_file)],
            check=True,
        )
        out = subprocess.check_output(
            [
                "psql",
                "-h",
                host,
                "-p",
                port,
                "-U",
                user,
                "-d",
                restore_db,
                "-tAc",
                "SELECT count(*) FROM information_schema.tables WHERE table_schema = 'public';",
            ],
            text=True,
        ).strip()
        assert int(out) >= 70
    finally:
        subprocess.run(
            ["psql", "-h", host, "-p", port, "-U", user, "-d", "postgres", "-c", f"DROP DATABASE IF EXISTS {restore_db};"],
            check=True,
        )


@pytest.mark.asyncio
async def test_redis_live_operations_ttl_rate_limit_and_degraded_detection() -> None:
    if not REDIS_URL:
        pytest.skip("AUREN_REDIS_TEST_URL not set")

    client = RedisCacheClient(redis_url=REDIS_URL)
    health = await client.health_check()
    assert health["status"] == "ok"
    assert health["mode"] == "redis"

    key = f"m153:test:{uuid.uuid4().hex[:8]}"
    await client.set_json(key, {"ok": True}, ttl_seconds=1)
    assert await client.get_json(key) == {"ok": True}

    await client.delete(key)
    assert await client.get_json(key) is None

    ttl_key = f"m153:ttl:{uuid.uuid4().hex[:8]}"
    await client.set_json(ttl_key, {"v": 1}, ttl_seconds=1)
    await asyncio.sleep(1.2)
    assert await client.get_json(ttl_key) is None

    rl_key = f"m153:rl:{uuid.uuid4().hex[:8]}"
    assert await client.check_rate_limit(rl_key, limit=2, window_seconds=10) is True
    assert await client.check_rate_limit(rl_key, limit=2, window_seconds=10) is True
    assert await client.check_rate_limit(rl_key, limit=2, window_seconds=10) is False

    # Verify unreachable Redis reports degraded (never false-positive healthy)
    dead_client = RedisCacheClient(redis_url="redis://127.0.0.1:59999/0")
    dead_health = await dead_client.health_check()
    assert dead_health["status"] == "degraded"
    assert dead_health["mode"] == "in-memory-fallback"


@pytest.mark.asyncio
async def test_app_readiness_against_live_postgres_and_redis(monkeypatch: pytest.MonkeyPatch) -> None:
    if not PG_URL or not REDIS_URL:
        pytest.skip("AUREN_PG_TEST_URL and AUREN_REDIS_TEST_URL required")

    monkeypatch.setenv("REDIS_URL", REDIS_URL)
    from app.main import app

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        r_health = await ac.get("/api/v1/health")
        assert r_health.status_code == 200
        assert r_health.json()["status"] == "ok"

        r_ready = await ac.get("/api/v1/ready")
        assert r_ready.status_code == 200
        body = r_ready.json()
        assert body["status"] == "ready"
        assert body["redis"] == "redis"

        # Simulate Redis failure -> readiness must NOT return false-positive 200
        monkeypatch.setenv("REDIS_URL", "redis://127.0.0.1:59999/0")
        r_unready = await ac.get("/api/v1/ready")
        assert r_unready.status_code == 503


def test_object_storage_local_and_minio_contract(tmp_path: Path) -> None:
    local_svc = ObjectStorageService(backend="local", local_root=tmp_path, signing_secret="m153-secret")
    ref = local_svc.save_private_object(
        customer_id="cust-1",
        namespace="wardrobe",
        filename="jacket.jpg",
        content=b"\xff\xd8\xff\xe0test-jpeg",
        mime_type="image/jpeg",
    )
    assert local_svc.get_private_object(object_key=ref.object_key, customer_id="cust-1") == b"\xff\xd8\xff\xe0test-jpeg"
    with pytest.raises(StorageValidationError):
        local_svc.get_private_object(object_key=ref.object_key, customer_id="cust-2")
    local_svc.delete_private_object(object_key=ref.object_key, customer_id="cust-1")

    if MINIO_URL:
        s3_svc = ObjectStorageService(
            backend="s3",
            s3_bucket="auren-private-media-test",
            s3_endpoint_url=MINIO_URL,
            s3_access_key_id=os.getenv("S3_ACCESS_KEY_ID", "auren-minio-admin"),
            s3_secret_access_key=os.getenv("S3_SECRET_ACCESS_KEY", "change-me-minio-secret"),
        )
        assert s3_svc.ensure_bucket_exists() is True
        s3_ref = s3_svc.save_private_object(
            customer_id="cust-1",
            namespace="wardrobe",
            filename="jacket.jpg",
            content=b"\xff\xd8\xff\xe0minio-jpeg",
            mime_type="image/jpeg",
        )
        assert s3_svc.get_private_object(object_key=s3_ref.object_key, customer_id="cust-1") == b"\xff\xd8\xff\xe0minio-jpeg"
        s3_svc.delete_private_object(object_key=s3_ref.object_key, customer_id="cust-1")
