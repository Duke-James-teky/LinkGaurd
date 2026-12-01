"""Domain age (RDAP), DNS records and TLS certificate inspection."""
from __future__ import annotations

import asyncio
import socket
import ssl
from datetime import UTC, datetime
from typing import Any

import dns.asyncresolver
import dns.exception
import dns.resolver
import httpx

from app.core.cache import cache
from app.core.config import settings
from app.core.logging import get_logger
from app.db.base import utcnow
from app.services.finding import Finding
from app.services.url_utils import registrable_domain
from app.services.url_validation_service import Target

logger = get_logger(__name__)


def _parse_datetime(value: Any) -> datetime | None:
    if not value or not isinstance(value, str):
        return None
    text = value.strip().replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed
    return parsed.astimezone(UTC).replace(tzinfo=None)


def _extract_registrar(payload: dict) -> str | None:
    for entity in payload.get("entities", []) or []:
        roles = entity.get("roles") or []
        if "registrar" not in roles:
            continue
        vcard = entity.get("vcardArray")
        if isinstance(vcard, list) and len(vcard) > 1:
            for entry in vcard[1]:
                if isinstance(entry, list) and len(entry) >= 4 and entry[0] in ("fn", "org"):
                    return str(entry[3])
        if entity.get("handle"):
            return str(entity["handle"])
    return None


async def _rdap_lookup(domain: str) -> dict:
    cache_key = f"rdap:{domain}"
    cached = cache.get_json(cache_key)
    if cached:
        return cached
    result: dict[str, Any] = {"available": False, "raw": {}}
    try:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(settings.rdap_timeout_seconds),
            follow_redirects=True,
            trust_env=False,
            headers={"Accept": "application/rdap+json, application/json"},
        ) as client:
            response = await client.get(settings.rdap_base_url.rstrip("/") + "/" + domain)
        if response.status_code == 200:
            payload = response.json()
            events = payload.get("events", []) or []
            registration = next(
                (e for e in events if e.get("eventAction") in ("registration", "registered")), None
            )
            expiration = next((e for e in events if e.get("eventAction") == "expiration"), None)
            last_changed = next((e for e in events if e.get("eventAction") == "last changed"), None)
            result = {
                "available": True,
                "registrar": _extract_registrar(payload),
                "registered_at": registration.get("eventDate") if registration else None,
                "expires_at": expiration.get("eventDate") if expiration else None,
                "updated_at": last_changed.get("eventDate") if last_changed else None,
                "status": payload.get("status", []),
                "raw": {
                    "handle": payload.get("handle"),
                    "ldhName": payload.get("ldhName"),
                    "status": payload.get("status", []),
                },
            }
            cache.set_json(cache_key, result, settings.domain_cache_ttl_seconds)
        elif response.status_code == 404:
            result = {"available": False, "raw": {}, "detail": "No RDAP record for this domain."}
            cache.set_json(cache_key, result, 3600)
        else:
            result = {"available": False, "raw": {}, "detail": f"RDAP returned HTTP {response.status_code}."}
    except Exception as exc:  # pragma: no cover - network dependent
        logger.info("RDAP lookup failed for %s: %s", domain, exc)
        result = {"available": False, "raw": {}, "detail": "RDAP service did not respond."}
    return result


async def _dns_records(domain: str) -> dict:
    cache_key = f"dnsrec:{domain}"
    cached = cache.get_json(cache_key)
    if cached:
        return cached
    records: dict[str, Any] = {"a": [], "aaaa": [], "mx": [], "ns": [], "txt": []}
    resolver = dns.asyncresolver.Resolver(configure=True)
    resolver.timeout = 3.0
    resolver.lifetime = 4.0

    async def _query(record_type: str) -> list[str]:
        try:
            answer = await resolver.resolve(domain, record_type, raise_on_no_answer=False)
            if answer.rrset:
                return [str(record).strip('"') for record in answer.rrset]
        except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer, dns.resolver.NoNameservers,
                dns.exception.Timeout, dns.exception.DNSException):
            return []
        return []

    results = await asyncio.gather(
        _query("A"), _query("AAAA"), _query("MX"), _query("NS"), _query("TXT"),
        return_exceptions=True,
    )
    for key, value in zip(("a", "aaaa", "mx", "ns", "txt"), results, strict=False):
        if isinstance(value, list):
            records[key] = value
    # MX answers look like "10 mail.example.com."; keep preference order.
    records["mx"] = sorted(records["mx"], key=lambda item: int(item.split()[0]) if item.split() and item.split()[0].isdigit() else 99)
    if any(records[key] for key in ("a", "aaaa", "mx", "ns")):
        cache.set_json(cache_key, records, 3600)
    return records


def _tls_probe(host: str, port: int = 443, timeout: float = 5.0) -> dict:
    """Synchronous TLS inspection run inside a worker thread."""
    info: dict[str, Any] = {
        "available": False, "valid": None, "issuer": None, "subject": None,
        "not_before": None, "not_after": None, "days_remaining": None,
        "error": None, "protocol": None, "san": [],
    }
    try:
        context = ssl.create_default_context()
        with socket.create_connection((host, port), timeout=timeout) as sock, context.wrap_socket(
            sock, server_hostname=host
        ) as tls:
                cert = tls.getpeercert()
                info.update(
                    {
                        "available": True,
                        "valid": True,
                        "issuer": dict(x[0] for x in cert.get("issuer", [])),
                        "subject": dict(x[0] for x in cert.get("subject", [])),
                        "not_before": cert.get("notBefore"),
                        "not_after": cert.get("notAfter"),
                        "protocol": tls.version(),
                        "san": [value for _, value in cert.get("subjectAltName", [])][:20],
                    }
                )
                not_after = cert.get("notAfter")
                if not_after:
                    try:
                        expiry = datetime.fromtimestamp(
                            ssl.cert_time_to_seconds(not_after), tz=UTC
                        )
                        info["days_remaining"] = (expiry - datetime.now(UTC)).days
                    except ValueError:
                        pass
    except ssl.SSLCertVerificationError as exc:
        info.update({"available": True, "valid": False, "error": getattr(exc, "verify_message", str(exc))})
    except (ssl.SSLError, TimeoutError, OSError) as exc:
        info.update({"available": False, "valid": None, "error": str(exc)[:200]})
    return info


async def collect_domain_intelligence(
    target: Target,
) -> tuple[dict, list[Finding], list[str]]:
    """Gather domain intelligence. Never raises; failures are reported honestly."""
    domain = registrable_domain(target.host)
    findings: list[Finding] = []
    unavailable: list[str] = []
    data: dict[str, Any] = {
        "domain": domain,
        "registrar": None,
        "registered_at": None,
        "expires_at": None,
        "age_days": None,
        "nameservers": [],
        "a_records": [],
        "aaaa_records": [],
        "mx_records": [],
        "txt_records": [],
        "rdap_available": False,
        "dns_available": False,
        "source": "rdap",
        "raw": {},
    }

    rdap_task = _rdap_lookup(domain)
    dns_task = _dns_records(target.host)
    tls_task = asyncio.to_thread(_tls_probe, target.host, 443, 5.0)
    rdap, dns_result, tls = await asyncio.gather(rdap_task, dns_task, tls_task, return_exceptions=True)

    if isinstance(rdap, dict):
        data["raw"] = rdap.get("raw", {})
        data["rdap_available"] = bool(rdap.get("available"))
        if rdap.get("available"):
            data["registrar"] = rdap.get("registrar")
            registered = _parse_datetime(rdap.get("registered_at"))
            expires = _parse_datetime(rdap.get("expires_at"))
            data["registered_at"] = registered
            data["expires_at"] = expires
            if registered:
                data["age_days"] = max((utcnow() - registered).days, 0)
        else:
            unavailable.append("Domain registration age (RDAP/WHOIS)")
    else:
        unavailable.append("Domain registration age (RDAP/WHOIS)")

    if isinstance(dns_result, dict):
        data["a_records"] = dns_result.get("a", [])
        data["aaaa_records"] = dns_result.get("aaaa", [])
        data["mx_records"] = dns_result.get("mx", [])
        data["nameservers"] = dns_result.get("ns", [])
        data["txt_records"] = dns_result.get("txt", [])[:10]
        data["dns_available"] = bool(data["a_records"] or data["aaaa_records"])
        if not data["dns_available"]:
            unavailable.append("DNS address records")
    else:
        unavailable.append("DNS records")

    if isinstance(tls, dict):
        data["tls"] = tls
        if tls.get("available") and tls.get("valid") is False:
            findings.append(
                Finding(
                    category="transport",
                    code="invalid_certificate",
                    severity="high",
                    title="HTTPS certificate is not trusted",
                    description=(
                        "The TLS certificate presented by this site failed validation ("
                        + (tls.get("error") or "unknown reason")
                        + "). This can indicate interception, a misconfigured server, or a "
                        "deliberately deceptive site."
                    ),
                    score=18,
                    recommendation="Do not enter credentials or payment details on this site.",
                    evidence={"error": tls.get("error")},
                    source="tls",
                )
            )
        elif not tls.get("available"):
            unavailable.append("TLS certificate inspection")
            findings.append(
                Finding(
                    category="transport",
                    code="tls_unavailable",
                    severity="low",
                    title="No TLS connection could be established",
                    description=(
                        "LinkGuard could not complete an HTTPS connection to this host. "
                        "The site may be offline, blocking automated clients, or not serving HTTPS."
                    ),
                    score=6,
                    recommendation="Avoid submitting personal data unless the site loads securely in your browser.",
                    evidence={"error": tls.get("error")},
                    source="tls",
                )
            )
        else:
            days = tls.get("days_remaining")
            if isinstance(days, int) and days < 14:
                findings.append(
                    Finding(
                        category="transport",
                        code="certificate_expiring",
                        severity="low",
                        title="HTTPS certificate expires soon",
                        description=f"The certificate expires in {max(days, 0)} day(s).",
                        score=4,
                        recommendation="A legitimate operator normally renews certificates well before expiry.",
                        evidence={"days_remaining": days},
                        source="tls",
                    )
                )
    else:
        data["tls"] = {"available": False, "error": "TLS probe failed"}
        unavailable.append("TLS certificate inspection")

    age = data.get("age_days")
    if isinstance(age, int):
        if age < 30:
            findings.append(
                Finding(
                    category="domain",
                    code="newly_registered_domain",
                    severity="high",
                    title=f"Domain registered {age} day(s) ago",
                    description=(
                        "Very new domains are heavily over-represented in phishing campaigns, "
                        "because attackers abandon them quickly after takedowns."
                    ),
                    score=20,
                    recommendation="Be extra cautious with links to newly registered domains.",
                    evidence={"age_days": age, "registered_at": str(data.get("registered_at"))},
                    source="rdap",
                )
            )
        elif age < 90:
            findings.append(
                Finding(
                    category="domain",
                    code="recent_domain",
                    severity="medium",
                    title=f"Domain is only {age} days old",
                    description="Recently registered domains carry higher risk than established ones.",
                    score=12,
                    recommendation="Verify the organisation through an independent channel.",
                    evidence={"age_days": age},
                    source="rdap",
                )
            )
        elif age < 365:
            findings.append(
                Finding(
                    category="domain",
                    code="young_domain",
                    severity="low",
                    title="Domain is less than a year old",
                    description="The domain has a short track record, which slightly increases uncertainty.",
                    score=5,
                    recommendation="Check for an established presence before trusting the site.",
                    evidence={"age_days": age},
                    source="rdap",
                )
            )

    expires = data.get("expires_at")
    if isinstance(expires, datetime):
        remaining = (expires - utcnow()).days
        if 0 <= remaining <= 30:
            findings.append(
                Finding(
                    category="domain",
                    code="domain_expiring",
                    severity="low",
                    title=f"Domain registration expires in {remaining} day(s)",
                    description="Short-lived registrations are common in disposable phishing infrastructure.",
                    score=5,
                    recommendation="Treat the site as unverified.",
                    evidence={"days_remaining": remaining},
                    source="rdap",
                )
            )

    return data, findings, unavailable
