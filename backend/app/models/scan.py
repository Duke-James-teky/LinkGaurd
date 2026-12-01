"""Scan, findings, domain intelligence, redirects, QR scans and reports."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, new_uuid, utcnow


class Scan(Base, TimestampMixin):
    __tablename__ = "scans"
    __table_args__ = (
        Index("ix_scans_user_created", "user_id", "created_at"),
        Index("ix_scans_domain", "domain"),
        Index("ix_scans_risk", "risk_score"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=True
    )
    target_url: Mapped[str] = mapped_column(Text, nullable=False)
    normalized_url: Mapped[str] = mapped_column(Text, nullable=False)
    final_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    domain: Mapped[str] = mapped_column(String(253), nullable=False)
    scheme: Mapped[str] = mapped_column(String(10), nullable=False)
    risk_score: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    risk_band: Mapped[str] = mapped_column(String(20), default="low", nullable=False)
    verdict: Mapped[str] = mapped_column(String(40), default="no_major_threats", nullable=False)
    verdict_label: Mapped[str] = mapped_column(String(80), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="completed", nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    duration_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    technical: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    checks_performed: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    unavailable_checks: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    recommendations: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    is_public_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    findings: Mapped[list[ScanFinding]] = relationship(
        back_populates="scan", cascade="all, delete-orphan", passive_deletes=True,
        order_by="ScanFinding.score_impact.desc()",
    )
    redirects: Mapped[list[RedirectRecord]] = relationship(
        back_populates="scan", cascade="all, delete-orphan", passive_deletes=True,
        order_by="RedirectRecord.hop_index",
    )
    domain_intelligence: Mapped[DomainIntelligence] = relationship(
        back_populates="scan", uselist=False, cascade="all, delete-orphan", passive_deletes=True
    )
    threat_intel: Mapped[list[ThreatIntelResult]] = relationship(
        back_populates="scan", cascade="all, delete-orphan", passive_deletes=True,
    )


class ScanFinding(Base):
    __tablename__ = "scan_findings"
    __table_args__ = (Index("ix_findings_scan_severity", "scan_id", "severity"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    scan_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("scans.id", ondelete="CASCADE"), nullable=False
    )
    category: Mapped[str] = mapped_column(String(40), nullable=False)
    code: Mapped[str] = mapped_column(String(80), nullable=False)
    severity: Mapped[str] = mapped_column(String(20), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    recommendation: Mapped[str | None] = mapped_column(Text, nullable=True)
    evidence: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    score_impact: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    source: Mapped[str] = mapped_column(String(60), default="linkguard", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    scan: Mapped[Scan] = relationship(back_populates="findings")


class DomainIntelligence(Base):
    __tablename__ = "domain_intelligence"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    scan_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("scans.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    domain: Mapped[str] = mapped_column(String(253), nullable=False, index=True)
    registrar: Mapped[str | None] = mapped_column(String(200), nullable=True)
    registered_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    updated_at_registry: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    age_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    nameservers: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    a_records: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    aaaa_records: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    mx_records: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    txt_records: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    ip_country: Mapped[str | None] = mapped_column(String(8), nullable=True)
    rdap_available: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    dns_available: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    source: Mapped[str] = mapped_column(String(60), default="rdap", nullable=False)
    raw: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    scan: Mapped[Scan] = relationship(back_populates="domain_intelligence")


class ThreatIntelResult(Base):
    __tablename__ = "threat_intel_results"
    __table_args__ = (Index("ix_ti_scan_provider", "scan_id", "provider"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    scan_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("scans.id", ondelete="CASCADE"), nullable=False
    )
    provider: Mapped[str] = mapped_column(String(60), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False)
    malicious: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    detections: Mapped[int | None] = mapped_column(Integer, nullable=True)
    total_engines: Mapped[int | None] = mapped_column(Integer, nullable=True)
    detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    raw: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    checked_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    scan: Mapped[Scan] = relationship(back_populates="threat_intel")


class RedirectRecord(Base):
    __tablename__ = "redirect_records"
    __table_args__ = (Index("ix_redirect_scan_hop", "scan_id", "hop_index"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    scan_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("scans.id", ondelete="CASCADE"), nullable=False
    )
    hop_index: Mapped[int] = mapped_column(Integer, nullable=False)
    from_url: Mapped[str] = mapped_column(Text, nullable=False)
    to_url: Mapped[str] = mapped_column(Text, nullable=False)
    status_code: Mapped[int | None] = mapped_column(Integer, nullable=True)
    blocked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    block_reason: Mapped[str | None] = mapped_column(String(200), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    scan: Mapped[Scan] = relationship(back_populates="redirects")


class QrScan(Base, TimestampMixin):
    __tablename__ = "qr_scans"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True
    )
    scan_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("scans.id", ondelete="SET NULL"), nullable=True
    )
    payload: Mapped[str] = mapped_column(Text, nullable=False)
    payload_type: Mapped[str] = mapped_column(String(20), default="url", nullable=False)
    decoded: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    image_mime: Mapped[str | None] = mapped_column(String(80), nullable=True)
    image_size_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)


class Report(Base):
    __tablename__ = "reports"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    scan_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("scans.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=True
    )
    report_format: Mapped[str] = mapped_column(String(10), default="pdf", nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
