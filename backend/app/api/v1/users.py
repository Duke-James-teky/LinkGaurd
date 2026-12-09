"""User profile, onboarding, preferences and statistics endpoints."""
from __future__ import annotations

import asyncio
import hmac
import secrets
from datetime import timedelta

from fastapi import APIRouter, Request, Response
from sqlalchemy import delete, func, select

from app.core.errors import RateLimitError, ServiceUnavailableError, ValidationAppError
from app.core.rate_limit import check_rate_limit, client_ip
from app.core.security import hash_short_code
from app.db.base import new_uuid, utcnow
from app.models.user import PhoneVerificationToken, Profile
from app.services.brevo_service import send_transactional_sms

from app.core.deps import CurrentUser, DbSession
from app.schemas.auth import UserSummary
from app.schemas.common import MessageResponse
from app.schemas.quiz import QuizHistoryItem
from app.schemas.user import (
    AccountDeleteRequest,
    LearningProgressOut,
    NotificationPreferencesOut,
    NotificationPreferencesUpdate,
    OnboardingUpdateRequest,
    PhoneVerificationConfirmRequest,
    PhoneVerificationRequest,
    UserDashboardStats,
    UserOut,
    UserUpdateRequest,
)
from app.services import education_service, quiz_service, user_service
from app.services.auth_service import delete_account
from app.services.notification_service import unread_count

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=UserOut)
def get_me(user: CurrentUser, db: DbSession) -> dict:
    return user_service.profile_payload(user)


@router.patch("/me", response_model=UserOut)
def update_me(payload: UserUpdateRequest, user: CurrentUser, db: DbSession) -> dict:
    return user_service.update_profile(db, user, payload.model_dump(exclude_unset=True))


@router.post("/me/phone-verification")
async def request_phone_verification(
    payload: PhoneVerificationRequest, request: Request, user: CurrentUser, db: DbSession
) -> dict:
    """Send a short-lived OTP to the account owner's E.164 phone number."""
    now = utcnow()
    # Remove expired verification records older than the retention window.
    db.execute(
        delete(PhoneVerificationToken).where(
            PhoneVerificationToken.created_at < now - timedelta(days=30)
        )
    )
    sent_last_hour = db.scalar(
        select(func.count(PhoneVerificationToken.id)).where(
            PhoneVerificationToken.user_id == user.id,
            PhoneVerificationToken.created_at >= now - timedelta(hours=1),
        )
    ) or 0
    sent_to_number_last_hour = db.scalar(
        select(func.count(PhoneVerificationToken.id)).where(
            PhoneVerificationToken.phone_number == payload.phone_number,
            PhoneVerificationToken.created_at >= now - timedelta(hours=1),
        )
    ) or 0
    if sent_last_hour >= 3 or sent_to_number_last_hour >= 3:
        raise RateLimitError("This account or phone number has reached the hourly verification SMS limit.", retry_after=3600)
    check_rate_limit("sms:phone-verification:send:user", user.id, 3, 3600)
    check_rate_limit("sms:phone-verification:send:ip", client_ip(request), 5, 3600)

    # Invalidate all previously issued, unused codes for this account.
    previous = list(
        db.execute(
            select(PhoneVerificationToken).where(
                PhoneVerificationToken.user_id == user.id,
                PhoneVerificationToken.used_at.is_(None),
            )
        ).scalars()
    )
    for item in previous:
        item.used_at = now

    code = f"{secrets.randbelow(1_000_000):06d}"
    token = PhoneVerificationToken(
        id=new_uuid(),
        user_id=user.id,
        phone_number=payload.phone_number,
        token_hash=hash_short_code(code),
        attempts=0,
        expires_at=now + timedelta(minutes=10),
    )
    db.add(token)
    db.commit()

    sent = await asyncio.to_thread(
        send_transactional_sms,
        payload.phone_number,
        f"Your LinkGuard verification code is {code}. It expires in 10 minutes. Do not share this code.",
    )
    if not sent:
        token.used_at = utcnow()
        db.commit()
        raise ServiceUnavailableError(
            "Phone verification SMS could not be sent. Confirm that Brevo SMS is configured and try again.",
            code="sms_delivery_unavailable",
        )

    masked = f"{payload.phone_number[:4]}{'*' * max(0, len(payload.phone_number) - 7)}{payload.phone_number[-3:]}"
    return {
        "message": "A verification code has been sent. It expires in 10 minutes.",
        "phone_number": masked,
        "expires_in_seconds": 600,
    }


@router.post("/me/phone-verification/confirm")
def confirm_phone_verification(
    payload: PhoneVerificationConfirmRequest, user: CurrentUser, db: DbSession
) -> dict:
    check_rate_limit("sms:phone-verification:confirm", user.id, 10, 900)
    now = utcnow()
    token = db.scalar(
        select(PhoneVerificationToken)
        .where(
            PhoneVerificationToken.user_id == user.id,
            PhoneVerificationToken.used_at.is_(None),
        )
        .order_by(PhoneVerificationToken.created_at.desc())
        .limit(1)
        .with_for_update()
    )
    if token is None or token.expires_at <= now or token.attempts >= 5:
        if token is not None and token.used_at is None:
            token.used_at = now
            db.commit()
        raise ValidationAppError(
            "The verification code is invalid or has expired. Request a new code.",
            code="phone_code_expired",
        )

    if not hmac.compare_digest(token.token_hash, hash_short_code(payload.code)):
        token.attempts += 1
        if token.attempts >= 5:
            token.used_at = now
        db.commit()
        raise ValidationAppError(
            "The verification code is incorrect. Check the code and try again.",
            code="phone_code_invalid",
        )

    profile = db.scalar(select(Profile).where(Profile.user_id == user.id))
    if profile is None:
        profile = Profile(user_id=user.id)
        db.add(profile)
        db.flush()

    profile.phone_number = token.phone_number
    profile.phone_verified_at = now
    # SMS security alerts require a separate explicit opt-in after verification.
    profile.sms_security_alerts = False
    token.used_at = now
    db.commit()

    return {
        "message": "Your phone number has been verified.",
        "phone_number": profile.phone_number,
        "phone_verified": True,
        "sms_security_alerts": False,
    }


@router.delete("/me", response_model=MessageResponse)
def delete_me(
    payload: AccountDeleteRequest, response: Response, user: CurrentUser, db: DbSession
) -> dict:
    delete_account(db, user, payload.password)
    from app.core.security import clear_auth_cookies

    clear_auth_cookies(response)
    return {"message": "Your account has been deleted."}


@router.get("/me/stats", response_model=UserDashboardStats)
def stats(user: CurrentUser, db: DbSession) -> dict:
    return user_service.dashboard_stats(db, user)


@router.get("/me/onboarding")
def get_onboarding(user: CurrentUser, db: DbSession) -> dict:
    return user_service.onboarding_payload(user_service.get_onboarding(db, user.id))


@router.patch("/me/onboarding")
def patch_onboarding(payload: OnboardingUpdateRequest, user: CurrentUser, db: DbSession) -> dict:
    progress = user_service.update_onboarding(
        db,
        user.id,
        current_step=payload.current_step,
        completed=payload.completed,
        skipped=payload.skipped,
    )
    return user_service.onboarding_payload(progress)


@router.post("/me/onboarding/restart")
def restart_onboarding(user: CurrentUser, db: DbSession) -> dict:
    return user_service.onboarding_payload(user_service.restart_onboarding(db, user.id))


@router.get("/me/learning", response_model=LearningProgressOut)
def learning(user: CurrentUser, db: DbSession) -> dict:
    return user_service.learning_payload(db, user.id)


@router.get("/me/quiz-history", response_model=list[QuizHistoryItem])
def quiz_history(
    user: CurrentUser, db: DbSession, page: int = 1, page_size: int = 10
) -> list[dict]:
    items, _ = quiz_service.history(db, user.id, page=page, page_size=page_size)
    return items


@router.get("/me/notification-preferences", response_model=NotificationPreferencesOut)
def get_preferences(user: CurrentUser, db: DbSession) -> dict:
    return user_service.preferences_payload(db, user.id)


@router.patch("/me/notification-preferences", response_model=NotificationPreferencesOut)
def update_preferences(
    payload: NotificationPreferencesUpdate, user: CurrentUser, db: DbSession
) -> dict:
    return user_service.update_preferences(db, user.id, payload.model_dump(exclude_unset=True))


@router.get("/me/saved-tips")
def saved_tips(user: CurrentUser, db: DbSession) -> list[dict]:
    return education_service.list_saved_tips(db, user.id)


@router.get("/me/summary")
def summary(user: CurrentUser, db: DbSession) -> dict:
    return {
        "user": UserSummary.model_validate(user),
        "unread_notifications": unread_count(db, user.id),
    }
