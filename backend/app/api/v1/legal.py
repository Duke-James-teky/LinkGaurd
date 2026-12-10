"""Legal document endpoints."""
from __future__ import annotations

from fastapi import APIRouter

from app.core.deps import CurrentUser, DbSession
from app.schemas.legal import (
    LegalAcceptRequest,
    LegalDocumentsOut,
    LegalStatusOut,
)
from app.services import legal_service

router = APIRouter(prefix="/legal", tags=["Legal"])


@router.get("/documents", response_model=LegalDocumentsOut)
def documents() -> dict:
    return legal_service.documents_payload()


@router.get("/status", response_model=LegalStatusOut)
def status(db: DbSession, user: CurrentUser) -> dict:
    return legal_service.acceptance_status(db, user.id)


@router.post("/accept", response_model=LegalStatusOut)
def accept(payload: LegalAcceptRequest, db: DbSession, user: CurrentUser) -> dict:
    legal_service.require_consent(payload.accept_terms, payload.accept_privacy)
    return legal_service.accept_current(db, user.id, source="settings")
