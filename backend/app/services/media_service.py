"""Private image, video, audio and document storage through Cloudinary.

Support uploads are always created as authenticated assets. The API verifies
ticket ownership before issuing a short-lived signed download URL; public
Cloudinary delivery URLs are never returned.
"""
from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime
from pathlib import Path

from app.core.config import settings
from app.core.errors import ServiceUnavailableError

logger = logging.getLogger(__name__)


class MediaStorageError(ServiceUnavailableError):
    """Cloudinary storage is unavailable or not configured."""


def _configure() -> None:
    if not settings.cloudinary_configured:
        raise MediaStorageError("Cloudinary media storage is not configured.")
    try:
        import cloudinary
    except ImportError:
        logger.exception("Cloudinary SDK is missing.")
        raise MediaStorageError("Cloudinary media storage is unavailable.") from None

    cloudinary.config(
        cloud_name=settings.cloudinary_cloud_name,
        api_key=settings.cloudinary_api_key,
        api_secret=settings.cloudinary_api_secret,
        secure=True,
    )


def upload_private_attachment(
    data: bytes,
    *,
    content_type: str,
    original_name: str,
    ticket_id: str,
) -> dict[str, str]:
    _configure()
    import cloudinary.uploader

    extension = Path(original_name).suffix.lower().lstrip(".")
    if content_type.startswith(("audio/", "video/")):
        resource_type = "video"
    elif content_type in {"application/pdf", "text/plain"}:
        resource_type = "raw"
    else:
        resource_type = "image"

    # Cloudinary raw assets must include their extension in the public ID.
    # Image/video public IDs must not include the extension.
    public_id = uuid.uuid4().hex
    if resource_type == "raw" and extension:
        public_id = f"{public_id}.{extension}"
    folder = f"{settings.cloudinary_folder.strip('/')}/support/{ticket_id}"

    try:
        result = cloudinary.uploader.upload(
            data,
            folder=folder,
            public_id=public_id,
            resource_type=resource_type,
            type="authenticated",
            overwrite=False,
            invalidate=True,
            tags=["linkguard", "support-attachment"],
        )
    except Exception:
        logger.exception("Cloudinary upload failed for support attachment.")
        raise MediaStorageError("The attachment could not be stored. Please try again.") from None

    stored_id = result.get("public_id")
    stored_format = str(result.get("format") or extension)
    if not stored_id:
        raise MediaStorageError("Cloudinary did not return an attachment identifier.")
    return {
        "stored_name": str(stored_id),
        "storage_provider": "cloudinary",
        "storage_resource_type": resource_type,
        "storage_format": stored_format,
    }


def private_download_url(*, public_id: str, resource_type: str, file_format: str) -> str:
    _configure()
    import cloudinary.utils

    expires_at = int(datetime.now(UTC).timestamp()) + max(
        60, min(settings.media_url_ttl_seconds, 900)
    )
    try:
        url = cloudinary.utils.private_download_url(
            public_id,
            file_format,
            resource_type=resource_type,
            type="authenticated",
            expires_at=expires_at,
            attachment=resource_type == "raw",
        )
    except Exception:
        logger.exception("Could not sign a private Cloudinary download URL.")
        raise MediaStorageError("The attachment could not be opened. Please try again.") from None
    if not url:
        raise MediaStorageError("Cloudinary did not return a secure download URL.")
    return str(url)


def delete_private_attachment(*, public_id: str, resource_type: str) -> None:
    if not settings.cloudinary_configured:
        logger.warning("Cannot delete Cloudinary asset because Cloudinary is not configured.")
        return
    _configure()
    import cloudinary.uploader

    try:
        cloudinary.uploader.destroy(
            public_id,
            resource_type=resource_type,
            type="authenticated",
            invalidate=True,
        )
    except Exception:
        # Cleanup must not prevent account/ticket deletion.
        logger.exception("Cloudinary cleanup failed for a support attachment.")
