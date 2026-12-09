"""Small in-process TTL cache used by the single-instance deployment."""
from __future__ import annotations

import json
import threading
import time
from typing import Any


class Cache:
    """Thread-safe in-memory cache for rate limits and scan metadata.

    It is intentionally process-local. Run a single API instance when using
    this cache; multiple instances would not share rate-limit counters.
    """

    def __init__(self) -> None:
        self._data: dict[str, tuple[float, str]] = {}
        self._lock = threading.Lock()

    @property
    def backend(self) -> str:
        return "memory"

    def _get(self, key: str) -> str | None:
        with self._lock:
            item = self._data.get(key)
            if item is None:
                return None
            expires_at, value = item
            if expires_at <= time.time():
                self._data.pop(key, None)
                return None
            return value

    def _set(self, key: str, value: str, ttl: int) -> None:
        with self._lock:
            now = time.time()
            if len(self._data) > 10_000:
                stale = [item_key for item_key, (expires, _) in self._data.items() if expires <= now]
                for item_key in stale[:2_000]:
                    self._data.pop(item_key, None)
            self._data[key] = (now + max(int(ttl), 1), value)

    def get_json(self, key: str) -> Any | None:
        raw = self._get(key)
        if raw is None:
            return None
        try:
            return json.loads(raw)
        except (TypeError, ValueError):
            return None

    def set_json(self, key: str, value: Any, ttl: int) -> None:
        self._set(key, json.dumps(value, default=str), ttl)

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
            self._data[key] = (now + max(int(ttl), 1), "1")
            return 1

    def ttl(self, key: str) -> int:
        with self._lock:
            item = self._data.get(key)
            if item is None:
                return 0
            return max(int(item[0] - time.time()), 0)


cache = Cache()
