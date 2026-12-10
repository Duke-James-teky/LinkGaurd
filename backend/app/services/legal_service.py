"""Legal document versions and acceptance records.

Versions are configured on the server (TERMS_VERSION, PRIVACY_VERSION) and the
client never decides which version was accepted.
"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import ValidationAppError
from app.db.base import utcnow
from app.models.legal import LegalAcceptance

DOCUMENTS: dict[str, dict[str, str]] = {
    "terms": {"title": "Terms of Service", "path": "/terms"},
    "privacy": {"title": "Privacy Policy", "path": "/privacy"},
}


def current_versions() -> dict[str, str]:
    return {"terms": settings.terms_version, "privacy": settings.privacy_version}


def documents_payload() -> dict:
    versions = current_versions()
    return {
        "documents": [
            {
                "key": key,
                "title": meta["title"],
                "version": versions[key],
                "path": meta["path"],
            }
            for key, meta in DOCUMENTS.items()
        ],
        "updated_at": None,
    }


def record_acceptances(
    db: Session, user_id: str, *, versions: dict[str, str], source: str = "registration"
) -> list[LegalAcceptance]:
    """Create missing acceptance rows. Safe to call more than once."""
    created: list[LegalAcceptance] = []
    for document, version in versions.items():
        exists = db.scalar(
            select(LegalAcceptance).where(
                LegalAcceptance.user_id == user_id,
                LegalAcceptance.document == document,
                LegalAcceptance.version == version,
            )
        )
        if exists:
            continue
        row = LegalAcceptance(
            user_id=user_id,
            document=document,
            version=version,
            accepted_at=utcnow(),
            source=source,
        )
        db.add(row)
        created.append(row)
    if created:
        db.flush()
    return created


def acceptance_status(db: Session, user_id: str) -> dict:
    rows = list(
        db.execute(
            select(LegalAcceptance)
            .where(LegalAcceptance.user_id == user_id)
            .order_by(LegalAcceptance.accepted_at.desc())
        ).scalars()
    )
    current = current_versions()
    latest: dict[str, dict] = {}
    for row in rows:
        latest.setdefault(row.document, {"document": row.document, "version": row.version, "accepted_at": row.accepted_at})
    pending = [key for key, version in current.items() if latest.get(key, {}).get("version") != version]
    return {
        "accepted": list(latest.values()),
        "current": current,
        "pending": pending,
        "up_to_date": not pending,
    }


def accept_current(db: Session, user_id: str, *, source: str = "settings") -> dict:
    record_acceptances(db, user_id, versions=current_versions(), source=source)
    db.commit()
    return acceptance_status(db, user_id)


def require_consent(accept_terms: bool, accept_privacy: bool) -> None:
    if not (accept_terms and accept_privacy):
        raise ValidationAppError(
            "Please agree to the Terms of Service and acknowledge the Privacy Policy to continue.",
            code="consent_required",
        )
