"""Brevo phone verification and opt-in SMS account-security alerts."""
from __future__ import annotations

import re


def test_phone_verification_rejects_non_e164_number(user_client):
    response = user_client.post(
        "/api/v1/users/me/phone-verification",
        json={"phone_number": "08012345678"},
    )
    assert response.status_code == 422


def test_verified_phone_can_enable_opt_in_sms_security_alerts(user_client, monkeypatch):
    sent_messages: list[tuple[str, str]] = []

    def fake_send_sms(recipient: str, content: str) -> bool:
        sent_messages.append((recipient, content))
        return True

    monkeypatch.setattr("app.api.v1.users.send_transactional_sms", fake_send_sms)

    requested = user_client.post(
        "/api/v1/users/me/phone-verification",
        json={"phone_number": "+2348012345678"},
    )
    assert requested.status_code == 200, requested.text
    assert requested.json()["expires_in_seconds"] == 600
    assert sent_messages and sent_messages[0][0] == "+2348012345678"

    match = re.search(r"\b([0-9]{6})\b", sent_messages[0][1])
    assert match is not None
    code = match.group(1)

    confirmed = user_client.post(
        "/api/v1/users/me/phone-verification/confirm",
        json={"code": code},
    )
    assert confirmed.status_code == 200, confirmed.text
    assert confirmed.json()["phone_verified"] is True
    assert confirmed.json()["sms_security_alerts"] is False

    profile = user_client.get("/api/v1/users/me")
    assert profile.status_code == 200
    assert profile.json()["profile"]["phone_number"] == "+2348012345678"
    assert profile.json()["profile"]["phone_verified_at"] is not None

    opted_in = user_client.patch(
        "/api/v1/users/me",
        json={"sms_security_alerts": True},
    )
    assert opted_in.status_code == 200, opted_in.text
    assert opted_in.json()["profile"]["sms_security_alerts"] is True


def test_sms_security_alerts_cannot_be_enabled_before_phone_verification(user_client):
    response = user_client.patch(
        "/api/v1/users/me",
        json={"sms_security_alerts": True},
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "phone_not_verified"


def test_phone_verification_code_expires_after_five_failed_attempts(user_client, monkeypatch):
    sent_messages: list[str] = []

    def fake_send_sms(recipient: str, content: str) -> bool:
        sent_messages.append(content)
        return True

    monkeypatch.setattr("app.api.v1.users.send_transactional_sms", fake_send_sms)
    requested = user_client.post(
        "/api/v1/users/me/phone-verification",
        json={"phone_number": "+2348012345678"},
    )
    assert requested.status_code == 200
    code = re.search(r"\b([0-9]{6})\b", sent_messages[0]).group(1)

    for _ in range(5):
        failed = user_client.post(
            "/api/v1/users/me/phone-verification/confirm",
            json={"code": "000000" if code != "000000" else "999999"},
        )
        assert failed.status_code == 422

    expired = user_client.post(
        "/api/v1/users/me/phone-verification/confirm",
        json={"code": code},
    )
    assert expired.status_code == 422
    assert expired.json()["error"]["code"] == "phone_code_expired"
