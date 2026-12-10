"""Administrator dashboard, audit and settings schemas."""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class UserStatsBlock(BaseModel):
    total: int
    new_last_7_days: int
    active_last_7_days: int
    verified: int
    admins: int


class ScanStatsBlock(BaseModel):
    total: int
    last_7_days: int
    average_risk_score: float
    verdict_distribution: dict[str, int] = Field(default_factory=dict)


class FeedbackStatsBlock(BaseModel):
    total: int
    unresolved: int
    by_status: dict[str, int] = Field(default_factory=dict)
    by_category: dict[str, int] = Field(default_factory=dict)


class QuizStatsBlock(BaseModel):
    sessions_completed: int
    participation_users: int
    average_score: float
    questions_answered: int
    overall_accuracy: float


class ContentStatsBlock(BaseModel):
    articles: int
    published_articles: int
    questions: int
    published_questions: int
    pending_questions: int
    threats: int
    tips: int


class PremiumStatsBlock(BaseModel):
    premium_enabled: bool
    active_subscriptions: int
    pending_payments: int
    verified_payments: int
    revenue_naira: int


class TopDomain(BaseModel):
    domain: str
    scans: int


class FeatureUsage(BaseModel):
    feature: str
    count: int


class AdminOverviewOut(BaseModel):
    users: UserStatsBlock
    scans: ScanStatsBlock
    feedback: FeedbackStatsBlock
    quizzes: QuizStatsBlock
    content: ContentStatsBlock
    premium: PremiumStatsBlock
    top_domains: list[TopDomain] = Field(default_factory=list)
    popular_topics: list[FeatureUsage] = Field(default_factory=list)
    feature_usage: list[FeatureUsage] = Field(default_factory=list)
    generated_at: datetime


class AdminUserUpdate(BaseModel):
    is_active: bool | None = None
    role: str | None = Field(default=None, pattern="^(user|admin)$")
    is_email_verified: bool | None = None


class AuditLogOut(BaseModel):
    id: str
    actor_email: str | None = None
    action: str
    entity_type: str | None = None
    entity_id: str | None = None
    meta: dict = Field(default_factory=dict)
    created_at: datetime


class SystemSettingOut(BaseModel):
    key: str
    value: str
    updated_at: datetime


class SystemSettingUpdate(BaseModel):
    value: str = Field(min_length=0, max_length=5000)


class PublicConfigOut(BaseModel):
    app_name: str
    environment: str
    password_min_length: int = 10
    premium_enabled: bool
    trial_days: int
    ai_assistant_enabled: bool = False
    screenshot_available: bool = False
    whatsapp_number: str
    whatsapp_link: str
    support_message_template: str
    opay_account_number: str | None = None
    opay_account_name: str | None = None
    plans: list[dict] = Field(default_factory=list)
    ai_enabled: bool
    threat_intel_providers: list[str] = Field(default_factory=list)
    version: str
