"""Audit trail helpers and real statistics access."""
from __future__ import annotations

import hashlib

from fastapi import Request
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.audit import AuditLog


def hash_ip(request: Request | None) -> str | None:
    if request is None:
        return None
    client = request.client.host if request.client else "unknown"
    forwarded = request.headers.get("x-forwarded-for") if settings.trust_proxy_headers else None
    if forwarded:
        client = forwarded.split(",")[0].strip() or client
    return hashlib.sha256(f"{settings.secret_key}:{client}".encode()).hexdigest()[:32]


def record_audit(
    db: Session,
    *,
    action: str,
    actor=None,
    entity_type: str | None = None,
    entity_id: str | None = None,
    request: Request | None = None,
    meta: dict | None = None,
) -> AuditLog:
    entry = AuditLog(
        actor_id=getattr(actor, "id", None),
        actor_email=getattr(actor, "email", None),
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        ip_hash=hash_ip(request),
        meta=meta or {},
    )
    db.add(entry)
    return entry
