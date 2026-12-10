"""Google sign-in tests.

Google's own verification library is mocked, so no test contacts Google. The
live check is described in HANDOVER.md.
"""
from __future__ import annotations

import json
import uuid

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.core.config import settings
from app.core.errors import UnauthorizedError
from app.db.session import SessionLocal
from app.main import app
from app.models.identity import AuthIdentity
from app.models.legal import LegalAcceptance
from app.models.user import User
from app.services import google_auth_service as google_auth
from tests.conftest import SAFE_PASSWORD, CSRFClient

CLIENT_ID = "test-client-id.apps.googleusercontent.com"
CREDENTIAL = "mocked-google-id-token-value"


def unique_email(prefix: str = "google") -> str:
    return f"{prefix}-{uuid.uuid4().hex[:10]}@linkguard.app"


def google_identity(sub: str | None = None, email: str | None = None):
    return google_auth.GoogleIdentity(
        subject=sub or f"google-sub-{uuid.uuid4().hex[:12]}",
        email=email or unique_email(),
        email_verified=True,
        full_name="Google User",
    )


def mock_verification(monkeypatch, identity=None):
    value = identity or google_identity()
    monkeypatch.setattr(google_auth, "verify_google_credential", lambda credential: value)
    return value


def post_google(client, *, accept_terms: bool = True, **extra):
    return client.post(
        "/api/v1/auth/google",
        json={"credential": CREDENTIAL, "accept_terms": accept_terms, **extra},
    )


def count_users(email: str) -> int:
    with SessionLocal() as db:
        return db.scalar(select(func.count(User.id)).where(User.email == email)) or 0


def linked_identities(user_id: str) -> int:
    with SessionLocal() as db:
        return (
            db.scalar(
                select(func.count(AuthIdentity.id)).where(AuthIdentity.user_id == user_id)
            )
            or 0
        )


# --- token verification ----------------------------------------------------


def test_valid_token_is_accepted(monkeypatch):
    monkeypatch.setattr(
        google_auth.google_id_token,
        "verify_token",
        lambda credential, request, audience: {
            "aud": CLIENT_ID,
            "iss": "https://accounts.google.com",
            "sub": "google-sub-valid",
            "email": "Valid.User@Example.com",
            "email_verified": True,
            "name": "Valid User",
        },
    )
    identity = google_auth.verify_google_credential(CREDENTIAL)
    assert identity.subject == "google-sub-valid"
    assert identity.email == "valid.user@example.com"
    assert identity.full_name == "Valid User"


def test_expired_token_is_rejected(monkeypatch):
    def expired(credential, request, audience):
        raise ValueError("Token expired, 1700000000")

    monkeypatch.setattr(google_auth.google_id_token, "verify_token", expired)
    with pytest.raises(UnauthorizedError) as exc:
        google_auth.verify_google_credential(CREDENTIAL)
    assert exc.value.code == "google_token_expired"


def test_invalid_signature_or_issuer_is_rejected(monkeypatch):
    for message in ("Invalid signature.", "Wrong issuer.", "Wrong recipient"):
        def invalid(credential, request, audience, _message=message):
            raise ValueError(_message)

        monkeypatch.setattr(google_auth.google_id_token, "verify_token", invalid)
        with pytest.raises(UnauthorizedError) as exc:
            google_auth.verify_google_credential(CREDENTIAL)
        assert exc.value.code == "google_token_invalid", message


def test_wrong_audience_is_rejected_even_if_library_returns_it(monkeypatch):
    monkeypatch.setattr(
        google_auth.google_id_token,
        "verify_token",
        lambda credential, request, audience: {
            "aud": "another-client.apps.googleusercontent.com",
            "iss": "accounts.google.com",
            "sub": "google-sub-1",
            "email": "user@example.com",
            "email_verified": True,
        },
    )
    with pytest.raises(UnauthorizedError) as exc:
        google_auth.verify_google_credential(CREDENTIAL)
    assert exc.value.code == "google_token_invalid"


def test_unverified_email_is_rejected(monkeypatch):
    monkeypatch.setattr(
        google_auth.google_id_token,
        "verify_token",
        lambda credential, request, audience: {
            "aud": CLIENT_ID,
            "iss": "accounts.google.com",
            "sub": "google-sub-1",
            "email": "user@example.com",
            "email_verified": False,
        },
    )
    with pytest.raises(UnauthorizedError) as exc:
        google_auth.verify_google_credential(CREDENTIAL)
    assert exc.value.code == "google_email_unverified"


def test_missing_identity_claims_are_rejected(monkeypatch):
    for claims in (
        {"aud": CLIENT_ID, "iss": "accounts.google.com", "email": "a@b.com", "email_verified": True},
        {"aud": CLIENT_ID, "iss": "accounts.google.com", "sub": "s", "email_verified": True},
    ):
        monkeypatch.setattr(
            google_auth.google_id_token,
            "verify_token",
            lambda credential, request, audience, _claims=claims: dict(_claims),
        )
        with pytest.raises(UnauthorizedError) as exc:
            google_auth.verify_google_credential(CREDENTIAL)
        assert exc.value.code == "google_token_invalid"


def test_certificate_request_uses_httpx_and_caches(monkeypatch):
    calls: list[str] = []

    class FakeResponse:
        status_code = 200

        def json(self):
            return {"test-kid": "certificate"}

    def fake_request(method, url, **kwargs):
        calls.append(f"{method} {url}")
        return FakeResponse()

    monkeypatch.setattr(google_auth.httpx, "request", fake_request)
    monkeypatch.setattr(google_auth, "_certs_cache", None)
    transport = google_auth._GoogleCertRequest()
    first = transport(google_auth.CERTS_URL)
    second = transport(google_auth.CERTS_URL, method="GET")

    assert first.status == 200
    assert second.data == first.data
    assert json.loads(first.data) == {"test-kid": "certificate"}
    assert calls == [f"GET {google_auth.CERTS_URL}"]


def test_token_is_never_written_to_the_log(monkeypatch, caplog):
    def invalid(credential, request, audience):
        raise ValueError(f"Wrong number of segments in token: {credential}")

    monkeypatch.setattr(google_auth.google_id_token, "verify_token", invalid)
    secret_token = "sensitive-token-value-1234567890"
    with caplog.at_level("INFO"), pytest.raises(UnauthorizedError):
        google_auth.verify_google_credential(secret_token)
    assert secret_token not in caplog.text


def test_missing_client_id_is_reported(monkeypatch):
    monkeypatch.setattr(settings, "google_client_id", "")
    with CSRFClient(app) as client:
        response = client.post(
            "/api/v1/auth/google", json={"credential": CREDENTIAL, "accept_terms": True}
        )
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "google_not_configured"


# --- sign-in and registration ---------------------------------------------


def test_new_google_account_is_created_with_session_and_consent(client, monkeypatch):
    identity = mock_verification(monkeypatch)
    response = post_google(client)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["user"]["email"] == identity.email
    assert body["user"]["is_email_verified"] is True
    assert body["user"]["has_password"] is False
    assert body["user"]["role"] == "user"
    assert body["subscription"]["trial_days"] == 7
    assert body["csrf_token"]
    assert "lg_access" in client.cookies
    assert client.get("/api/v1/auth/me").status_code == 200

    with SessionLocal() as db:
        user_id = body["user"]["id"]
        assert linked_identities(user_id) == 1
        acceptances = list(
            db.execute(
                select(LegalAcceptance).where(LegalAcceptance.user_id == user_id)
            ).scalars()
        )
        assert {row.document for row in acceptances} == {"terms", "privacy"}
        assert {row.source for row in acceptances} == {"google"}
        assert all(row.accepted_at is not None for row in acceptances)


def test_new_google_account_requires_consent(client, monkeypatch):
    identity = mock_verification(monkeypatch)
    response = post_google(client, accept_terms=False)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "consent_required"
    assert count_users(identity.email) == 0


def test_existing_email_account_is_not_merged(client, register_user, monkeypatch):
    email = unique_email("has-password")
    register_user(client, email=email)
    client.post("/api/v1/auth/logout")
    identity = mock_verification(monkeypatch, google_identity(email=email))
    response = post_google(client)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "google_link_required"
    assert count_users(identity.email) == 1
    assert client.get("/api/v1/auth/me").status_code == 401


def test_linked_google_identity_signs_in_again(client, monkeypatch):
    identity = mock_verification(monkeypatch)
    first = post_google(client).json()
    client.post("/api/v1/auth/logout")
    second = post_google(client, accept_terms=False)
    assert second.status_code == 200
    assert second.json()["user"]["id"] == first["user"]["id"]
    assert count_users(identity.email) == 1


def test_one_google_identity_cannot_belong_to_two_accounts(monkeypatch):
    subject = f"shared-sub-{uuid.uuid4().hex[:8]}"
    first_email = unique_email("first")
    second_email = unique_email("second")
    mock_verification(monkeypatch, google_identity(sub=subject, email=first_email))
    with CSRFClient(app) as first:
        created = first.post(
            "/api/v1/auth/google", json={"credential": CREDENTIAL, "accept_terms": True}
        )
    assert created.status_code == 200

    mock_verification(monkeypatch, google_identity(sub=subject, email=second_email))
    with CSRFClient(app) as second:
        response = second.post(
            "/api/v1/auth/google", json={"credential": CREDENTIAL, "accept_terms": True}
        )
    assert response.status_code == 200
    assert response.json()["user"]["email"] == first_email
    assert count_users(second_email) == 0


def test_database_rejects_duplicate_identity_rows(client, monkeypatch):
    mock_verification(monkeypatch)
    user_id = post_google(client).json()["user"]["id"]
    with SessionLocal() as db:
        existing = db.scalar(
            select(AuthIdentity).where(AuthIdentity.user_id == user_id)
        )
        db.add(
            AuthIdentity(
                user_id=user_id,
                provider="google",
                provider_subject=existing.provider_subject,
                provider_email=unique_email("duplicate"),
            )
        )
        with pytest.raises(IntegrityError):
            db.commit()


def test_google_sign_in_keeps_role(client, monkeypatch):
    mock_verification(monkeypatch)
    user_id = post_google(client).json()["user"]["id"]
    with SessionLocal() as db:
        user = db.get(User, user_id)
        user.role = "admin"
        db.commit()
    client.post("/api/v1/auth/logout")
    response = post_google(client, accept_terms=False)
    assert response.status_code == 200
    assert response.json()["user"]["role"] == "admin"
    assert client.get("/api/v1/admin/overview").status_code == 200


def test_invalid_token_leaves_user_signed_out(client, monkeypatch):
    def rejected(credential):
        raise UnauthorizedError("We could not verify that Google sign-in.", code="google_token_invalid")

    monkeypatch.setattr(google_auth, "verify_google_credential", rejected)
    response = post_google(client)
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "google_token_invalid"
    assert client.get("/api/v1/auth/me").status_code == 401


def test_google_endpoint_is_csrf_exempt_but_linking_is_not(client, monkeypatch):
    email = unique_email("csrf-check")
    mock_verification(monkeypatch, google_identity(email=email))
    client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": SAFE_PASSWORD,
            "full_name": "CSRF Check",
            "accept_terms": True,
        },
    )
    signin = client.post(
        "/api/v1/auth/google",
        json={"credential": CREDENTIAL, "accept_terms": True},
        headers={"X-CSRF-Token": "deliberately-wrong"},
    )
    # Reaches the handler (409 for the existing email): CSRF exemption works.
    assert signin.status_code == 409

    link = client.post(
        "/api/v1/auth/google/link",
        json={"credential": CREDENTIAL, "password": SAFE_PASSWORD},
        headers={"X-CSRF-Token": "deliberately-wrong"},
    )
    assert link.status_code == 403
    assert link.json()["error"]["code"] == "csrf_failed"


def test_logout_ends_google_session(client, monkeypatch):
    mock_verification(monkeypatch)
    post_google(client)
    assert client.post("/api/v1/auth/logout").status_code == 200
    assert client.get("/api/v1/auth/me").status_code == 401


# --- password interaction --------------------------------------------------


def test_google_only_account_cannot_use_password_login(client, monkeypatch):
    identity = mock_verification(monkeypatch)
    post_google(client)
    client.post("/api/v1/auth/logout")
    response = client.post(
        "/api/v1/auth/login",
        json={"email": identity.email, "password": SAFE_PASSWORD},
    )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "invalid_credentials"


def test_google_only_account_can_set_a_password_and_sign_in(client, monkeypatch):
    identity = mock_verification(monkeypatch)
    post_google(client)
    changed = client.post(
        "/api/v1/auth/change-password",
        json={"current_password": "", "new_password": "GoogleAccountPass7"},
    )
    assert changed.status_code == 200, changed.text
    client.post("/api/v1/auth/logout")
    login = client.post(
        "/api/v1/auth/login",
        json={"email": identity.email, "password": "GoogleAccountPass7"},
    )
    assert login.status_code == 200
    assert login.json()["user"]["has_password"] is True


# --- account linking -------------------------------------------------------


def test_link_google_from_security_settings(user_client, monkeypatch):
    identity = mock_verification(monkeypatch, google_identity(email=unique_email("owner")))
    status = user_client.get("/api/v1/auth/google/status")
    assert status.status_code == 200
    assert status.json() == {
        "configured": True,
        "linked": False,
        "email": None,
        "has_password": True,
        "can_disconnect": False,
    }

    linked = user_client.post(
        "/api/v1/auth/google/link",
        json={"credential": CREDENTIAL, "password": SAFE_PASSWORD},
    )
    assert linked.status_code == 200, linked.text
    assert linked.json()["linked"] is True
    assert linked.json()["email"] == identity.email
    assert linked.json()["can_disconnect"] is True

    user_id = user_client.user_id
    user_client.post("/api/v1/auth/logout")
    signin = post_google(user_client, accept_terms=False)
    assert signin.status_code == 200
    assert signin.json()["user"]["id"] == user_id


def test_link_requires_the_correct_password(user_client, monkeypatch):
    mock_verification(monkeypatch)
    response = user_client.post(
        "/api/v1/auth/google/link",
        json={"credential": CREDENTIAL, "password": "WrongPassword123"},
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "reauth_required"
    assert linked_identities(user_client.user_id) == 0


def test_identity_owned_by_another_account_cannot_be_linked(user_client, monkeypatch):
    identity = google_identity(email=unique_email("taken"))
    mock_verification(monkeypatch, identity)
    with CSRFClient(app) as other:
        created = other.post(
            "/api/v1/auth/google", json={"credential": CREDENTIAL, "accept_terms": True}
        )
    assert created.status_code == 200

    response = user_client.post(
        "/api/v1/auth/google/link",
        json={"credential": CREDENTIAL, "password": SAFE_PASSWORD},
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "google_linked_elsewhere"
    assert linked_identities(user_client.user_id) == 0


def test_unlink_restores_password_only_sign_in(user_client, monkeypatch):
    mock_verification(monkeypatch)
    linked = user_client.post(
        "/api/v1/auth/google/link",
        json={"credential": CREDENTIAL, "password": SAFE_PASSWORD},
    )
    assert linked.status_code == 200

    response = user_client.post(
        "/api/v1/auth/google/unlink", json={"password": SAFE_PASSWORD}
    )
    assert response.status_code == 200, response.text
    assert response.json()["linked"] is False
    assert linked_identities(user_client.user_id) == 0

    user_client.post("/api/v1/auth/logout")
    login = user_client.post(
        "/api/v1/auth/login",
        json={"email": user_client.user_email, "password": SAFE_PASSWORD},
    )
    assert login.status_code == 200


def test_unlink_requires_a_remaining_sign_in_method(client, monkeypatch):
    mock_verification(monkeypatch)
    body = post_google(client).json()
    response = client.post(
        "/api/v1/auth/google/unlink", json={"password": "whatever-password"}
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "password_required"
    assert linked_identities(body["user"]["id"]) == 1
