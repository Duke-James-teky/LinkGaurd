"""Validated private support attachment storage.

Images, videos, audio and documents are verified by their file signatures
before persistence. Production uploads use authenticated Cloudinary assets;
local disk storage is restricted to development and tests.
"""
from __future__ import annotations

import re
import uuid
from pathlib import Path

from app.core.config import settings
from app.core.errors import ServiceUnavailableError, ValidationAppError
from app.services import media_service

IMAGE_TYPES = {
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/webp": ".webp",
    "image/gif": ".gif",
}
VIDEO_TYPES = {
    "video/mp4": ".mp4",
    "video/webm": ".webm",
    "video/quicktime": ".mov",
}
AUDIO_TYPES = {
    "audio/webm": ".webm",
    "audio/mpeg": ".mp3",
    "audio/mp3": ".mp3",
    "audio/ogg": ".ogg",
    "audio/wav": ".wav",
    "audio/x-wav": ".wav",
    "audio/mp4": ".m4a",
    "audio/x-m4a": ".m4a",
}
DOCUMENT_TYPES = {
    "application/pdf": ".pdf",
    "text/plain": ".txt",
}

MIME_EXTENSIONS = {
    **IMAGE_TYPES,
    **VIDEO_TYPES,
    **AUDIO_TYPES,
    **DOCUMENT_TYPES,
}


def _is_mp4_container(data: bytes) -> bool:
    return len(data) >= 12 and data[4:8] == b"ftyp"


def _is_webm_container(data: bytes) -> bool:
    return data.startswith(b"\x1a\x45\xdf\xa3")


def _is_plain_text(data: bytes) -> bool:
    try:
        value = data.decode("utf-8")
    except UnicodeDecodeError:
        return False
    return "\x00" not in value


MAGIC_CHECKS = {
    "image/png": lambda data: data.startswith(b"\x89PNG\r\n\x1a\n"),
    "image/jpeg": lambda data: data.startswith(b"\xff\xd8\xff"),
    "image/gif": lambda data: data.startswith((b"GIF87a", b"GIF89a")),
    "image/webp": lambda data: len(data) > 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP",
    "video/mp4": _is_mp4_container,
    "video/quicktime": _is_mp4_container,
    "video/webm": _is_webm_container,
    "audio/webm": _is_webm_container,
    "audio/ogg": lambda data: data.startswith(b"OggS"),
    "audio/wav": lambda data: len(data) > 12 and data[:4] == b"RIFF" and data[8:12] == b"WAVE",
    "audio/x-wav": lambda data: len(data) > 12 and data[:4] == b"RIFF" and data[8:12] == b"WAVE",
    "audio/mpeg": lambda data: data.startswith(b"ID3") or data[:2] in (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"),
    "audio/mp3": lambda data: data.startswith(b"ID3") or data[:2] in (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"),
    "audio/mp4": _is_mp4_container,
    "audio/x-m4a": _is_mp4_container,
    "application/pdf": lambda data: data.startswith(b"%PDF-"),
    "text/plain": _is_plain_text,
}


def _safe_name(name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", Path(name).name)
    return cleaned[:120] or "attachment"


def _kind_for_content_type(content_type: str) -> str:
    if content_type in IMAGE_TYPES:
        return "image"
    if content_type in VIDEO_TYPES:
        return "video"
    if content_type in AUDIO_TYPES:
        return "voice"
    return "document"


def _resource_type_for_kind(kind: str) -> str:
    if kind in {"video", "voice"}:
        return "video"
    if kind == "document":
        return "raw"
    return "image"


def media_root() -> Path:
    root = Path(settings.media_root).resolve()
    root.mkdir(parents=True, exist_ok=True)
    return root


def save_attachment(
    *,
    data: bytes,
    content_type: str,
    original_name: str,
    ticket_id: str,
) -> dict:
    content_type = (content_type or "").split(";")[0].strip().lower()
    if content_type not in settings.upload_content_types:
        raise ValidationAppError(
            "Choose a supported image, video, audio, PDF or plain-text file.",
            code="unsupported_file_type",
        )
    if len(data) > settings.max_upload_bytes:
        limit_mb = max(1, settings.max_upload_bytes // (1024 * 1024))
        raise ValidationAppError(
            f"Attachments must be {limit_mb} MB or smaller.",
            code="file_too_large",
        )
    if not data:
        raise ValidationAppError("The uploaded file is empty.", code="empty_file")

    check = MAGIC_CHECKS.get(content_type)
    if check is None or not check(data):
        raise ValidationAppError(
            "The file content does not match its declared type.",
            code="file_signature_mismatch",
        )

    kind = _kind_for_content_type(content_type)
    resource_type = _resource_type_for_kind(kind)
    filename = _safe_name(original_name or "attachment")
    extension = MIME_EXTENSIONS[content_type]

    if settings.cloudinary_configured:
        stored = media_service.upload_private_attachment(
            data,
            content_type=content_type,
            original_name=filename,
            ticket_id=ticket_id,
        )
        return {
            **stored,
            "original_name": filename,
            "content_type": content_type,
            "size_bytes": len(data),
            "kind": kind,
        }

    if settings.environment == "production":
        raise ServiceUnavailableError(
            "Private attachment storage is not configured. Please try again later.",
            code="media_storage_not_configured",
        )

    stored_name = f"tickets/{ticket_id}/{uuid.uuid4().hex}{extension}"
    target = media_root() / stored_name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    return {
        "stored_name": stored_name,
        "storage_provider": "local",
        "storage_resource_type": resource_type,
        "storage_format": extension.lstrip("."),
        "original_name": filename,
        "content_type": content_type,
        "size_bytes": len(data),
        "kind": kind,
    }


def attachment_path(stored_name: str) -> Path:
    root = media_root()
    candidate = (root / stored_name).resolve()
    try:
        candidate.relative_to(root)
    except ValueError:
        raise ValidationAppError("Invalid attachment path.", code="invalid_path") from None
    if not candidate.exists():
        raise ValidationAppError("That attachment is no longer available.", code="attachment_missing")
    return candidate


def attachment_download_url(attachment) -> str | None:
    if attachment.storage_provider != "cloudinary":
        return None
    return media_service.private_download_url(
        public_id=attachment.stored_name,
        resource_type=attachment.storage_resource_type or "image",
        file_format=attachment.storage_format or Path(attachment.original_name).suffix.lstrip("."),
    )


def delete_attachment(attachment) -> None:
    if attachment.storage_provider == "cloudinary":
        media_service.delete_private_attachment(
            public_id=attachment.stored_name,
            resource_type=attachment.storage_resource_type or "image",
        )
        return
    try:
        attachment_path(attachment.stored_name).unlink(missing_ok=True)
    except ValidationAppError:
        return


def delete_ticket_folder(ticket_id: str) -> None:
    root = media_root()
    folder = (root / "tickets" / ticket_id).resolve()
    try:
        folder.relative_to(root)
    except ValueError:
        raise ValidationAppError("Invalid attachment folder path.", code="invalid_path") from None
    if folder.exists() and folder.is_dir():
        for file in folder.iterdir():
            if file.is_file():
                file.unlink(missing_ok=True)
        folder.rmdir()
