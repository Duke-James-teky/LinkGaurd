"""Paystack checkout and browser-return verification integration tests."""
from __future__ import annotations

import uuid

import pytest
from sqlalchemy import select

from app.core.config import settings
from app.db.base import utcnow
from app.db.session import SessionLocal
from app.models.subscription import Payment, Subscription
from app.services import paystack_payment_service


def _create_pending_payment(user_client, *, amount_kobo: int = 200_000) -> tuple[str, str]:
    reference = f"lg-api-test-{uuid.uuid4().hex}"
    with SessionLocal() as db:
        payment = Payment(
            user_id=user_client.user_id,
            plan="monthly",
            amount_kobo=amount_kobo,
            currency="NGN",
            reference=reference,
            provider="paystack",
            status="pending",
            provider_status="pending",
            submitted_at=utcnow(),
            payer_name="Test Member",
        )
        db.add(payment)
        db.commit()
        db.refresh(payment)
        return payment.id, reference


def test_checkout_initialization_persists_payment_and_returns_hosted_session(
    user_client, monkeypatch
):
    monkeypatch.setattr(settings, "premium_enabled", True)
    monkeypatch.setattr(settings, "payment_provider", "paystack")
    monkeypatch.setattr(paystack_payment_service.paystack_service, "is_configured", lambda: True)
    captured = {}

    def fake_initialize_transaction(**kwargs):
        captured.update(kwargs)
        return {
            "authorization_url": "https://checkout.paystack.com/test-session",
            "access_code": "test-session",
            "reference": kwargs["reference"],
        }

    monkeypatch.setattr(
        paystack_payment_service.paystack_service,
        "initialize_transaction",
        fake_initialize_transaction,
    )

    response = user_client.post(
        "/api/v1/subscriptions/checkout/initialize",
        json={"plan": "monthly"},
    )

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["authorization_url"] == "https://checkout.paystack.com/test-session"
    assert body["access_code"] == "test-session"
    assert body["amount_kobo"] == 200_000
    assert body["amount_naira"] == 2_000
    assert body["currency"] == "NGN"
    assert body["status"] == "pending"
    assert body["reference"].startswith("lg-")
    assert captured["email"] == user_client.user_email
    assert captured["amount_kobo"] == 200_000
    assert captured["metadata"]["user_id"] == user_client.user_id
    assert captured["metadata"]["plan_code"] == "monthly"

    with SessionLocal() as db:
        payment = db.scalar(select(Payment).where(Payment.id == body["payment_id"]))
        assert payment is not None
        assert payment.user_id == user_client.user_id
        assert payment.reference == body["reference"]
        assert payment.provider == "paystack"
        assert payment.status == "pending"
        assert payment.authorization_url == body["authorization_url"]


def test_verified_checkout_return_activates_premium_once(user_client, monkeypatch):
    payment_id, reference = _create_pending_payment(user_client)
    provider_calls = []

    def fake_verify_transaction(value):
        provider_calls.append(value)
        return {
            "id": 987654321,
            "status": "success",
            "reference": reference,
            "amount": 200_000,
            "currency": "NGN",
            "customer": {"email": user_client.user_email},
            "gateway_response": "Successful",
        }

    monkeypatch.setattr(
        paystack_payment_service.paystack_service,
        "verify_transaction",
        fake_verify_transaction,
    )

    response = user_client.post(
        "/api/v1/subscriptions/payments/verify",
        json={"reference": reference},
    )

    assert response.status_code == 200, response.text
    assert response.json()["id"] == payment_id
    assert response.json()["status"] == "activated"
    assert provider_calls == [reference]

    with SessionLocal() as db:
        payment = db.get(Payment, payment_id)
        assert payment is not None
        assert payment.provider_transaction_id == "987654321"
        assert payment.status == "activated"
        subscription = db.scalar(
            select(Subscription).where(Subscription.user_id == user_client.user_id)
        )
        assert subscription is not None
        assert subscription.status == "active"
        assert subscription.plan == "monthly"

    # A repeated browser return must not call Paystack or activate twice.
    repeated = user_client.post(
        "/api/v1/subscriptions/payments/verify",
        json={"reference": reference},
    )
    assert repeated.status_code == 200
    assert repeated.json()["status"] == "activated"
    assert provider_calls == [reference]


@pytest.mark.parametrize(
    ("field", "invalid_value"),
    [
        ("amount", 199_999),
        ("currency", "USD"),
        ("customer_email", "different@example.com"),
    ],
)
def test_success_response_with_mismatched_payment_details_never_activates_premium(
    user_client, monkeypatch, field, invalid_value
):
    payment_id, reference = _create_pending_payment(user_client)
    provider_data = {
        "id": 123456789,
        "status": "success",
        "reference": reference,
        "amount": 200_000,
        "currency": "NGN",
        "customer": {"email": user_client.user_email},
    }
    if field == "customer_email":
        provider_data["customer"]["email"] = invalid_value
    else:
        provider_data[field] = invalid_value

    monkeypatch.setattr(
        paystack_payment_service.paystack_service,
        "verify_transaction",
        lambda _reference: provider_data,
    )

    response = user_client.post(
        "/api/v1/subscriptions/payments/verify",
        json={"reference": reference},
    )

    assert response.status_code == 200, response.text
    assert response.json()["id"] == payment_id
    assert response.json()["status"] == "verification_failed"
    subscription = user_client.get("/api/v1/subscriptions/me")
    assert subscription.status_code == 200
    assert subscription.json()["is_premium"] is False


def test_user_cannot_verify_another_accounts_paystack_reference(user_client, register_user, monkeypatch):
    from app.main import app
    from tests.conftest import CSRFClient

    _, reference = _create_pending_payment(user_client)
    provider_calls = []
    monkeypatch.setattr(
        paystack_payment_service.paystack_service,
        "verify_transaction",
        lambda value: provider_calls.append(value),
    )

    with CSRFClient(app) as other_client:
        register_user(other_client, email=f"other-{uuid.uuid4().hex[:8]}@linkguard.app")
        response = other_client.post(
            "/api/v1/subscriptions/payments/verify",
            json={"reference": reference},
        )

    assert response.status_code == 404
    assert provider_calls == []
