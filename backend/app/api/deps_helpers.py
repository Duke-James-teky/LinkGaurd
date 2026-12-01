"""Helpers shared by route modules."""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.user import User
from app.services.notification_service import unread_count
from app.services.subscription_service import state_payload
from app.services.user_service import get_onboarding, onboarding_payload


def session_payload(db: Session, user: User) -> dict:
    return {
        "user": user,
        "onboarding": onboarding_payload(get_onboarding(db, user.id)),
        "subscription": state_payload(db, user.id),
        "unread_notifications": unread_count(db, user.id),
    }
