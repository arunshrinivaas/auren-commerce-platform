"""Milestone 15.1 tests: Redis fallback, ObjectStorage security, headers & backup/restore."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

from app.commerce.infra.object_storage import (
    ObjectStorageService,
    StorageValidationError,
)
from app.commerce.infra.redis_client import RedisCacheClient
from app.main import app


@pytest.mark.asyncio
async def test_redis_client_graceful_fallback_and_rate_limit():
    # Unreachable Redis URL -> degrades gracefully to in-memory without crashing
    rc = RedisCacheClient(redis_url="redis://127.0.0.1:6399/0")
    health = await rc.health_check()
    assert health["status"] in ("fallback", "degraded")

    await rc.set_json("k1", {"ok": True}, ttl_seconds=60)
    assert await rc.get_json("k1") == {"ok": True}
    await rc.delete("k1")
    assert await rc.get_json("k1") is None

    assert await rc.check_rate_limit("rl:test", limit=2, window_seconds=60) is True
    assert await rc.check_rate_limit("rl:test", limit=2, window_seconds=60) is True
    assert await rc.check_rate_limit("rl:test", limit=2, window_seconds=60) is False


def test_object_storage_validation_and_ownership(tmp_path: Path):
    store = ObjectStorageService(backend="local", local_root=tmp_path)

    with pytest.raises(StorageValidationError):
        store.validate_upload(content=b"bad", mime_type="application/x-executable")

    ref = store.save_private_object(
        customer_id="cust-1",
        namespace="wardrobe",
        filename="coat.jpg",
        content=b"\xff\xd8\xff\xe0test-jpeg",
        mime_type="image/jpeg",
    )
    assert ref.is_private is True
    assert (tmp_path / ref.object_key).exists()

    signed = store.generate_signed_access_url(
        object_key=ref.object_key, customer_id="cust-1"
    )
    assert "sig=" in signed

    # Cross-customer signed URL generation blocked
    with pytest.raises(StorageValidationError):
        store.generate_signed_access_url(
            object_key=ref.object_key, customer_id="cust-2"
        )


@pytest.mark.asyncio
async def test_security_headers_present():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        res = await client.get("/api/v1/health")
        assert res.status_code == 200
        assert res.headers.get("X-Content-Type-Options") == "nosniff"
        assert res.headers.get("X-Frame-Options") == "DENY"
        assert res.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"


def test_isolated_backup_and_restore_script(tmp_path: Path):
    repo_root = Path(__file__).resolve().parents[2]
    live_db = repo_root / "backend" / "auren_commerce.db"
    backup_dir = tmp_path / "backups"
    restored_db = tmp_path / "restored.db"

    b_res = subprocess.run(
        [str(repo_root / "scripts" / "backup_commerce_db.sh"), str(live_db), str(backup_dir)],
        capture_output=True,
        text=True,
        check=True,
    )
    assert "Verified backup created:" in b_res.stdout
    backups = list(backup_dir.glob("auren_commerce_*.db"))
    assert len(backups) == 1

    r_res = subprocess.run(
        [str(repo_root / "scripts" / "restore_commerce_db.sh"), str(backups[0]), str(restored_db)],
        capture_output=True,
        text=True,
        check=True,
    )
    assert "Restored" in r_res.stdout
    assert restored_db.exists()
