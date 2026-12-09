"""Subscription plans, entitlement checks and the (gated) premium trial."""
from __future__ import annotations

from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.base import utcnow
from app.models.subscription import Payment, Subscription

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
    if subscription.status not in ("active", "premium", "trial"):
        return False
    end = subscription.current_period_end or subscription.trial_ends_at
    return bool(end and end > utcnow())


def state_payload(db: Session, user_id: str) -> dict:
    subscription = get_subscription(db, user_id)
    end = subscription.current_period_end or (
        subscription.trial_ends_at if subscription.status == "trial" else None
    )
    days_remaining = None
    if end and end > utcnow():
        days_remaining = (end - utcnow()).days
    return {
        "plan": subscription.plan,
        "status": subscription.status,
        "premium_enabled": settings.premium_enabled,
        "trial_used": subscription.trial_used,
        "trial_started_at": subscription.trial_started_at,
        "trial_ends_at": subscription.trial_ends_at,
        "current_period_start": subscription.current_period_start,
        "current_period_end": subscription.current_period_end,
        "days_remaining": days_remaining,
        "is_premium": is_premium(subscription),
    }


def maybe_start_trial(db: Session, user_id: str) -> Subscription:
    """Grant the one-time trial only when Premium is actually launched."""
    subscription = get_subscription(db, user_id)
    if (
        not settings.premium_enabled
        or subscription.trial_used
        or subscription.status in ("active", "trial")
        or subscription.plan != "free"
    ):
        return subscription
    now = utcnow()
    subscription.trial_used = True
    subscription.trial_started_at = now
    subscription.trial_ends_at = now + timedelta(days=settings.trial_days)
    subscription.status = "trial"
    subscription.plan = "trial"
    subscription.activated_by = None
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
