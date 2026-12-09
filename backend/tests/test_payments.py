"""Paystack checkout, verification and webhook protection tests."""
from __future__ import annotations

import hashlib
import hmac
import json

from app.core.config import settings
from app.services import payment_service


def _successful_transaction(payment, email: str) -> dict:
    return {
        "status": "success",
        "reference": payment.reference,
        "amount": payment.amount_kobo,
        "currency": "NGN",
        "customer": {"email": email},
    }


def test_premium_is_closed_before_launch(user_client):
    response = user_client.get("/api/v1/subscriptions/plans")
    assert response.status_code == 200
    prices = {plan["code"]: plan["price_naira"] for plan in response.json()}
    assert prices == {"monthly": 2000, "six_month": 10000, "annual": 20000}

    checkout = user_client.get("/api/v1/subscriptions/checkout")
    assert checkout.status_code == 200
    assert checkout.json()["premium_enabled"] is False
    assert checkout.json()["payment_provider"] == "paystack"

    attempt = user_client.post("/api/v1/subscriptions/payments", json={"plan": "monthly"})
    assert attempt.status_code == 503
    assert attempt.json()["error"]["code"] == "premium_not_launched"
    assert user_client.get("/api/v1/subscriptions/me").json()["plan"] == "free"


def test_paystack_checkout_initializes_server_side(user_client, premium_enabled, monkeypatch):
    monkeypatch.setattr(settings, "paystack_secret_key", "sk_test_unit_test_key")
    monkeypatch.setattr(settings, "paystack_callback_url", "http://localhost:5173/app/premium/pending")
    calls = []

    async def fake_request(method, path, payload=None):
        calls.append((method, path, payload))
        return {
            "authorization_url": "https://checkout.paystack.com/test-checkout",
            "access_code": "unit-test-access",
            "reference": payload["reference"],
        }

    monkeypatch.setattr(payment_service, "_paystack_request", fake_request)
    response = user_client.post("/api/v1/subscriptions/payments", json={"plan": "monthly"})
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["status"] == "awaiting_payment"
    assert body["authorization_url"].startswith("https://checkout.paystack.com/")
    assert body["amount_kobo"] == 200000
    assert calls[0][0:2] == ("POST", "/transaction/initialize")
    assert calls[0][2]["amount"] == 200000
    assert "sk_test" not in json.dumps(body)


def test_successful_verification_activates_once(user_client, premium_enabled, monkeypatch):
    monkeypatch.setattr(settings, "paystack_secret_key", "sk_test_unit_test_key")
    monkeypatch.setattr(settings, "paystack_callback_url", "http://localhost:5173/app/premium/pending")

    async def fake_request(method, path, payload=None):
        if method == "POST":
            return {
                "authorization_url": "https://checkout.paystack.com/test-checkout",
                "access_code": "unit-test-access",
                "reference": payload["reference"],
            }
        reference = path.rsplit("/", 1)[-1]
        from app.db.session import SessionLocal
        from app.models.subscription import Payment

        with SessionLocal() as db:
            payment = db.query(Payment).filter_by(reference=reference).one()
            return _successful_transaction(payment, user_client.user_email)

    monkeypatch.setattr(payment_service, "_paystack_request", fake_request)
    created = user_client.post("/api/v1/subscriptions/payments", json={"plan": "monthly"})
    assert created.status_code == 201, created.text
    reference = created.json()["reference"]

    first = user_client.get("/api/v1/subscriptions/payments/verify", params={"reference": reference})
    assert first.status_code == 200, first.text
    assert first.json()["status"] == "activated"

    second = user_client.get("/api/v1/subscriptions/payments/verify", params={"reference": reference})
    assert second.status_code == 200, second.text
    assert second.json()["status"] == "activated"

    subscription = user_client.get("/api/v1/subscriptions/me").json()
    assert subscription["status"] == "active"
    assert subscription["plan"] == "monthly"
    assert subscription["is_premium"] is True


def test_paystack_webhook_signature_uses_raw_body(monkeypatch):
    secret = "sk_test_webhook_unit_test_key"
    monkeypatch.setattr(settings, "paystack_secret_key", secret)
    body = b'{"event":"charge.success","data":{"reference":"LG-TEST"}}'
    signature = hmac.new(secret.encode(), body, hashlib.sha512).hexdigest()
    assert payment_service.verify_webhook_signature(body, signature)
    assert not payment_service.verify_webhook_signature(body, "invalid-signature")


def test_verification_rejects_amount_mismatch(user_client, premium_enabled, monkeypatch):
    monkeypatch.setattr(settings, "paystack_secret_key", "sk_test_unit_test_key")
    monkeypatch.setattr(settings, "paystack_callback_url", "http://localhost:5173/app/premium/pending")

    async def fake_request(method, path, payload=None):
        if method == "POST":
            return {
                "authorization_url": "https://checkout.paystack.com/test-checkout",
                "access_code": "unit-test-access",
                "reference": payload["reference"],
            }
        reference = path.rsplit("/", 1)[-1]
        from app.db.session import SessionLocal
        from app.models.subscription import Payment

        with SessionLocal() as db:
            payment = db.query(Payment).filter_by(reference=reference).one()
            result = _successful_transaction(payment, user_client.user_email)
        result["amount"] -= 1
        return result

    monkeypatch.setattr(payment_service, "_paystack_request", fake_request)
    created = user_client.post("/api/v1/subscriptions/payments", json={"plan": "annual"})
    assert created.status_code == 201, created.text
    verified = user_client.get(
        "/api/v1/subscriptions/payments/verify",
        params={"reference": created.json()["reference"]},
    )
    assert verified.status_code == 200, verified.text
    assert verified.json()["status"] == "failed"
    assert user_client.get("/api/v1/subscriptions/me").json()["is_premium"] is False
