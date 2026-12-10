"""Subscription plans, entitlement checks and the (gated) premium trial."""
from __future__ import annotations

from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.base import utcnow
from app.models.subscription import Payment, Subscription
from app.services.entitlement_service import access_payload, trial_window_started

PLANS: list[dict] = [
    {
        "code": "monthly",
        "name": "Monthly Premium",
        "duration_label": "1 month",
        "months": 1,
        "price_naira": 2_000,
        "amount_kobo": 200_000,
        "description": "Full LinkGuard protection, billed monthly.",
        "features": [
            "Unlimited saved scans",
            "Integrated AI security explanations",
            "Deeper website inspection",
            "Advanced threat intelligence",
            "Downloadable PDF reports",
            "Full redirect-chain analysis",
        ],
        "popular": False,
    },
    {
        "code": "six_month",
        "name": "Six-Month Premium",
        "duration_label": "6 months",
        "months": 6,
        "price_naira": 10_000,
        "amount_kobo": 1_000_000,
        "description": "Prepaid six-month plan with a lower monthly cost.",
        "features": [
            "Everything in Monthly",
            "Batch URL scanning",
            "Extended scan history",
            "Advanced QR analysis",
            "Personalised security recommendations",
        ],
        "popular": True,
    },
    {
        "code": "annual",
        "name": "Annual Premium",
        "duration_label": "1 year",
        "months": 12,
        "price_naira": 20_000,
        "amount_kobo": 2_000_000,
        "description": "Best value: a full year of premium protection.",
        "features": [
            "Everything in Six-Month",
            "Advanced quiz analytics",
            "Personalised learning paths",
            "Advanced security-awareness assessments",
            "Priority support",
        ],
        "popular": False,
    },
]

PLAN_MAP = {plan["code"]: plan for plan in PLANS}


def plan_by_code(code: str) -> dict | None:
    return PLAN_MAP.get(code)


def public_plans() -> list[dict]:
    return PLANS


def get_subscription(db: Session, user_id: str) -> Subscription:
    subscription = db.scalar(select(Subscription).where(Subscription.user_id == user_id))
    if subscription is None:
        subscription = Subscription(user_id=user_id, plan="free", status="free", trial_used=False)
        db.add(subscription)
        db.commit()
        db.refresh(subscription)
    return subscription


def is_premium(subscription: Subscription) -> bool:
    """True only for a verified, paid plan. The trial is a separate access level."""
    if subscription.status not in ("active", "premium"):
        return False
    end = subscription.current_period_end
    return bool(end and end > utcnow())


def state_payload(db: Session, user_id: str) -> dict:
    subscription = get_subscription(db, user_id)
    access = access_payload(db, user_id)
    return {
        "plan": subscription.plan,
        "status": subscription.status,
        "premium_enabled": settings.premium_enabled,
        "trial_used": subscription.trial_used,
        "trial_started_at": subscription.trial_started_at,
        "trial_ends_at": subscription.trial_ends_at,
        "trial_days": settings.trial_length_days,
        "current_period_start": subscription.current_period_start,
        "current_period_end": subscription.current_period_end,
        "days_remaining": access["days_remaining"],
        "is_premium": is_premium(subscription),
        "access_level": access["access_level"],
        "has_full_access": access["has_full_access"],
        "is_trial": access["is_trial"],
        "limits": access["limits"],
    }


def maybe_start_trial(db: Session, user_id: str) -> Subscription:
    """Grant the one-time full-access trial. Never granted twice."""
    subscription = trial_window_started(db, user_id)
    db.commit()
    db.refresh(subscription)
    return subscription


def activate(
    db: Session,
    user_id: str,
    plan_code: str,
    *,
    actor_id: str | None = None,
    commit: bool = True,
) -> Subscription:
    """Activate a plan; callers handling a payment can include this in their transaction."""
    plan = plan_by_code(plan_code)
    if not plan:
        raise ValueError("Unknown plan")
    subscription = get_subscription(db, user_id)
    now = utcnow()
    base = (
        subscription.current_period_end
        if subscription.current_period_end and subscription.current_period_end > now
        else now
    )
    new_end = base + timedelta(days=30 * plan["months"])
    subscription.plan = plan_code
    subscription.status = "active"
    subscription.current_period_start = now
    subscription.current_period_end = new_end
    subscription.trial_used = True
    subscription.activated_by = actor_id
    subscription.cancelled_at = None
    if commit:
        db.commit()
        db.refresh(subscription)
    else:
        db.flush()
    return subscription


def payment_summary(db: Session, user_id: str) -> dict:
    pending = db.scalar(
        select(Payment.id)
        .where(
            Payment.user_id == user_id,
            Payment.status.in_(["pending", "initializing", "awaiting_verification"]),
        )
        .limit(1)
    )
    return {"has_pending_payment": pending is not None}
