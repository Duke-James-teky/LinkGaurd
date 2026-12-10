"""Legal documents, registration consent and versioning."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import select

from app.core.config import settings
from app.db.base import utcnow
from app.db.session import SessionLocal
from app.models.legal import LegalAcceptance
from tests.conftest import SAFE_PASSWORD


def _registrations(db, user_id: str) -> list[LegalAcceptance]:
    return list(
        db.execute(select(LegalAcceptance).where(LegalAcceptance.user_id == user_id)).scalars()
    )


def test_documents_are_public_and_versioned(client):
    response = client.get("/api/v1/legal/documents")
    assert response.status_code == 200
    keys = {item["key"]: item for item in response.json()["documents"]}
    assert keys["terms"]["version"] == settings.terms_version
    assert keys["privacy"]["version"] == settings.privacy_version
    assert keys["terms"]["path"] == "/terms"
    assert keys["privacy"]["path"] == "/privacy"


def test_registration_requires_consent(client):
    base = {
        "email": "no-consent@linkguard.app",
        "password": SAFE_PASSWORD,
        "full_name": "No Consent",
    }
    # Explicit refusal and an omitted field must both be rejected.
    for payload in ({**base, "accept_terms": False}, base):
        response = client.post("/api/v1/auth/register", json=payload)
        assert response.status_code == 422, response.text
        details = response.json()["error"]["details"]
        assert any("Terms of Service" in item["message"] for item in details)


def test_registration_records_acceptances(client):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "consent@linkguard.app",
            "password": SAFE_PASSWORD,
            "full_name": "Consent User",
            "accept_terms": True,
        },
    )
    assert response.status_code == 201, response.text
    user_id = response.json()["user"]["id"]

    with SessionLocal() as db:
        rows = _registrations(db, user_id)
        documents = {row.document: row for row in rows}
        assert set(documents) == {"terms", "privacy"}
        assert documents["terms"].version == settings.terms_version
        assert documents["privacy"].version == settings.privacy_version
        assert documents["terms"].source == "registration"
        for row in rows:
            assert isinstance(row.accepted_at, datetime)
            delta = abs((utcnow() - row.accepted_at).total_seconds())
            assert delta < 300, "accepted_at must be stored in UTC, close to now"


def test_marketing_consent_is_separate_and_off_by_default(client):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "no-marketing@linkguard.app",
            "password": SAFE_PASSWORD,
            "full_name": "Quiet User",
            "accept_terms": True,
        },
    )
    assert response.status_code == 201, response.text
    prefs = client.get("/api/v1/users/me/notification-preferences")
    assert prefs.status_code == 200, prefs.text
    assert prefs.json()["product_announcements"] is False


def test_marketing_opt_in_is_honoured_when_checked(client):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "yes-marketing@linkguard.app",
            "password": SAFE_PASSWORD,
            "full_name": "Happy User",
            "accept_terms": True,
            "marketing_opt_in": True,
        },
    )
    assert response.status_code == 201, response.text
    prefs = client.get("/api/v1/users/me/notification-preferences")
    assert prefs.json()["product_announcements"] is True


def test_status_requires_authentication(client):
    assert client.get("/api/v1/legal/status").status_code == 401
    assert client.post("/api/v1/legal/accept", json={"accept_terms": True}).status_code == 401


def test_status_reports_current_acceptance(client, register_user):
    register_user(client)
    response = client.get("/api/v1/legal/status")
    assert response.status_code == 200
    body = response.json()
    assert body["up_to_date"] is True
    assert body["pending"] == []
    assert {item["document"] for item in body["accepted"]} == {"terms", "privacy"}


def test_new_version_requires_reacceptance(client, register_user, monkeypatch):
    register_user(client)
    monkeypatch.setattr(settings, "privacy_version", "2027-01-01")

    status = client.get("/api/v1/legal/status").json()
    assert status["up_to_date"] is False
    assert status["pending"] == ["privacy"]

    refused = client.post("/api/v1/legal/accept", json={"accept_terms": True})
    assert refused.status_code == 422
    assert refused.json()["error"]["code"] == "consent_required"

    accepted = client.post("/api/v1/legal/accept", json={"accept_terms": True, "accept_privacy": True})
    assert accepted.status_code == 200, accepted.text
    assert accepted.json()["up_to_date"] is True
    assert accepted.json()["current"]["privacy"] == "2027-01-01"


def test_acceptance_is_idempotent(client, register_user):
    data = register_user(client)
    user_id = data["user"]["id"]
    first = client.post("/api/v1/legal/accept", json={"accept_terms": True, "accept_privacy": True})
    second = client.post("/api/v1/legal/accept", json={"accept_terms": True, "accept_privacy": True})
    assert first.status_code == 200 and second.status_code == 200
    with SessionLocal() as db:
        assert len(_registrations(db, user_id)) == 2
