"""Risk scoring, brand impersonation and typosquatting tests."""
from __future__ import annotations

import uuid

from app.services.brand_detection_service import detect_url_impersonation
from app.services.finding import Finding
from app.services.risk_scoring_engine import band_for, evaluate
from app.services.typosquatting_service import detect_typosquatting


def _finding(score: int, severity: str = "medium", category: str = "structure") -> Finding:
    return Finding(
        category=category,
        code=f"test_{uuid.uuid4().hex}",
        severity=severity,
        title="Test finding",
        description="Synthetic finding for scoring tests.",
        score=score,
    )


def test_score_bands_and_verdicts():
    assert band_for(0) == ("low", "Low Risk")
    assert band_for(19) == ("low", "Low Risk")
    assert band_for(20) == ("moderate", "Moderate Risk")
    assert band_for(40) == ("suspicious", "Suspicious")
    assert band_for(75) == ("high", "High Risk")
    assert band_for(100) == ("critical", "Critical Risk")


def test_scores_are_capped_at_100():
    findings = [_finding(40, "critical", category) for category in
                ("structure", "brand", "phishing", "malware", "threat_intel", "phishing")]
    assessment = evaluate(findings, network_ok=True, critical_checks_available=True)
    assert assessment.score == 100
    assert assessment.verdict == "dangerous"


def test_category_caps_limit_single_category_inflation():
    findings = [_finding(20, "high", "structure") for _ in range(5)]
    assessment = evaluate(findings, network_ok=True, critical_checks_available=True)
    assert assessment.score == 30


def test_low_risk_verdict_is_not_a_safety_guarantee():
    assessment = evaluate([], network_ok=True, critical_checks_available=True)
    assert assessment.score == 0
    assert assessment.verdict == "no_major_threats"
    assert "not a guarantee" in assessment.summary.lower() or "cannot guarantee" in assessment.summary.lower()


def test_unable_to_determine_when_no_checks_ran():
    assessment = evaluate([], network_ok=False, critical_checks_available=False)
    assert assessment.verdict == "unable_to_determine"
    assert assessment.verdict_label == "Unable to Determine"


def test_brand_impersonation_detected():
    findings = detect_url_impersonation("paypal-secure-login.xyz", "/signin", "")
    assert findings, "expected impersonation finding"
    assert any("paypal" in finding.code for finding in findings)
    assert all(finding.category == "brand" for finding in findings)


def test_official_domain_not_flagged_as_impersonation():
    assert detect_url_impersonation("paypal.com", "/signin", "") == []


def test_homoglyph_typosquatting_detected():
    findings = detect_typosquatting("paypa1.com")
    assert findings
    assert any("homoglyph" in finding.code for finding in findings)


def test_close_typo_detected():
    findings = detect_typosquatting("paypall.com")
    assert findings


def test_unrelated_domain_not_typosquatted():
    assert detect_typosquatting("wikipedia.org") == []
