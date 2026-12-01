"""Threat-intelligence provider integrations.

Providers are only queried when credentials are configured. Missing keys,
timeouts, rate limits and provider errors are reported as *unavailable*, never
as a clean result: LinkGuard never fabricates reputation data.
"""
from __future__ import annotations

import base64
import hashlib
from typing import Any

import httpx

from app.core.cache import cache
from app.core.config import settings
from app.core.logging import get_logger
from app.db.base import utcnow
from app.services.finding import Finding

logger = get_logger(__name__)

GSB_ENDPOINT = "https://safebrowsing.googleapis.com/v4/threatMatches:find"
VT_ENDPOINT = "https://www.virustotal.com/api/v3/urls/"


def _provider_result(provider: str, status: str, **kwargs: Any) -> dict:
    return {
        "provider": provider,
        "status": status,
        "malicious": kwargs.get("malicious"),
        "detections": kwargs.get("detections"),
        "total_engines": kwargs.get("total_engines"),
        "detail": kwargs.get("detail"),
        "raw": kwargs.get("raw", {}),
        "checked_at": utcnow(),
    }


async def _google_safe_browsing(url: str) -> dict:
    if not settings.google_safe_browsing_api_key:
        return _provider_result(
            "google_safe_browsing", "unavailable",
            detail="Not configured. Add GOOGLE_SAFE_BROWSING_API_KEY on the server to enable this check.",
        )

    cache_key = "gsb:" + hashlib.sha256(url.encode()).hexdigest()
    cached = cache.get_json(cache_key)
    if cached:
        cached["checked_at"] = utcnow()
        return cached

    payload = {
        "client": {"clientId": "linkguard", "clientVersion": settings.version},
        "threatInfo": {
            "threatTypes": [
                "MALWARE", "SOCIAL_ENGINEERING", "UNWANTED_SOFTWARE", "POTENTIALLY_HARMFUL_APPLICATION",
            ],
            "platformTypes": ["ANY_PLATFORM"],
            "threatEntryTypes": ["URL"],
            "threatEntries": [{"url": url}],
        },
    }
    try:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(settings.threat_intel_timeout_seconds), trust_env=False
        ) as client:
            response = await client.post(
                GSB_ENDPOINT,
                params={"key": settings.google_safe_browsing_api_key},
                json=payload,
            )
        if response.status_code == 200:
            matches = response.json().get("matches", [])
            result = _provider_result(
                "google_safe_browsing",
                "flagged" if matches else "clean",
                malicious=bool(matches),
                detail=(
                    "Google Safe Browsing lists this URL as a threat: "
                    + ", ".join(sorted({match.get("threatType", "UNKNOWN") for match in matches}))
                    if matches
                    else "Google Safe Browsing returned no matches for this URL."
                ),
                raw={"matches": matches[:5]},
            )
            cache.set_json(cache_key, result, settings.threat_intel_cache_ttl_seconds)
            return result
        if response.status_code in (429, 403):
            return _provider_result(
                "google_safe_browsing", "rate_limited",
                detail="Google Safe Browsing rejected the request (quota or permission).",
            )
        return _provider_result(
            "google_safe_browsing", "error",
            detail=f"Google Safe Browsing returned HTTP {response.status_code}.",
        )
    except httpx.TimeoutException:
        return _provider_result("google_safe_browsing", "timeout", detail="Google Safe Browsing timed out.")
    except httpx.HTTPError as exc:
        logger.info("GSB request failed: %s", exc)
        return _provider_result("google_safe_browsing", "error", detail="Google Safe Browsing was unreachable.")


async def _virus_total(url: str) -> dict:
    if not settings.virustotal_api_key:
        return _provider_result(
            "virustotal", "unavailable",
            detail="Not configured. Add VIRUSTOTAL_API_KEY on the server to enable this check.",
        )

    cache_key = "vt:" + hashlib.sha256(url.encode()).hexdigest()
    cached = cache.get_json(cache_key)
    if cached:
        cached["checked_at"] = utcnow()
        return cached

    url_id = base64.urlsafe_b64encode(url.encode()).decode().rstrip("=")
    try:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(settings.threat_intel_timeout_seconds),
            trust_env=False,
            headers={"x-apikey": settings.virustotal_api_key},
        ) as client:
            response = await client.get(VT_ENDPOINT + url_id)
        if response.status_code == 200:
            attributes = response.json().get("data", {}).get("attributes", {})
            stats = attributes.get("last_analysis_stats", {}) or {}
            malicious = int(stats.get("malicious", 0)) + int(stats.get("suspicious", 0))
            total = sum(int(value) for value in stats.values() if isinstance(value, (int, float)))
            result = _provider_result(
                "virustotal",
                "flagged" if malicious else "clean",
                malicious=malicious > 0,
                detections=malicious,
                total_engines=total,
                detail=(
                    f"{malicious} of {total} VirusTotal engines flagged this URL."
                    if total else "VirusTotal returned a report without engine statistics."
                ),
                raw={"last_analysis_stats": stats, "last_analysis_date": attributes.get("last_analysis_date")},
            )
            cache.set_json(cache_key, result, settings.threat_intel_cache_ttl_seconds)
            return result
        if response.status_code == 404:
            return _provider_result(
                "virustotal", "no_report",
                detail="VirusTotal has no existing report for this URL. LinkGuard does not submit URLs automatically.",
            )
        if response.status_code == 429:
            return _provider_result(
                "virustotal", "rate_limited",
                detail="VirusTotal rate limit reached. Try again later.",
            )
        return _provider_result(
            "virustotal", "error", detail=f"VirusTotal returned HTTP {response.status_code}."
        )
    except httpx.TimeoutException:
        return _provider_result("virustotal", "timeout", detail="VirusTotal timed out.")
    except httpx.HTTPError as exc:
        logger.info("VirusTotal request failed: %s", exc)
        return _provider_result("virustotal", "error", detail="VirusTotal was unreachable.")


def _findings_from(results: list[dict]) -> list[Finding]:
    findings: list[Finding] = []
    for result in results:
        provider = result["provider"]
        label = "Google Safe Browsing" if provider == "google_safe_browsing" else "VirusTotal"
        if result["status"] == "flagged":
            detections = result.get("detections")
            if provider == "virustotal" and detections is not None and detections < 3:
                findings.append(
                    Finding(
                        category="threat_intel",
                        code="virustotal_suspicious",
                        severity="medium",
                        title=f"{label} reports {detections} detection(s)",
                        description=(
                            "A small number of VirusTotal engines flagged this URL. A single "
                            "detection can be a false positive, but it warrants caution."
                        ),
                        score=16,
                        recommendation="Avoid the link and verify it through an official channel.",
                        evidence={"detections": detections, "total": result.get("total_engines")},
                        source="virustotal",
                    )
                )
            else:
                findings.append(
                    Finding(
                        category="threat_intel",
                        code=f"{provider}_malicious",
                        severity="critical",
                        title=f"{label} flagged this URL as malicious",
                        description=result.get("detail") or f"{label} reported a threat match.",
                        score=45,
                        recommendation="Do not open this link. Block it and report it to the organisation it imitates.",
                        evidence={"detections": detections, "total": result.get("total_engines")},
                        source=provider,
                    )
                )
    return findings


async def check_threat_intelligence(url: str) -> tuple[list[dict], list[Finding], list[str]]:
    import asyncio

    results = await asyncio.gather(
        _google_safe_browsing(url), _virus_total(url), return_exceptions=True
    )
    collected: list[dict] = []
    unavailable: list[str] = []
    for provider, result in zip(("google_safe_browsing", "virustotal"), results, strict=False):
        label = "Google Safe Browsing" if provider == "google_safe_browsing" else "VirusTotal"
        if isinstance(result, Exception):  # pragma: no cover - defensive
            logger.info("Threat intel provider %s failed: %s", provider, result)
            collected.append(_provider_result(provider, "error", detail="Provider check failed."))
            unavailable.append(label)
            continue
        collected.append(result)
        if result["status"] not in ("clean", "flagged"):
            suffix = {
                "unavailable": "not configured",
                "timeout": "timed out",
                "rate_limited": "rate limited",
                "no_report": "no existing report",
                "error": "unavailable",
            }.get(result["status"], "unavailable")
            unavailable.append(f"{label} ({suffix})")
    return collected, _findings_from(collected), unavailable
