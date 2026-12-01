"""Threat Watch endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Query

from app.api.pagination import page_meta
from app.core.deps import CurrentUser, DbSession
from app.schemas.education import ThreatOut
from app.services import education_service

router = APIRouter(prefix="/threats", tags=["Threat Watch"])


@router.get("")
def list_threats(
    db: DbSession,
    _: CurrentUser,
    page: int = Query(1, ge=1, le=500),
    page_size: int = Query(9, ge=1, le=50),
    severity: str | None = Query(default=None, pattern="^(low|medium|high|critical)$"),
    category: str | None = Query(default=None, max_length=60),
    search: str | None = Query(default=None, max_length=120),
) -> dict:
    items, total = education_service.list_threats(
        db, page=page, page_size=page_size, severity=severity, category=category, search=search
    )
    return {
        "items": [ThreatOut.model_validate(item).model_dump() for item in items],
        "pagination": page_meta(total, page, page_size),
    }


@router.get("/{threat_id}", response_model=ThreatOut)
def get_threat(threat_id: str, db: DbSession, _: CurrentUser) -> dict:
    return education_service.get_threat(db, threat_id)
