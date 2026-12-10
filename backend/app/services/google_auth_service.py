"""Google sign-in: ID-token verification and LinkGuard account handling.

The browser receives a Google ID token from Google Identity Services. This
module verifies it with Google's own library (signature, issuer, audience,
expiry) and then maps it to a LinkGuard account. Google only proves identity;
the session itself stays LinkGuard's own cookie session.
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass

import httpx
from google.auth.exceptions import GoogleAuthError
from google.oauth2 import id_token as google_id_token
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import (
    ConflictError,
    ForbiddenError,
    ServiceUnavailableError,
    UnauthorizedError,
    ValidationAppError,
)
from app.core.logging import get_logger
from app.core.security import verify_password
from app.db.base import utcnow
from app.models.identity import AuthIdentity
from app.models.user import User
from app.services.audit_service import record_audit
from app.services.auth_service import get_user_by_email, provision_user

logger = get_logger(__name__)

PROVIDER = "google"
GOOGLE_ISSUERS = {"accounts.google.com", "https://accounts.google.com"}
MAX_CREDENTIAL_LENGTH = 8192
# Google publishes its signing certificates at this URL. They change about once
# a day, so one fetch per hour is enough and keeps sign-in fast.
CERTS_URL = "https://www.googleapis.com/oauth2/v1/certs"
CERTS_TTL_SECONDS = 3600.0
_certs_cache: tuple[float, dict] | None = None


class _CachedResponse:
    """Minimal response object for google-auth's transport interface."""

    def __init__(self, data: dict, status: int = 200) -> None:
        self.status = status
        self.data = json.dumps(data).encode("utf-8")


class _GoogleCertRequest:
    """google-auth transport backed by httpx (the project's HTTP client).

    Using this instead of google-auth's requests transport avoids adding the
    requests package. The certificate response is cached in process memory.
    """

    def __call__(self, url, method="GET", body=None, headers=None, timeout=None):
        del body  # Only GET requests are needed here.
        global _certs_cache
        now = time.monotonic()
        if url == CERTS_URL and _certs_cache is not None and now < _certs_cache[0]:
            return _CachedResponse(_certs_cache[1])
        response = httpx.request(method, url, headers=headers, timeout=timeout or 10.0)
        data = response.json() if response.status_code == 200 else {}
        if url == CERTS_URL and response.status_code == 200:
            _certs_cache = (now + CERTS_TTL_SECONDS, data)
        return _CachedResponse(data, status=response.status_code)

LINK_GUIDANCE = (
    "An account already uses this email address. Sign in with your LinkGuard password, "
    "then connect Google from Profile, Security tab."
)


@dataclass(frozen=True)
class GoogleIdentity:
    """The verified claims LinkGuard keeps from a Google ID token."""

    subject: str
    email: str
    email_verified: bool
    full_name: str


def _invalid(message: str = "We could not verify that Google sign-in. Please try again.") -> UnauthorizedError:
    return UnauthorizedError(message, code="google_token_invalid")


def _expired() -> UnauthorizedError:
    return UnauthorizedError(
        "That Google sign-in has expired. Please try again.", code="google_token_expired"
    )


def _clean_name(claims: dict, email: str) -> str:
    raw = str(claims.get("name") or "").strip()
    if len(raw) < 2:
        raw = email.split("@", 1)[0].replace(".", " ").replace("_", " ").strip()
    cleaned = " ".join(raw.split())
    return cleaned[:120] or "LinkGuard member"


def verify_google_credential(credential: str) -> GoogleIdentity:
    """Verify a Google ID token and return its usable identity claims.

    Raises a 503 when Google sign-in is not configured and a 401 for every
    rejected token. Raw tokens and claim values are never logged.
    """
    client_id = settings.google_client_id.strip()
    if not client_id:
        raise ServiceUnavailableError(
            "Google sign-in is not available right now. Please use your email and password.",
            code="google_not_configured",
        )
    if not credential or len(credential) > MAX_CREDENTIAL_LENGTH:
        raise _invalid()

    try:
        claims = google_id_token.verify_token(
            credential, _GoogleCertRequest(), client_id
        )
    except ValueError as exc:
        # Google's messages can echo the token, so only a fixed reason is logged.
        if "expired" in str(exc).lower():
            logger.info("Google ID token rejected (expired)")
            raise _expired() from None
        logger.info("Google ID token rejected (invalid)")
        raise _invalid() from None
    except (GoogleAuthError, httpx.HTTPError, OSError) as exc:
        # Certificate retrieval or clock problems: Google could not be reached.
        logger.warning("Google token verification unavailable: %s", exc)
        raise ServiceUnavailableError(
            "Google sign-in could not be checked right now. Please try again in a moment.",
            code="google_unavailable",
        ) from None
    except Exception as exc:
        # Never leak an internal traceback or the token to the user or the log.
        logger.error("Unexpected Google token verification failure (%s)", type(exc).__name__)
        raise ServiceUnavailableError(
            "Google sign-in could not be checked right now. Please try again in a moment.",
            code="google_unavailable",
        ) from None

    audience = claims.get("aud")
    audiences = audience if isinstance(audience, list) else [audience]
    if client_id not in audiences:
        raise _invalid()
    if claims.get("iss") not in GOOGLE_ISSUERS:
        raise _invalid()

    subject = str(claims.get("sub") or "").strip()
    email = str(claims.get("email") or "").strip().lower()
    if not subject or not email:
        raise _invalid()
    if claims.get("email_verified") is not True:
        raise UnauthorizedError(
            "Your Google email address is not verified, so it cannot be used to sign in.",
            code="google_email_unverified",
        )
    return GoogleIdentity(
        subject=subject,
        email=email,
        email_verified=True,
        full_name=_clean_name(claims, email),
    )


def find_identity(db: Session, subject: str) -> AuthIdentity | None:
    return db.scalar(
        select(AuthIdentity).where(
            AuthIdentity.provider == PROVIDER,
            AuthIdentity.provider_subject == subject,
        )
    )


def _account_for(db: Session, identity: AuthIdentity) -> User:
    user = db.get(User, identity.user_id)
    if user is None or user.deleted_at:
        raise UnauthorizedError(
            "This account is not available. Please contact support.", code="account_unavailable"
        )
    if not user.is_active:
        raise ForbiddenError(
            "This account has been disabled. Contact support.", code="account_disabled"
        )
    return user


def sign_in_with_google(
    db: Session,
    identity: GoogleIdentity,
    *,
    accept_terms: bool,
    marketing_opt_in: bool = False,
    request=None,
) -> User:
    """Sign in a linked user, or create a new account from the register page.

    An existing account that holds the same email is never merged automatically:
    the user must sign in and connect Google from account settings.
    """
    link = find_identity(db, identity.subject)
    if link is not None:
        user = _account_for(db, link)
        link.provider_email = identity.email
        user.last_login_at = utcnow()
        record_audit(
            db,
            action="auth.login_google",
            actor=user,
            entity_type="user",
            entity_id=user.id,
            request=request,
        )
        db.commit()
        db.refresh(user)
        return user

    existing = get_user_by_email(db, identity.email)
    if existing is not None:
        raise ConflictError(LINK_GUIDANCE, code="google_link_required")

    if not accept_terms:
        raise ValidationAppError(
            "Please agree to the Terms of Service and acknowledge the Privacy Policy to continue.",
            code="consent_required",
        )

    user = provision_user(
        db,
        email=identity.email,
        full_name=identity.full_name,
        password_hash=None,
        marketing_opt_in=marketing_opt_in,
        request=request,
        is_email_verified=identity.email_verified,
        consent_source="google",
    )
    db.add(
        AuthIdentity(
            user_id=user.id,
            provider=PROVIDER,
            provider_subject=identity.subject,
            provider_email=identity.email,
        )
    )
    record_audit(
        db,
        action="auth.register_google",
        actor=user,
        entity_type="user",
        entity_id=user.id,
        request=request,
    )
    try:
        db.commit()
    except IntegrityError:
        # A concurrent request created the same identity or email address. The
        # unique constraints prevent duplicates; report a safe retry message.
        db.rollback()
        raise ConflictError(
            "This Google account could not be connected. Please try again.",
            code="google_identity_conflict",
        ) from None
    db.refresh(user)
    return user


def _require_password_confirmation(user: User, password: str | None) -> None:
    """Linking and unlinking are sensitive: confirm the local password."""
    if not user.password_hash:
        raise ValidationAppError(
            "Set a LinkGuard password in the Security tab before you change Google sign-in.",
            code="password_required",
        )
    if not password or not verify_password(password, user.password_hash):
        raise ForbiddenError(
            "Enter your LinkGuard password to confirm this change.", code="reauth_required"
        )


def link_google_identity(
    db: Session, user: User, identity: GoogleIdentity, *, password: str | None, request=None
) -> AuthIdentity:
    _require_password_confirmation(user, password)

    existing = find_identity(db, identity.subject)
    if existing is not None:
        if existing.user_id == user.id:
            return existing
        raise ConflictError(
            "This Google account is already connected to another LinkGuard account.",
            code="google_linked_elsewhere",
        )
    current = db.scalar(
        select(AuthIdentity).where(
            AuthIdentity.user_id == user.id, AuthIdentity.provider == PROVIDER
        )
    )
    if current is not None:
        raise ConflictError(
            "A Google account is already connected to this account. Disconnect it first.",
            code="google_already_linked",
        )

    link = AuthIdentity(
        user_id=user.id,
        provider=PROVIDER,
        provider_subject=identity.subject,
        provider_email=identity.email,
    )
    db.add(link)
    record_audit(
        db,
        action="auth.google_identity_linked",
        actor=user,
        entity_type="user",
        entity_id=user.id,
        request=request,
    )
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise ConflictError(
            "This Google account could not be connected. Please try again.",
            code="google_identity_conflict",
        ) from None
    db.refresh(link)
    return link


def unlink_google_identity(
    db: Session, user: User, *, password: str | None, request=None
) -> None:
    _require_password_confirmation(user, password)
    link = db.scalar(
        select(AuthIdentity).where(
            AuthIdentity.user_id == user.id, AuthIdentity.provider == PROVIDER
        )
    )
    if link is None:
        raise ValidationAppError(
            "No Google account is connected to this account.", code="google_not_linked"
        )
    db.delete(link)
    record_audit(
        db,
        action="auth.google_identity_unlinked",
        actor=user,
        entity_type="user",
        entity_id=user.id,
        request=request,
    )
    db.commit()


def status_payload(db: Session, user: User) -> dict:
    link = db.scalar(
        select(AuthIdentity).where(
            AuthIdentity.user_id == user.id, AuthIdentity.provider == PROVIDER
        )
    )
    return {
        "configured": settings.google_oauth_configured,
        "linked": link is not None,
        "email": link.provider_email if link else None,
        "has_password": bool(user.password_hash),
        "can_disconnect": link is not None and bool(user.password_hash),
    }
