"""Scan persistence, history, reports and tenant isolation."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.finding import Finding
from app.services.redirect_analysis_service import FetchResult
from app.services.risk_scoring_engine import evaluate
from app.services.scan_service import AnalysisResult
from app.services.url_validation_service import normalize_url
from tests.conftest import CSRFClient


def fake_analysis(url: str = "https://paypal-secure-login.xyz/signin") -> AnalysisResult:
    target = normalize_url(url)
    finding = Finding(
        category="phishing",
        code="credential_harvest",
        severity="high",
        title="Credential form on a look-alike domain",
        description="The page imitates a payment provider but is not hosted on its official domain.",
        score=45,
        recommendation="Do not sign in. Reach the provider through its official app.",
    )
    assessment = evaluate([finding], network_ok=True, critical_checks_available=True)
    fetch = FetchResult(
        final_url=target.url,
        status_code=200,
        content_type="text/html; charset=utf-8",
        body="<html><head><title>Sign in</title></head><body><form><input type='password'></form></body></html>",
        headers={"server": "nginx"},
        server="nginx",
    )
    return AnalysisResult(
        target=target,
        findings=assessment.findings,
        assessment=assessment,
        domain_data={"domain": target.registrable_domain, "rdap_available": True, "dns_available": True},
        intel=[
            {
                "provider": "google_safe_browsing",
                "status": "unavailable",
                "malicious": None,
                "detail": "Not configured in tests.",
                "raw": {},
            }
        ],
        fetch=fetch,
        content_info={"title": "Sign in", "form_count": 1},
        redirects=[
            {
                "hop_index": 0,
                "from_url": "https://bit.ly/abc",
                "to_url": target.url,
                "status_code": 302,
                "blocked": False,
                "block_reason": None,
            }
        ],
        checks=["URL structure", "Website content analysis"],
        unavailable=["Google Safe Browsing (not configured)"],
        technical={"http": {"status_code": 200}},
        status="completed",
        error=None,
        duration_ms=42,
        final_url=target.url,
    )


@pytest.fixture
def persisted_scan(user_client, monkeypatch):
    async def _fake(_url: str):
        return fake_analysis()

    monkeypatch.setattr("app.api.v1.scans.analyze_url", _fake)
    response = user_client.post("/api/v1/scans", json={"url": "https://paypal-secure-login.xyz/signin"})
    assert response.status_code == 201, response.text
    return response.json()


def test_scan_is_saved_with_findings(persisted_scan):
    scan = persisted_scan
    assert scan["risk_score"] > 0
    assert scan["verdict"] in {"suspicious", "dangerous", "likely_safe"}
    assert scan["findings"]
    assert scan["findings"][0]["severity"] == "high"
    assert scan["domain"]
    assert scan["checks_performed"]
    assert scan["unavailable_checks"]


def test_scan_history_search_and_filter(user_client, persisted_scan):
    history = user_client.get("/api/v1/scans", params={"search": "paypal"})
    assert history.status_code == 200
    assert history.json()["pagination"]["total"] >= 1

    filtered = user_client.get("/api/v1/scans", params={"min_score": 90})
    assert filtered.status_code == 200
    assert all(item["risk_score"] >= 90 for item in filtered.json()["items"])

    sorted_result = user_client.get("/api/v1/scans", params={"sort": "risk_desc"})
    scores = [item["risk_score"] for item in sorted_result.json()["items"]]
    assert scores == sorted(scores, reverse=True)


def test_pdf_report_download(user_client, persisted_scan):
    response = user_client.get(f"/api/v1/scans/{persisted_scan['id']}/report.pdf")
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content.startswith(b"%PDF")


def test_scan_isolated_between_users(persisted_scan, register_user):
    with CSRFClient(app) as other_client:
        register_user(other_client, email="other-viewer@linkguard.app")
        response = other_client.get(f"/api/v1/scans/{persisted_scan['id']}")
        assert response.status_code == 404


def test_scan_delete(user_client, persisted_scan):
    deleted = user_client.delete(f"/api/v1/scans/{persisted_scan['id']}")
    assert deleted.status_code == 200
    assert user_client.get(f"/api/v1/scans/{persisted_scan['id']}").status_code == 404


def test_clear_history(user_client, persisted_scan):
    response = user_client.delete("/api/v1/scans")
    assert response.status_code == 200
    assert response.json()["deleted"] >= 1
    assert user_client.get("/api/v1/scans").json()["pagination"]["total"] == 0


def test_anonymous_scan_does_not_persist(monkeypatch):
    async def _fake(_url: str):
        return fake_analysis()

    monkeypatch.setattr("app.api.v1.public.analyze_url", _fake)
    with TestClient(app) as anonymous:
        response = anonymous.post("/api/v1/public/scan", json={"url": "https://example.com"})
        assert response.status_code == 200
        body = response.json()
        assert body["disclaimer"]
        assert "id" not in body



def test_scan_persistence_redacts_sensitive_query_values(user_client, monkeypatch):
    requested = "https://example.com/login?token=private-token&campaign=spring&email=user%40example.com"

    async def _fake(_url: str):
        result = fake_analysis(requested)
        result.technical = {
            "url": requested,
            "content": {
                "preview": {
                    "forms": [
                        {"action": "https://collector.example/submit?api_key=private-key&source=page"}
                    ]
                }
            },
        }
        return result

    monkeypatch.setattr("app.api.v1.scans.analyze_url", _fake)
    response = user_client.post("/api/v1/scans", json={"url": requested})
    assert response.status_code == 201, response.text
    body = response.json()

    for stored_url in (body["target_url"], body["normalized_url"], body["final_url"]):
        assert "private-token" not in stored_url
        assert "user%40example.com" not in stored_url
        assert "campaign=spring" in stored_url
        assert "%5BREDACTED%5D" in stored_url or "[REDACTED]" in stored_url

    technical = body["technical"]
    assert "private-token" not in technical["url"]
    form_action = technical["content"]["preview"]["forms"][0]["action"]
    assert "private-key" not in form_action
    assert "source=page" in form_action

    redirect = body["redirects"][0]
    assert "private-token" not in redirect["to_url"]


def test_qr_dangerous_payload_is_classified_without_fetching_it(user_client, monkeypatch):
    async def fail_if_called(_url: str):
        raise AssertionError("Dangerous QR payload must never reach the URL scanner.")

    monkeypatch.setattr("app.api.v1.qr.analyze_url", fail_if_called)
    response = user_client.post(
        "/api/v1/qr/scan",
        data={"payload": "javascript:alert(1)"},
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["payload_type"] == "dangerous"
    assert body["scan"] is None
    assert body["saved_scan_id"] is None
    assert "will not process it" in body["warning"]


def test_qr_url_payload_runs_through_the_regular_scan_pipeline(user_client, monkeypatch):
    async def _fake(url: str):
        return fake_analysis(url)

    monkeypatch.setattr("app.api.v1.qr.analyze_url", _fake)
    response = user_client.post(
        "/api/v1/qr/scan",
        data={
            "payload": "https://paypal-secure-login.xyz/signin",
            "scan_now": "true",
        },
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["payload_type"] == "url"
    assert body["decoded"] is False
    assert body["scan"] is not None
    assert body["saved_scan_id"]
    saved = user_client.get(f"/api/v1/scans/{body['saved_scan_id']}")
    assert saved.status_code == 200
    history = user_client.get("/api/v1/scans", params={"search": "paypal"})
    assert history.status_code == 200
    assert history.json()["pagination"]["total"] == 1


def test_qr_decode_only_classifies_a_contact_action_without_saving_a_scan(user_client):
    response = user_client.post(
        "/api/v1/qr/decode",
        json={"payload": "mailto:security@example.com"},
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["payload_type"] == "action"
    assert body["scan"] is None
    assert body["saved_scan_id"] is None
    assert "call, message or email" in body["warning"]

