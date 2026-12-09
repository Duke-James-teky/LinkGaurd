"""Manual OPay payment workflow with administrator verification."""
from __future__ import annotations

from datetime import datetime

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

PAYMENT_STATUSES = {
    "awaiting_payment", "submitted", "awaiting_verification",
    "verified", "rejected", "activated",
}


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
        "provider": payment.provider or "opay_manual",
        "provider_status": payment.provider_status,
        "provider_transaction_id": payment.provider_transaction_id,
        "status": payment.status,
        "payer_name": payment.payer_name,
        "payer_bank": payment.payer_bank,
        "transaction_details": payment.transaction_details,
        "paid_at": payment.paid_at,
        "submitted_at": payment.submitted_at,
        "verified_at": payment.verified_at,
        "rejection_reason": payment.rejection_reason,
        "admin_note": payment.admin_note,
    }


def create_payment(
    db: Session,
    *,
    user,
    plan_code: str,
    reference: str,
    payer_name: str,
    payer_bank: str | None,
    paid_at: datetime | None,
    transaction_details: str | None,
    request=None,
) -> Payment:
    if not settings.premium_enabled:
        raise ServiceUnavailableError(
            "Premium subscriptions are not open yet. LinkGuard Free remains fully available, "
            "and no payment should be sent at this time.",
            code="premium_not_launched",
        )
    plan = plan_by_code(plan_code)
    if not plan:
        raise ValidationAppError("Choose a valid subscription plan.", code="invalid_plan")

    reference = reference.strip()
    if len(reference) < 4:
        raise ValidationAppError("Enter the OPay transaction reference.", code="invalid_reference")
    existing = db.scalar(select(Payment).where(func.lower(Payment.reference) == reference.lower()))
    if existing:
        raise ConflictError(
            "That payment reference has already been submitted. Contact support if you need help.",
            code="duplicate_reference",
        )

    payment = Payment(
        user_id=user.id,
        plan=plan_code,
        amount_kobo=plan["amount_kobo"],
        currency="NGN",
        reference=reference,
        provider="opay_manual",
        status="awaiting_verification",
        payer_name=payer_name.strip(),
        payer_bank=(payer_bank or "").strip() or None,
        paid_at=paid_at,
        transaction_details=(transaction_details or "").strip() or None,
    )
    db.add(payment)
    notify(
        db,
        user.id,
        notification_type="account",
        title="Payment submitted for verification",
        body=(
            f"We received your payment reference for {plan['name']} (₦{plan['price_naira']:,}). "
            "An administrator will verify the transfer before Premium is activated."
        ),
        link="/premium/pending",
        severity="info",
        respect_preferences=False,
    )
    record_audit(db, action="payment.submitted", actor=user, entity_type="payment", entity_id=payment.id,
                 request=request, meta={"plan": plan_code, "amount_kobo": plan["amount_kobo"]})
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
    verifiers = {}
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


def approve_payment(db: Session, *, admin, payment_id: str, note: str | None, request=None) -> dict:
    payment = db.scalar(select(Payment).where(Payment.id == payment_id).with_for_update())
    if not payment:
        raise NotFoundError("That payment could not be found.")
    if payment.provider == "paystack":
        raise ConflictError(
            "Paystack payments are verified directly with the payment provider and cannot be approved manually.",
            code="provider_managed_payment",
        )
    if payment.status in ("verified", "activated"):
        raise ConflictError("This payment has already been verified.", code="payment_already_verified")
    if payment.status == "rejected":
        raise ConflictError("This payment was rejected. Ask the user to submit a new reference.",
                            code="payment_rejected")
    if payment.status not in ("awaiting_verification", "submitted", "awaiting_payment"):
        raise ValidationAppError("This payment cannot be verified in its current state.", code="invalid_payment_state")
    if not payment.user_id:
        raise ValidationAppError("This payment is not linked to an account.", code="payment_orphaned")

    plan = plan_by_code(payment.plan)
    if not plan:
        raise ValidationAppError("Unknown plan on this payment.", code="invalid_plan")

    payment.status = "activated"
    payment.verified_at = utcnow()
    payment.verified_by = admin.id
    payment.admin_note = note
    payment.rejection_reason = None
    activate(db, payment.user_id, payment.plan, actor_id=admin.id)
    subscription = get_subscription(db, payment.user_id)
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
        action="payment.verified",
        actor=admin,
        entity_type="payment",
        entity_id=payment.id,
        request=request,
        meta={"plan": payment.plan, "amount_kobo": payment.amount_kobo, "user_id": payment.user_id},
    )
    db.commit()
    db.refresh(payment)
    return _payment_payload(payment)


def reject_payment(db: Session, *, admin, payment_id: str, reason: str, request=None) -> dict:
    payment = db.scalar(select(Payment).where(Payment.id == payment_id).with_for_update())
    if not payment:
        raise NotFoundError("That payment could not be found.")
    if payment.provider == "paystack":
        raise ConflictError(
            "Paystack payments are settled only after provider verification and cannot be rejected manually.",
            code="provider_managed_payment",
        )
    if payment.status in ("verified", "activated"):
        raise ConflictError("Verified payments cannot be rejected.", code="payment_already_verified")
    payment.status = "rejected"
    payment.rejection_reason = reason.strip()
    payment.verified_by = admin.id
    payment.verified_at = utcnow()
    if payment.user_id:
        notify(
            db,
            payment.user_id,
            notification_type="account",
            title="Payment could not be verified",
            body=(
                f"We could not verify your payment reference {payment.reference}. "
                f"Reason: {payment.rejection_reason}. Contact support via WhatsApp if you believe this is wrong."
            ),
            link="/premium/pending",
            severity="warning",
            respect_preferences=False,
        )
    record_audit(
        db,
        action="payment.rejected",
        actor=admin,
        entity_type="payment",
        entity_id=payment.id,
        request=request,
        meta={"reason": payment.rejection_reason},
    )
    db.commit()
    db.refresh(payment)
    return _payment_payload(payment)


def pending_count(db: Session) -> int:
    return db.scalar(
        select(func.count(Payment.id)).where(
            Payment.status.in_(["initializing", "pending", "awaiting_verification", "submitted"])
        )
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
