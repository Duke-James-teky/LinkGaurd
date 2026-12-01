"""QR code scanning endpoints."""
from __future__ import annotations

from fastapi import APIRouter, File, Form, UploadFile

from app.core.deps import CurrentUser, DbSession
from app.core.errors import ValidationAppError
from app.core.rate_limit import enforce_user_scan_limit
from app.models.scan import QrScan
from app.schemas.scan import QrPayloadRequest, QrScanResult
from app.services.qr_analysis_service import (
    classify_payload,
    decode_qr_image,
    describe_payload,
    normalise_payload_url,
)
from app.services.scan_service import analyze_url, persist_scan, public_scan_payload

router = APIRouter(prefix="/qr", tags=["QR Scanner"])

MAX_QR_IMAGE_BYTES = 5 * 1024 * 1024


@router.post("/scan", response_model=QrScanResult)
async def scan_qr(
    db: DbSession,
    user: CurrentUser,
    file: UploadFile | None = File(default=None),
    payload: str | None = Form(default=None),
    scan_now: bool = Form(default=True),
) -> dict:
    enforce_user_scan_limit(user.id)
    decoded = False
    image_mime = None
    image_size = None

    if file is not None:
        data = await file.read(MAX_QR_IMAGE_BYTES + 1)
        if len(data) > MAX_QR_IMAGE_BYTES:
            raise ValidationAppError("Images must be 5 MB or smaller.", code="file_too_large")
        image_mime = file.content_type
        image_size = len(data)
        payload_text = await decode_qr_image(data, file.content_type)
        decoded = True
    elif payload:
        payload_text = payload.strip()
    else:
        raise ValidationAppError("Upload a QR code image or paste its contents.", code="payload_required")

    payload_type = classify_payload(payload_text)
    warning = describe_payload(payload_text, payload_type)

    result: dict = {
        "payload": payload_text[:4096],
        "payload_type": payload_type,
        "decoded": decoded,
        "scan": None,
        "warning": warning,
        "saved_scan_id": None,
    }

    if payload_type == "url" and scan_now:
        target_url = normalise_payload_url(payload_text)
        analysis = await analyze_url(target_url)
        scan = persist_scan(db, analysis, user.id)
        result["scan"] = public_scan_payload(analysis)
        result["saved_scan_id"] = scan.id
        result["payload"] = target_url

    qr = QrScan(
        user_id=user.id,
        scan_id=result["saved_scan_id"],
        payload=payload_text[:4096],
        payload_type=payload_type,
        decoded=decoded,
        image_mime=image_mime,
        image_size_bytes=image_size,
    )
    db.add(qr)
    db.commit()
    return result


@router.post("/decode", response_model=QrScanResult)
async def decode_only(payload: QrPayloadRequest, user: CurrentUser) -> dict:
    """Classify pasted QR contents without scanning the destination."""
    payload_type = classify_payload(payload.payload)
    return {
        "payload": payload.payload[:4096],
        "payload_type": payload_type,
        "decoded": False,
        "scan": None,
        "warning": describe_payload(payload.payload, payload_type),
        "saved_scan_id": None,
    }
