"""Rate limiting backed by Redis when available, otherwise process memory."""
from __future__ import annotations

import ipaddress

from fastapi import Request

from app.core.cache import cache
from app.core.config import settings
from app.core.errors import RateLimitError


def client_ip(request: Request) -> str:
    """Return the peer address, trusting a forwarded address only from an allow-listed proxy."""
    peer = request.client.host if request.client and request.client.host else None
    if not peer:
        return "unknown"

    if settings.trust_proxy_headers:
        try:
            peer_address = ipaddress.ip_address(peer)
        except ValueError:
            peer_address = None

        trusted = peer_address is not None and any(
            peer_address in network for network in settings.trusted_proxy_networks
        )
        if trusted:
            forwarded = request.headers.get(settings.trusted_proxy_client_ip_header, "").strip()
            if forwarded:
                try:
                    return str(ipaddress.ip_address(forwarded))
                except ValueError:
                    # A malformed proxy header must never replace the known peer.
                    pass

    # If the proxy is not explicitly allow-listed, caller-supplied forwarding
    # headers are ignored. This may group traffic by proxy IP, but cannot be
    # bypassed by spoofing X-Real-IP or CF-Connecting-IP.
    return peer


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
