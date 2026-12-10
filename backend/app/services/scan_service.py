"""Scan orchestration, persistence and history queries."""
from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass
from datetime import date, datetime
from enum import Enum

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.errors import NotFoundError
from app.core.logging import get_logger
from app.db.base import utcnow
from app.models.scan import (
    DomainIntelligence,
    RedirectRecord,
    Scan,
    ScanFinding,
    ThreatIntelResult,
)
from app.services.domain_intelligence_service import collect_domain_intelligence
from app.services.finding import SEVERITY_ORDER, Finding
from app.services.redirect_analysis_service import FetchResult, fetch_chain
from app.services.risk_scoring_engine import DISCLAIMER, RiskAssessment, evaluate
from app.services.threat_intelligence_service import check_threat_intelligence
from app.services.url_analysis_service import analyze_structure
from app.services.url_utils import redact_sensitive_url, redact_urls_in_payload
from app.services.url_validation_service import Target, validate_target
from app.services.website_content_service import analyze_content

logger = get_logger(__name__)


def json_safe(value):
    """Convert analysis values into JSON-serialisable structures.

    Domain and TLS checks return ``datetime`` objects. SQLite's JSON column (and
    PostgreSQL's jsonb) cannot serialise those directly, so every persisted JSON
    payload passes through this function first.
    """
    if isinstance(value, dict):
        return {str(key): json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [json_safe(item) for item in value]
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, bytes):
        return value.decode("utf-8", "replace")
    return value


@dataclass
class AnalysisResult:
    target: Target
    findings: list[Finding]
    assessment: RiskAssessment
    domain_data: dict
    intel: list[dict]
    fetch: FetchResult
    content_info: dict
    redirects: list[dict]
    checks: list[str]
    unavailable: list[str]
    technical: dict
    status: str
    error: str | None
    duration_ms: int
    final_url: str
    disclaimer: str = DISCLAIMER


async def analyze_url(raw_url: str) -> AnalysisResult:
    """Run the full scanning pipeline. Raises ScanError for unsafe input."""
    started = time.perf_counter()
    target = await validate_target(raw_url)

    findings: list[Finding] = list(analyze_structure(target))
    checks = ["URL structure", "Brand impersonation", "Typosquatting analysis"]
    unavailable: list[str] = []

    if target.dns_error:
        findings.append(
            Finding(
                category="domain",
                code="dns_resolution_failed",
                severity="medium",
                title="Domain could not be resolved",
                description=(
                    "The domain does not currently resolve in DNS. It may be offline, newly "
                    "registered, or already taken down. Live website checks could not run."
                ),
                score=14,
                recommendation="Do not rely on this link; confirm it with the sender through another channel.",
                evidence={"error": target.dns_error},
                source="dns",
            )
        )

    domain_task = collect_domain_intelligence(target)
    intel_task = check_threat_intelligence(target.url)
    fetch_task = fetch_chain(target)

    domain_result, intel_result, fetch_result = await asyncio.gather(
        domain_task, intel_task, fetch_task, return_exceptions=True
    )

    domain_data: dict = {}
    if isinstance(domain_result, tuple):
        domain_data, domain_findings, domain_unavailable = domain_result
        findings.extend(domain_findings)
        unavailable.extend(domain_unavailable)
        if domain_data.get("rdap_available"):
            checks.append("Domain registration age (RDAP)")
        if domain_data.get("dns_available"):
            checks.append("DNS records")
        if (domain_data.get("tls") or {}).get("available"):
            checks.append("TLS certificate")
    else:  # pragma: no cover - defensive
        logger.warning("Domain intelligence failed: %s", domain_result)
        unavailable.extend(["Domain registration age (RDAP/WHOIS)", "DNS records", "TLS certificate inspection"])

    intel: list[dict] = []
    if isinstance(intel_result, tuple):
        intel, intel_findings, intel_unavailable = intel_result
        findings.extend(intel_findings)
        unavailable.extend(intel_unavailable)
        for result in intel:
            label = "Google Safe Browsing" if result["provider"] == "google_safe_browsing" else "VirusTotal"
            if result["status"] in ("clean", "flagged") and label not in checks:
                checks.append(label)
    else:  # pragma: no cover
        logger.warning("Threat intelligence failed: %s", intel_result)
        unavailable.extend(["Google Safe Browsing", "VirusTotal"])

    fetch = fetch_result if isinstance(fetch_result, FetchResult) else FetchResult(
        final_url=target.url, error="The site could not be fetched."
    )
    redirects = list(fetch.hops)
    if fetch.status_code:
        checks.append("Redirect chain")

    if fetch.blocked:
        findings.append(
            Finding(
                category="redirect",
                code="blocked_redirect",
                severity="critical",
                title="A redirect was blocked for safety",
                description=(
                    "The link tried to redirect to a private, internal or otherwise disallowed "
                    "destination. LinkGuard stopped following it. This is a strong sign of abuse."
                ),
                score=32,
                recommendation="Do not open the link. Report it to the service it pretends to belong to.",
                evidence={"reason": fetch.error, "hops": len(fetch.hops)},
                source="redirect_analysis",
            )
        )

    content_info: dict = {}
    if fetch.status_code and fetch.body:
        try:
            content_info, content_findings, content_unavailable = analyze_content(target, fetch)
            findings.extend(content_findings)
            if content_info:
                checks.append("Website content analysis")
            unavailable.extend(content_unavailable)
        except Exception as exc:  # pragma: no cover - defensive
            logger.warning("Content analysis failed for %s: %s", target.host, exc)
            unavailable.append("Website content analysis")
    elif fetch.error:
        unavailable.append("Website content analysis")
    if fetch.status_code and fetch.status_code >= 400:
        unavailable.append("Website content analysis (server returned an error page)")

    network_ok = bool(fetch.status_code) or bool(domain_data.get("dns_available"))
    critical_checks_available = any(
        result.get("status") in ("clean", "flagged") for result in intel
    ) or bool(fetch.status_code)
    status = "completed" if fetch.status_code else "partial"
    error = fetch.error if not fetch.status_code else None

    assessment = evaluate(
        findings,
        network_ok=network_ok,
        critical_checks_available=critical_checks_available,
        status=status,
    )

    technical = {
        "url": target.url,
        "final_url": fetch.final_url,
        "scheme": target.scheme,
        "host": target.host,
        "port": target.port,
        "registrable_domain": target.registrable_domain,
        "resolved_ips": target.resolved_ips,
        "connected_ip": fetch.connected_ip,
        "dns": {
            "a": domain_data.get("a_records", []),
            "aaaa": domain_data.get("aaaa_records", []),
            "mx": domain_data.get("mx_records", []),
            "ns": domain_data.get("nameservers", []),
            "txt_count": len(domain_data.get("txt_records", [])),
        },
        "tls": domain_data.get("tls") or {},
        "rdap": {
            "registrar": domain_data.get("registrar"),
            "registered_at": domain_data.get("registered_at"),
            "expires_at": domain_data.get("expires_at"),
            "age_days": domain_data.get("age_days"),
        },
        "http": {
            "status_code": fetch.status_code,
            "server": fetch.server,
            "content_type": fetch.content_type,
            "redirect_count": len(redirects),
        },
        "content": content_info,
        "providers": [
            {"provider": result["provider"], "status": result["status"], "detail": result.get("detail")}
            for result in intel
        ],
        "limitations": unavailable,
    }

    return AnalysisResult(
        target=target,
        findings=assessment.findings,
        assessment=assessment,
        domain_data=domain_data,
        intel=intel,
        fetch=fetch,
        content_info=content_info,
        redirects=redirects,
        checks=checks,
        unavailable=unavailable,
        technical=technical,
        status=status,
        error=error,
        duration_ms=int((time.perf_counter() - started) * 1000),
        final_url=fetch.final_url or target.url,
    )


def persist_scan(db: Session, result: AnalysisResult, user_id: str | None) -> Scan:
    scan = Scan(
        user_id=user_id,
        target_url=redact_sensitive_url(result.target.raw[:2048]),
        normalized_url=redact_sensitive_url(result.target.url),
        final_url=redact_sensitive_url(result.final_url),
        domain=result.target.registrable_domain or result.target.host,
        scheme=result.target.scheme,
        risk_score=result.assessment.score,
        risk_band=result.assessment.band,
        verdict=result.assessment.verdict,
        verdict_label=result.assessment.verdict_label,
        summary=result.assessment.summary,
        status=result.status,
        error_message=redact_urls_in_payload(result.error),
        duration_ms=result.duration_ms,
        technical=json_safe(redact_urls_in_payload(result.technical)),
        checks_performed=json_safe(result.checks),
        unavailable_checks=json_safe(result.unavailable),
        recommendations=json_safe(redact_urls_in_payload(result.assessment.recommendations)),
    )
    db.add(scan)
    db.flush()

    for finding in result.findings:
        db.add(
            ScanFinding(
                scan_id=scan.id,
                category=finding.category,
                code=finding.code,
                severity=finding.severity,
                title=finding.title,
                description=finding.description,
                recommendation=finding.recommendation,
                evidence=json_safe(redact_urls_in_payload(finding.evidence)),
                score_impact=finding.score,
                source=finding.source,
            )
        )

    for hop in result.redirects:
        db.add(
            RedirectRecord(
                scan_id=scan.id,
                hop_index=hop["hop_index"],
                from_url=redact_sensitive_url(hop["from_url"][:2048]),
                to_url=redact_sensitive_url(hop["to_url"][:2048]),
                status_code=hop.get("status_code"),
                blocked=bool(hop.get("blocked")),
                block_reason=hop.get("block_reason"),
            )
        )

    if result.domain_data:
        data = result.domain_data
        db.add(
            DomainIntelligence(
                scan_id=scan.id,
                domain=data.get("domain") or result.target.registrable_domain,
                registrar=data.get("registrar"),
                registered_at=data.get("registered_at"),
                expires_at=data.get("expires_at"),
                age_days=data.get("age_days"),
                nameservers=data.get("nameservers", []),
                a_records=data.get("a_records", []),
                aaaa_records=data.get("aaaa_records", []),
                mx_records=data.get("mx_records", []),
                txt_records=data.get("txt_records", []),
                rdap_available=bool(data.get("rdap_available")),
                dns_available=bool(data.get("dns_available")),
                source=data.get("source", "rdap"),
                raw=json_safe(redact_urls_in_payload(data.get("raw", {}))),
            )
        )

    for provider in result.intel:
        db.add(
            ThreatIntelResult(
                scan_id=scan.id,
                provider=provider["provider"],
                status=provider["status"],
                malicious=provider.get("malicious"),
                detections=provider.get("detections"),
                total_engines=provider.get("total_engines"),
                detail=redact_urls_in_payload(provider.get("detail")),
                raw=json_safe(redact_urls_in_payload(provider.get("raw", {}))),
            )
        )

    db.commit()
    db.refresh(scan)
    return scan


def get_scan_for_user(db: Session, scan_id: str, user, *, allow_admin: bool = False) -> Scan:
    stmt = (
        select(Scan)
        .options(
            selectinload(Scan.findings),
            selectinload(Scan.redirects),
            selectinload(Scan.domain_intelligence),
            selectinload(Scan.threat_intel),
        )
        .where(Scan.id == scan_id)
    )
    scan = db.execute(stmt).scalar_one_or_none()
    if scan is None:
        raise NotFoundError("That scan could not be found.")
    if scan.user_id != user.id and not (allow_admin and user.is_admin):
        raise NotFoundError("That scan could not be found.")
    return scan


def top_severity(findings) -> str | None:
    best: str | None = None
    for finding in findings:
        if best is None or SEVERITY_ORDER.get(finding.severity, 0) > SEVERITY_ORDER.get(best, 0):
            best = finding.severity
    return best


def scan_summary(scan: Scan, finding_count: int | None = None, severity: str | None = None) -> dict:
    return {
        "id": scan.id,
        "target_url": scan.target_url,
        "normalized_url": scan.normalized_url,
        "final_url": scan.final_url,
        "domain": scan.domain,
        "scheme": scan.scheme,
        "risk_score": scan.risk_score,
        "risk_band": scan.risk_band,
        "verdict": scan.verdict,
        "verdict_label": scan.verdict_label,
        "summary": scan.summary,
        "status": scan.status,
        "duration_ms": scan.duration_ms,
        "created_at": scan.created_at,
        "is_public_demo": scan.is_public_demo,
        "finding_count": finding_count if finding_count is not None else len(scan.findings or []),
        "top_severity": severity if severity is not None else top_severity(scan.findings or []),
    }


def scan_detail(scan: Scan) -> dict:
    findings = list(scan.findings or [])
    data = scan_summary(scan, len(findings), top_severity(findings))
    data.update(
        {
            "error_message": scan.error_message,
            "technical": scan.technical or {},
            "checks_performed": scan.checks_performed or [],
            "unavailable_checks": scan.unavailable_checks or [],
            "recommendations": scan.recommendations or [],
            "findings": [
                {
                    "id": finding.id,
                    "category": finding.category,
                    "code": finding.code,
                    "severity": finding.severity,
                    "title": finding.title,
                    "description": finding.description,
                    "recommendation": finding.recommendation,
                    "evidence": finding.evidence or {},
                    "score_impact": finding.score_impact,
                    "source": finding.source,
                }
                for finding in findings
            ],
            "redirects": [
                {
                    "hop_index": hop.hop_index,
                    "from_url": hop.from_url,
                    "to_url": hop.to_url,
                    "status_code": hop.status_code,
                    "blocked": hop.blocked,
                    "block_reason": hop.block_reason,
                }
                for hop in scan.redirects or []
            ],
            "domain_intelligence": (
                {
                    "domain": scan.domain_intelligence.domain,
                    "registrar": scan.domain_intelligence.registrar,
                    "registered_at": scan.domain_intelligence.registered_at,
                    "expires_at": scan.domain_intelligence.expires_at,
                    "age_days": scan.domain_intelligence.age_days,
                    "nameservers": scan.domain_intelligence.nameservers,
                    "a_records": scan.domain_intelligence.a_records,
                    "aaaa_records": scan.domain_intelligence.aaaa_records,
                    "mx_records": scan.domain_intelligence.mx_records,
                    "txt_records": scan.domain_intelligence.txt_records,
                    "rdap_available": scan.domain_intelligence.rdap_available,
                    "dns_available": scan.domain_intelligence.dns_available,
                    "source": scan.domain_intelligence.source,
                }
                if scan.domain_intelligence
                else None
            ),
            "threat_intel": [
                {
                    "provider": item.provider,
                    "status": item.status,
                    "malicious": item.malicious,
                    "detections": item.detections,
                    "total_engines": item.total_engines,
                    "detail": item.detail,
                    "checked_at": item.checked_at,
                }
                for item in scan.threat_intel or []
            ],
        }
    )
    return data


def scan_preview(scan: Scan) -> dict:
    """Sanitised page preview for a saved scan. Never returns raw HTML."""
    technical = scan.technical or {}
    content = technical.get("content") if isinstance(technical, dict) else None
    preview = content.get("preview") if isinstance(content, dict) else None

    payload = {
        "scan_id": scan.id,
        "domain": scan.domain,
        "requested_url": scan.normalized_url,
        "final_url": scan.final_url,
        "retrieved_at": scan.created_at,
        "limitations": scan.unavailable_checks or [],
        "http_status": (preview or {}).get("http_status"),
        "available": False,
        "reason": None,
    }
    if not preview:
        if scan.status != "completed":
            payload["reason"] = (
                "The page could not be retrieved for this scan, so there is no content to preview. "
                "This is not a safety result."
            )
        else:
            payload["reason"] = (
                "This scan was saved before page previews were recorded. Run the scan again to capture the "
                "page content."
            )
        return payload

    payload.update(
        {
            "available": True,
            "inaccessible": not preview.get("text") and not preview.get("headings"),
            "title": preview.get("title"),
            "description": preview.get("description"),
            "language": preview.get("language"),
            "headings": preview.get("headings", []),
            "text": preview.get("text", ""),
            "links": preview.get("links", []),
            "resource_domains": preview.get("resource_domains", []),
            "forms": preview.get("forms", []),
            "canonical_url": preview.get("canonical_url"),
            "favicon_url": preview.get("favicon_url"),
            "observations": preview.get("observations", []),
        }
    )
    return payload


def public_scan_payload(result: AnalysisResult) -> dict:
    top_findings = result.assessment.findings[:12]
    return {
        "normalized_url": result.target.url,
        "domain": result.target.registrable_domain or result.target.host,
        "risk_score": result.assessment.score,
        "risk_band": result.assessment.band,
        "verdict": result.assessment.verdict,
        "verdict_label": result.assessment.verdict_label,
        "summary": result.assessment.summary,
        "status": result.status,
        "duration_ms": result.duration_ms,
        "findings": [
            {
                "id": finding.code,
                "category": finding.category,
                "code": finding.code,
                "severity": finding.severity,
                "title": finding.title,
                "description": finding.description,
                "recommendation": finding.recommendation,
                "evidence": {},
                "score_impact": finding.score,
                "source": finding.source,
            }
            for finding in top_findings
        ],
        "unavailable_checks": result.unavailable,
        "recommendations": result.assessment.recommendations,
        "disclaimer": DISCLAIMER,
    }


def list_scans(
    db: Session,
    user_id: str,
    *,
    page: int = 1,
    page_size: int = 10,
    search: str | None = None,
    verdict: str | None = None,
    risk_band: str | None = None,
    min_score: int | None = None,
    max_score: int | None = None,
    sort: str = "newest",
) -> tuple[list[Scan], int]:
    conditions = [Scan.user_id == user_id]
    if search:
        needle = f"%{search.strip().lower()}%"
        conditions.append(
            or_(func.lower(Scan.domain).like(needle), func.lower(Scan.target_url).like(needle))
        )
    if verdict:
        conditions.append(Scan.verdict == verdict)
    if risk_band:
        conditions.append(Scan.risk_band == risk_band)
    if min_score is not None:
        conditions.append(Scan.risk_score >= min_score)
    if max_score is not None:
        conditions.append(Scan.risk_score <= max_score)

    total = db.scalar(select(func.count(Scan.id)).where(*conditions)) or 0

    order = {
        "newest": Scan.created_at.desc(),
        "oldest": Scan.created_at.asc(),
        "risk_desc": Scan.risk_score.desc(),
        "risk_asc": Scan.risk_score.asc(),
        "domain": Scan.domain.asc(),
    }.get(sort, Scan.created_at.desc())

    stmt = (
        select(Scan)
        .where(*conditions)
        .order_by(order)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    scans = list(db.execute(stmt).scalars())
    return scans, total


def finding_counts_for(db: Session, scan_ids: list[str]) -> dict[str, tuple[int, str | None]]:
    if not scan_ids:
        return {}
    stmt = (
        select(ScanFinding.scan_id, func.count(ScanFinding.id))
        .where(ScanFinding.scan_id.in_(scan_ids))
        .group_by(ScanFinding.scan_id)
    )
    counts = {scan_id: (count, None) for scan_id, count in db.execute(stmt).all()}

    severity_stmt = (
        select(ScanFinding.scan_id, ScanFinding.severity)
        .where(ScanFinding.scan_id.in_(scan_ids))
        .distinct()
    )
    for scan_id, severity in db.execute(severity_stmt).all():
        existing = counts.get(scan_id, (0, None))
        if SEVERITY_ORDER.get(severity, 0) > SEVERITY_ORDER.get(existing[1] or "info", 0):
            counts[scan_id] = (existing[0], severity)
    return counts


def delete_scan(db: Session, scan: Scan) -> None:
    from app.services import screenshot_service

    screenshot_service.delete_for_scan(db, scan.id)
    db.delete(scan)
    db.commit()


def clear_history(db: Session, user_id: str) -> int:
    from app.services import screenshot_service

    scans = list(db.execute(select(Scan).where(Scan.user_id == user_id)).scalars())
    for scan in scans:
        screenshot_service.delete_for_scan(db, scan.id)
        db.delete(scan)
    db.commit()
    return len(scans)


def last_scan_at(db: Session, user_id: str):
    return db.scalar(
        select(func.max(Scan.created_at)).where(Scan.user_id == user_id)
    )


def today_utc():
    return utcnow()
