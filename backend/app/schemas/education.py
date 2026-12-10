"""Education, daily tip and Threat Watch schemas."""
from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class EducationCategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    slug: str
    name: str
    description: str
    icon: str
    article_count: int = 0


class ArticleSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    slug: str
    title: str
    summary: str
    difficulty: str
    reading_minutes: int
    category_slug: str
    category_name: str
    is_read: bool = False
    has_video: bool = False


class LessonVideoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    channel: str
    youtube_id: str
    description: str = ""
    topic: str = ""
    duration_label: str | None = None
    watch_url: str
    embed_url: str


class ArticleDetailOut(ArticleSummaryOut):
    content: str
    warning_signs: list = Field(default_factory=list)
    prevention_tips: list = Field(default_factory=list)
    key_takeaways: list = Field(default_factory=list)
    examples: list = Field(default_factory=list)
    published_at: datetime | None = None
    related: list[ArticleSummaryOut] = Field(default_factory=list)
    videos: list[LessonVideoOut] = Field(default_factory=list)


class PathLessonOut(BaseModel):
    slug: str
    title: str
    summary: str
    difficulty: str
    reading_minutes: int
    category_name: str
    is_read: bool = False
    has_video: bool = False


class LearningPathOut(BaseModel):
    slug: str
    title: str
    description: str
    level: str
    icon: str
    objectives: list[str] = Field(default_factory=list)
    lesson_count: int
    completed_count: int
    percent: int
    next_lesson: PathLessonOut | None = None
    lessons: list[PathLessonOut] = Field(default_factory=list)


class ArticleUpsertRequest(BaseModel):
    category_slug: str
    title: str = Field(min_length=4, max_length=200)
    summary: str = Field(min_length=10, max_length=500)
    content: str = Field(min_length=50)
    difficulty: str = Field(default="beginner", pattern="^(beginner|intermediate|advanced)$")
    reading_minutes: int = Field(default=5, ge=1, le=60)
    warning_signs: list[str] = Field(default_factory=list)
    prevention_tips: list[str] = Field(default_factory=list)
    key_takeaways: list[str] = Field(default_factory=list)
    examples: list[str] = Field(default_factory=list)
    is_published: bool = True
    slug: str | None = None

    @field_validator("slug")
    @classmethod
    def _slug(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip().lower()
        if not cleaned.replace("-", "").isalnum():
            raise ValueError("Slug may only contain letters, numbers and hyphens.")
        return cleaned


class CategoryCreateRequest(BaseModel):
    slug: str = Field(min_length=2, max_length=80, pattern="^[a-z0-9-]+$")
    name: str = Field(min_length=2, max_length=120)
    description: str = Field(default="", max_length=500)
    icon: str = Field(default="shield", max_length=40)
    order_index: int = 0


class TipOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    text: str
    category: str
    source: str
    publish_date: date
    saved: bool = False


class TipCreateRequest(BaseModel):
    text: str = Field(min_length=10, max_length=500)
    category: str = Field(default="general", max_length=60)
    source: str = Field(default="LinkGuard", max_length=120)
    publish_date: date | None = None


class TipStateRequest(BaseModel):
    saved: bool | None = None
    dismissed: bool | None = None


class ThreatOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    category: str
    summary: str
    content: str
    severity: str
    source_name: str
    source_url: str | None = None
    precautions: list = Field(default_factory=list)
    is_verified: bool
    published_at: datetime | None = None


class ThreatUpsertRequest(BaseModel):
    title: str = Field(min_length=4, max_length=220)
    category: str = Field(min_length=2, max_length=60)
    summary: str = Field(min_length=10, max_length=1000)
    content: str = Field(default="", max_length=8000)
    severity: str = Field(default="medium", pattern="^(low|medium|high|critical)$")
    source_name: str = Field(min_length=2, max_length=160)
    source_url: str | None = Field(default=None, max_length=500)
    precautions: list[str] = Field(default_factory=list)
    is_published: bool = True
    is_verified: bool = True

    @field_validator("source_url")
    @classmethod
    def _url(cls, value: str | None) -> str | None:
        if value and not value.startswith(("https://", "http://")):
            raise ValueError("Source URL must start with http:// or https://")
        return value
