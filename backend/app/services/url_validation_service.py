"""SSRF-hardened URL validation.

Every URL that LinkGuard fetches passes through this module:

* only http/https, only ports 80/443
* no embedded credentials or control characters
* hostnames are resolved and every answer must be a public IP address
* localhost, private, link-local, reserved and cloud-metadata ranges are denied
* DNS answers are cached briefly and re-checked on every redirect hop
"""
from __future__ import annotations

import asyncio
import ipaddress
from dataclasses import dataclass, field
from urllib.parse import urlsplit, urlunsplit

import dns.asyncresolver
import dns.exception
import dns.resolver

from app.core.cache import cache
from app.core.config import settings
from app.core.errors import ScanError
from app.core.logging import get_logger
from app.services.url_utils import is_ip_address, registrable_domain

logger = get_logger(__name__)

BLOCKED_HOSTNAMES = {
    "localhost",
    "localhost.localdomain",
    "ip6-localhost",
    "ip6-loopback",
    "metadata",
    "metadata.google.internal",
    "metadata.google.internal.",
    "instance-data",
    "kubernetes.default",
    "kubernetes.default.svc",
    "host.docker.internal",
    "gateway.docker.internal",
    "docker.for.mac.localhost",
}

BLOCKED_SUFFIXES = (
    ".localhost",
    ".local",
    ".internal",
    ".localdomain",
    ".lan",
    ".home",
    ".corp",
    ".intranet",
    ".test",
    ".invalid",
    ".example",
)

# Addresses that are technically public but must never be reachable from the
# scanner (cloud metadata services).
EXTRA_BLOCKED_NETWORKS = [
    ipaddress.ip_network("169.254.0.0/16"),
    ipaddress.ip_network("100.100.100.200/32"),
    ipaddress.ip_network("fd00:ec2::254/128"),
    ipaddress.ip_network("192.0.0.0/24"),
    ipaddress.ip_network("198.18.0.0/15"),
    ipaddress.ip_network("192.0.2.0/24"),
    ipaddress.ip_network("198.51.100.0/24"),
    ipaddress.ip_network("203.0.113.0/24"),
]

MAX_URL_LENGTH = 2048


@dataclass
class Target:
    raw: str
    url: str
    scheme: str
    host: str
    port: int
    path: str
    query: str
    registrable_domain: str
    resolved_ips: list[str] = field(default_factory=list)
    dns_error: str | None = None

    @property
    def origin(self) -> str:
        return f"{self.scheme}://{self.host}" + (f":{self.port}" if self.port not in (80, 443) else "")


def _rebuild(scheme: str, host: str, port: int, path: str, query: str) -> str:
    netloc = host if port in (80, 443) and (port == 80) == (scheme == "http") else f"{host}:{port}"
    return urlunsplit((scheme, netloc, path or "/", query, ""))


def normalize_url(raw: str) -> Target:
    """Parse and normalise user input without any network access."""
    if not raw or not isinstance(raw, str):
        raise ScanError("Enter a URL to scan.", code="url_required")

    candidate = raw.strip()
    if len(candidate) > MAX_URL_LENGTH:
        raise ScanError("That URL is too long to scan (maximum 2048 characters).", code="url_too_long")
    if any(ch in candidate for ch in ("\n", "\r", "\t", "\x00")) or " " in candidate:
        raise ScanError("URLs cannot contain spaces or control characters.", code="url_invalid")

    if "://" not in candidate:
        candidate = "https://" + candidate

    try:
        parsed = urlsplit(candidate)
    except ValueError as exc:
        raise ScanError("That does not look like a valid URL.", code="url_invalid") from exc

    scheme = (parsed.scheme or "").lower()
    if scheme not in ("http", "https"):
        raise ScanError("Only http:// and https:// links can be scanned.", code="scheme_not_allowed")

    if parsed.username or parsed.password:
        raise ScanError(
            "URLs containing embedded usernames or passwords are blocked for safety.",
            code="credentials_in_url",
        )

    host = (parsed.hostname or "").strip().lower().rstrip(".")
    if not host:
        raise ScanError("That URL is missing a domain name.", code="host_missing")

    try:
        port = parsed.port or (443 if scheme == "https" else 80)
    except ValueError as exc:
        raise ScanError("That URL has an invalid port.", code="port_invalid") from exc

    if port not in settings.allowed_ports:
        raise ScanError(
            "Only standard web ports (80 and 443) can be scanned.",
            code="port_not_allowed",
        )

    if host in BLOCKED_HOSTNAMES or host.endswith(BLOCKED_SUFFIXES):
        raise ScanError("Local and internal hostnames cannot be scanned.", code="host_blocked")

    if is_ip_address(host):
        _assert_public_ip(host.strip("[]"))
        ascii_host = host.strip("[]")
        if ":" in ascii_host:
            ascii_host = f"[{ascii_host}]"
    else:
        try:
            ascii_host = host.encode("idna").decode("ascii")
        except UnicodeError as exc:
            raise ScanError("The domain name is not valid.", code="host_invalid") from exc
        if len(ascii_host) > 253:
            raise ScanError("The domain name is too long.", code="host_invalid")

    path = parsed.path or "/"
    query = parsed.query
    url = _rebuild(scheme, ascii_host, port, path, query)

    return Target(
        raw=raw.strip(),
        url=url,
        scheme=scheme,
        host=ascii_host,
        port=port,
        path=path,
        query=query,
        registrable_domain=registrable_domain(ascii_host),
    )


def _assert_public_ip(value: str) -> None:
    try:
        address = ipaddress.ip_address(value)
    except ValueError as exc:
        raise ScanError("The resolved address is not valid.", code="ip_invalid") from exc

    if (
        address.is_private
        or address.is_loopback
        or address.is_link_local
        or address.is_multicast
        or address.is_reserved
        or address.is_unspecified
    ):
        raise ScanError("That link points to a private or internal address and was blocked.", code="ip_blocked")

    for network in EXTRA_BLOCKED_NETWORKS:
        if address.version == network.version and address in network:
            raise ScanError("That link points to a blocked network range.", code="ip_blocked")

    if str(address) in {"0.0.0.0", "255.255.255.255"}:
        raise ScanError("That link points to a blocked address.", code="ip_blocked")


def assert_public_address(value: str) -> None:
    """Public wrapper used after connecting (DNS rebinding defence)."""
    if not value:
        return
    _assert_public_ip(value.split("%")[0])


async def resolve_host(host: str, *, timeout: float = 3.0, use_cache: bool = True) -> tuple[list[str], str | None]:
    """Resolve A/AAAA records and validate every answer."""
    bare = host.strip("[]")
    if is_ip_address(bare):
        _assert_public_ip(bare)
        return [bare], None

    cache_key = f"dns:{bare}"
    if use_cache:
        cached = cache.get_json(cache_key)
        if cached:
            return cached["ips"], cached.get("error")

    addresses: list[str] = []
    error: str | None = None
    try:
        resolver = dns.asyncresolver.Resolver(configure=True)
        resolver.timeout = timeout
        resolver.lifetime = timeout
        for record_type in ("A", "AAAA"):
            try:
                answer = await resolver.resolve(bare, record_type, raise_on_no_answer=False)
            except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer, dns.resolver.NoNameservers):
                continue
            except dns.exception.Timeout:
                error = "DNS lookup timed out."
                continue
            if answer.rrset:
                for record in answer.rrset:
                    addresses.append(str(record))
    except Exception as exc:  # pragma: no cover - network dependent
        logger.warning("DNS resolution failed for %s: %s", bare, exc)
        error = "DNS lookup failed."

    if not addresses and error is None:
        error = "The domain did not resolve to any address."

    unique = list(dict.fromkeys(addresses))
    for address in unique:
        _assert_public_ip(address)

    if use_cache:
        cache.set_json(cache_key, {"ips": unique, "error": error}, 300)
    return unique, error


async def validate_target(raw: str, *, resolve: bool = True) -> Target:
    target = normalize_url(raw)
    if resolve:
        addresses, error = await resolve_host(target.host)
        target.resolved_ips = addresses
        target.dns_error = error
    return target


def validate_http_url_structure(raw: str) -> Target:
    """Cheap structural validation used for redirect targets (no DNS)."""
    return normalize_url(raw)


async def is_safe_redirect_target(raw_url: str, base_url: str) -> tuple[Target | None, str | None]:
    """Validate a redirect destination, returning (target, block_reason)."""
    from urllib.parse import urljoin

    absolute = urljoin(base_url, raw_url)
    try:
        target = normalize_url(absolute)
    except ScanError as exc:
        return None, exc.message
    try:
        addresses, error = await resolve_host(target.host, timeout=2.0)
    except ScanError as exc:
        return None, exc.message
    if not addresses:
        return None, error or "Redirect target did not resolve."
    target.resolved_ips = addresses
    target.dns_error = error
    return target, None


async def gather_resolution(hosts: list[str]) -> dict[str, list[str]]:
    results = await asyncio.gather(*(resolve_host(host) for host in hosts), return_exceptions=True)
    output: dict[str, list[str]] = {}
    for host, result in zip(hosts, results, strict=False):
        if isinstance(result, Exception):
            output[host] = []
        else:
            output[host] = result[0]
    return output
