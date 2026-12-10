"""Education content, daily tips and Threat Watch updates."""
from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, new_uuid, utcnow


class EducationCategory(Base, TimestampMixin):
    __tablename__ = "education_categories"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    slug: Mapped[str] = mapped_column(String(80), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    icon: Mapped[str] = mapped_column(String(40), default="shield", nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    articles: Mapped[list[EducationArticle]] = relationship(back_populates="category")


class EducationArticle(Base, TimestampMixin):
    __tablename__ = "education_articles"
    __table_args__ = (Index("ix_articles_category_published", "category_id", "is_published"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    category_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("education_categories.id", ondelete="RESTRICT"), nullable=False
    )
    slug: Mapped[str] = mapped_column(String(160), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    difficulty: Mapped[str] = mapped_column(String(20), default="beginner", nullable=False)
    reading_minutes: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    warning_signs: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    prevention_tips: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    key_takeaways: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    examples: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    is_published: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_by: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    views: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    category: Mapped[EducationCategory] = relationship(back_populates="articles")
    videos: Mapped[list[LessonVideo]] = relationship(
        back_populates="article",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="LessonVideo.order_index",
    )


class LessonVideo(Base, TimestampMixin):
    """A curated YouTube video embedded in a lesson.

    LinkGuard never downloads or re-hosts the video. Only the public video ID is
    stored; the player loads YouTube's official embed.
    """

    __tablename__ = "lesson_videos"
    __table_args__ = (Index("ix_videos_article_published", "article_id", "is_published"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    article_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("education_articles.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    channel: Mapped[str] = mapped_column(String(120), nullable=False)
    youtube_id: Mapped[str] = mapped_column(String(20), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    topic: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    duration_label: Mapped[str | None] = mapped_column(String(20), nullable=True)
    order_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_published: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    article: Mapped[EducationArticle] = relationship(back_populates="videos")


class SecurityTip(Base, TimestampMixin):
    __tablename__ = "security_tips"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(60), default="general", nullable=False)
    source: Mapped[str] = mapped_column(String(120), default="LinkGuard", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    publish_date: Mapped[date] = mapped_column(Date, default=lambda: utcnow().date(), nullable=False, index=True)
    created_by: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )


class UserTipState(Base):
    __tablename__ = "user_tip_states"
    __table_args__ = (UniqueConstraint("user_id", "tip_id", name="uq_user_tip"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    tip_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("security_tips.id", ondelete="CASCADE"), nullable=False
    )
    saved: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    dismissed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)


class ThreatUpdate(Base, TimestampMixin):
    __tablename__ = "threat_updates"
    __table_args__ = (Index("ix_threats_published", "is_published", "published_at"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    category: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False, default="")
    severity: Mapped[str] = mapped_column(String(20), default="medium", nullable=False)
    source_name: Mapped[str] = mapped_column(String(160), nullable=False)
    source_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    precautions: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    is_published: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    published_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_by: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
