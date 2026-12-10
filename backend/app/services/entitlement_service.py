"""Access levels, the configurable trial window and central feature limits.

One module decides what a user may use, so the plan structure can change
without hunting for hardcoded checks. Limits only restrict users once Premium
checkout is open (``PREMIUM_ENABLED=true``). While it is closed, every signed-in
user keeps preview access to the full feature set.
"""
from __future__ import annotations

from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.base import utcnow
from app.models.subscription import Subscription

ACCESS_PREMIUM = "premium"
ACCESS_TRIAL = "trial"
ACCESS_FREE = "free"

# Central, code-defined limits. Adjust here when the paid plans are finalised.
FEATURE_LIMITS: dict[str, dict[str, int | None]] = {
    ACCESS_PREMIUM: {
        "ai_questions_per_day": 50,
        "saved_scans": None,
        "report_downloads_per_day": None,
        "quiz_attempts_per_day": None,
    },
    ACCESS_TRIAL: {
        "ai_questions_per_day": 20,
        "saved_scans": None,
        "report_downloads_per_day": 10,
        "quiz_attempts_per_day": None,
    },
    ACCESS_FREE: {
        "ai_questions_per_day": settings.free_ai_daily_limit,
        "saved_scans": 50,
        "report_downloads_per_day": 3,
        "quiz_attempts_per_day": 10,
    },
}


def trial_window_started(db: Session, user_id: str) -> Subscription:
    """Give a new account the one-time full-access trial.

    The trial is recorded even while Premium checkout is closed so the access
    level is visible and testable. It is never granted twice.
    """
    subscription = db.scalar(select(Subscription).where(Subscription.user_id == user_id))
    if subscription is None:
        subscription = Subscription(user_id=user_id, plan="free", status="free", trial_used=False)
        db.add(subscription)
        db.flush()
    if subscription.trial_used or subscription.status in ("active", "premium", "trial"):
        return subscription
    now = utcnow()
    subscription.trial_used = True
    subscription.trial_started_at = now
    subscription.trial_ends_at = now + timedelta(days=settings.trial_length_days)
    subscription.status = "trial"
    subscription.plan = "trial"
    db.flush()
    return subscription


def trial_is_active(subscription: Subscription | None) -> bool:
    if subscription is None or subscription.status != "trial":
        return False
    return bool(subscription.trial_ends_at and subscription.trial_ends_at > utcnow())


def paid_plan_is_active(subscription: Subscription | None) -> bool:
    if subscription is None or subscription.status not in ("active", "premium"):
        return False
    return bool(subscription.current_period_end and subscription.current_period_end > utcnow())


def access_level_for(subscription: Subscription | None) -> str:
    if paid_plan_is_active(subscription):
        return ACCESS_PREMIUM
    if trial_is_active(subscription):
        return ACCESS_TRIAL
    return ACCESS_FREE


def limits_for(level: str) -> dict[str, int | None]:
    limits = dict(FEATURE_LIMITS.get(level, FEATURE_LIMITS[ACCESS_FREE]))
    if level == ACCESS_FREE:
        # Read the free AI cap from live settings, not the import-time constant,
        # so the limit can be tuned in one place and in tests.
        limits["ai_questions_per_day"] = settings.free_ai_daily_limit
    return limits


def access_payload(db: Session, user_id: str) -> dict:
    """Authoritative, server-side access description for a user."""
    subscription = db.scalar(select(Subscription).where(Subscription.user_id == user_id))
    level = access_level_for(subscription)
    trial_end = subscription.trial_ends_at if subscription else None
    days_remaining = None
    if level == ACCESS_TRIAL and trial_end:
        remaining = trial_end - utcnow()
        days_remaining = max(0, remaining.days + (1 if remaining.seconds else 0))
    elif level == ACCESS_PREMIUM and subscription and subscription.current_period_end:
        remaining = subscription.current_period_end - utcnow()
        days_remaining = max(0, remaining.days)
    return {
        "access_level": level,
        "has_full_access": level in (ACCESS_PREMIUM, ACCESS_TRIAL),
        "is_trial": level == ACCESS_TRIAL,
        "gating_active": settings.premium_enabled,
        "trial_started_at": subscription.trial_started_at if subscription else None,
        "trial_ends_at": trial_end,
        "trial_days": settings.trial_length_days,
        "days_remaining": days_remaining,
        "limits": limits_for(level),
    }


def effective_ai_daily_limit(db: Session, user_id: str) -> int:
    """Questions per day. Preview mode (no checkout) keeps a generous cap."""
    payload = access_payload(db, user_id)
    if not payload["gating_active"] and payload["access_level"] == ACCESS_FREE:
        return max(int(settings.ai_assistant_rate_limit), 1)
    limits = payload["limits"]
    value = limits.get("ai_questions_per_day")
    return int(value) if value else int(settings.ai_assistant_rate_limit)
