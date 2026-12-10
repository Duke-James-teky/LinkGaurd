"""URL scanning, history and report endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Query, status
from fastapi.responses import FileResponse, Response

from app.api.pagination import page_meta
from app.core.deps import CurrentUser, DbSession
from app.core.errors import NotFoundError
from app.core.rate_limit import enforce_user_scan_limit
from app.schemas.common import Page
from app.schemas.feedback import TicketOut
from app.schemas.scan import ScanDetailOut, ScanRequest, ScanSummaryOut
from app.services.feedback_service import create_ticket, ticket_payload
from app.services.report_service import generate_report, get_scan_owned
from app.services.scan_service import (
    analyze_url,
    clear_history,
    delete_scan,
    finding_counts_for,
    get_scan_for_user,
    list_scans,
    persist_scan,
    scan_detail,
    scan_preview,
    scan_summary,
)
from app.services.screenshot_service import (
    capture,
    delete_record,
    latest_for_scan,
    safe_path,
    storage_root,
)
from app.services.url_validation_service import validate_target

router = APIRouter(prefix="/scans", tags=["Scans"])


@router.post("", response_model=ScanDetailOut, status_code=status.HTTP_201_CREATED)
async def create_scan(payload: ScanRequest, user: CurrentUser, db: DbSession) -> dict:
    enforce_user_scan_limit(user.id)
    result = await analyze_url(payload.url)
    scan = persist_scan(db, result, user.id)
    return scan_detail(scan)


@router.get("", response_model=Page[ScanSummaryOut])
def history(
    user: CurrentUser,
    db: DbSession,
    page: int = Query(1, ge=1, le=1000),
    page_size: int = Query(10, ge=1, le=100),
    search: str | None = Query(default=None, max_length=200),
    verdict: str | None = Query(default=None, max_length=40),
    risk_band: str | None = Query(default=None, max_length=20),
    min_score: int | None = Query(default=None, ge=0, le=100),
    max_score: int | None = Query(default=None, ge=0, le=100),
    sort: str = Query(default="newest", pattern="^(newest|oldest|risk_desc|risk_asc|domain)$"),
) -> dict:
    scans, total = list_scans(
        db,
        user.id,
        page=page,
        page_size=page_size,
        search=search,
        verdict=verdict,
        risk_band=risk_band,
        min_score=min_score,
        max_score=max_score,
        sort=sort,
    )
    counts = finding_counts_for(db, [scan.id for scan in scans])
    items = [
        scan_summary(scan, counts.get(scan.id, (0, None))[0], counts.get(scan.id, (0, None))[1])
        for scan in scans
    ]
    return {"items": items, "pagination": page_meta(total, page, page_size)}


@router.delete("", response_model=dict)
def delete_all(user: CurrentUser, db: DbSession) -> dict:
    deleted = clear_history(db, user.id)
    return {"message": f"{deleted} scan(s) deleted.", "deleted": deleted}


@router.get("/{scan_id}", response_model=ScanDetailOut)
def get_scan(scan_id: str, user: CurrentUser, db: DbSession) -> dict:
    return scan_detail(get_scan_for_user(db, scan_id, user))


@router.delete("/{scan_id}")
def remove_scan(scan_id: str, user: CurrentUser, db: DbSession) -> dict:
    scan = get_scan_for_user(db, scan_id, user)
    delete_scan(db, scan)
    return {"message": "Scan deleted."}


@router.get("/{scan_id}/preview")
def get_preview(scan_id: str, user: CurrentUser, db: DbSession) -> dict:
    """Read the stored, sanitised content of the scanned page."""
    return scan_preview(get_scan_for_user(db, scan_id, user))


@router.post("/{scan_id}/screenshot", status_code=status.HTTP_201_CREATED)
async def create_screenshot(scan_id: str, user: CurrentUser, db: DbSession) -> dict:
    scan = get_scan_for_user(db, scan_id, user)
    # Revalidate right before capture: the stored URL is fetched again by the
    # isolated renderer, so it must still pass the SSRF rules.
    target = await validate_target(scan.final_url or scan.normalized_url)
    record = await capture(db, scan_id=scan.id, user_id=user.id, url=target.url)
    return {
        "id": record.id,
        "captured_at": record.created_at,
        "expires_at": record.expires_at,
        "content_type": record.content_type,
        "image_url": f"/api/v1/scans/{scan.id}/screenshot",
    }


@router.get("/{scan_id}/screenshot")
def get_screenshot(scan_id: str, user: CurrentUser, db: DbSession) -> FileResponse:
    scan = get_scan_for_user(db, scan_id, user)
    record = latest_for_scan(db, scan_id=scan.id, user_id=user.id)
    if record is None:
        raise NotFoundError("No screenshot is available for this scan.", code="screenshot_missing")
    path = safe_path(storage_root(), record.stored_name)
    if not path.exists():
        raise NotFoundError("That screenshot has expired.", code="screenshot_missing")
    return FileResponse(
        path,
        media_type=record.content_type,
        headers={
            "Cache-Control": "no-store, private",
            "Content-Disposition": "inline",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.delete("/{scan_id}/screenshot")
def remove_screenshot(scan_id: str, user: CurrentUser, db: DbSession) -> dict:
    scan = get_scan_for_user(db, scan_id, user)
    record = latest_for_scan(db, scan_id=scan.id, user_id=user.id)
    if record is None:
        return {"message": "No screenshot to remove."}
    delete_record(db, record)
    return {"message": "Screenshot deleted."}


@router.get("/{scan_id}/report.pdf")
def download_report(scan_id: str, user: CurrentUser, db: DbSession) -> Response:
    scan = get_scan_owned(db, scan_id, user)
    pdf, filename = generate_report(db, scan, user.id)
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
        },
    )


@router.post("/{scan_id}/feedback", response_model=TicketOut, status_code=201)
def scan_feedback(
    scan_id: str, payload: dict, user: CurrentUser, db: DbSession
) -> dict:
    from app.core.errors import ValidationAppError
    from app.schemas.feedback import FEEDBACK_CATEGORIES

    category = payload.get("category", "general_feedback")
    message = (payload.get("message") or "").strip()
    if category not in FEEDBACK_CATEGORIES:
        raise ValidationAppError("Unknown feedback category.", code="invalid_category")
    if len(message) < 10:
        raise ValidationAppError("Please describe the issue in at least 10 characters.", code="message_too_short")
    scan = get_scan_for_user(db, scan_id, user)
    ticket = create_ticket(
        db,
        user=user,
        category=category,
        subject=f"Feedback on scan of {scan.domain}"[:200],
        message=message,
        scan_id=scan.id,
    )
    return ticket_payload(ticket)
