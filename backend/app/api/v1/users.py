"""User profile, onboarding, preferences and statistics endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Response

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
