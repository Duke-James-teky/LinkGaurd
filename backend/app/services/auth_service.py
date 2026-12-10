"""Registration, login, session and account-recovery logic."""
from __future__ import annotations

from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.email import email_configured, reset_email, send_email, verification_email
from app.core.errors import (
    ConflictError,
    ForbiddenError,
    UnauthorizedError,
    ValidationAppError,
)
from app.core.logging import get_logger
from app.core.security import (
    generate_url_token,
    hash_password,
    hash_token,
    needs_rehash,
    verify_password,
)
from app.db.base import utcnow
from app.models.notification import NotificationPreference
from app.models.subscription import Subscription
from app.models.user import (
    EmailVerificationToken,
    LearningProgress,
    OnboardingProgress,
    PasswordResetToken,
    Profile,
    User,
)
from app.services.audit_service import record_audit
from app.services.entitlement_service import trial_window_started
from app.services.legal_service import current_versions as legal_versions
from app.services.legal_service import record_acceptances
from app.services.notification_service import notify

logger = get_logger(__name__)


def normalize_email(email: str) -> str:
    return email.strip().lower()


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == normalize_email(email)))


def provision_user(
    db: Session,
    *,
    email: str,
    full_name: str,
    password_hash: str | None,
    marketing_opt_in: bool = False,
    request=None,
    is_email_verified: bool = False,
    consent_source: str = "registration",
) -> User:
    """Create the account row and everything every new account needs.

    Shared by email registration and Google sign-up so trial, onboarding,
    notifications and legal acceptance stay identical. The caller commits.
    """
    email = normalize_email(email)
    if get_user_by_email(db, email):
        raise ConflictError("An account with this email already exists.", code="email_in_use")

    user = User(
        email=email,
        password_hash=password_hash,
        full_name=full_name.strip()[:120] or "LinkGuard member",
        role="user",
        is_active=True,
    )
    if is_email_verified:
        user.is_email_verified = True
        user.email_verified_at = utcnow()
    db.add(user)
    db.flush()

    db.add(Profile(user_id=user.id))
    db.add(
        OnboardingProgress(
            user_id=user.id,
            current_step=0,
            total_steps=6,
            completed=False,
            skipped=False,
        )
    )
    db.add(Subscription(user_id=user.id, plan="free", status="free", trial_used=False))
    db.flush()
    # Consent to the Terms of Service and Privacy Policy is recorded with the
    # server's published versions and a UTC timestamp. Marketing is separate.
    record_acceptances(db, user.id, versions=legal_versions(), source=consent_source)
    db.add(NotificationPreference(user_id=user.id, product_announcements=bool(marketing_opt_in)))
    # Every new account gets the one-time full-access trial. The window length
    # comes from the server (TRIAL_DURATION_DAYS), never from the client.
    trial_window_started(db, user.id)
    db.add(LearningProgress(user_id=user.id))
    notify(
        db,
        user.id,
        notification_type="system",
        title="Welcome to LinkGuard",
        body=(
            "Your account is ready. Check a suspicious link, explore the Learn Center, "
            "and take the daily quiz to build safer habits."
        ),
        link="/dashboard",
        respect_preferences=False,
    )
    db.flush()
    return user


def create_user(
    db: Session, *, email: str, password: str, full_name: str, request=None, marketing_opt_in: bool = False
) -> User:
    user = provision_user(
        db,
        email=email,
        full_name=full_name,
        password_hash=hash_password(password),
        marketing_opt_in=marketing_opt_in,
        request=request,
    )
    record_audit(db, action="auth.register", actor=user, entity_type="user", entity_id=user.id, request=request)
    db.commit()
    db.refresh(user)
    return user


def create_email_verification(db: Session, user: User) -> str | None:
    existing = list(
        db.execute(
            select(EmailVerificationToken).where(
                EmailVerificationToken.user_id == user.id,
                EmailVerificationToken.used_at.is_(None),
            )
        ).scalars()
    )
    for token in existing:
        token.used_at = utcnow()

    raw, hashed = generate_url_token()
    db.add(
        EmailVerificationToken(
            user_id=user.id,
            token_hash=hashed,
            expires_at=utcnow() + timedelta(hours=24),
        )
    )
    db.commit()
    return raw


async def send_verification(db: Session, user: User) -> str | None:
    raw = create_email_verification(db, user)
    if raw is None:
        return None
    await send_email(user.email, "Verify your LinkGuard email", verification_email(user.full_name, raw))
    return raw if not settings.is_production else None


def authenticate(db: Session, *, email: str, password: str, request=None) -> User:
    user = get_user_by_email(db, email)
    if not user or user.deleted_at:
        raise UnauthorizedError("Email or password is incorrect.", code="invalid_credentials")
    # Accounts created through Google have no local password, so the password
    # route must never accept them.
    if not user.password_hash or not verify_password(password, user.password_hash):
        raise UnauthorizedError("Email or password is incorrect.", code="invalid_credentials")
    if not user.is_active:
        raise ForbiddenError("This account has been disabled. Contact support.", code="account_disabled")

    if needs_rehash(user.password_hash):
        user.password_hash = hash_password(password)
    user.last_login_at = utcnow()
    record_audit(db, action="auth.login", actor=user, entity_type="user", entity_id=user.id, request=request)
    db.commit()
    db.refresh(user)
    return user


async def request_password_reset(db: Session, email: str, request=None) -> str | None:
    user = get_user_by_email(db, email)
    if not user or user.deleted_at or not user.is_active:
        return None
    raw, hashed = generate_url_token()
    db.add(
        PasswordResetToken(
            user_id=user.id,
            token_hash=hashed,
            expires_at=utcnow() + timedelta(minutes=60),
        )
    )
    db.commit()
    record_audit(
        db, action="auth.password_reset_requested", actor=user, entity_type="user", entity_id=user.id, request=request
    )
    db.commit()
    await send_email(user.email, "Reset your LinkGuard password", reset_email(user.full_name, raw))
    if settings.is_production:
        return None
    return raw


def reset_password(db: Session, *, token: str, password: str, request=None) -> User:
    token_hash = hash_token(token)
    record = db.scalar(
        select(PasswordResetToken).where(PasswordResetToken.token_hash == token_hash)
    )
    if not record or not record.is_valid():
        raise ValidationAppError("This reset link is invalid or has expired.", code="token_invalid")
    user = db.get(User, record.user_id)
    if not user or user.deleted_at:
        raise ValidationAppError("This reset link is invalid or has expired.", code="token_invalid")

    user.password_hash = hash_password(password)
    user.token_version += 1
    record.used_at = utcnow()
    record_audit(db, action="auth.password_reset", actor=user, entity_type="user", entity_id=user.id, request=request)
    notify(
        db,
        user.id,
        notification_type="security",
        title="Password changed",
        body="Your LinkGuard password was reset. If this wasn't you, contact support immediately.",
        link="/profile/security",
        severity="warning",
        respect_preferences=False,
    )
    db.commit()
    return user


def verify_email(db: Session, *, token: str, request=None) -> User:
    record = db.scalar(
        select(EmailVerificationToken).where(EmailVerificationToken.token_hash == hash_token(token))
    )
    if not record or not record.is_valid():
        raise ValidationAppError("This verification link is invalid or has expired.", code="token_invalid")
    user = db.get(User, record.user_id)
    if not user or user.deleted_at:
        raise ValidationAppError("This verification link is invalid or has expired.", code="token_invalid")
    user.is_email_verified = True
    user.email_verified_at = utcnow()
    record.used_at = utcnow()
    record_audit(db, action="auth.email_verified", actor=user, entity_type="user", entity_id=user.id, request=request)
    db.commit()
    return user


def change_password(
    db: Session, user: User, *, current_password: str, new_password: str, request=None
) -> None:
    # A Google-created account has no password to confirm: this call sets the
    # first one, which also enables the email-and-password sign-in route.
    if user.password_hash:
        if not verify_password(current_password, user.password_hash):
            raise ValidationAppError("Your current password is incorrect.", code="invalid_password")
        if verify_password(new_password, user.password_hash):
            raise ValidationAppError("Choose a password you have not used before.", code="password_reused")
    user.password_hash = hash_password(new_password)
    user.token_version += 1
    record_audit(db, action="auth.password_changed", actor=user, entity_type="user", entity_id=user.id, request=request)
    notify(
        db,
        user.id,
        notification_type="security",
        title="Password updated",
        body="Your password was changed and other sessions were signed out.",
        link="/profile/security",
        severity="info",
        respect_preferences=False,
    )
    db.commit()


def delete_account(db: Session, user: User, password: str, request=None) -> None:
    if user.password_hash and not verify_password(password, user.password_hash):
        raise ValidationAppError("Password is incorrect.", code="invalid_password")
    user_id = user.id
    email = user.email

    record_audit(
        db,
        action="account.deleted",
        actor=user,
        entity_type="user",
        entity_id=user_id,
        request=request,
        meta={"email_hash": hash_token(email)[:16]},
    )
    notify(
        db,
        user_id,
        notification_type="account",
        title="Account deleted",
        body="Your LinkGuard account and associated scans have been removed.",
        respect_preferences=False,
    )
    db.commit()
    # Sessions are invalidated immediately, then personal data is removed. The
    # row is retained in anonymised form so financial audit records keep referential
    # integrity without holding personal information.
    user.is_active = False
    user.deleted_at = utcnow()
    user.email = f"deleted+{user_id}@deleted.invalid"
    user.full_name = "Deleted user"
    user.password_hash = hash_password(generate_url_token()[0])
    user.token_version += 1
    if user.profile:
        user.profile.phone_number = None
        user.profile.phone_verified_at = None
        user.profile.sms_security_alerts = False
    db.commit()


def require_configured_email_or_dev() -> bool:
    """Whether a reset/verification token may be returned to the client."""
    return (not settings.is_production) or email_configured()
