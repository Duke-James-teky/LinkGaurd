"""User profile, preferences, onboarding and learning schemas."""
from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    country: str | None = None
    headline: str | None = None
    bio: str | None = None
    security_goal: str | None = None
    timezone: str | None = None
    phone_number: str | None = None
    phone_verified_at: datetime | None = None
    sms_security_alerts: bool = False


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    full_name: str
    role: str
    is_email_verified: bool
    created_at: datetime
    last_login_at: datetime | None = None
    has_password: bool = False
    profile: ProfileOut | None = None


class UserUpdateRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    country: str | None = Field(default=None, max_length=80)
    headline: str | None = Field(default=None, max_length=120)
    bio: str | None = Field(default=None, max_length=1000)
    security_goal: str | None = Field(default=None, max_length=200)
    timezone: str | None = Field(default=None, max_length=64)
    sms_security_alerts: bool | None = None

    @field_validator("full_name")
    @classmethod
    def _clean_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = " ".join(value.split())
        if len(cleaned) < 2:
            raise ValueError("Name is too short.")
        return cleaned


class AccountDeleteRequest(BaseModel):
    # Reauthentication is required; Google-created accounts must set a LinkGuard password first.
    password: str = Field(default="", max_length=128)
    confirm: str = Field(min_length=5, max_length=20)

    @field_validator("confirm")
    @classmethod
    def _confirm(cls, value: str) -> str:
        if value.strip().upper() != "DELETE":
            raise ValueError('Type "DELETE" to confirm account deletion.')
        return value


class OnboardingUpdateRequest(BaseModel):
    current_step: int = Field(ge=0, le=20)
    completed: bool | None = None
    skipped: bool | None = None


class NotificationPreferencesOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    feedback_updates: bool
    education_updates: bool
    threat_updates: bool
    account_security: bool
    product_announcements: bool
    system_notifications: bool


class NotificationPreferencesUpdate(BaseModel):
    feedback_updates: bool | None = None
    education_updates: bool | None = None
    threat_updates: bool | None = None
    account_security: bool | None = None
    product_announcements: bool | None = None
    system_notifications: bool | None = None


class ScanStats(BaseModel):
    total_scans: int
    average_risk_score: float
    dangerous_scans: int
    safe_scans: int
    last_scan_at: datetime | None = None
    by_verdict: dict[str, int] = Field(default_factory=dict)


class QuizStats(BaseModel):
    quizzes_completed: int
    questions_answered: int
    accuracy: float
    best_score: float


class LearningProgressOut(BaseModel):
    articles_read: int
    quizzes_completed: int
    questions_answered: int
    questions_correct: int
    accuracy: float
    time_spent_seconds: int
    streak_days: int
    longest_streak: int
    last_activity_date: date | None = None


class CategoryProgress(BaseModel):
    category: str
    attempted: int
    correct: int
    accuracy: float


class UserDashboardStats(BaseModel):
    scans: ScanStats
    quizzes: QuizStats
    learning: LearningProgressOut
    category_accuracy: list[CategoryProgress] = Field(default_factory=list)
    unread_notifications: int
    member_since: datetime


class AdminUserOut(BaseModel):
    id: str
    email: str
    full_name: str
    role: str
    is_active: bool
    is_email_verified: bool
    created_at: datetime
    last_login_at: datetime | None = None
    scan_count: int = 0
    plan: str = "free"


class PhoneVerificationRequest(BaseModel):
    phone_number: str = Field(min_length=9, max_length=16, pattern=r"^\+[1-9][0-9]{7,14}$")


class PhoneVerificationConfirmRequest(BaseModel):
    code: str = Field(min_length=6, max_length=6, pattern=r"^[0-9]{6}$")
