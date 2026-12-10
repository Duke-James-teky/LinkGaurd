"""Paystack checkout, verification and idempotent webhook settlement."""
from __future__ import annotations

import logging
import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import ConflictError, NotFoundError, ServiceUnavailableError, UnauthorizedError
from app.db.base import utcnow
from app.models.subscription import Payment, PaymentWebhookEvent
from app.models.user import User
from app.services import paystack_service
from app.services.audit_service import record_audit
from app.services.notification_service import notify
from app.services.subscription_service import activate, plan_by_code

logger = logging.getLogger(__name__)


def _payload(payment: Payment) -> dict[str, Any]:
    plan = plan_by_code(payment.plan)
    return {
        "id": payment.id,
        "plan": payment.plan,
        "plan_name": plan["name"] if plan else payment.plan,
        "amount_kobo": payment.amount_kobo,
        "amount_naira": payment.amount_kobo // 100,
        "currency": payment.currency,
        "reference": payment.reference,
        "provider": payment.provider,
        "provider_status": payment.provider_status,
        "provider_transaction_id": payment.provider_transaction_id,
        "status": payment.status,
        "authorization_url": payment.authorization_url,
        "payer_name": payment.payer_name,
        "submitted_at": payment.submitted_at,
        "paid_at": payment.paid_at,
        "verified_at": payment.verified_at,
        "gateway_response": payment.gateway_response,
    }


def initialize_checkout(
    db: Session,
    *,
    user: User,
    plan_code: str,
    request=None,
) -> dict[str, Any]:
    if not settings.premium_enabled:
        raise ServiceUnavailableError(
            "Premium checkout is not open yet. No payment should be made at this time.",
            code="premium_not_launched",
        )
    if settings.payment_provider != "paystack" or not paystack_service.is_configured():
        raise ServiceUnavailableError(
            "Paystack checkout is not configured. Please try again later.",
            code="payment_not_configured",
        )

    plan = plan_by_code(plan_code)
    if not plan:
        raise ConflictError("Choose a valid subscription plan.", code="invalid_plan")

    reference = f"lg-{uuid.uuid4().hex}"
    callback_url = settings.paystack_callback_url.strip() or (
        f"{settings.frontend_url.rstrip('/')}/app/premium/callback"
    )
    payment = Payment(
        user_id=user.id,
        plan=plan_code,
        amount_kobo=plan["amount_kobo"],
        currency="NGN",
        reference=reference,
        provider="paystack",
        status="initializing",
        payer_name=user.full_name,
        submitted_at=utcnow(),
        provider_status="initializing",
    )
    db.add(payment)
    db.flush()

    try:
        checkout = paystack_service.initialize_transaction(
            email=user.email,
            amount_kobo=payment.amount_kobo,
            reference=reference,
            callback_url=callback_url,
            metadata={
                "source": "linkguard",
                "payment_id": payment.id,
                "user_id": user.id,
                "plan_code": plan_code,
                "amount_kobo": payment.amount_kobo,
            },
        )
    except Exception:
        db.rollback()
        raise

    payment.authorization_url = str(checkout["authorization_url"])
    payment.access_code = str(checkout["access_code"])
    payment.status = "pending"
    payment.provider_status = "pending"
    record_audit(
        db,
        action="payment.initialized",
        actor=user,
        entity_type="payment",
        entity_id=payment.id,
        request=request,
        meta={"provider": "paystack", "plan": plan_code, "amount_kobo": payment.amount_kobo},
    )
    db.commit()
    db.refresh(payment)
    result = _payload(payment)
    # The checkout endpoint needs this provider-issued value to complete its
    # response. PaymentOut filters it from ordinary payment history responses.
    result["access_code"] = payment.access_code
    return result


def _find_payment(db: Session, reference: str, *, user_id: str | None = None) -> Payment:
    statement = select(Payment).where(
        Payment.reference == reference,
        Payment.provider == "paystack",
    )
    if user_id is not None:
        statement = statement.where(Payment.user_id == user_id)
    statement = statement.with_for_update()
    payment = db.scalar(statement)
    if payment is None:
        raise NotFoundError("That payment could not be found.")
    return payment


def _settle_from_provider(
    db: Session,
    payment: Payment,
    provider_data: dict[str, Any],
    *,
    actor: User | None = None,
    request=None,
    commit: bool = True,
) -> Payment:
    provider_status = str(provider_data.get("status") or "").lower()
    payment.provider_status = provider_status[:40] or None
    transaction_id = provider_data.get("id")
    payment.provider_transaction_id = str(transaction_id)[:80] if transaction_id is not None else None
    payment.gateway_response = str(provider_data.get("gateway_response") or "")[:1000] or None

    if provider_status != "success":
        if provider_status in {"failed", "abandoned", "reversed"}:
            payment.status = "failed"
            payment.verified_at = utcnow()
        else:
            payment.status = "pending"
        if commit:
            db.commit()
            db.refresh(payment)
        else:
            db.flush()
        return payment

    expected_reference = payment.reference
    actual_reference = str(provider_data.get("reference") or "")
    try:
        actual_amount = int(provider_data.get("amount"))
    except (TypeError, ValueError):
        actual_amount = -1
    currency = str(provider_data.get("currency") or "").upper()
    customer = provider_data.get("customer") or {}
    customer_email = str(customer.get("email") or "").strip().lower()
    linked_user = db.get(User, payment.user_id) if payment.user_id else None

    mismatch = (
        actual_reference != expected_reference
        or actual_amount != payment.amount_kobo
        or currency != "NGN"
        or linked_user is None
        or customer_email != linked_user.email.lower()
    )
    if mismatch:
        payment.status = "verification_failed"
        payment.verified_at = utcnow()
        payment.gateway_response = (
            "Paystack reported a successful transaction, but its reference, amount, currency "
            "or customer identity did not match the LinkGuard checkout."
        )
        logger.error("Payment %s failed settlement reconciliation.", payment.id)
        if commit:
            db.commit()
            db.refresh(payment)
        else:
            db.flush()
        return payment

    if payment.status == "activated":
        return payment

    if not payment.user_id:
        payment.status = "verification_failed"
        payment.gateway_response = "The payment is not attached to an active LinkGuard account."
        if commit:
            db.commit()
            db.refresh(payment)
        else:
            db.flush()
        return payment

    plan = plan_by_code(payment.plan)
    if not plan:
        raise ConflictError("The subscription plan on this payment is invalid.", code="invalid_plan")

    subscription = activate(db, payment.user_id, payment.plan, actor_id=None, commit=False)
    payment.subscription_id = subscription.id
    payment.status = "activated"
    payment.paid_at = utcnow()
    payment.verified_at = utcnow()
    payment.rejection_reason = None

    notify(
        db,
        payment.user_id,
        notification_type="account",
        title="Premium activated",
        body=(
            f"Your {plan['name']} subscription is active. "
            f"Access runs until {subscription.current_period_end:%d %b %Y}."
        ),
        link="/premium",
        severity="success",
        respect_preferences=False,
    )
    record_audit(
        db,
        action="payment.verified",
        actor=actor,
        entity_type="payment",
        entity_id=payment.id,
        request=request,
        meta={
            "provider": "paystack",
            "plan": payment.plan,
            "amount_kobo": payment.amount_kobo,
            "user_id": payment.user_id,
        },
    )
    if commit:
        db.commit()
        db.refresh(payment)
    else:
        db.flush()
    return payment


def verify_user_payment(
    db: Session,
    *,
    user: User,
    reference: str,
    request=None,
) -> dict[str, Any]:
    payment = _find_payment(db, reference, user_id=user.id)
    if payment.status == "activated":
        return _payload(payment)

    provider_data = paystack_service.verify_transaction(reference)
    payment = _settle_from_provider(
        db, payment, provider_data, actor=user, request=request, commit=True
    )
    return _payload(payment)


def process_webhook(db: Session, raw_body: bytes, signature: str | None) -> dict[str, str]:
    if not paystack_service.verify_webhook_signature(raw_body, signature):
        raise UnauthorizedError("The Paystack webhook signature is invalid.", code="invalid_webhook_signature")

    payload = paystack_service.parse_webhook(raw_body)
    event_type = str(payload.get("event") or "").strip()
    data = payload.get("data") or {}
    if not event_type:
        raise ConflictError("The Paystack webhook event type is missing.", code="invalid_webhook")

    reference = str(data.get("reference") or "")[:120] or None
    if event_type == "charge.success" and not reference:
        raise ConflictError("The Paystack success event has no transaction reference.", code="invalid_webhook")
    provider_id = str(data.get("id") or reference or "")[:120]
    if not provider_id:
        raise ConflictError("The Paystack webhook event has no transaction identifier.", code="invalid_webhook")
    event_key = f"{event_type}:{provider_id}"[:160]

    if db.scalar(
        select(PaymentWebhookEvent.id).where(PaymentWebhookEvent.external_event_id == event_key)
    ):
        return {"status": "duplicate", "result": "already_processed"}

    event = PaymentWebhookEvent(
        provider="paystack",
        external_event_id=event_key,
        event_type=event_type[:80],
        reference=reference,
    )
    try:
        with db.begin_nested():
            db.add(event)
            db.flush()
    except IntegrityError:
        return {"status": "duplicate", "result": "already_processed"}

    if event_type != "charge.success" or not reference:
        event.processed_at = utcnow()
        db.commit()
        return {"status": "ignored", "result": "event_not_applicable"}

    payment = db.scalar(
        select(Payment)
        .where(Payment.reference == reference, Payment.provider == "paystack")
        .with_for_update()
    )
    if payment is None:
        event.processed_at = utcnow()
        db.commit()
        logger.warning("Paystack webhook received for an unknown LinkGuard reference.")
        return {"status": "ignored", "result": "unknown_reference"}

    if payment.status == "activated":
        event.processed_at = utcnow()
        db.commit()
        return {"status": "duplicate", "result": "payment_already_activated"}

    # The exact raw webhook body was authenticated with Paystack's signing
    # secret. Reconcile its signed transaction fields against the pending
    # payment record before granting Premium. Avoid an extra provider API
    # roundtrip so the webhook can be acknowledged promptly.
    _settle_from_provider(db, payment, data, commit=False)
    event.processed_at = utcnow()
    db.commit()
    return {"status": "processed", "result": payment.status}


def payment_payload(payment: Payment) -> dict[str, Any]:
    return _payload(payment)
