"""PDF security report generation."""
from __future__ import annotations

import io
from xml.sax.saxutils import escape

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import NotFoundError
from app.db.base import utcnow
from app.models.scan import Report, Scan
from app.services.risk_scoring_engine import DISCLAIMER

LEVEL_COLORS = {
    "critical": "#b91c1c",
    "high": "#dc2626",
    "medium": "#b45309",
    "low": "#0369a1",
    "info": "#475569",
}


def _p(text: str, style):
    from reportlab.platypus import Paragraph

    return Paragraph(escape(str(text)).replace("\n", "<br/>"), style)


def build_pdf(scan: Scan) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import (
        KeepTogether,
        Paragraph,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
    )

    buffer = io.BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title=f"LinkGuard report — {scan.domain}",
        author="LinkGuard",
    )
    base = getSampleStyleSheet()
    heading = ParagraphStyle("Heading", parent=base["Heading1"], fontSize=20, textColor=colors.HexColor("#0b2545"), spaceAfter=4)
    subheading = ParagraphStyle("Subheading", parent=base["Heading2"], fontSize=13, textColor=colors.HexColor("#0b2545"), spaceBefore=12, spaceAfter=4)
    body = ParagraphStyle("Body", parent=base["BodyText"], fontSize=9.5, leading=13, textColor=colors.HexColor("#1f2937"))
    small = ParagraphStyle("Small", parent=base["BodyText"], fontSize=8, leading=10.5, textColor=colors.HexColor("#475569"))
    label = ParagraphStyle("Label", parent=body, fontSize=8, textColor=colors.HexColor("#64748b"))

    story = []
    story.append(_p("LinkGuard Security Report", heading))
    story.append(_p(f"Generated {utcnow():%d %b %Y %H:%M} UTC", small))
    story.append(Spacer(1, 8))

    score_color = LEVEL_COLORS.get(scan.risk_band, "#0b2545")
    summary_data = [
        [_p("Scanned URL", label), _p(scan.target_url, body)],
        [_p("Domain", label), _p(scan.domain, body)],
        [_p("Final destination", label), _p(scan.final_url or scan.normalized_url, body)],
        [_p("Scan time", label), _p(f"{scan.created_at:%d %b %Y %H:%M} UTC", body)],
        [_p("Risk score", label), Paragraph(
            f'<font color="{score_color}"><b>{scan.risk_score}/100</b></font>', body
        )],
        [_p("Verdict", label), Paragraph(f'<font color="{score_color}"><b>{escape(scan.verdict_label)}</b></font>', body)],
        [_p("Status", label), _p(scan.status, body)],
    ]
    table = Table(summary_data, colWidths=[38 * mm, 130 * mm])
    table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LINEBELOW", (0, 0), (-1, -2), 0.25, colors.HexColor("#e2e8f0")),
            ]
        )
    )
    story.append(table)
    story.append(Spacer(1, 10))
    story.append(_p(scan.summary, body))

    story.append(_p("Findings", subheading))
    if not scan.findings:
        story.append(_p("No findings were recorded for this scan.", body))
    else:
        rows = [[_p("Severity", label), _p("Finding", label), _p("Why it matters", label), _p("Weight", label)]]
        for finding in scan.findings:
            rows.append(
                [
                    Paragraph(
                        f'<font color="{LEVEL_COLORS.get(finding.severity, "#334155")}"><b>{escape(finding.severity.title())}</b></font>',
                        body,
                    ),
                    _p(f"{finding.title} ({finding.category})", body),
                    _p(finding.description, small),
                    _p(f"+{finding.score_impact}", small),
                ]
            )
        findings_table = Table(rows, colWidths=[20 * mm, 50 * mm, 88 * mm, 12 * mm], repeatRows=1)
        findings_table.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#e2e8f0")),
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f1f5f9")),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(findings_table)

    story.append(_p("Recommendations", subheading))
    for item in scan.recommendations or []:
        story.append(_p(f"• {item}", body))

    technical = scan.technical or {}
    rdap = technical.get("rdap", {}) or {}
    tls = technical.get("tls", {}) or {}
    http = technical.get("http", {}) or {}
    details = [
        ["Registrar", rdap.get("registrar") or "Unavailable"],
        ["Domain age", f"{rdap.get('age_days')} days" if rdap.get("age_days") is not None else "Unavailable"],
        ["Resolved IPs", ", ".join(technical.get("resolved_ips", [])[:5]) or "Unavailable"],
        ["TLS certificate", "Valid" if tls.get("valid") else ("Invalid" if tls.get("available") else "Unavailable")],
        ["Certificate expires", tls.get("not_after") or "Unavailable"],
        ["HTTP status", str(http.get("status_code") or "No response")],
        ["Redirects", str(http.get("redirect_count", 0))],
    ]
    story.append(_p("Technical information", subheading))
    tech_table = Table(
        [[_p(key, label), _p(value, body)] for key, value in details],
        colWidths=[45 * mm, 123 * mm],
    )
    tech_table.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    story.append(tech_table)

    providers = technical.get("providers", []) or []
    if providers:
        story.append(_p("Threat intelligence sources", subheading))
        for provider in providers:
            label_text = "Google Safe Browsing" if provider.get("provider") == "google_safe_browsing" else "VirusTotal"
            story.append(
                _p(f"{label_text}: {provider.get('status', 'unknown')} — {provider.get('detail') or 'No detail'}", small)
            )

    story.append(_p("Checks performed", subheading))
    story.append(_p(", ".join(scan.checks_performed or []) or "None recorded", small))

    if scan.unavailable_checks:
        story.append(_p("Checks that could not be completed", subheading))
        for item in scan.unavailable_checks:
            story.append(_p(f"• {item}", small))

    if scan.redirects:
        story.append(_p("Redirect chain", subheading))
        for hop in scan.redirects:
            blocked = " [BLOCKED]" if hop.blocked else ""
            story.append(_p(f"{hop.hop_index + 1}. {hop.from_url} → {hop.to_url} ({hop.status_code or '-'}){blocked}", small))

    story.append(Spacer(1, 14))
    story.append(
        KeepTogether(
            [
                _p("Disclaimer", subheading),
                _p(DISCLAIMER, small),
                _p(
                    f"Report generated by {settings.app_name}. Never enter credentials on a site you do not trust.",
                    small,
                ),
            ]
        )
    )

    document.build(story)
    return buffer.getvalue()


def generate_report(db: Session, scan: Scan, user_id: str | None) -> tuple[bytes, str]:
    pdf = build_pdf(scan)
    report = Report(
        scan_id=scan.id,
        user_id=user_id,
        report_format="pdf",
        size_bytes=len(pdf),
    )
    db.add(report)
    db.commit()
    filename = f"linkguard-{scan.domain.replace('.', '-')}-{utcnow():%Y%m%d%H%M}.pdf"
    return pdf, filename


def get_scan_owned(db: Session, scan_id: str, user) -> Scan:
    from sqlalchemy import select
    from sqlalchemy.orm import selectinload

    scan = db.scalar(
        select(Scan)
        .options(
            selectinload(Scan.findings),
            selectinload(Scan.redirects),
            selectinload(Scan.domain_intelligence),
        )
        .where(Scan.id == scan_id, Scan.user_id == user.id)
    )
    if not scan:
        raise NotFoundError("That scan could not be found.")
    return scan
