"""Legal document schemas."""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class LegalDocument(BaseModel):
    key: str
    title: str
    version: str
    path: str


class LegalDocumentsOut(BaseModel):
    documents: list[LegalDocument]
    updated_at: datetime | None = None


class LegalAcceptanceOut(BaseModel):
    document: str
    version: str
    accepted_at: datetime


class LegalStatusOut(BaseModel):
    accepted: list[LegalAcceptanceOut] = Field(default_factory=list)
    current: dict[str, str] = Field(default_factory=dict)
    pending: list[str] = Field(default_factory=list)
    up_to_date: bool = True


class LegalAcceptRequest(BaseModel):
    accept_terms: bool = False
    accept_privacy: bool = False
