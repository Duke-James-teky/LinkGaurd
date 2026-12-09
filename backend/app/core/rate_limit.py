"""Rate limiting backed by Redis when available, otherwise process memory."""
from __future__ import annotations

from fastapi import Request

from app.core.cache import cache
from app.core.config import settings
from app.core.errors import RateLimitError


def client_ip(request: Request) -> str:
    """Best-effort client address.

    Proxy headers are only trusted when the reverse proxy is ours (Docker,
    Render, Cloudflare). The left-most X-Forwarded-For entry is the client.
    """
    if settings.trust_proxy_headers:
        # Cloudflare overwrites CF-Connecting-IP at its edge. Prefer it over
        # X-Forwarded-For, whose left-most value can be supplied by a caller.
        real_ip = request.headers.get("cf-connecting-ip")
        if real_ip:
            return real_ip.strip()
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip.strip()
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            first = forwarded.split(",")[0].strip()
            if first:
                return first
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


def check_rate_limit(scope: str, identifier: str, limit: int, window_seconds: int) -> None:
    if not settings.rate_limit_enabled or limit <= 0:
        return
    key = f"rl:{scope}:{identifier}"
    count = cache.incr(key, window_seconds)
    if count > limit:
        retry_after = cache.ttl(key) or window_seconds
        raise RateLimitError(
            "Rate limit exceeded. Please slow down and try again shortly.",
            retry_after=retry_after,
        )


def rate_limit_dependency(scope: str, limit: int, window_seconds: int):
    """FastAPI dependency factory keyed by client IP."""

    async def _dependency(request: Request) -> None:
        check_rate_limit(scope, client_ip(request), limit, window_seconds)

    return _dependency


def enforce_user_scan_limit(user_id: str) -> None:
    check_rate_limit(
        "scan:user",
        user_id,
        settings.scan_rate_limit,
        settings.scan_rate_window_seconds,
    )


def enforce_anonymous_scan_limit(request: Request) -> None:
    check_rate_limit(
        "scan:anon",
        client_ip(request),
        settings.anonymous_scan_rate_limit,
        settings.scan_rate_window_seconds,
    )


def enforce_ai_limit(user_id: str) -> None:
    check_rate_limit("ai:generate", user_id, settings.ai_rate_limit, settings.ai_rate_window_seconds)
