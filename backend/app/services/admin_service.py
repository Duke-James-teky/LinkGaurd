"""Administrator statistics, user management, audit and system settings."""
from __future__ import annotations

from datetime import timedelta

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import NotFoundError, ValidationAppError
from app.db.base import utcnow
from app.models.audit import AuditLog, SystemSetting
from app.models.education import (
    EducationArticle,
    EducationCategory,
    SecurityTip,
    ThreatUpdate,
    UserTipState,
)
from app.models.feedback import FeedbackTicket
from app.models.notification import Notification
from app.models.quiz import Question, QuizAttempt, QuizSession
from app.models.scan import QrScan, Scan
from app.models.subscription import Payment, Subscription
from app.models.user import User, UserArticleRead
from app.services.audit_service import record_audit
from app.services.payment_service import pending_count, revenue_naira
from app.services.subscription_service import is_premium

SETTING_KEYS = {
    "support_hours",
    "maintenance_message",
    "scan_public_enabled",
    "premium_notice",
    "threat_watch_notice",
}


def overview(db: Session) -> dict:
    now = utcnow()
    week_ago = now - timedelta(days=7)

    total_users = db.scalar(select(func.count(User.id)).where(User.deleted_at.is_(None))) or 0
    new_users = db.scalar(
        select(func.count(User.id)).where(User.created_at >= week_ago, User.deleted_at.is_(None))
    ) or 0
    verified = db.scalar(
        select(func.count(User.id)).where(User.is_email_verified.is_(True), User.deleted_at.is_(None))
    ) or 0
    admins = db.scalar(select(func.count(User.id)).where(User.role == "admin")) or 0

    active_scan_users = set(
        db.execute(
            select(Scan.user_id).where(Scan.created_at >= week_ago, Scan.user_id.isnot(None)).distinct()
        ).scalars()
    )
    active_quiz_users = set(
        db.execute(select(QuizSession.user_id).where(QuizSession.started_at >= week_ago).distinct()).scalars()
    )
    active_users = len(active_scan_users | active_quiz_users)

    total_scans = db.scalar(select(func.count(Scan.id))) or 0
    scans_week = db.scalar(select(func.count(Scan.id)).where(Scan.created_at >= week_ago)) or 0
    avg_risk = db.scalar(select(func.avg(Scan.risk_score))) or 0
    verdict_rows = db.execute(
        select(Scan.verdict_label, func.count(Scan.id)).group_by(Scan.verdict_label)
    ).all()

    top_domain_rows = db.execute(
        select(Scan.domain, func.count(Scan.id).label("scans"))
        .group_by(Scan.domain)
        .order_by(func.count(Scan.id).desc())
        .limit(5)
    ).all()

    total_feedback = db.scalar(select(func.count(FeedbackTicket.id))) or 0
    unresolved = db.scalar(
        select(func.count(FeedbackTicket.id)).where(
            FeedbackTicket.status.notin_(["RESOLVED", "CLOSED"]), FeedbackTicket.archived.is_(False)
        )
    ) or 0
    feedback_status = dict(
        db.execute(select(FeedbackTicket.status, func.count(FeedbackTicket.id)).group_by(FeedbackTicket.status)).all()
    )
    feedback_category = dict(
        db.execute(
            select(FeedbackTicket.category, func.count(FeedbackTicket.id)).group_by(FeedbackTicket.category)
        ).all()
    )

    completed_quizzes = db.scalar(
        select(func.count(QuizSession.id)).where(QuizSession.status == "completed")
    ) or 0
    quiz_participants = db.scalar(select(func.count(func.distinct(QuizSession.user_id)))) or 0
    avg_score = db.scalar(
        select(func.avg(QuizSession.score)).where(QuizSession.status == "completed")
    ) or 0
    answered = db.scalar(select(func.count(QuizAttempt.id)).where(QuizAttempt.is_correct.isnot(None))) or 0
    correct = db.scalar(select(func.count(QuizAttempt.id)).where(QuizAttempt.is_correct.is_(True))) or 0

    articles = db.scalar(select(func.count(EducationArticle.id))) or 0
    published_articles = db.scalar(
        select(func.count(EducationArticle.id)).where(EducationArticle.is_published.is_(True))
    ) or 0
    questions = db.scalar(select(func.count(Question.id))) or 0
    published_questions = db.scalar(
        select(func.count(Question.id)).where(Question.status == "PUBLISHED")
    ) or 0
    pending_questions = db.scalar(
        select(func.count(Question.id)).where(Question.status == "PENDING_REVIEW")
    ) or 0
    threats = db.scalar(select(func.count(ThreatUpdate.id))) or 0
    tips = db.scalar(select(func.count(SecurityTip.id))) or 0

    active_subs = 0
    for subscription in db.execute(
        select(Subscription).where(Subscription.status.in_(["active", "trial"]))
    ).scalars():
        if is_premium(subscription):
            active_subs += 1
    verified_payments = db.scalar(
        select(func.count(Payment.id)).where(Payment.status.in_(["verified", "activated"]))
    ) or 0

    popular_topics = [
        {"feature": name, "count": int(count)}
        for name, count in db.execute(
            select(EducationCategory.name, func.count(EducationArticle.id))
            .join(EducationArticle, EducationArticle.category_id == EducationCategory.id)
            .group_by(EducationCategory.name)
            .order_by(func.sum(EducationArticle.views).desc())
            .limit(5)
        ).all()
    ]

    qr_scans = db.scalar(select(func.count(QrScan.id))) or 0
    lessons_read = db.scalar(select(func.count(UserArticleRead.id))) or 0
    quizzes_started = db.scalar(select(func.count(QuizSession.id))) or 0
    saved_tips = db.scalar(select(func.count(UserTipState.id)).where(UserTipState.saved.is_(True))) or 0

    feature_usage = [
        {"feature": "URL scans", "count": total_scans},
        {"feature": "QR scans", "count": qr_scans},
        {"feature": "Quizzes started", "count": quizzes_started},
        {"feature": "Lessons completed", "count": lessons_read},
        {"feature": "Support tickets", "count": total_feedback},
        {"feature": "Saved tips", "count": saved_tips},
        {"feature": "Notifications sent", "count": db.scalar(select(func.count(Notification.id))) or 0},
    ]

    return {
        "users": {
            "total": total_users,
            "new_last_7_days": new_users,
            "active_last_7_days": active_users,
            "verified": verified,
            "admins": admins,
        },
        "scans": {
            "total": total_scans,
            "last_7_days": scans_week,
            "average_risk_score": round(float(avg_risk), 1),
            "verdict_distribution": {label: int(count) for label, count in verdict_rows},
        },
        "feedback": {
            "total": total_feedback,
            "unresolved": unresolved,
            "by_status": {key: int(value) for key, value in feedback_status.items()},
            "by_category": {key: int(value) for key, value in feedback_category.items()},
        },
        "quizzes": {
            "sessions_completed": completed_quizzes,
            "participation_users": quiz_participants,
            "average_score": round(float(avg_score), 1),
            "questions_answered": answered,
            "overall_accuracy": round(correct / answered * 100, 1) if answered else 0.0,
        },
        "content": {
            "articles": articles,
            "published_articles": published_articles,
            "questions": questions,
            "published_questions": published_questions,
            "pending_questions": pending_questions,
            "threats": threats,
            "tips": tips,
        },
        "premium": {
            "premium_enabled": settings.premium_enabled,
            "active_subscriptions": active_subs,
            "pending_payments": pending_count(db),
            "verified_payments": verified_payments,
            "revenue_naira": revenue_naira(db),
        },
        "top_domains": [{"domain": domain, "scans": int(count)} for domain, count in top_domain_rows],
        "popular_topics": popular_topics,
        "feature_usage": feature_usage,
        "generated_at": now,
    }


def list_users(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 20,
    search: str | None = None,
    role: str | None = None,
) -> tuple[list[dict], int]:
    conditions = [User.deleted_at.is_(None)]
    if role:
        conditions.append(User.role == role)
    if search:
        needle = f"%{search.strip().lower()}%"
        conditions.append(
            or_(func.lower(User.email).like(needle), func.lower(User.full_name).like(needle))
        )
    total = db.scalar(select(func.count(User.id)).where(*conditions)) or 0
    scan_counts = (
        select(Scan.user_id, func.count(Scan.id).label("scan_count"))
        .group_by(Scan.user_id)
        .subquery()
    )
    rows = db.execute(
        select(User, func.coalesce(scan_counts.c.scan_count, 0), Subscription.plan)
        .outerjoin(scan_counts, scan_counts.c.user_id == User.id)
        .outerjoin(Subscription, Subscription.user_id == User.id)
        .where(*conditions)
        .order_by(User.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return [
        {
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role,
            "is_active": user.is_active,
            "is_email_verified": user.is_email_verified,
            "created_at": user.created_at,
            "last_login_at": user.last_login_at,
            "scan_count": int(scan_count),
            "plan": plan or "free",
        }
        for user, scan_count, plan in rows
    ], total


def update_user(db: Session, *, actor, target_id: str, payload: dict, request=None) -> User:
    target = db.get(User, target_id)
    if not target or target.deleted_at:
        raise NotFoundError("That user could not be found.")
    if target.id == actor.id and payload.get("role") == "user":
        raise ValidationAppError("You cannot remove your own administrator role.", code="self_demotion")
    if target.id == actor.id and payload.get("is_active") is False:
        raise ValidationAppError("You cannot deactivate your own account here.", code="self_deactivation")

    if payload.get("role") == "user" and target.role == "admin":
        remaining = db.scalar(
            select(func.count(User.id)).where(
                User.role == "admin", User.is_active.is_(True), User.id != target.id
            )
        ) or 0
        if remaining == 0:
            raise ValidationAppError("At least one active administrator is required.", code="last_admin")

    for field in ("is_active", "role", "is_email_verified"):
        if payload.get(field) is not None:
            setattr(target, field, payload[field])

    record_audit(
        db,
        action="admin.user_updated",
        actor=actor,
        entity_type="user",
        entity_id=target.id,
        request=request,
        meta={key: value for key, value in payload.items() if value is not None},
    )
    db.commit()
    db.refresh(target)
    return target


def list_audit_logs(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 30,
    action: str | None = None,
    search: str | None = None,
) -> tuple[list[AuditLog], int]:
    conditions = []
    if action:
        conditions.append(AuditLog.action == action)
    if search:
        needle = f"%{search.strip().lower()}%"
        conditions.append(
            or_(func.lower(func.coalesce(AuditLog.actor_email, "")).like(needle),
                func.lower(AuditLog.action).like(needle))
        )
    total = db.scalar(select(func.count(AuditLog.id)).where(*conditions)) or 0
    items = list(
        db.execute(
            select(AuditLog)
            .where(*conditions)
            .order_by(AuditLog.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).scalars()
    )
    return items, total


def list_settings(db: Session) -> list[SystemSetting]:
    return list(db.execute(select(SystemSetting).order_by(SystemSetting.key)).scalars())


def set_setting(db: Session, *, actor, key: str, value: str, request=None) -> SystemSetting:
    if key not in SETTING_KEYS:
        raise ValidationAppError("That setting is not editable.", code="setting_not_allowed")
    setting = db.get(SystemSetting, key)
    if setting is None:
        setting = SystemSetting(key=key, value=value, updated_by=actor.id)
        db.add(setting)
    else:
        setting.value = value
        setting.updated_by = actor.id
    record_audit(db, action="admin.setting_updated", actor=actor, entity_type="setting", entity_id=key,
                 request=request, meta={"key": key})
    db.commit()
    db.refresh(setting)
    return setting
