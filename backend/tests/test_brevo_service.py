"""Brevo transactional email provider contract tests."""
from __future__ import annotations

from app.core.config import settings
from app.services import brevo_service


def test_brevo_email_uses_one_supported_body_format(monkeypatch):
    captured = []

    class FakeResponse:
        def raise_for_status(self):
            return None

    class FakeClient:
        def __init__(self, **kwargs):
            self.kwargs = kwargs

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, traceback):
            return False

        def post(self, url, *, headers, json):
            captured.append({"url": url, "headers": headers, "json": json})
            return FakeResponse()

    monkeypatch.setattr(settings, "brevo_api_key", "test-api-key")
    monkeypatch.setattr(settings, "brevo_sender_email", "verified@example.com")
    monkeypatch.setattr(settings, "brevo_sender_name", "LinkGuard")
    monkeypatch.setattr(settings, "brevo_reply_to_email", "")
    monkeypatch.setattr(settings, "brevo_api_url", "https://api.brevo.com/v3/smtp/email")
    monkeypatch.setattr(brevo_service.httpx, "Client", FakeClient)

    sent = brevo_service.send_transactional_email(
        "member@example.com", "Verify your LinkGuard email", "Hi Ada,\nConfirm your account."
    )

    assert sent is True
    request = captured[0]
    assert request["url"] == "https://api.brevo.com/v3/smtp/email"
    assert request["headers"]["api-key"] == "test-api-key"
    payload = request["json"]
    assert payload["to"] == [{"email": "member@example.com"}]
    assert payload["subject"] == "Verify your LinkGuard email"
    assert payload["sender"] == {"name": "LinkGuard", "email": "verified@example.com"}
    body_keys = {"htmlContent", "textContent", "templateId"} & payload.keys()
    assert body_keys == {"htmlContent"}
    assert "Hi Ada" in payload["htmlContent"]
    assert "<br>" in payload["htmlContent"]


def test_brevo_email_requires_api_key_and_verified_sender(monkeypatch):
    monkeypatch.setattr(settings, "brevo_api_key", "")
    monkeypatch.setattr(settings, "brevo_sender_email", "verified@example.com")
    assert brevo_service.send_transactional_email("member@example.com", "Subject", "Body") is False

    monkeypatch.setattr(settings, "brevo_api_key", "test-api-key")
    monkeypatch.setattr(settings, "brevo_sender_email", "")
    assert brevo_service.send_transactional_email("member@example.com", "Subject", "Body") is False

def test_brevo_sms_uses_transactional_endpoint_and_e164_digits(monkeypatch):
    captured = []

    class FakeResponse:
        def raise_for_status(self):
            return None

    class FakeClient:
        def __init__(self, **kwargs):
            self.kwargs = kwargs

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, traceback):
            return False

        def post(self, url, *, headers, json):
            captured.append({"url": url, "headers": headers, "json": json})
            return FakeResponse()

    monkeypatch.setattr(settings, "brevo_api_key", "test-api-key")
    monkeypatch.setattr(settings, "brevo_sms_sender", "LinkGuard")
    monkeypatch.setattr(brevo_service.httpx, "Client", FakeClient)

    sent = brevo_service.send_transactional_sms(
        "+2348012345678", "Your LinkGuard verification code is 123456."
    )

    assert sent is True
    request = captured[0]
    assert request["url"] == "https://api.brevo.com/v3/transactionalSMS/send"
    assert request["headers"]["api-key"] == "test-api-key"
    assert request["json"]["recipient"] == "2348012345678"
    assert request["json"]["sender"] == "LinkGuard"
    assert request["json"]["type"] == "transactional"


def test_brevo_sms_rejects_invalid_phone_and_long_sender(monkeypatch):
    monkeypatch.setattr(settings, "brevo_api_key", "test-api-key")
    monkeypatch.setattr(settings, "brevo_sms_sender", "LinkGuardSecurity")
    assert brevo_service.send_transactional_sms("08012345678", "Test") is False
    assert brevo_service.send_transactional_sms("+2348012345678", "Test") is False
