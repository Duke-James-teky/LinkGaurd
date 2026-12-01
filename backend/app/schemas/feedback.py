"""Feedback and support schemas."""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

FEEDBACK_CATEGORIES = {
    "bug_report": "Bug Report",
    "feature_request": "Feature Request",
    "false_positive": "False Positive",
    "false_negative": "False Negative",
    "general_feedback": "General Feedback",
    "account_billing": "Account / Billing",
    "other": "Other",
}


class AttachmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    original_name: str
    content_type: str
    size_bytes: int
    kind: str
    created_at: datetime


class FeedbackMessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    body: str
    author_name: str
    is_staff: bool
    created_at: datetime
    attachments: list[AttachmentOut] = Field(default_factory=list)


class TicketOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    ticket_number: str
    category: str
    category_label: str
    subject: str
    message: str
    status: str
    priority: str
    related_scan_id: str | None = None
    related_url: str | None = None
    related_risk_score: int | None = None
    related_verdict: str | None = None
    reply_count: int
    created_at: datetime
    updated_at: datetime


class TicketDetailOut(TicketOut):
    messages: list[FeedbackMessageOut] = Field(default_factory=list)


class TicketCreateRequest(BaseModel):
    category: str = Field(default="general_feedback", max_length=40)
    subject: str = Field(min_length=4, max_length=200)
    message: str = Field(min_length=10, max_length=4000)
    scan_id: str | None = None
    scan_url: str | None = Field(default=None, max_length=2048)

    @field_validator("category")
    @classmethod
    def _category(cls, value: str) -> str:
        if value not in FEEDBACK_CATEGORIES:
            raise ValueError("Unknown feedback category.")
        return value


class ReplyRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


class AdminTicketUpdate(BaseModel):
    status: str | None = Field(default=None, max_length=30)
    priority: str | None = Field(default=None, max_length=20)
    assigned_to: str | None = None
    archived: bool | None = None

    @field_validator("status")
    @classmethod
    def _status(cls, value: str | None) -> str | None:
        allowed = {"NEW", "IN_REVIEW", "WAITING_FOR_USER", "RESOLVED", "CLOSED"}
        if value and value not in allowed:
            raise ValueError("Invalid ticket status.")
        return value

    @field_validator("priority")
    @classmethod
    def _priority(cls, value: str | None) -> str | None:
        if value and value not in {"low", "normal", "high", "urgent"}:
            raise ValueError("Invalid priority.")
        return value


class AdminReplyRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    status: str | None = None
