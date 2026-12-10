"""Bounded, SSRF-safe HTTP fetching with manual redirect tracing."""
from __future__ import annotations

import asyncio
import ipaddress
import ssl
from dataclasses import dataclass, field
from urllib.parse import urljoin, urlsplit, urlunsplit

import httpx

from app.core.config import settings
from app.core.errors import ScanError
from app.core.logging import get_logger
from app.services.url_validation_service import (
    Target,
    assert_public_address,
    is_safe_redirect_target,
)

logger = get_logger(__name__)

REDIRECT_STATUSES = {301, 302, 303, 307, 308}
HTML_TYPES = ("text/html", "application/xhtml+xml")


@dataclass
class FetchResult:
    final_url: str
    status_code: int | None = None
    content_type: str = ""
    body: str = ""
    headers: dict[str, str] = field(default_factory=dict)
    server: str | None = None
    hops: list[dict] = field(default_factory=list)
    error: str | None = None
    blocked: bool = False
    connected_ip: str | None = None


def _decode_body(raw: bytes, content_type: str) -> str:
    charset = "utf-8"
    for part in content_type.split(";")[1:]:
        part = part.strip()
        if part.lower().startswith("charset="):
            charset = part.split("=", 1)[1].strip().strip('"') or "utf-8"
    try:
        return raw.decode(charset, errors="replace")
    except LookupError:
        return raw.decode("utf-8", errors="replace")


def _pinned_request_details(target: Target) -> tuple[str, str, bytes, str]:
    """Build a request to a validated IP while preserving Host and TLS SNI."""
    if not target.resolved_ips:
        raise ScanError("The destination address could not be verified.", code="dns_unverified")

    try:
        pinned_ip = ipaddress.ip_address(target.resolved_ips[0])
        assert_public_address(str(pinned_ip))
    except ValueError:
        raise ScanError("The destination address could not be verified.", code="dns_unverified") from None

    default_port = 443 if target.scheme == "https" else 80
    ip_host = f"[{pinned_ip.compressed}]" if pinned_ip.version == 6 else pinned_ip.compressed
    netloc = ip_host if target.port == default_port else f"{ip_host}:{target.port}"
    parsed = urlsplit(target.url)
    pinned_url = urlunsplit((target.scheme, netloc, parsed.path or "/", parsed.query, ""))

    host_header = target.host
    if target.port != default_port:
        host_header = f"{host_header}:{target.port}"
    sni_hostname = target.host.strip("[]").encode("ascii")
    return pinned_url, host_header, sni_hostname, str(pinned_ip)


async def _stream_get(
    client: httpx.AsyncClient, target: Target
) -> tuple[int, dict[str, str], bytes, str | None]:
    limit = settings.scan_max_response_bytes
    headers = {
        "User-Agent": settings.scan_user_agent,
        "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.5",
        "Accept-Language": "en",
        "Cache-Control": "no-cache",
        "Range": f"bytes=0-{limit - 1}",
    }
    pinned_url, host_header, sni_hostname, pinned_ip = _pinned_request_details(target)
    request = client.build_request("GET", pinned_url, headers=headers)
    request.headers["Host"] = host_header
    if target.scheme == "https":
        # The TCP connection goes to the validated IP, while TLS certificate
        # validation and virtual-host routing still use the original hostname.
        request.extensions["sni_hostname"] = sni_hostname

    response = await client.send(request, stream=True)
    try:
        connected_ip = pinned_ip
        try:
            network_stream = response.extensions.get("network_stream")
            if network_stream is not None:
                server_addr = network_stream.get_extra_info("server_addr")
                if isinstance(server_addr, tuple) and server_addr:
                    connected_ip = str(server_addr[0])
                    assert_public_address(connected_ip)
                    if ipaddress.ip_address(connected_ip) != ipaddress.ip_address(pinned_ip):
                        raise ScanError(
                            "The site connected to an address different from the one verified.",
                            code="dns_rebinding_blocked",
                        )
        except ScanError:
            raise
        except Exception:  # pragma: no cover - transport implementation detail
            # The request URL itself is pinned to a validated IP, so DNS cannot
            # change the destination even if the transport omits peer metadata.
            connected_ip = pinned_ip

        chunks: list[bytes] = []
        total = 0
        async for chunk in response.aiter_bytes():
            chunks.append(chunk)
            total += len(chunk)
            if total >= limit:
                break
        body = b"".join(chunks)[:limit]
        header_map = {key.lower(): value for key, value in response.headers.items()}
        return response.status_code, header_map, body, connected_ip
    finally:
        await response.aclose()


async def fetch_chain(target: Target) -> FetchResult:
    """Fetch a URL while tracing redirects and re-validating every hop."""
    hops: list[dict] = []
    current = target
    timeout = httpx.Timeout(settings.scan_timeout_seconds, connect=min(settings.scan_timeout_seconds, 5.0))
    limits = httpx.Limits(max_connections=4, max_keepalive_connections=0)

    try:
        async with httpx.AsyncClient(
            follow_redirects=False,
            timeout=timeout,
            limits=limits,
            trust_env=False,
            verify=True,
        ) as client:
            for hop_index in range(settings.scan_max_redirects + 1):
                try:
                    status, headers, body, connected_ip = await _stream_get(client, current)
                except httpx.TimeoutException:
                    return FetchResult(
                        final_url=current.url, hops=hops, error="The site took too long to respond.",
                    )
                except httpx.ConnectError:
                    return FetchResult(
                        final_url=current.url, hops=hops, error="Could not connect to the site.",
                    )
                except ssl.SSLError:
                    return FetchResult(
                        final_url=current.url, hops=hops,
                        error="The site's HTTPS certificate could not be verified.",
                    )
                except ScanError as exc:
                    return FetchResult(
                        final_url=current.url, hops=hops, error=exc.message, blocked=True,
                    )
                except httpx.HTTPError as exc:
                    logger.info("Fetch error for %s: %s", current.url, exc)
                    return FetchResult(
                        final_url=current.url, hops=hops, error="The request could not be completed.",
                    )

                location = headers.get("location")
                if status in REDIRECT_STATUSES and location:
                    destination = urljoin(current.url, location)
                    if hop_index >= settings.scan_max_redirects:
                        hops.append(
                            {
                                "hop_index": hop_index,
                                "from_url": current.url,
                                "to_url": destination,
                                "status_code": status,
                                "blocked": True,
                                "block_reason": "Redirect limit reached.",
                            }
                        )
                        return FetchResult(
                            final_url=current.url, hops=hops, blocked=True,
                            error="The link redirects too many times.",
                        )
                    next_target, block_reason = await is_safe_redirect_target(destination, current.url)
                    hops.append(
                        {
                            "hop_index": hop_index,
                            "from_url": current.url,
                            "to_url": destination,
                            "status_code": status,
                            "blocked": next_target is None,
                            "block_reason": block_reason,
                        }
                    )
                    if next_target is None:
                        return FetchResult(
                            final_url=current.url, hops=hops, blocked=True,
                            error="A redirect pointed to a blocked destination.",
                        )
                    current = next_target
                    continue

                content_type = headers.get("content-type", "")
                is_html = any(media in content_type.lower() for media in HTML_TYPES) or (
                    not content_type and body[:200].lstrip().lower().startswith((b"<!doctype", b"<html"))
                )
                decoded = _decode_body(body, content_type) if is_html else ""
                return FetchResult(
                    final_url=current.url,
                    status_code=status,
                    content_type=content_type,
                    body=decoded,
                    headers=headers,
                    server=headers.get("server"),
                    hops=hops,
                    connected_ip=connected_ip,
                )
    except asyncio.CancelledError:  # pragma: no cover
        raise
    except Exception as exc:  # pragma: no cover - defensive
        logger.warning("Unexpected fetch failure for %s: %s", target.url, exc)
        return FetchResult(final_url=target.url, hops=hops, error="The request could not be completed.")

    return FetchResult(final_url=current.url, hops=hops, error="The request could not be completed.")
