"""Authentication and authorisation tests."""
from __future__ import annotations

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
