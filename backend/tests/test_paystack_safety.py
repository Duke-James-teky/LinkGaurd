"""Paystack checkout safety and provider-managed settlement."""
from __future__ import annotations

import uuid

from app.db.base import utcnow
from app.db.session import SessionLocal
from app.models.subscription import Payment


def test_paystack_checkout_is_closed_before_launch(user_client):
    response = user_client.post(
        "/api/v1/subscriptions/checkout/initialize",
        json={"plan": "monthly"},
    )
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "premium_not_launched"


def test_paystack_payment_cannot_be_manually_approved_or_rejected(admin_client):
    with SessionLocal() as db:
        payment = Payment(
            user_id=admin_client.user_id,
            plan="monthly",
            amount_kobo=200_000,
            currency="NGN",
            reference=f"lg-test-{uuid.uuid4().hex}",
            provider="paystack",
            status="pending",
            provider_status="pending",
            submitted_at=utcnow(),
        )
        db.add(payment)
        db.commit()
        db.refresh(payment)
        payment_id = payment.id

    approved = admin_client.post(
        f"/api/v1/admin/payments/{payment_id}/approve",
        json={"note": "Attempted manual approval"},
    )
    assert approved.status_code == 409
    assert approved.json()["error"]["code"] == "provider_managed_payment"

    rejected = admin_client.post(
        f"/api/v1/admin/payments/{payment_id}/reject",
        json={"reason": "Attempted manual rejection"},
    )
    assert rejected.status_code == 409
    assert rejected.json()["error"]["code"] == "provider_managed_payment"


def test_legacy_manual_payment_request_is_disabled_for_paystack_provider(user_client, monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "premium_enabled", True)
    monkeypatch.setattr(settings, "payment_provider", "paystack")
    response = user_client.post(
        "/api/v1/subscriptions/payments",
        json={
            "plan": "monthly",
            "reference": "LEGACY-REF-1001",
            "payer_name": "Test User",
        },
    )
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "manual_payments_disabled"

def test_paystack_timestamped_webhook_signature_is_verified(monkeypatch):
    import hashlib
    import hmac

    from app.core.config import settings
    from app.services import paystack_service

    timestamp = 1_800_000_000
    body = b'{"event":"charge.success","data":{"reference":"lg-reference-1234"}}'
    secret = "whsec_test_secret"
    digest = hmac.new(
        secret.encode("utf-8"),
        str(timestamp).encode("ascii") + b"." + body,
        hashlib.sha512,
    ).hexdigest()
    signature = f"t={timestamp},v1=whk_test-key:{digest}"

    monkeypatch.setattr(settings, "paystack_webhook_secret", secret)
    monkeypatch.setattr(paystack_service.time, "time", lambda: timestamp)

    assert paystack_service.verify_webhook_signature(body, signature) is True
    assert paystack_service.verify_webhook_signature(body + b" ", signature) is False


def test_paystack_timestamped_webhook_rejects_stale_signature(monkeypatch):
    import hashlib
    import hmac

    from app.core.config import settings
    from app.services import paystack_service

    timestamp = 1_800_000_000
    body = b'{"event":"charge.success","data":{}}'
    secret = "whsec_test_secret"
    digest = hmac.new(
        secret.encode("utf-8"),
        str(timestamp).encode("ascii") + b"." + body,
        hashlib.sha512,
    ).hexdigest()
    signature = f"t={timestamp},v1=whk_test-key:{digest}"

    monkeypatch.setattr(settings, "paystack_webhook_secret", secret)
    monkeypatch.setattr(paystack_service.time, "time", lambda: timestamp + 301)

    assert paystack_service.verify_webhook_signature(body, signature) is False


def test_paystack_legacy_webhook_signature_is_supported(monkeypatch):
    import hashlib
    import hmac

    from app.core.config import settings
    from app.services import paystack_service

    body = b'{"event":"charge.success","data":{}}'
    secret = "sk_test_linkguard_secret"
    digest = hmac.new(secret.encode("utf-8"), body, hashlib.sha512).hexdigest()

    monkeypatch.setattr(settings, "paystack_webhook_secret", "")
    monkeypatch.setattr(settings, "paystack_secret_key", secret)

    assert paystack_service.verify_webhook_signature(body, digest) is True
    assert paystack_service.verify_webhook_signature(body, digest + "00") is False


def test_paystack_verification_reference_rejects_path_characters():
    import pytest
    from pydantic import ValidationError

    from app.schemas.subscription import PaymentVerifyRequest

    assert PaymentVerifyRequest.model_validate({"reference": "lg-good-1234"}).reference == "lg-good-1234"
    with pytest.raises(ValidationError):
        PaymentVerifyRequest.model_validate({"reference": "../bad-reference"})
