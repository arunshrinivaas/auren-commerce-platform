"""Redis cache, rate-limit, and short-lived lock abstraction with graceful fallback."""

from __future__ import annotations

import json
import os
import time
from typing import Any


class RedisCacheClient:
    """Optional Redis client with TTL policies and in-memory fallback when unavailable."""

    def __init__(self, redis_url: str | None = None) -> None:
        self.redis_url = (redis_url if redis_url is not None else os.getenv("REDIS_URL", "")).strip()
        self._mem_kv: dict[str, tuple[str, float]] = {}
        self._mem_rl: dict[str, list[float]] = {}
        self._client: Any = None
        if self.redis_url:
            try:
                import redis.asyncio as aioredis  # type: ignore[import-not-found]

                self._client = aioredis.from_url(
                    self.redis_url,
                    encoding="utf-8",
                    decode_responses=True,
                    socket_connect_timeout=2.0,
                    socket_timeout=2.0,
                )
            except Exception:
                self._client = None

    async def health_check(self) -> dict[str, str]:
        if not self.redis_url:
            return {"status": "fallback", "mode": "in-memory"}
        if self._client is None:
            return {"status": "degraded", "mode": "in-memory-fallback"}
        try:
            await self._client.ping()
            return {"status": "ok", "mode": "redis"}
        except Exception as exc:
            return {"status": "degraded", "mode": "in-memory-fallback", "detail": str(exc)[:120]}

    async def get_json(self, key: str) -> Any | None:
        if self._client is not None:
            try:
                raw = await self._client.get(key)
                return json.loads(raw) if raw else None
            except Exception:
                pass
        entry = self._mem_kv.get(key)
        if not entry:
            return None
        raw_val, exp = entry
        if time.monotonic() > exp:
            self._mem_kv.pop(key, None)
            return None
        return json.loads(raw_val)

    async def set_json(self, key: str, value: Any, *, ttl_seconds: int = 300) -> None:
        encoded = json.dumps(value)
        if self._client is not None:
            try:
                await self._client.set(key, encoded, ex=max(1, ttl_seconds))
                return
            except Exception:
                pass
        self._mem_kv[key] = (encoded, time.monotonic() + max(1, ttl_seconds))

    async def delete(self, key: str) -> None:
        if self._client is not None:
            try:
                await self._client.delete(key)
            except Exception:
                pass
        self._mem_kv.pop(key, None)

    async def check_rate_limit(
        self, key: str, *, limit: int, window_seconds: int
    ) -> bool:
        """Return True if within limit, False if rate-limited."""
        if self._client is not None:
            try:
                count = await self._client.incr(key)
                if count == 1:
                    await self._client.expire(key, window_seconds)
                return int(count) <= limit
            except Exception:
                pass
        now = time.monotonic()
        cutoff = now - window_seconds
        hits = [t for t in self._mem_rl.get(key, []) if t > cutoff]
        if len(hits) >= limit:
            self._mem_rl[key] = hits
            return False
        hits.append(now)
        self._mem_rl[key] = hits
        return True
