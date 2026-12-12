"""Assistant chat schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4000)


class AssistantChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    history: list[ChatTurn] = Field(default_factory=list, max_length=20)
    scan_id: str | None = Field(default=None, max_length=36)
    # An image the user already uploaded. It is owned and re-checked server-side.
    image_id: str | None = Field(default=None, max_length=36)


class AssistantImageGenerateRequest(BaseModel):
    prompt: str = Field(min_length=3, max_length=3000)


class AssistantImageQuotaOut(BaseModel):
    used: int
    limit: int
    remaining: int
    resets_at: datetime
    rule: str


class AssistantImageOut(BaseModel):
    id: str
    width: int
    height: int
    uploaded_at: datetime
    expires_at: datetime
    image_url: str
    quota: AssistantImageQuotaOut
    prompt: str | None = None
    model: str | None = None


class ScanFindingOut(BaseModel):
    severity: str | None = None
    title: str | None = None
    recommendation: str | None = None


class ScanContextOut(BaseModel):
    domain: str | None = None
    risk_score: int | None = None
    risk_band: str | None = None
    verdict: str | None = None
    verdict_label: str | None = None
    summary: str | None = None
    status: str | None = None
    findings: list[ScanFindingOut] = Field(default_factory=list)
    checks_performed: list[str] = Field(default_factory=list)
    unavailable_checks: list[str] = Field(default_factory=list)
    tls_issuer: str | None = None
    domain_age_days: int | None = None
    redirect_count: int | None = None


class AssistantAction(BaseModel):
    label: str
    path: str


class RelatedLesson(BaseModel):
    title: str
    slug: str
    category: str


class AssistantSource(BaseModel):
    """A clickable source returned by provider grounding. Never invented here."""

    index: int
    title: str
    url: str
    domain: str | None = None


class AssistantReplyOut(BaseModel):
    reply: str
    ai_generated: bool = True
    mode: Literal["ai"]
    provider: str
    model: str | None = None
    scan: ScanContextOut | None = None
    actions: list[AssistantAction] = Field(default_factory=list)
    related_lessons: list[RelatedLesson] = Field(default_factory=list)
    # Empty when the provider did not ground the answer in a live search.
    sources: list[AssistantSource] = Field(default_factory=list)
    research_used: bool = False
    # Titles of the LinkGuard or security reference sections used for this reply.
    knowledge_topics: list[str] = Field(default_factory=list)


class AssistantStatusOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    enabled: bool
    available: bool
    provider: str
    model: str | None = None
    max_input_chars: int
    daily_limit: int
    access_level: str
    suggestions: list[str] = Field(default_factory=list)
    provider_allowed: bool = False
    research_enabled: bool = False
    research_note: str = ""
    notice: str = ""
    image_quota: AssistantImageQuotaOut | None = None
    image_generation_enabled: bool = False
    vision_enabled: bool = False
    voice_enabled: bool = False
    voice_note: str = ""
