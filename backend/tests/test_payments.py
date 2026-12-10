"""Manual OPay payment workflow and subscription activation."""
from __future__ import annotations

import uuid


def _payload(reference: str | None = None, plan: str = "monthly") -> dict:
    return {
        "plan": plan,
        "reference": reference or f"OPAY-{uuid.uuid4().hex[:10].upper()}",
        "payer_name": "Test Payer",
        "payer_bank": "OPay",
        "transaction_details": "Transfer from wallet",
    }


def test_premium_is_closed_before_launch(user_client):
    response = user_client.get("/api/v1/subscriptions/plans")
    assert response.status_code == 200
    prices = {plan["code"]: plan["price_naira"] for plan in response.json()}
    assert prices == {"monthly": 2000, "six_month": 10000, "annual": 20000}

    checkout = user_client.get("/api/v1/subscriptions/checkout").json()
    assert checkout["premium_enabled"] is False
    assert checkout["account_number"] == ""
    assert checkout["instructions"]

    attempt = user_client.post("/api/v1/subscriptions/payments", json=_payload())
    assert attempt.status_code == 503
    assert attempt.json()["error"]["code"] == "premium_not_launched"

    subscription = user_client.get("/api/v1/subscriptions/me").json()
    assert subscription["plan"] == "trial"
    assert subscription["trial_used"] is True
    assert subscription["is_premium"] is False


def test_payment_submission_and_admin_approval(user_client, admin_client, premium_enabled):
    reference = f"OPAY-{uuid.uuid4().hex[:8].upper()}"
    submitted = user_client.post("/api/v1/subscriptions/payments", json=_payload(reference))
    assert submitted.status_code == 201, submitted.text
    payment = submitted.json()
    assert payment["status"] == "awaiting_verification"
    assert payment["amount_naira"] == 2000

    duplicate = user_client.post("/api/v1/subscriptions/payments", json=_payload(reference))
    assert duplicate.status_code == 409

    pending = admin_client.get("/api/v1/admin/payments", params={"status": "awaiting_verification"})
    assert pending.status_code == 200
    assert any(item["id"] == payment["id"] for item in pending.json()["items"])

    approved = admin_client.post(
        f"/api/v1/admin/payments/{payment['id']}/approve", json={"note": "Confirmed in OPay records"}
    )
    assert approved.status_code == 200, approved.text
    assert approved.json()["status"] == "activated"

    again = admin_client.post(
        f"/api/v1/admin/payments/{payment['id']}/approve", json={"note": "Duplicate"}
    )
    assert again.status_code == 409

    subscription = user_client.get("/api/v1/subscriptions/me").json()
    assert subscription["status"] == "active"
    assert subscription["plan"] == "monthly"
    assert subscription["is_premium"] is True

    notifications = user_client.get("/api/v1/notifications").json()
    assert any("Premium activated" in item["title"] for item in notifications["items"])


def test_payment_rejection_records_reason(user_client, admin_client, premium_enabled):
    payment = user_client.post("/api/v1/subscriptions/payments", json=_payload(plan="annual")).json()
    rejected = admin_client.post(
        f"/api/v1/admin/payments/{payment['id']}/reject",
        json={"reason": "No matching transfer was found in the OPay account records."},
    )
    assert rejected.status_code == 200
    assert rejected.json()["status"] == "rejected"
    assert "No matching transfer" in rejected.json()["rejection_reason"]

    subscription = user_client.get("/api/v1/subscriptions/me").json()
    assert subscription["is_premium"] is False


def test_payment_checks_reference_uniqueness_across_users(user_client, register_user, premium_enabled):
    from app.main import app
    from tests.conftest import CSRFClient

    reference = f"SHARED-{uuid.uuid4().hex[:8]}"
    assert user_client.post("/api/v1/subscriptions/payments", json=_payload(reference)).status_code == 201
    with CSRFClient(app) as other:
        register_user(other, email="second-payer@linkguard.app")
        collision = other.post("/api/v1/subscriptions/payments", json=_payload(reference))
        assert collision.status_code == 409


def test_payment_requires_admin(user_client, premium_enabled):
    payment = user_client.post("/api/v1/subscriptions/payments", json=_payload()).json()
    response = user_client.post(f"/api/v1/admin/payments/{payment['id']}/approve", json={})
    assert response.status_code == 403
