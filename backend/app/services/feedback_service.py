"""Feedback tickets, replies, attachments and admin inbox operations."""
from __future__ import annotations

import secrets

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.errors import ForbiddenError, NotFoundError, ValidationAppError
from app.db.base import utcnow
from app.models.feedback import FeedbackAttachment, FeedbackMessage, FeedbackTicket
from app.models.scan import Scan
from app.schemas.feedback import FEEDBACK_CATEGORIES
from app.services.notification_service import notify, notify_admins
from app.services.storage_service import delete_attachment, delete_ticket_folder

STATUSES = {"NEW", "IN_REVIEW", "WAITING_FOR_USER", "RESOLVED", "CLOSED"}


def _ticket_number(db: Session) -> str:
    for _ in range(10):
        candidate = "LG-" + secrets.token_hex(3).upper()
        if not db.scalar(select(FeedbackTicket.id).where(FeedbackTicket.ticket_number == candidate)):
            return candidate
    return "LG-" + secrets.token_hex(4).upper()


def create_ticket(
    db: Session,
    *,
    user,
    category: str,
    subject: str,
    message: str,
    scan_id: str | None = None,
    scan_url: str | None = None,
) -> FeedbackTicket:
    if category not in FEEDBACK_CATEGORIES:
        raise ValidationAppError("Unknown feedback category.", code="invalid_category")

    related_scan: Scan | None = None
    if scan_id:
        related_scan = db.scalar(select(Scan).where(Scan.id == scan_id, Scan.user_id == user.id))
        if not related_scan:
            raise NotFoundError("The related scan could not be found.")

    ticket = FeedbackTicket(
        ticket_number=_ticket_number(db),
        user_id=user.id,
        category=category,
        subject=subject.strip(),
        message=message.strip(),
        status="NEW",
        priority="high" if category in ("false_positive", "false_negative") else "normal",
        related_scan_id=related_scan.id if related_scan else None,
        related_url=(related_scan.target_url if related_scan else scan_url),
        related_risk_score=related_scan.risk_score if related_scan else None,
        related_verdict=related_scan.verdict_label if related_scan else None,
        scan_timestamp=related_scan.created_at if related_scan else None,
    )
    db.add(ticket)
    db.flush()
    db.add(
        FeedbackMessage(
            ticket_id=ticket.id,
            author_id=user.id,
            author_name=user.full_name,
            body=message.strip(),
            is_staff=False,
        )
    )
    notify_admins(
        db,
        notification_type="feedback",
        title=f"New {FEEDBACK_CATEGORIES[category]} ticket",
        body=f"{user.full_name} submitted {ticket.ticket_number}: {ticket.subject}",
        link=f"/admin/feedback/{ticket.id}",
        severity="warning" if ticket.priority == "high" else "info",
    )
    db.commit()
    db.refresh(ticket)
    return ticket


def get_ticket(db: Session, ticket_id: str, user=None, *, admin: bool = False) -> FeedbackTicket:
    stmt = (
        select(FeedbackTicket)
        .options(selectinload(FeedbackTicket.messages).selectinload(FeedbackMessage.attachments))
        .where(FeedbackTicket.id == ticket_id)
    )
    ticket = db.scalar(stmt)
    if not ticket:
        raise NotFoundError("That support ticket could not be found.")
    if not admin and ticket.user_id != getattr(user, "id", None):
        raise NotFoundError("That support ticket could not be found.")
    return ticket


def list_tickets(
    db: Session, user_id: str, *, page: int = 1, page_size: int = 10
) -> tuple[list[FeedbackTicket], int]:
    total = db.scalar(select(func.count(FeedbackTicket.id)).where(FeedbackTicket.user_id == user_id)) or 0
    items = list(
        db.execute(
            select(FeedbackTicket)
            .where(FeedbackTicket.user_id == user_id)
            .order_by(FeedbackTicket.updated_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).scalars()
    )
    return items, total


def add_user_message(db: Session, ticket: FeedbackTicket, user, body: str) -> FeedbackMessage:
    if ticket.status == "CLOSED":
        raise ValidationAppError(
            "This ticket is closed. Open a new ticket if you still need help.", code="ticket_closed"
        )
    message = FeedbackMessage(
        ticket_id=ticket.id,
        author_id=user.id,
        author_name=user.full_name,
        body=body.strip(),
        is_staff=False,
    )
    db.add(message)
    ticket.reply_count = (ticket.reply_count or 0) + 1
    ticket.status = "IN_REVIEW"
    db.commit()
    db.refresh(message)
    return message


def add_staff_message(db: Session, ticket: FeedbackTicket, admin, body: str, *, status: str | None = None) -> FeedbackMessage:
    if status and status not in STATUSES:
        raise ValidationAppError("Invalid ticket status.", code="invalid_status")
    message = FeedbackMessage(
        ticket_id=ticket.id,
        author_id=admin.id,
        author_name=f"LinkGuard Support ({admin.full_name})",
        body=body.strip(),
        is_staff=True,
    )
    db.add(message)
    ticket.reply_count = (ticket.reply_count or 0) + 1
    ticket.status = status or "WAITING_FOR_USER"
    if ticket.status in ("RESOLVED", "CLOSED"):
        ticket.resolved_at = utcnow()
    if ticket.user_id:
        notify(
            db,
            ticket.user_id,
            notification_type="feedback",
            title=f"Reply on {ticket.ticket_number}",
            body=body[:300],
            link=f"/profile/support/{ticket.id}",
        )
    db.commit()
    db.refresh(message)
    return message


def update_ticket(db: Session, ticket: FeedbackTicket, *, status=None, priority=None, assigned_to=None, archived=None) -> FeedbackTicket:
    if status is not None:
        if status not in STATUSES:
            raise ValidationAppError("Invalid ticket status.", code="invalid_status")
        ticket.status = status
        ticket.resolved_at = utcnow() if status in ("RESOLVED", "CLOSED") else None
    if priority is not None:
        ticket.priority = priority
    if assigned_to is not None:
        ticket.assigned_to = assigned_to or None
    if archived is not None:
        ticket.archived = archived
    if ticket.user_id and status:
        notify(
            db,
            ticket.user_id,
            notification_type="feedback",
            title=f"Ticket {ticket.ticket_number} updated",
            body=f"Your support ticket status is now {status.replace('_', ' ').title()}.",
            link=f"/profile/support/{ticket.id}",
        )
    db.commit()
    db.refresh(ticket)
    return ticket


def add_attachment(
    db: Session,
    *,
    ticket: FeedbackTicket,
    user,
    stored: dict,
    message_id: str | None = None,
) -> FeedbackAttachment:
    if message_id:
        message = db.get(FeedbackMessage, message_id)
        if not message or message.ticket_id != ticket.id or message.author_id != user.id:
            raise NotFoundError("That message could not be found.")
    else:
        # The support UI uploads files separately from replies. Attach an upload
        # to the owner's latest message so it appears in the conversation rather
        # than being stored as an invisible orphan attachment.
        message = db.scalar(
            select(FeedbackMessage)
            .where(
                FeedbackMessage.ticket_id == ticket.id,
                FeedbackMessage.author_id == user.id,
                FeedbackMessage.is_staff.is_(False),
            )
            .order_by(FeedbackMessage.created_at.desc())
            .limit(1)
        )
        if message is None:
            raise ValidationAppError(
                "Send a message before attaching a file.",
                code="attachment_message_required",
            )
        message_id = message.id

    attachment = FeedbackAttachment(
        ticket_id=ticket.id,
        message_id=message_id,
        uploaded_by=user.id,
        original_name=stored["original_name"],
        stored_name=stored["stored_name"],
        storage_provider=stored.get("storage_provider", "local"),
        storage_resource_type=stored.get("storage_resource_type", "image"),
        storage_format=stored.get("storage_format"),
        content_type=stored["content_type"],
        size_bytes=stored["size_bytes"],
        kind=stored["kind"],
    )
    db.add(attachment)
    ticket.updated_at = utcnow()
    db.commit()
    db.refresh(attachment)
    return attachment


def get_attachment_for_user(db: Session, attachment_id: str, user, *, admin: bool = False) -> FeedbackAttachment:
    attachment = db.get(FeedbackAttachment, attachment_id)
    if not attachment:
        raise NotFoundError("That attachment could not be found.")
    ticket = db.get(FeedbackTicket, attachment.ticket_id)
    if not ticket or (not admin and ticket.user_id != user.id):
        raise ForbiddenError("You do not have access to that attachment.")
    return attachment


def admin_list_tickets(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 20,
    status: str | None = None,
    category: str | None = None,
    priority: str | None = None,
    search: str | None = None,
    archived: bool | None = False,
) -> tuple[list[FeedbackTicket], int]:
    conditions = []
    if status:
        conditions.append(FeedbackTicket.status == status)
    if category:
        conditions.append(FeedbackTicket.category == category)
    if priority:
        conditions.append(FeedbackTicket.priority == priority)
    if archived is not None:
        conditions.append(FeedbackTicket.archived.is_(archived))
    if search:
        needle = f"%{search.strip().lower()}%"
        conditions.append(
            or_(
                func.lower(FeedbackTicket.subject).like(needle),
                func.lower(FeedbackTicket.ticket_number).like(needle),
            )
        )
    total = db.scalar(select(func.count(FeedbackTicket.id)).where(*conditions)) or 0
    items = list(
        db.execute(
            select(FeedbackTicket)
            .where(*conditions)
            .order_by(FeedbackTicket.updated_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).scalars()
    )
    return items, total


def ticket_payload(ticket: FeedbackTicket, *, include_messages: bool = False) -> dict:
    data = {
        "id": ticket.id,
        "ticket_number": ticket.ticket_number,
        "category": ticket.category,
        "category_label": FEEDBACK_CATEGORIES.get(ticket.category, ticket.category),
        "subject": ticket.subject,
        "message": ticket.message,
        "status": ticket.status,
        "priority": ticket.priority,
        "related_scan_id": ticket.related_scan_id,
        "related_url": ticket.related_url,
        "related_risk_score": ticket.related_risk_score,
        "related_verdict": ticket.related_verdict,
        "reply_count": ticket.reply_count,
        "created_at": ticket.created_at,
        "updated_at": ticket.updated_at,
    }
    if include_messages:
        data["messages"] = [
            {
                "id": message.id,
                "body": message.body,
                "author_name": message.author_name,
                "is_staff": message.is_staff,
                "created_at": message.created_at,
                "attachments": [
                    {
                        "id": attachment.id,
                        "original_name": attachment.original_name,
                        "content_type": attachment.content_type,
                        "size_bytes": attachment.size_bytes,
                        "kind": attachment.kind,
                        "created_at": attachment.created_at,
                    }
                    for attachment in message.attachments
                ],
            }
            for message in ticket.messages
        ]
    return data


def delete_ticket(db: Session, ticket: FeedbackTicket) -> None:
    attachments = list(db.scalars(select(FeedbackAttachment).where(FeedbackAttachment.ticket_id == ticket.id)))
    for attachment in attachments:
        delete_attachment(attachment)
    delete_ticket_folder(ticket.id)
    db.delete(ticket)
    db.commit()
