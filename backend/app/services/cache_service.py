"""
Redis Cache Service — VogueVector
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Optimisations (v2):
- search:{query}:{filters_hash} key scheme (preserves filter accuracy)
- 20-minute TTL for fresh searches (1200 s)
- 2-hour TTL still available for longer caching
- get_or_set helper for one-shot fetch-or-populate
- Graceful no-op when Redis is unavailable (never breaks search)
- Cache hit/miss/write timing logged
"""
import hashlib
import json
import time
import redis.asyncio as redis
from app.core.config import settings
from loguru import logger


class RedisCache:
    def __init__(self):
        self.redis_client = None

    async def connect(self):
        if not self.redis_client:
            try:
                self.redis_client = await redis.from_url(
                    settings.REDIS_URL,
                    decode_responses=True,
                    socket_connect_timeout=5,
                    socket_keepalive=True,
                )
                await self.redis_client.ping()
                logger.info(f"Redis connected: {settings.REDIS_URL}")
            except Exception as e:
                logger.warning(f"Redis connection failed (non-fatal): {e}")
                self.redis_client = None

    # ── Internal helpers ──────────────────────────────────────────────────────

    def _make_key(self, query: str, filters: dict | None = None) -> str:
        """
        Build a deterministic cache key.
        If filters are provided, append a hash of their sorted representation
        so that filtered results don't cross-contaminate unfiltered ones.
        """
        base = f"search:{query.lower().strip()}"
        if filters:
            # Normalise: remove None / falsy values so empty filters == no filters
            active = {k: v for k, v in sorted(filters.items()) if v is not None and v != ""}
            if active:
                fhash = hashlib.md5(json.dumps(active, sort_keys=True).encode()).hexdigest()[:8]
                return f"{base}:{fhash}"
        return base

    async def _ensure_connected(self) -> bool:
        if not self.redis_client:
            await self.connect()
        return self.redis_client is not None

    # ── Public API ────────────────────────────────────────────────────────────

    async def get_cached_search(self, query: str, filters: dict | None = None):
        if not await self._ensure_connected():
            return None
        key = self._make_key(query, filters)
        t0 = time.perf_counter()
        try:
            data = await self.redis_client.get(key)
            if data:
                elapsed = round((time.perf_counter() - t0) * 1000, 1)
                results = json.loads(data)
                logger.info(f"[Cache HIT] '{key}' → {len(results)} products in {elapsed}ms")
                return results
        except Exception as e:
            logger.warning(f"Redis GET error: {e}")
        return None

    async def set_cached_search(
        self,
        query: str,
        results: list,
        expire: int = 1200,          # 20 minutes default (was 7200)
        filters: dict | None = None,
    ):
        if not await self._ensure_connected():
            return
        key = self._make_key(query, filters)
        t0 = time.perf_counter()
        try:
            payload = json.dumps(results, default=str)
            await self.redis_client.setex(key, expire, payload)
            elapsed = round((time.perf_counter() - t0) * 1000, 1)
            size_kb = round(len(payload) / 1024, 1)
            logger.info(
                f"[Cache WRITE] '{key}' → {len(results)} products, "
                f"{size_kb}KB, TTL={expire}s in {elapsed}ms"
            )
        except Exception as e:
            logger.warning(f"Redis SET error: {e}")

    async def invalidate(self, query: str):
        """Delete all cache keys matching this query (regardless of filters)."""
        if not await self._ensure_connected():
            return
        try:
            pattern = f"search:{query.lower().strip()}*"
            keys = await self.redis_client.keys(pattern)
            if keys:
                await self.redis_client.delete(*keys)
                logger.info(f"[Cache INVALIDATE] Deleted {len(keys)} keys for '{query}'")
        except Exception as e:
            logger.warning(f"Redis INVALIDATE error: {e}")

    async def delete_cached_search(self, query: str):
        """Alias for invalidate — used by background tasks."""
        await self.invalidate(query)

    async def warm_query(self, query: str, fetcher_fn, expire: int = 1800):
        """
        Pre-warm: if not cached, call fetcher_fn() and cache the result.
        Returns (results, was_cached).
        """
        cached = await self.get_cached_search(query)
        if cached:
            return cached, True
        try:
            results = await fetcher_fn()
            if results:
                await self.set_cached_search(query, results, expire=expire)
            return results, False
        except Exception as e:
            logger.warning(f"[Cache WARM] Error for '{query}': {e}")
            return [], False

    async def get_stats(self) -> dict:
        """Return basic Redis info for diagnostics."""
        if not await self._ensure_connected():
            return {"status": "unavailable"}
        try:
            info = await self.redis_client.info("stats")
            return {
                "status":       "ok",
                "hits":         info.get("keyspace_hits", 0),
                "misses":       info.get("keyspace_misses", 0),
                "hit_rate":     round(
                    info.get("keyspace_hits", 0) /
                    max(1, info.get("keyspace_hits", 0) + info.get("keyspace_misses", 0)) * 100,
                    1,
                ),
            }
        except Exception as e:
            return {"status": "error", "error": str(e)}

    async def close(self):
        if self.redis_client:
            try:
                await self.redis_client.aclose()
                logger.info("Redis connection closed.")
            except Exception:
                pass
            self.redis_client = None


# Dependency instance
redis_cache = RedisCache()
