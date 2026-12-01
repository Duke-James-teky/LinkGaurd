"""Weighted risk scoring and user-facing verdicts."""
from __future__ import annotations

from dataclasses import dataclass, field

from app.services.finding import SEVERITY_ORDER, Finding, dedupe

BANDS = (
    (0, 19, "low", "Low Risk"),
    (20, 39, "moderate", "Moderate Risk"),
    (40, 59, "suspicious", "Suspicious"),
    (60, 79, "high", "High Risk"),
    (80, 100, "critical", "Critical Risk"),
)

VERDICTS = {
    "low": ("no_major_threats", "No Major Threats Detected"),
    "moderate": ("likely_safe", "Likely Safe"),
    "suspicious": ("suspicious", "Suspicious"),
    "high": ("dangerous", "Dangerous"),
    "critical": ("dangerous", "Dangerous"),
}

CATEGORY_CAPS = {
    "structure": 30,
    "brand": 32,
    "typosquatting": 30,
    "phishing": 30,
    "domain": 30,
    "transport": 25,
    "website": 22,
    "redirect": 20,
    "malware": 32,
    "threat_intel": 50,
}

DISCLAIMER = (
    "LinkGuard reports the indicators found by automated checks. It cannot guarantee "
    "that a website is safe or malicious, and results may be incomplete when external "
    "providers are unavailable."
)

BASE_RECOMMENDATIONS = [
    "Navigate to services by typing the official address or using a saved bookmark.",
    "Never enter passwords, one-time codes or card details on a page reached from an unexpected link.",
    "Enable multi-factor authentication on the accounts that matter most.",
    "Report suspicious messages to the organisation they claim to come from.",
]


@dataclass
class RiskAssessment:
    score: int
    band: str
    band_label: str
    verdict: str
    verdict_label: str
    summary: str
    recommendations: list[str] = field(default_factory=list)
    findings: list[Finding] = field(default_factory=list)


def band_for(score: int) -> tuple[str, str]:
    for low, high, key, label in BANDS:
        if low <= score <= high:
            return key, label
    return "critical", "Critical Risk"


def _score_findings(findings: list[Finding]) -> int:
    totals: dict[str, int] = {}
    for finding in findings:
        totals[finding.category] = totals.get(finding.category, 0) + max(finding.score, 0)
    total = 0
    for category, value in totals.items():
        cap = CATEGORY_CAPS.get(category, 25)
        total += min(value, cap)
    return max(0, min(100, total))


def _summary(verdict: str, findings: list[Finding], score: int, network_ok: bool) -> str:
    top = sorted(findings, key=lambda item: (-item.score, -SEVERITY_ORDER.get(item.severity, 0)))
    top_titles = [finding.title for finding in top[:3]]

    if verdict == "unable_to_determine":
        return (
            "LinkGuard could not complete enough checks to judge this link. Treat it as "
            "unverified and avoid entering any information."
        )
    if verdict == "dangerous":
        base = (
            f"Multiple strong warning signs were found (risk score {score}/100). "
            "This address shows patterns consistently used in phishing, fraud or malware campaigns."
        )
    elif verdict == "suspicious":
        base = (
            f"Some indicators of risk were detected (risk score {score}/100). "
            "Legitimate sites can look like this, but treat the link with caution."
        )
    elif verdict == "likely_safe":
        base = (
            f"Few risk indicators were found (risk score {score}/100). "
            "Nothing conclusive was detected, but no automated scan can prove a site is safe."
        )
    else:
        base = (
            f"No major threats were detected in the checks that completed (risk score {score}/100). "
            "This is not a guarantee of safety."
        )
    if top_titles:
        base += " Key observations: " + "; ".join(top_titles) + "."
    if not network_ok:
        base += " Some live checks could not run, so coverage was limited."
    return base


def evaluate(
    findings: list[Finding],
    *,
    network_ok: bool,
    critical_checks_available: bool,
    status: str = "completed",
) -> RiskAssessment:
    unique = dedupe(findings)
    score = _score_findings(unique)
    band, band_label = band_for(score)
    verdict, verdict_label = VERDICTS[band]

    has_critical = any(
        finding.severity == "critical" and finding.category in ("threat_intel", "brand", "phishing")
        for finding in unique
    )
    if status == "failed" or (not network_ok and score < 40 and not has_critical and not critical_checks_available):
        verdict, verdict_label = "unable_to_determine", "Unable to Determine"
        band, band_label = "unknown", "Not Enough Information"

    recommendations: list[str] = []
    ranked = sorted(unique, key=lambda item: (-item.score, -SEVERITY_ORDER.get(item.severity, 0)))
    for finding in ranked:
        if finding.recommendation and finding.recommendation not in recommendations:
            recommendations.append(finding.recommendation)
        if len(recommendations) >= 5:
            break
    for recommendation in BASE_RECOMMENDATIONS:
        if len(recommendations) >= 6:
            break
        if recommendation not in recommendations:
            recommendations.append(recommendation)

    return RiskAssessment(
        score=score,
        band=band,
        band_label=band_label,
        verdict=verdict,
        verdict_label=verdict_label,
        summary=_summary(verdict, unique, score, network_ok),
        recommendations=recommendations,
        findings=ranked,
    )
