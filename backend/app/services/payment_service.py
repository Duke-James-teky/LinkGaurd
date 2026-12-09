"""Paystack checkout, server-side verification and idempotent subscription activation."""
from __future__ import annotations

import hashlib
import hmac
import json
import secrets
from urllib.parse import quote

import httpx
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import (
    ConflictError,
    NotFoundError,
    ServiceUnavailableError,
    ValidationAppError,
)
from app.db.base import utcnow
from app.models.subscription import Payment
from app.models.user import User
from app.services.audit_service import record_audit
from app.services.notification_service import notify
from app.services.subscription_service import (
    activate,
    get_subscription,
    is_premium,
    plan_by_code,
)

PENDING_STATUSES = {"awaiting_payment", "awaiting_verification", "submitted"}


async def _paystack_request(method: str, path: str, payload: dict | None = None) -> dict:
    """Call Paystack only from the server; never expose the secret key to the browser."""
    if not settings.paystack_secret_key:
        raise ServiceUnavailableError(
            "Paystack is not configured. Contact the platform administrator.",
            code="payment_provider_not_configured",
        )

    url = f"{settings.paystack_base_url.rstrip('/')}/{path.lstrip('/')}"
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(20.0)) as client:
            response = await client.request(
                method.upper(),
                url,
                headers={
                    "Authorization": f"Bearer {settings.paystack_secret_key}",
                    "Accept": "application/json",
                    "Content-Type": "application/json",
                },
                json=payload if method.upper() != "GET" else None,
            )
            response.raise_for_status()
            envelope = response.json()
    except httpx.HTTPStatusError as exc:
        # Do not log provider response bodies; they can contain customer/payment data.
        from app.core.logging import get_logger

        get_logger(__name__).error("Paystack request failed with HTTP %s.", exc.response.status_code)
        raise ServiceUnavailableError(
            "The payment provider could not complete the request. Please try again.",
            code="payment_provider_error",
        ) from exc
    except (httpx.HTTPError, ValueError) as exc:
        raise ServiceUnavailableError(
            "The payment provider is temporarily unavailable. Please try again.",
            code="payment_provider_unavailable",
        ) from exc

    if not isinstance(envelope, dict) or not envelope.get("status"):
        raise ServiceUnavailableError(
            "The payment provider did not accept the request. Please try again.",
            code="payment_provider_error",
        )
    data = envelope.get("data")
    return data if isinstance(data, dict) else {}


def _stored_checkout_url(payment: Payment) -> str | None:
    try:
        details = json.loads(payment.transaction_details or "{}")
    except (TypeError, ValueError):
        return None
    if not isinstance(details, dict):
        return None
    value = details.get("authorization_url")
    return value if isinstance(value, str) and value.startswith("https://") else None


def _payment_payload(payment: Payment, plan_name: str | None = None) -> dict:
    plan = plan_by_code(payment.plan)
    return {
        "id": payment.id,
        "plan": payment.plan,
        "plan_name": plan_name or (plan["name"] if plan else payment.plan),
        "amount_kobo": payment.amount_kobo,
        "amount_naira": payment.amount_kobo // 100,
        "currency": payment.currency,
        "reference": payment.reference,
        "status": payment.status,
        "payer_name": payment.payer_name,
        "payer_bank": payment.payer_bank,
        "paid_at": payment.paid_at,
        "submitted_at": payment.submitted_at,
        "verified_at": payment.verified_at,
        "rejection_reason": payment.rejection_reason,
        "admin_note": payment.admin_note,
        "authorization_url": _stored_checkout_url(payment),
    }


async def create_payment(
    db: Session,
    *,
    user: User,
    plan_code: str,
    request=None,
) -> Payment:
    """Create a pending payment record and initialize its Paystack checkout."""
    if not settings.premium_enabled:
        raise ServiceUnavailableError(
            "Premium subscriptions are not open yet. LinkGuard Free remains available.",
            code="premium_not_launched",
        )
    plan = plan_by_code(plan_code)
    if not plan:
        raise ValidationAppError("Choose a valid subscription plan.", code="invalid_plan")
    if not settings.paystack_callback_url:
        raise ServiceUnavailableError(
            "The payment callback URL has not been configured.",
            code="payment_provider_not_configured",
        )

    # Reuse an unexpired checkout for the same user and plan to avoid duplicate
    # pending payment rows when the user double-clicks or refreshes checkout.
    existing = db.scalar(
        select(Payment)
        .where(
            Payment.user_id == user.id,
            Payment.plan == plan_code,
            Payment.status == "awaiting_payment",
        )
        .order_by(Payment.submitted_at.desc())
        .limit(1)
    )
    if existing and _stored_checkout_url(existing):
        return existing

    reference = f"LG-{secrets.token_hex(12).upper()}"
    payment = Payment(
        user_id=user.id,
        plan=plan_code,
        amount_kobo=plan["amount_kobo"],
        currency="NGN",
        reference=reference,
        status="awaiting_payment",
        payer_name=user.full_name,
    )
    db.add(payment)
    db.commit()
    db.refresh(payment)

    try:
        data = await _paystack_request(
            "POST",
            "/transaction/initialize",
            {
                "email": user.email,
                "amount": payment.amount_kobo,
                "currency": payment.currency,
                "reference": payment.reference,
                "callback_url": settings.paystack_callback_url,
                "metadata": {
                    "payment_id": payment.id,
                    "user_id": user.id,
                    "plan": plan_code,
                },
            },
        )
        authorization_url = data.get("authorization_url")
        returned_reference = data.get("reference")
        if (
            not isinstance(authorization_url, str)
            or not authorization_url.startswith("https://")
            or returned_reference != payment.reference
        ):
            raise ServiceUnavailableError(
                "The payment provider returned an invalid checkout response.",
                code="payment_provider_invalid_response",
            )
        payment.transaction_details = json.dumps(
            {
                "provider": "paystack",
                "authorization_url": authorization_url,
                "access_code": data.get("access_code"),
            }
        )
        db.commit()
        db.refresh(payment)
    except Exception:
        payment.status = "failed"
        payment.rejection_reason = "Checkout could not be initialized. No payment was confirmed."
        db.commit()
        raise

    record_audit(
        db,
        action="payment.paystack_initialized",
        actor=user,
        entity_type="payment",
        entity_id=payment.id,
        request=request,
        meta={"plan": plan_code, "amount_kobo": payment.amount_kobo},
    )
    db.commit()
    db.refresh(payment)
    return payment


def payment_payload(payment: Payment) -> dict:
    return _payment_payload(payment)


def list_user_payments(db: Session, user_id: str, *, page: int = 1, page_size: int = 10):
    total = db.scalar(select(func.count(Payment.id)).where(Payment.user_id == user_id)) or 0
    items = list(
        db.execute(
            select(Payment)
            .where(Payment.user_id == user_id)
            .order_by(Payment.submitted_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).scalars()
    )
    return [_payment_payload(item) for item in items], total


def get_user_payment(db: Session, user_id: str, payment_id: str) -> Payment:
    payment = db.scalar(select(Payment).where(Payment.id == payment_id, Payment.user_id == user_id))
    if not payment:
        raise NotFoundError("That payment could not be found.")
    return payment


def admin_list_payments(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 20,
    status: str | None = None,
    search: str | None = None,
) -> tuple[list[dict], int]:
    conditions = []
    if status:
        conditions.append(Payment.status == status)
    if search:
        needle = f"%{search.strip().lower()}%"
        conditions.append(
            or_(
                func.lower(Payment.reference).like(needle),
                func.lower(func.coalesce(Payment.payer_name, "")).like(needle),
            )
        )
    total = db.scalar(select(func.count(Payment.id)).where(*conditions)) or 0
    rows = db.execute(
        select(Payment, User)
        .outerjoin(User, User.id == Payment.user_id)
        .where(*conditions)
        .order_by(Payment.submitted_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    verifiers: dict[str, str | None] = {}
    output = []
    for payment, user in rows:
        data = _payment_payload(payment)
        data.update(
            {
                "user_id": payment.user_id,
                "user_email": user.email if user else None,
                "user_name": user.full_name if user else None,
                "verified_by_email": None,
            }
        )
        if payment.verified_by and payment.verified_by not in verifiers:
            verifier = db.get(User, payment.verified_by)
            verifiers[payment.verified_by] = verifier.email if verifier else None
        data["verified_by_email"] = verifiers.get(payment.verified_by)
        output.append(data)
    return output, total


def _mark_failed(db: Session, payment: Payment, reason: str, request=None) -> Payment:
    payment.status = "failed"
    payment.rejection_reason = reason
    payment.verified_at = utcnow()
    user = db.get(User, payment.user_id) if payment.user_id else None
    if user:
        record_audit(
            db,
            action="payment.paystack_verification_failed",
            actor=user,
            entity_type="payment",
            entity_id=payment.id,
            request=request,
            meta={"reason": reason},
        )
        notify(
            db,
            user.id,
            notification_type="account",
            title="Payment was not completed",
            body=f"Paystack could not confirm the payment for {payment.reference}. You can try checkout again.",
            link="/premium",
            severity="warning",
            respect_preferences=False,
        )
    db.commit()
    db.refresh(payment)
    return payment


async def verify_payment_by_reference(db: Session, reference: str, *, request=None) -> Payment:
    """Verify a Paystack transaction and activate the entitlement once."""
    clean_reference = (reference or "").strip()
    if not clean_reference or len(clean_reference) > 120:
        raise ValidationAppError("A valid transaction reference is required.", code="invalid_reference")

    payment = db.scalar(select(Payment).where(Payment.reference == clean_reference))
    if not payment:
        raise NotFoundError("That payment reference could not be found.")
    if payment.status == "activated":
        return payment

    data = await _paystack_request(
        "GET",
        f"/transaction/verify/{quote(clean_reference, safe='')}",
    )

    provider_status = str(data.get("status") or "").lower()
    if provider_status not in {"success"}:
        if provider_status in {"failed", "abandoned"}:
            return _mark_failed(
                db,
                payment,
                "The payment provider reported that the transaction did not complete.",
                request,
            )
        return payment

    user = db.get(User, payment.user_id) if payment.user_id else None
    returned_reference = str(data.get("reference") or "")
    returned_currency = str(data.get("currency") or "").upper()
    try:
        returned_amount = int(data.get("amount"))
    except (TypeError, ValueError):
        returned_amount = -1
    customer = data.get("customer") if isinstance(data.get("customer"), dict) else {}
    returned_email = str(customer.get("email") or "").strip().lower()

    matches = (
        user is not None
        and returned_reference == payment.reference
        and returned_currency == payment.currency.upper()
        and returned_amount == payment.amount_kobo
        and returned_email == user.email.strip().lower()
    )
    if not matches:
        return _mark_failed(
            db,
            payment,
            "The verified transaction details did not match the original checkout.",
            request,
        )

    # Re-lock and re-check after the network request. Webhook and callback
    # verification can arrive concurrently; only one request may activate.
    payment = db.scalar(select(Payment).where(Payment.id == payment.id).with_for_update())
    if payment.status == "activated":
        return payment
    if payment.status not in PENDING_STATUSES:
        return payment

    plan = plan_by_code(payment.plan)
    if not plan:
        return _mark_failed(db, payment, "The payment is linked to an unknown subscription plan.", request)

    subscription = activate(db, payment.user_id, payment.plan, actor_id=None, commit=False)
    payment.status = "activated"
    payment.paid_at = utcnow()
    payment.verified_at = utcnow()
    payment.verified_by = None
    payment.rejection_reason = None
    payment.admin_note = "Automatically verified by Paystack."
    payment.subscription_id = subscription.id

    notify(
        db,
        payment.user_id,
        notification_type="account",
        title="Premium activated",
        body=(
            f"Your {plan['name']} subscription is active. Access runs until "
            f"{subscription.current_period_end:%d %b %Y}."
        ),
        link="/premium",
        severity="success",
        respect_preferences=False,
    )
    record_audit(
        db,
        action="payment.paystack_verified",
        actor=user,
        entity_type="payment",
        entity_id=payment.id,
        request=request,
        meta={"plan": payment.plan, "amount_kobo": payment.amount_kobo, "user_id": payment.user_id},
    )
    db.commit()
    db.refresh(payment)
    return payment


async def verify_user_payment(db: Session, user_id: str, reference: str, *, request=None) -> Payment:
    payment = db.scalar(
        select(Payment).where(Payment.reference == reference, Payment.user_id == user_id)
    )
    if not payment:
        raise NotFoundError("That payment could not be found on your account.")
    return await verify_payment_by_reference(db, reference, request=request)


def verify_webhook_signature(raw_body: bytes, signature: str) -> bool:
    """Validate Paystack's x-paystack-signature HMAC-SHA512 header."""
    if not settings.paystack_secret_key or not signature:
        return False
    expected = hmac.new(
        settings.paystack_secret_key.encode("utf-8"),
        raw_body,
        hashlib.sha512,
    ).hexdigest()
    return hmac.compare_digest(expected, signature)


def pending_count(db: Session) -> int:
    return db.scalar(
        select(func.count(Payment.id)).where(Payment.status.in_(list(PENDING_STATUSES)))
    ) or 0


def revenue_naira(db: Session) -> int:
    total = db.scalar(
        select(func.coalesce(func.sum(Payment.amount_kobo), 0)).where(
            Payment.status.in_(["verified", "activated"])
        )
    ) or 0
    return int(total) // 100


def subscription_summary(db: Session, user_id: str) -> dict:
    subscription = get_subscription(db, user_id)
    return {
        "plan": subscription.plan,
        "status": subscription.status,
        "is_premium": is_premium(subscription),
        "ends_at": subscription.current_period_end,
    }
