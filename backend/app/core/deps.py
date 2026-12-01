"""Reusable FastAPI dependencies (database, authentication, authorisation)."""
from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.core.errors import ForbiddenError, UnauthorizedError
from app.core.security import ACCESS_COOKIE, decode_token
from app.db.session import get_db
from app.models.user import User

DbSession = Annotated[Session, Depends(get_db)]


def _extract_token(request: Request) -> str | None:
    token = request.cookies.get(ACCESS_COOKIE)
    if token:
        return token
    header = request.headers.get("Authorization", "")
    if header.lower().startswith("bearer "):
        return header[7:].strip() or None
    return None


def resolve_user(request: Request, db: Session) -> User | None:
    token = _extract_token(request)
    if not token:
        return None
    payload = decode_token(token, "access")
    user = db.get(User, payload.get("sub"))
    if not user or user.deleted_at or not user.is_active:
        raise UnauthorizedError("This account is not available.", code="account_unavailable")
    if int(payload.get("ver", 0)) != int(user.token_version):
        raise UnauthorizedError("Your session has ended. Please sign in again.", code="session_ended")
    return user


def get_current_user(request: Request, db: DbSession) -> User:
    user = resolve_user(request, db)
    if not user:
        raise UnauthorizedError("Please sign in to continue.")
    return user


def get_optional_user(request: Request, db: DbSession) -> User | None:
    try:
        return resolve_user(request, db)
    except UnauthorizedError:
        return None


def require_admin(user: Annotated[User, Depends(get_current_user)]) -> User:
    if not user.is_admin:
        raise ForbiddenError("Administrator access is required.")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
OptionalUser = Annotated[User | None, Depends(get_optional_user)]
AdminUser = Annotated[User, Depends(require_admin)]
