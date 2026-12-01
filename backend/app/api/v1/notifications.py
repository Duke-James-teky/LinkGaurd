"""Notification endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Query

from app.core.deps import CurrentUser, DbSession
from app.schemas.common import MessageResponse
from app.schemas.notification import NotificationListOut
from app.schemas.user import NotificationPreferencesOut, NotificationPreferencesUpdate
from app.services import notification_service, user_service

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("", response_model=NotificationListOut)
def list_notifications(
    db: DbSession,
    user: CurrentUser,
    page: int = Query(1, ge=1, le=200),
    page_size: int = Query(20, ge=1, le=100),
    unread_only: bool = Query(default=False),
) -> dict:
    items, total, unread = notification_service.list_notifications(
        db, user.id, page=page, page_size=page_size, unread_only=unread_only
    )
    return {
        "items": items,
        "unread_count": unread,
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/preferences", response_model=NotificationPreferencesOut)
def preferences(db: DbSession, user: CurrentUser) -> dict:
    return user_service.preferences_payload(db, user.id)


@router.patch("/preferences", response_model=NotificationPreferencesOut)
def update_preferences(
    payload: NotificationPreferencesUpdate, db: DbSession, user: CurrentUser
) -> dict:
    return user_service.update_preferences(db, user.id, payload.model_dump(exclude_unset=True))


@router.post("/read-all", response_model=MessageResponse)
def read_all(db: DbSession, user: CurrentUser) -> dict:
    count = notification_service.mark_all_read(db, user.id)
    return {"message": f"{count} notification(s) marked as read."}


@router.delete("", response_model=MessageResponse)
def clear_read(db: DbSession, user: CurrentUser) -> dict:
    count = notification_service.clear_read(db, user.id)
    return {"message": f"{count} notification(s) removed."}


@router.post("/{notification_id}/read", response_model=MessageResponse)
def mark_read(notification_id: str, db: DbSession, user: CurrentUser) -> dict:
    notification_service.mark_read(db, user.id, notification_id)
    return {"message": "Notification marked as read."}


@router.delete("/{notification_id}", response_model=MessageResponse)
def delete(notification_id: str, db: DbSession, user: CurrentUser) -> dict:
    removed = notification_service.delete_notification(db, user.id, notification_id)
    if not removed:
        from app.core.errors import NotFoundError

        raise NotFoundError("That notification could not be found.")
    return {"message": "Notification deleted."}
