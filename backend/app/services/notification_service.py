"""In-app notification creation and retrieval."""
from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.base import utcnow
from app.models.notification import Notification, NotificationPreference


def get_preferences(db: Session, user_id: str) -> NotificationPreference:
    prefs = db.scalar(select(NotificationPreference).where(NotificationPreference.user_id == user_id))
    if prefs is None:
        prefs = NotificationPreference(user_id=user_id)
        db.add(prefs)
        db.flush()
    return prefs


def notify(
    db: Session,
    user_id: str,
    *,
    notification_type: str,
    title: str,
    body: str,
    link: str | None = None,
    severity: str = "info",
    respect_preferences: bool = True,
) -> Notification | None:
    if respect_preferences:
        prefs = get_preferences(db, user_id)
        if not prefs.allows(notification_type):
            return None
    notification = Notification(
        user_id=user_id,
        type=notification_type,
        title=title[:200],
        body=body[:2000],
        link=link,
        severity=severity,
    )
    db.add(notification)
    return notification


def notify_admins(
    db: Session,
    *,
    notification_type: str,
    title: str,
    body: str,
    link: str | None = None,
    severity: str = "info",
) -> int:
    from app.models.user import User

    admin_ids = list(
        db.execute(select(User.id).where(User.role == "admin", User.is_active.is_(True))).scalars()
    )
    count = 0
    for admin_id in admin_ids:
        if notify(
            db,
            admin_id,
            notification_type=notification_type,
            title=title,
            body=body,
            link=link,
            severity=severity,
            respect_preferences=False,
        ):
            count += 1
    return count


def list_notifications(
    db: Session, user_id: str, *, page: int = 1, page_size: int = 20, unread_only: bool = False
) -> tuple[list[Notification], int, int]:
    conditions = [Notification.user_id == user_id]
    if unread_only:
        conditions.append(Notification.is_read.is_(False))
    total = db.scalar(select(func.count(Notification.id)).where(*conditions)) or 0
    unread = db.scalar(
        select(func.count(Notification.id)).where(
            Notification.user_id == user_id, Notification.is_read.is_(False)
        )
    ) or 0
    stmt = (
        select(Notification)
        .where(*conditions)
        .order_by(Notification.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return list(db.execute(stmt).scalars()), total, unread


def unread_count(db: Session, user_id: str) -> int:
    return db.scalar(
        select(func.count(Notification.id)).where(
            Notification.user_id == user_id, Notification.is_read.is_(False)
        )
    ) or 0


def mark_read(db: Session, user_id: str, notification_id: str) -> Notification | None:
    notification = db.scalar(
        select(Notification).where(
            Notification.id == notification_id, Notification.user_id == user_id
        )
    )
    if notification and not notification.is_read:
        notification.is_read = True
        notification.read_at = utcnow()
        db.commit()
    return notification


def mark_all_read(db: Session, user_id: str) -> int:
    notifications = list(
        db.execute(
            select(Notification).where(
                Notification.user_id == user_id, Notification.is_read.is_(False)
            )
        ).scalars()
    )
    now = utcnow()
    for notification in notifications:
        notification.is_read = True
        notification.read_at = now
    db.commit()
    return len(notifications)


def delete_notification(db: Session, user_id: str, notification_id: str) -> bool:
    notification = db.scalar(
        select(Notification).where(
            Notification.id == notification_id, Notification.user_id == user_id
        )
    )
    if not notification:
        return False
    db.delete(notification)
    db.commit()
    return True


def clear_read(db: Session, user_id: str) -> int:
    notifications = list(
        db.execute(
            select(Notification).where(
                Notification.user_id == user_id, Notification.is_read.is_(True)
            )
        ).scalars()
    )
    for notification in notifications:
        db.delete(notification)
    db.commit()
    return len(notifications)
