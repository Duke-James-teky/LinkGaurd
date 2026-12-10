"""External authentication identities linked to a LinkGuard account."""
from __future__ import annotations

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, new_uuid


class AuthIdentity(Base, TimestampMixin):
    """One external sign-in identity (currently Google).

    The provider subject is the stable external identifier and is unique per
    provider, so one identity can never be attached to two LinkGuard accounts.
    A user may hold at most one identity per provider.
    """

    __tablename__ = "auth_identities"
    __table_args__ = (
        UniqueConstraint(
            "provider", "provider_subject", name="uq_auth_identities_provider_subject"
        ),
        UniqueConstraint("user_id", "provider", name="uq_auth_identities_user_provider"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    provider: Mapped[str] = mapped_column(String(20), nullable=False)
    provider_subject: Mapped[str] = mapped_column(String(255), nullable=False)
    # The verified address Google returned. Informational only: the account's
    # sign-in address stays in users.email.
    provider_email: Mapped[str | None] = mapped_column(String(320), nullable=True)
