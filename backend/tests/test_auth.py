"""Authentication and authorisation tests."""
from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import select
from starlette.requests import Request

from app.core.config import settings
from app.core.rate_limit import client_ip
from app.db.session import SessionLocal
from app.models.feedback import FeedbackTicket
from app.models.identity import AuthIdentity
from app.models.media import AssistantImageQuota
from app.models.notification import Notification
from app.models.quiz import QuizSession
from app.models.scan import QrScan, Scan
from app.models.subscription import Subscription
from app.models.user import LearningProgress, User
from tests.conftest import SAFE_PASSWORD


def test_register_login_and_session(client):
    email = "new-user@linkguard.app"
    response = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": SAFE_PASSWORD, "full_name": "Ada Lovelace", "accept_terms": True},
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["user"]["email"] == email
    assert body["user"]["role"] == "user"
    assert body["onboarding"]["completed"] is False
    assert body["subscription"]["plan"] == "trial"
    assert body["subscription"]["has_full_access"] is True
    assert body["subscription"]["trial_days"] == 7
    assert body["csrf_token"]
    assert "lg_access" in client.cookies

    me = client.get("/api/v1/auth/me")
    assert me.status_code == 200
    assert me.json()["user"]["full_name"] == "Ada Lovelace"

    logout = client.post("/api/v1/auth/logout")
    assert logout.status_code == 200
    assert client.get("/api/v1/auth/me").status_code == 401

    login = client.post("/api/v1/auth/login", json={"email": email, "password": SAFE_PASSWORD})
    assert login.status_code == 200
    assert login.json()["user"]["email"] == email


def test_duplicate_email_is_rejected(client):
    email = "duplicate@linkguard.app"
    payload = {"email": email, "password": SAFE_PASSWORD, "full_name": "First", "accept_terms": True}
    assert client.post("/api/v1/auth/register", json=payload).status_code == 201
    second = client.post("/api/v1/auth/register", json=payload)
    assert second.status_code == 409
    assert second.json()["error"]["code"] == "email_in_use"


def test_weak_passwords_are_rejected(client):
    weak_values = ["short1", "alllettersonly", "12345678901234", "password123"]
    for weak in weak_values:
        response = client.post(
            "/api/v1/auth/register",
            json={
                "email": f"weak-{abs(hash(weak))}@linkguard.app",
                "password": weak,
                "full_name": "Weak User",
                "accept_terms": True,
            },
        )
        assert response.status_code == 422, weak


def test_wrong_password_and_missing_auth(client):
    email = "wrong-pass@linkguard.app"
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": SAFE_PASSWORD, "full_name": "Wrong Pass", "accept_terms": True},
    )
    client.post("/api/v1/auth/logout")
    response = client.post("/api/v1/auth/login", json={"email": email, "password": "NotThePassword9"})
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "invalid_credentials"
    assert client.get("/api/v1/scans").status_code == 401


def test_csrf_required_for_mutations(client, register_user):
    register_user(client, email="csrf-user@linkguard.app")
    response = client.post("/api/v1/users/me/onboarding/restart", headers={"X-CSRF-Token": "wrong"})
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "csrf_failed"


def test_non_admin_cannot_reach_admin_api(user_client):
    response = user_client.get("/api/v1/admin/overview")
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "forbidden"


def test_admin_api_available(admin_client):
    response = admin_client.get("/api/v1/admin/overview")
    assert response.status_code == 200
    assert "users" in response.json()


def test_password_change_invalidates_sessions(user_client):
    changed = user_client.post(
        "/api/v1/auth/change-password",
        json={"current_password": SAFE_PASSWORD, "new_password": "BrandNewPass99"},
    )
    assert changed.status_code == 200, changed.text
    assert user_client.get("/api/v1/auth/me").status_code == 401


def test_onboarding_progress_is_persisted(user_client):
    update = user_client.patch(
        "/api/v1/users/me/onboarding", json={"current_step": 3, "completed": False}
    )
    assert update.status_code == 200
    assert update.json()["current_step"] == 3
    fetched = user_client.get("/api/v1/users/me/onboarding").json()
    assert fetched["current_step"] == 3

    finish = user_client.patch("/api/v1/users/me/onboarding", json={"current_step": 6, "completed": True})
    assert finish.json()["completed"] is True
    restart = user_client.post("/api/v1/users/me/onboarding/restart")
    assert restart.json()["current_step"] == 0
    assert restart.json()["completed"] is False


def test_account_deletion_removes_user_owned_records(user_client):
    user_id = user_client.user_id
    with SessionLocal() as db:
        db.add(
            AuthIdentity(
                user_id=user_id,
                provider="google",
                provider_subject="google-subject-for-deletion-test",
                provider_email=user_client.user_email,
            )
        )
        db.add(
            Scan(
                user_id=user_id,
                target_url="https://example.com/?token=secret",
                normalized_url="https://example.com/?token=secret",
                domain="example.com",
                scheme="https",
                verdict_label="No major threats detected",
                summary="Test scan",
            )
        )
        db.add(QrScan(user_id=user_id, payload="https://example.com", payload_type="url"))
        db.add(QuizSession(user_id=user_id))
        db.add(Notification(user_id=user_id, title="Test", body="Test notification"))
        db.add(
            FeedbackTicket(
                ticket_number="LG-DELETE-TEST",
                user_id=user_id,
                category="general",
                subject="Deletion test",
                message="This ticket should be deleted.",
            )
        )
        db.add(AssistantImageQuota(user_id=user_id, day=datetime.now(UTC).date(), used=1))
        db.commit()

    response = user_client.request(
        "DELETE",
        "/api/v1/users/me",
        json={"password": SAFE_PASSWORD, "confirm": "DELETE"},
    )
    assert response.status_code == 200, response.text

    with SessionLocal() as db:
        user = db.get(User, user_id)
        assert user is not None
        assert user.deleted_at is not None
        assert user.is_active is False
        assert user.email.endswith("@deleted.invalid")
        assert db.scalar(select(AuthIdentity.id).where(AuthIdentity.user_id == user_id)) is None
        assert db.scalar(select(Scan.id).where(Scan.user_id == user_id)) is None
        assert db.scalar(select(QrScan.id).where(QrScan.user_id == user_id)) is None
        assert db.scalar(select(QuizSession.id).where(QuizSession.user_id == user_id)) is None
        assert db.scalar(select(Notification.id).where(Notification.user_id == user_id)) is None
        assert db.scalar(select(FeedbackTicket.id).where(FeedbackTicket.user_id == user_id)) is None
        assert db.scalar(select(AssistantImageQuota.id).where(AssistantImageQuota.user_id == user_id)) is None
        assert db.scalar(select(LearningProgress.id).where(LearningProgress.user_id == user_id)) is None
        assert db.scalar(select(Subscription.id).where(Subscription.user_id == user_id)) is None


def test_google_only_account_must_reauthenticate_before_deletion(user_client):
    user_id = user_client.user_id
    with SessionLocal() as db:
        user = db.get(User, user_id)
        assert user is not None
        user.password_hash = None
        db.commit()

    response = user_client.request(
        "DELETE",
        "/api/v1/users/me",
        json={"password": "", "confirm": "DELETE"},
    )
    assert response.status_code == 422, response.text
    assert response.json()["error"]["code"] == "password_required"


def test_csrf_rejects_authenticated_mutation_when_csrf_cookie_is_missing(user_client):
    # The access cookie alone must never make a browser mutation CSRF-exempt.
    user_client.cookies.delete("lg_csrf")
    response = user_client.post("/api/v1/users/me/onboarding/restart")
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "csrf_failed"



def test_refresh_requires_csrf_for_authenticated_user(user_client):
    user_client.cookies.delete("lg_csrf")
    response = user_client.post("/api/v1/auth/refresh")
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "csrf_failed"


def test_refresh_rotates_session_tokens_when_csrf_is_valid(user_client):
    previous_access = user_client.cookies.get("lg_access")
    previous_refresh = user_client.cookies.get("lg_refresh")

    response = user_client.post("/api/v1/auth/refresh")

    assert response.status_code == 200, response.text
    assert user_client.cookies.get("lg_access") != previous_access
    assert user_client.cookies.get("lg_refresh") != previous_refresh
    assert user_client.get("/api/v1/auth/me").status_code == 200


def test_resend_verification_requires_csrf_for_authenticated_user(user_client):
    user_client.cookies.delete("lg_csrf")
    response = user_client.post("/api/v1/auth/resend-verification")
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "csrf_failed"


def test_untrusted_forwarded_ip_headers_cannot_bypass_rate_limits(monkeypatch):
    monkeypatch.setattr(settings, "trust_proxy_headers", True)
    monkeypatch.setattr(settings, "trusted_proxy_ips", "")
    request = Request(
        {
            "type": "http",
            "headers": [
                (b"x-real-ip", b"198.51.100.20"),
                (b"cf-connecting-ip", b"203.0.113.30"),
            ],
            "client": ("192.0.2.10", 12345),
        }
    )
    assert client_ip(request) == "192.0.2.10"


def test_forwarded_ip_is_trusted_only_from_allowlisted_proxy(monkeypatch):
    monkeypatch.setattr(settings, "trust_proxy_headers", True)
    monkeypatch.setattr(settings, "trusted_proxy_ips", "192.0.2.10/32")
    monkeypatch.setattr(settings, "trusted_proxy_client_ip_header", "x-real-ip")
    request = Request(
        {
            "type": "http",
            "headers": [(b"x-real-ip", b"198.51.100.20")],
            "client": ("192.0.2.10", 12345),
        }
    )
    assert client_ip(request) == "198.51.100.20"
