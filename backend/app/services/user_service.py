"""User profile, dashboard statistics and onboarding state."""
from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import NotFoundError
from app.db.base import utcnow
from app.models.quiz import QuizAttempt, QuizSession
from app.models.scan import Scan
from app.models.user import LearningProgress, OnboardingProgress, Profile, User
from app.services.notification_service import get_preferences, unread_count
from app.services.progress_service import get_progress
from app.services.quiz_service import category_accuracy


def profile_payload(user: User) -> dict:
    profile = user.profile
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role,
        "is_email_verified": user.is_email_verified,
        "created_at": user.created_at,
        "last_login_at": user.last_login_at,
        "has_password": bool(user.password_hash),
        "profile": {
            "country": profile.country if profile else None,
            "headline": profile.headline if profile else None,
            "bio": profile.bio if profile else None,
            "security_goal": profile.security_goal if profile else None,
            "timezone": profile.timezone if profile else None,
            "phone_number": profile.phone_number if profile else None,
            "phone_verified_at": profile.phone_verified_at if profile else None,
            "sms_security_alerts": profile.sms_security_alerts if profile else False,
        },
    }


def update_profile(db: Session, user: User, payload: dict) -> dict:
    if payload.get("full_name"):
        user.full_name = payload["full_name"].strip()
    profile = user.profile
    if profile is None:
        profile = Profile(user_id=user.id)
        db.add(profile)
        db.flush()
    for field in ("country", "headline", "bio", "security_goal", "timezone"):
        if field in payload and payload[field] is not None:
            setattr(profile, field, payload[field].strip() if isinstance(payload[field], str) else payload[field])
    if "sms_security_alerts" in payload and payload["sms_security_alerts"] is not None:
        if payload["sms_security_alerts"] and not (profile.phone_number and profile.phone_verified_at):
            from app.core.errors import ValidationAppError

            raise ValidationAppError(
                "Verify a phone number before enabling SMS security alerts.",
                code="phone_not_verified",
            )
        profile.sms_security_alerts = payload["sms_security_alerts"]
    db.commit()
    db.refresh(user)
    return profile_payload(user)


def get_onboarding(db: Session, user_id: str) -> OnboardingProgress:
    progress = db.scalar(
        select(OnboardingProgress).where(OnboardingProgress.user_id == user_id)
    )
    if progress is None:
        progress = OnboardingProgress(user_id=user_id, current_step=0, total_steps=6)
        db.add(progress)
        db.commit()
        db.refresh(progress)
    return progress


def onboarding_payload(progress: OnboardingProgress) -> dict:
    return {
        "current_step": progress.current_step,
        "total_steps": progress.total_steps,
        "completed": progress.completed,
        "skipped": progress.skipped,
    }


def update_onboarding(
    db: Session, user_id: str, *, current_step: int, completed: bool | None, skipped: bool | None
) -> OnboardingProgress:
    progress = get_onboarding(db, user_id)
    progress.current_step = max(0, min(current_step, progress.total_steps))
    if completed is not None:
        progress.completed = completed
        if completed:
            progress.completed_at = utcnow()
            progress.current_step = progress.total_steps
    if skipped is not None:
        progress.skipped = skipped
        if skipped:
            progress.completed = True
            progress.completed_at = utcnow()
    db.commit()
    db.refresh(progress)
    return progress


def restart_onboarding(db: Session, user_id: str) -> OnboardingProgress:
    progress = get_onboarding(db, user_id)
    progress.current_step = 0
    progress.completed = False
    progress.skipped = False
    progress.completed_at = None
    progress.restarted_at = utcnow()
    db.commit()
    db.refresh(progress)
    return progress


def scan_stats(db: Session, user_id: str) -> dict:
    total = db.scalar(select(func.count(Scan.id)).where(Scan.user_id == user_id)) or 0
    average = db.scalar(select(func.avg(Scan.risk_score)).where(Scan.user_id == user_id)) or 0
    dangerous = db.scalar(
        select(func.count(Scan.id)).where(Scan.user_id == user_id, Scan.verdict == "dangerous")
    ) or 0
    safe = db.scalar(
        select(func.count(Scan.id)).where(Scan.user_id == user_id, Scan.risk_score < 20)
    ) or 0
    last = db.scalar(select(func.max(Scan.created_at)).where(Scan.user_id == user_id))
    by_verdict = dict(
        db.execute(
            select(Scan.verdict_label, func.count(Scan.id))
            .where(Scan.user_id == user_id)
            .group_by(Scan.verdict_label)
        ).all()
    )
    return {
        "total_scans": total,
        "average_risk_score": round(float(average), 1),
        "dangerous_scans": dangerous,
        "safe_scans": safe,
        "last_scan_at": last,
        "by_verdict": {key: int(value) for key, value in by_verdict.items()},
    }


def quiz_stats(db: Session, user_id: str) -> dict:
    completed = db.scalar(
        select(func.count(QuizSession.id)).where(
            QuizSession.user_id == user_id, QuizSession.status == "completed"
        )
    ) or 0
    answered = db.scalar(
        select(func.count(QuizAttempt.id))
        .join(QuizSession, QuizSession.id == QuizAttempt.quiz_id)
        .where(QuizSession.user_id == user_id, QuizAttempt.is_correct.isnot(None))
    ) or 0
    correct = db.scalar(
        select(func.count(QuizAttempt.id))
        .join(QuizSession, QuizSession.id == QuizAttempt.quiz_id)
        .where(QuizSession.user_id == user_id, QuizAttempt.is_correct.is_(True))
    ) or 0
    best = db.scalar(
        select(func.max(QuizSession.score)).where(
            QuizSession.user_id == user_id, QuizSession.status == "completed"
        )
    ) or 0
    return {
        "quizzes_completed": completed,
        "questions_answered": answered,
        "accuracy": round(correct / answered * 100, 1) if answered else 0.0,
        "best_score": round(float(best), 1),
    }


def learning_payload(db: Session, user_id: str) -> dict:
    progress: LearningProgress = get_progress(db, user_id)
    db.commit()
    return {
        "articles_read": progress.articles_read,
        "quizzes_completed": progress.quizzes_completed,
        "questions_answered": progress.questions_answered,
        "questions_correct": progress.questions_correct,
        "accuracy": progress.accuracy,
        "time_spent_seconds": progress.time_spent_seconds,
        "streak_days": progress.streak_days,
        "longest_streak": progress.longest_streak,
        "last_activity_date": progress.last_activity_date,
    }


def dashboard_stats(db: Session, user: User) -> dict:
    return {
        "scans": scan_stats(db, user.id),
        "quizzes": quiz_stats(db, user.id),
        "learning": learning_payload(db, user.id),
        "category_accuracy": category_accuracy(db, user.id),
        "unread_notifications": unread_count(db, user.id),
        "member_since": user.created_at,
    }


def preferences_payload(db: Session, user_id: str) -> dict:
    prefs = get_preferences(db, user_id)
    db.commit()
    return {
        "feedback_updates": prefs.feedback_updates,
        "education_updates": prefs.education_updates,
        "threat_updates": prefs.threat_updates,
        "account_security": prefs.account_security,
        "product_announcements": prefs.product_announcements,
        "system_notifications": prefs.system_notifications,
    }


def update_preferences(db: Session, user_id: str, payload: dict) -> dict:
    prefs = get_preferences(db, user_id)
    for field, value in payload.items():
        if value is not None and hasattr(prefs, field):
            setattr(prefs, field, value)
    db.commit()
    return preferences_payload(db, user_id)


def get_user(db: Session, user_id: str) -> User:
    user = db.get(User, user_id)
    if not user or user.deleted_at:
        raise NotFoundError("That user could not be found.")
    return user
