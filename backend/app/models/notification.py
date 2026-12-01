"""In-app notifications and per-user notification preferences."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, new_uuid, utcnow


class Notification(Base):
    __tablename__ = "notifications"
    __table_args__ = (Index("ix_notifications_user_read", "user_id", "is_read", "created_at"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    type: Mapped[str] = mapped_column(String(40), default="system", nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    link: Mapped[str | None] = mapped_column(String(300), nullable=True)
    severity: Mapped[str] = mapped_column(String(20), default="info", nullable=False)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    read_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class NotificationPreference(Base, TimestampMixin):
    __tablename__ = "notification_preferences"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    feedback_updates: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    education_updates: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    threat_updates: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    account_security: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    product_announcements: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    system_notifications: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    def allows(self, notification_type: str) -> bool:
        mapping = {
            "feedback": self.feedback_updates,
            "education": self.education_updates,
            "threat": self.threat_updates,
            "security": self.account_security,
            "account": self.account_security,
            "product": self.product_announcements,
            "system": self.system_notifications,
        }
        return mapping.get(notification_type, True)
