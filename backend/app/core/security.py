"""Password hashing, JSON Web Tokens and CSRF helpers."""
from __future__ import annotations

import secrets
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

from app.core.config import settings
from app.core.errors import UnauthorizedError

# Argon2id with parameters tuned for interactive authentication (OWASP guidance).
_hasher = PasswordHasher(
    time_cost=3,
    memory_cost=65536,
    parallelism=4,
    hash_len=32,
    salt_len=16,
)

ACCESS_COOKIE = "lg_access"
REFRESH_COOKIE = "lg_refresh"
CSRF_COOKIE = "lg_csrf"
CSRF_HEADER = "X-CSRF-Token"


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def needs_rehash(password_hash: str) -> bool:
    try:
        return _hasher.check_needs_rehash(password_hash)
    except InvalidHashError:
        return True


def _now() -> datetime:
    return datetime.now(UTC)


def create_token(
    user_id: str,
    token_type: str,
    *,
    token_version: int = 0,
    expires_delta: timedelta | None = None,
) -> str:
    if expires_delta is None:
        expires_delta = (
            timedelta(minutes=settings.access_token_minutes)
            if token_type == "access"
            else timedelta(days=settings.refresh_token_days)
        )
    issued_at = _now()
    payload: dict[str, Any] = {
        "sub": user_id,
        "type": token_type,
        "ver": token_version,
        "jti": uuid.uuid4().hex,
        "iat": issued_at,
        "nbf": issued_at,
        "exp": issued_at + expires_delta,
        "iss": "linkguard",
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)


def decode_token(token: str, expected_type: str) -> dict[str, Any]:
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.jwt_algorithm],
            issuer="linkguard",
            options={"require": ["exp", "sub", "type", "iat"]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise UnauthorizedError("Your session has expired. Please sign in again.", code="token_expired") from exc
    except jwt.InvalidTokenError as exc:
        raise UnauthorizedError("Invalid authentication token.", code="invalid_token") from exc
    if payload.get("type") != expected_type:
        raise UnauthorizedError("Invalid authentication token.", code="invalid_token")
    return payload


def set_auth_cookies(response, access_token: str, refresh_token: str) -> str:
    """Attach httpOnly session cookies and return the CSRF token to expose."""

    csrf_token = secrets.token_urlsafe(32)
    common = {
        "httponly": True,
        "secure": settings.cookie_secure,
        "samesite": settings.cookie_samesite_value,
        "domain": settings.cookie_domain or None,
    }
    response.set_cookie(
        ACCESS_COOKIE,
        access_token,
        max_age=settings.access_token_minutes * 60,
        path="/",
        **common,
    )
    response.set_cookie(
        REFRESH_COOKIE,
        refresh_token,
        max_age=settings.refresh_token_days * 24 * 3600,
        path="/api/v1/auth",
        **common,
    )
    # Readable by JavaScript on purpose: double-submit CSRF token.
    response.set_cookie(
        CSRF_COOKIE,
        csrf_token,
        max_age=settings.refresh_token_days * 24 * 3600,
        httponly=False,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite_value,
        domain=settings.cookie_domain or None,
        path="/",
    )
    return csrf_token


def clear_auth_cookies(response) -> None:
    common = {
        "secure": settings.cookie_secure,
        "samesite": settings.cookie_samesite_value,
        "domain": settings.cookie_domain or None,
    }
    response.delete_cookie(ACCESS_COOKIE, path="/", **common)
    response.delete_cookie(REFRESH_COOKIE, path="/api/v1/auth", **common)
    response.delete_cookie(CSRF_COOKIE, path="/", **common)


def hash_token(raw_token: str) -> str:
    import hashlib

    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def hash_short_code(code: str) -> str:
    """Pepper low-entropy OTPs with the application secret before persistence."""
    import hashlib
    import hmac

    return hmac.new(settings.secret_key.encode("utf-8"), code.encode("ascii"), hashlib.sha256).hexdigest()


def generate_url_token() -> tuple[str, str]:
    raw = secrets.token_urlsafe(40)
    return raw, hash_token(raw)
