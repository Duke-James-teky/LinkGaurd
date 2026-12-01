"""Scan, finding and report schemas."""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ScanRequest(BaseModel):
    url: str = Field(min_length=3, max_length=2048)


class FindingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    category: str
    code: str
    severity: str
    title: str
    description: str
    recommendation: str | None = None
    evidence: dict = Field(default_factory=dict)
    score_impact: int
    source: str


class RedirectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    hop_index: int
    from_url: str
    to_url: str
    status_code: int | None = None
    blocked: bool
    block_reason: str | None = None


class DomainIntelOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    domain: str
    registrar: str | None = None
    registered_at: datetime | None = None
    expires_at: datetime | None = None
    age_days: int | None = None
    nameservers: list = Field(default_factory=list)
    a_records: list = Field(default_factory=list)
    aaaa_records: list = Field(default_factory=list)
    mx_records: list = Field(default_factory=list)
    txt_records: list = Field(default_factory=list)
    rdap_available: bool = False
    dns_available: bool = False
    source: str = "rdap"


class ThreatIntelOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    provider: str
    status: str
    malicious: bool | None = None
    detections: int | None = None
    total_engines: int | None = None
    detail: str | None = None
    checked_at: datetime


class ScanSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    target_url: str
    normalized_url: str
    final_url: str | None = None
    domain: str
    scheme: str
    risk_score: int
    risk_band: str
    verdict: str
    verdict_label: str
    summary: str
    status: str
    duration_ms: int
    created_at: datetime
    is_public_demo: bool = False
    finding_count: int = 0
    top_severity: str | None = None


class ScanDetailOut(ScanSummaryOut):
    error_message: str | None = None
    technical: dict = Field(default_factory=dict)
    checks_performed: list = Field(default_factory=list)
    unavailable_checks: list = Field(default_factory=list)
    recommendations: list = Field(default_factory=list)
    findings: list[FindingOut] = Field(default_factory=list)
    redirects: list[RedirectOut] = Field(default_factory=list)
    domain_intelligence: DomainIntelOut | None = None
    threat_intel: list[ThreatIntelOut] = Field(default_factory=list)


class PublicScanResult(BaseModel):
    """Anonymous scan result. Never persisted, never linked to a user."""

    normalized_url: str
    domain: str
    risk_score: int
    risk_band: str
    verdict: str
    verdict_label: str
    summary: str
    status: str
    duration_ms: int
    findings: list[FindingOut] = Field(default_factory=list)
    unavailable_checks: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    disclaimer: str


class ScanHistoryQuery(BaseModel):
    search: str | None = None
    verdict: str | None = None
    risk_band: str | None = None
    min_score: int | None = Field(default=None, ge=0, le=100)
    max_score: int | None = Field(default=None, ge=0, le=100)
    sort: str = "newest"


class ScanFeedbackRequest(BaseModel):
    category: str = Field(pattern="^(false_positive|false_negative|general)$")
    message: str = Field(min_length=10, max_length=2000)


class QrPayloadRequest(BaseModel):
    payload: str = Field(min_length=2, max_length=4096)


class QrScanResult(BaseModel):
    payload: str
    payload_type: str
    decoded: bool
    scan: PublicScanResult | None = None
    warning: str | None = None
    saved_scan_id: str | None = None
