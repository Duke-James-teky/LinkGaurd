"""Cache abstraction: Redis when configured, in-process TTL cache otherwise."""
from __future__ import annotations

import json
import threading
import time
from typing import Any

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class _MemoryCache:
    def __init__(self) -> None:
        self._data: dict[str, tuple[float, str]] = {}
        self._lock = threading.Lock()

    def get(self, key: str) -> str | None:
        with self._lock:
            item = self._data.get(key)
            if not item:
                return None
            expires_at, value = item
            if expires_at < time.time():
                self._data.pop(key, None)
                return None
            return value

    def setex(self, key: str, ttl: int, value: str) -> None:
        with self._lock:
            if len(self._data) > 10_000:
                now = time.time()
                for stale_key in [k for k, (exp, _) in self._data.items() if exp < now][:2000]:
                    self._data.pop(stale_key, None)
            self._data[key] = (time.time() + max(ttl, 1), value)

    def delete(self, *keys: str) -> None:
        with self._lock:
            for key in keys:
                self._data.pop(key, None)

    def incr(self, key: str, ttl: int) -> int:
        with self._lock:
            now = time.time()
            current = self._data.get(key)
            if current and current[0] > now:
                value = int(current[1]) + 1
                self._data[key] = (current[0], str(value))
                return value
            self._data[key] = (now + max(ttl, 1), "1")
            return 1

    def ttl(self, key: str) -> int:
        with self._lock:
            item = self._data.get(key)
            if not item:
                return 0
            return max(int(item[0] - time.time()), 0)


class Cache:
    """Small wrapper exposing the subset of Redis commands we rely on."""

    def __init__(self) -> None:
        self._redis = None
        self._memory = _MemoryCache()
        if settings.redis_url:
            try:
                import redis  # imported lazily so Redis stays optional

                client = redis.Redis.from_url(settings.redis_url, decode_responses=True, socket_timeout=2)
                client.ping()
                self._redis = client
                logger.info("Redis cache connected")
            except Exception as exc:  # pragma: no cover - environment dependent
                logger.warning("Redis unavailable (%s); using in-process cache", exc)

    @property
    def backend(self) -> str:
        return "redis" if self._redis is not None else "memory"

    def get_json(self, key: str) -> Any | None:
        raw = self._redis.get(key) if self._redis is not None else self._memory.get(key)
        if raw is None:
            return None
        try:
            return json.loads(raw)
        except (TypeError, ValueError):
            return None

    def set_json(self, key: str, value: Any, ttl: int) -> None:
        payload = json.dumps(value, default=str)
        if self._redis is not None:
            self._redis.setex(key, ttl, payload)
        else:
            self._memory.setex(key, ttl, payload)

    def delete(self, *keys: str) -> None:
        if self._redis is not None:
            if keys:
                self._redis.delete(*keys)
        else:
            self._memory.delete(*keys)

    def incr(self, key: str, ttl: int) -> int:
        if self._redis is not None:
            value = self._redis.incr(key)
            if value == 1:
                self._redis.expire(key, ttl)
            return int(value)
        return self._memory.incr(key, ttl)

    def ttl(self, key: str) -> int:
        if self._redis is not None:
            return max(int(self._redis.ttl(key)), 0)
        return self._memory.ttl(key)


cache = Cache()
