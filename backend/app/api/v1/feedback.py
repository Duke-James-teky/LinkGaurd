"""Feedback and support endpoints."""
from __future__ import annotations

from fastapi import APIRouter, File, Form, Query, UploadFile, status
from fastapi.responses import FileResponse, RedirectResponse

from app.api.pagination import page_meta
from app.core.config import settings
from app.core.deps import CurrentUser, DbSession
from app.core.errors import ValidationAppError
from app.core.rate_limit import check_rate_limit
from app.schemas.common import Page
from app.schemas.feedback import (
    FEEDBACK_CATEGORIES,
    AttachmentOut,
    FeedbackMessageOut,
    ReplyRequest,
    TicketCreateRequest,
    TicketDetailOut,
    TicketOut,
)
from app.services import feedback_service
from app.services.storage_service import attachment_download_url, attachment_path, save_attachment

router = APIRouter(prefix="/feedback", tags=["Feedback & Support"])


@router.get("/categories")
def categories() -> list[dict]:
    return [{"value": key, "label": label} for key, label in FEEDBACK_CATEGORIES.items()]


@router.get("/attachments/{attachment_id}", response_model=None)
def download_attachment(
    attachment_id: str, db: DbSession, user: CurrentUser
) -> FileResponse | RedirectResponse:
    attachment = feedback_service.get_attachment_for_user(db, attachment_id, user, admin=user.is_admin)
    signed_url = attachment_download_url(attachment)
    if signed_url:
        return RedirectResponse(
            signed_url,
            status_code=302,
            headers={
                "Cache-Control": "no-store",
                "Referrer-Policy": "no-referrer",
                "X-Content-Type-Options": "nosniff",
            },
        )
    path = attachment_path(attachment.stored_name)
    return FileResponse(
        path,
        media_type=attachment.content_type,
        filename=attachment.original_name,
        headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
    )


@router.post("", response_model=TicketDetailOut, status_code=status.HTTP_201_CREATED)
def create_ticket(payload: TicketCreateRequest, db: DbSession, user: CurrentUser) -> dict:
    check_rate_limit("feedback:create", user.id, 10, 3600)
    ticket = feedback_service.create_ticket(
        db,
        user=user,
        category=payload.category,
        subject=payload.subject,
        message=payload.message,
        scan_id=payload.scan_id,
        scan_url=payload.scan_url,
    )
    return feedback_service.ticket_payload(ticket, include_messages=True)


@router.get("", response_model=Page[TicketOut])
def list_tickets(
    db: DbSession,
    user: CurrentUser,
    page: int = Query(1, ge=1, le=200),
    page_size: int = Query(10, ge=1, le=50),
) -> dict:
    items, total = feedback_service.list_tickets(db, user.id, page=page, page_size=page_size)
    return {
        "items": [feedback_service.ticket_payload(item) for item in items],
        "pagination": page_meta(total, page, page_size),
    }


@router.get("/{ticket_id}", response_model=TicketDetailOut)
def get_ticket(ticket_id: str, db: DbSession, user: CurrentUser) -> dict:
    ticket = feedback_service.get_ticket(db, ticket_id, user)
    return feedback_service.ticket_payload(ticket, include_messages=True)


@router.post("/{ticket_id}/messages", response_model=FeedbackMessageOut)
def reply(ticket_id: str, payload: ReplyRequest, db: DbSession, user: CurrentUser) -> dict:
    ticket = feedback_service.get_ticket(db, ticket_id, user)
    message = feedback_service.add_user_message(db, ticket, user, payload.message)
    return {
        "id": message.id,
        "body": message.body,
        "author_name": message.author_name,
        "is_staff": message.is_staff,
        "created_at": message.created_at,
        "attachments": [],
    }


@router.post("/{ticket_id}/attachments", response_model=AttachmentOut, status_code=201)
async def upload_attachment(
    ticket_id: str,
    db: DbSession,
    user: CurrentUser,
    file: UploadFile = File(...),
    message_id: str | None = Form(default=None),
) -> dict:
    ticket = feedback_service.get_ticket(db, ticket_id, user)
    check_rate_limit("feedback:attachment_upload", user.id, 20, 3600)
    data = await file.read(settings.max_upload_bytes + 1)
    await file.close()
    if len(data) > settings.max_upload_bytes:
        limit_mb = max(1, settings.max_upload_bytes // (1024 * 1024))
        raise ValidationAppError(
            f"Attachments must be {limit_mb} MB or smaller.",
            code="file_too_large",
        )
    stored = save_attachment(
        data=data,
        content_type=file.content_type or "",
        original_name=file.filename or "attachment",
        ticket_id=ticket.id,
    )
    return feedback_service.add_attachment(
        db, ticket=ticket, user=user, stored=stored, message_id=message_id
    )
