"""Legal document acceptance records (Terms of Service and Privacy Policy)."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, new_uuid, utcnow


class LegalAcceptance(Base, TimestampMixin):
    """One row per user, document and published version.

    ``accepted_at`` is stored in UTC. The unique constraint keeps the record
    idempotent: accepting the same version twice updates nothing.
    """

    __tablename__ = "legal_acceptances"
    __table_args__ = (
        UniqueConstraint("user_id", "document", "version", name="uq_legal_acceptance"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # "terms" or "privacy".
    document: Mapped[str] = mapped_column(String(20), nullable=False)
    version: Mapped[str] = mapped_column(String(20), nullable=False)
    accepted_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    # Where the acceptance happened: "registration" or "settings".
    source: Mapped[str] = mapped_column(String(20), nullable=False, default="registration")
