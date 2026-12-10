"""Temporary, private screenshots of a scanned page.

LinkGuard itself never launches a browser. Capture is delegated to a separate
disposable renderer (``SCREENSHOT_PROVIDER_URL``) that is expected to enforce its
own network policy: no cookies, no credentials, no localhost or private ranges,
no downloads, no form submissions, and a hard time limit. When that renderer is
not configured the feature reports an honest unavailable state instead of using
the user's browser.

Files are stored outside the served frontend under ``media_root/screenshots``,
are readable only through an authenticated endpoint, and expire automatically.
"""
from __future__ import annotations

import secrets
from datetime import timedelta
from pathlib import Path

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import ServiceUnavailableError
from app.core.logging import get_logger
from app.db.base import utcnow
from app.models.media import AssistantImage, ScanScreenshot

logger = get_logger(__name__)

ALLOWED_TYPES = {
    "image/png": (b"\x89PNG\r\n\x1a\n", ".png"),
    "image/jpeg": (b"\xff\xd8\xff", ".jpg"),
    "image/webp": (b"RIFF", ".webp"),
}


class ScreenshotUnavailable(ServiceUnavailableError):
    """The isolated renderer is not configured or did not return an image."""


def storage_root() -> Path:
    root = (Path(settings.media_root).resolve() / "screenshots")
    root.mkdir(parents=True, exist_ok=True)
    return root


def image_root() -> Path:
    root = (Path(settings.media_root).resolve() / "assistant-images")
    root.mkdir(parents=True, exist_ok=True)
    return root


def safe_path(root: Path, stored_name: str) -> Path:
    candidate = (root / stored_name).resolve()
    try:
        candidate.relative_to(root)
    except ValueError:
        raise ServiceUnavailableError("That file is not available.", code="file_not_found") from None
    return candidate


def _check_image_bytes(data: bytes, content_type: str) -> str:
    normalised = (content_type or "").split(";")[0].strip().lower()
    if normalised not in ALLOWED_TYPES:
        raise ScreenshotUnavailable(
            "The isolated renderer returned an unsupported image format.", code="screenshot_bad_format"
        )
    prefix = ALLOWED_TYPES[normalised][0]
    if not data.startswith(prefix):
        raise ScreenshotUnavailable(
            "The isolated renderer returned data that is not an image.", code="screenshot_bad_format"
        )
    if len(data) > settings.screenshot_max_bytes:
        raise ScreenshotUnavailable(
            "The captured image is larger than the allowed limit.", code="screenshot_too_large"
        )
    return normalised


async def _request_renderer(url: str) -> tuple[bytes, str]:
    headers = {"Content-Type": "application/json"}
    if settings.screenshot_provider_token.strip():
        headers["Authorization"] = f"Bearer {settings.screenshot_provider_token.strip()}"
    try:
        async with httpx.AsyncClient(timeout=settings.screenshot_timeout_seconds) as client:
            response = await client.post(
                settings.screenshot_provider_url,
                json={"url": url, "viewport": {"width": 1280, "height": 800}, "full_page": False},
                headers=headers,
            )
    except httpx.HTTPError as exc:
        logger.warning("Screenshot renderer request failed: %s", type(exc).__name__)
        raise ScreenshotUnavailable(
            "The isolated screenshot renderer could not be reached. Please try again later.",
            code="screenshot_renderer_unreachable",
        ) from None
    if response.status_code == 429:
        raise ScreenshotUnavailable(
            "The screenshot renderer is busy. Please try again in a moment.", code="screenshot_busy"
        )
    if response.status_code != 200:
        raise ScreenshotUnavailable(
            "The isolated screenshot renderer did not return a capture.", code="screenshot_failed"
        )
    content_type = response.headers.get("content-type", "image/png")
    return response.content, content_type


async def capture(db: Session, *, scan_id: str, user_id: str, url: str) -> ScanScreenshot:
    """Capture one page and keep the image for the configured short period."""
    if not settings.screenshots_configured:
        raise ScreenshotUnavailable(
            "Screenshot capture is not available because no isolated renderer is configured. "
            "LinkGuard will not use your own browser.",
            code="screenshot_unavailable",
        )

    purge_expired(db, user_id=user_id)
    data, content_type = await _request_renderer(url)
    normalised = _check_image_bytes(data, content_type)
    extension = ALLOWED_TYPES[normalised][1]
    stored_name = f"{secrets.token_hex(20)}{extension}"
    target = safe_path(storage_root(), stored_name)
    target.write_bytes(data)

    record = ScanScreenshot(
        scan_id=scan_id,
        user_id=user_id,
        stored_name=stored_name,
        content_type=normalised,
        size_bytes=len(data),
        expires_at=utcnow() + timedelta(seconds=max(60, settings.screenshot_ttl_seconds)),
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def latest_for_scan(db: Session, *, scan_id: str, user_id: str) -> ScanScreenshot | None:
    record = db.scalar(
        select(ScanScreenshot)
        .where(ScanScreenshot.scan_id == scan_id, ScanScreenshot.user_id == user_id)
        .order_by(ScanScreenshot.created_at.desc())
        .limit(1)
    )
    if record is None:
        return None
    if record.expires_at <= utcnow():
        delete_record(db, record)
        return None
    return record


def delete_record(db: Session, record: ScanScreenshot) -> None:
    safe_path(storage_root(), record.stored_name).unlink(missing_ok=True)
    db.delete(record)
    db.commit()


def purge_expired(db: Session, *, user_id: str | None = None) -> int:
    """Delete expired screenshots and assistant images, files included."""
    now = utcnow()
    conditions = [ScanScreenshot.expires_at <= now]
    if user_id:
        conditions.append(ScanScreenshot.user_id == user_id)
    expired_shots = list(db.execute(select(ScanScreenshot).where(*conditions)).scalars())
    for record in expired_shots:
        safe_path(storage_root(), record.stored_name).unlink(missing_ok=True)
        db.delete(record)

    image_conditions = [AssistantImage.expires_at <= now]
    if user_id:
        image_conditions.append(AssistantImage.user_id == user_id)
    expired_images = list(db.execute(select(AssistantImage).where(*image_conditions)).scalars())
    for record in expired_images:
        safe_path(image_root(), record.stored_name).unlink(missing_ok=True)
        db.delete(record)

    if expired_shots or expired_images:
        db.commit()
    return len(expired_shots) + len(expired_images)


def delete_for_scan(db: Session, scan_id: str) -> None:
    records = list(db.execute(select(ScanScreenshot).where(ScanScreenshot.scan_id == scan_id)).scalars())
    for record in records:
        safe_path(storage_root(), record.stored_name).unlink(missing_ok=True)
        db.delete(record)
