"""Authentication request/response schemas."""
from __future__ import annotations

import re
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.core.config import settings

COMMON_PASSWORDS = {
    "password", "password1", "password123", "12345678", "123456789", "1234567890",
    "qwerty123", "letmein123", "welcome123", "admin123", "iloveyou", "linkguard",
    "changeme", "p@ssw0rd", "passw0rd", "11111111", "abc12345",
}


def validate_password_strength(value: str) -> str:
    if len(value) < settings.password_min_length:
        raise ValueError(f"Password must be at least {settings.password_min_length} characters.")
    if len(value) > 128:
        raise ValueError("Password must be at most 128 characters.")
    if not re.search(r"[A-Za-z]", value):
        raise ValueError("Password must include at least one letter.")
    if not re.search(r"\d", value):
        raise ValueError("Password must include at least one number.")
    if value.lower() in COMMON_PASSWORDS:
        raise ValueError("This password is too common. Choose a stronger password.")
    if re.search(r"(.)\1{3,}", value):
        raise ValueError("Password must not repeat the same character four times in a row.")
    return value


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=120)
    accept_terms: bool = True

    @field_validator("password")
    @classmethod
    def _password(cls, value: str) -> str:
        return validate_password_strength(value)

    @field_validator("full_name")
    @classmethod
    def _name(cls, value: str) -> str:
        cleaned = " ".join(value.split())
        if len(cleaned) < 2:
            raise ValueError("Please provide your name.")
        return cleaned

    @field_validator("accept_terms")
    @classmethod
    def _terms(cls, value: bool) -> bool:
        if not value:
            raise ValueError("You must accept the terms to create an account.")
        return value


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=20, max_length=200)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("password")
    @classmethod
    def _password(cls, value: str) -> str:
        return validate_password_strength(value)


class VerifyEmailRequest(BaseModel):
    token: str = Field(min_length=20, max_length=200)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def _password(cls, value: str) -> str:
        return validate_password_strength(value)


class UserSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    full_name: str
    role: str
    is_email_verified: bool
    created_at: datetime
    last_login_at: datetime | None = None


class OnboardingState(BaseModel):
    current_step: int
    total_steps: int
    completed: bool
    skipped: bool


class SubscriptionState(BaseModel):
    plan: str
    status: str
    premium_enabled: bool
    trial_used: bool
    trial_ends_at: datetime | None = None
    current_period_end: datetime | None = None


class SessionUser(BaseModel):
    user: UserSummary
    onboarding: OnboardingState
    subscription: SubscriptionState
    unread_notifications: int = 0


class AuthResponse(SessionUser):
    csrf_token: str
    # Only populated outside production, or when email delivery is not configured.
    verification_token: str | None = None


class PasswordResetResponse(BaseModel):
    message: str
    reset_token: str | None = None


class EmailVerificationResponse(BaseModel):
    message: str
    verification_token: str | None = None
