"""Safe storage for permitted feedback attachments."""
from __future__ import annotations

import re
import uuid
from pathlib import Path

from app.core.config import settings
from app.core.errors import ValidationAppError

IMAGE_TYPES = {
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/webp": ".webp",
    "image/gif": ".gif",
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

MAGIC_CHECKS = {
    "image/png": lambda data: data.startswith(b"\x89PNG\r\n\x1a\n"),
    "image/jpeg": lambda data: data.startswith(b"\xff\xd8\xff"),
    "image/gif": lambda data: data.startswith((b"GIF87a", b"GIF89a")),
    "image/webp": lambda data: len(data) > 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP",
    "audio/webm": lambda data: data.startswith(b"\x1aE\xdf\xa3"),
    "audio/ogg": lambda data: data.startswith(b"OggS"),
    "audio/wav": lambda data: len(data) > 12 and data[:4] == b"RIFF" and data[8:12] == b"WAVE",
    "audio/x-wav": lambda data: len(data) > 12 and data[:4] == b"RIFF" and data[8:12] == b"WAVE",
    "audio/mpeg": lambda data: data.startswith(b"ID3") or data[:2] in (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"),
    "audio/mp3": lambda data: data.startswith(b"ID3") or data[:2] in (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"),
    "audio/mp4": lambda data: len(data) > 12 and data[4:8] == b"ftyp",
    "audio/x-m4a": lambda data: len(data) > 12 and data[4:8] == b"ftyp",
}


def _safe_name(name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", Path(name).name)
    return cleaned[:120] or "attachment"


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
            "Only images and voice notes are accepted (PNG, JPEG, WEBP, GIF, WEBM, MP3, OGG, WAV).",
            code="unsupported_file_type",
        )
    if len(data) > settings.max_upload_bytes:
        raise ValidationAppError("Attachments must be 5 MB or smaller.", code="file_too_large")
    if not data:
        raise ValidationAppError("The uploaded file is empty.", code="empty_file")

    check = MAGIC_CHECKS.get(content_type)
    if check is None or not check(data):
        raise ValidationAppError(
            "The file content does not match its declared type.", code="file_signature_mismatch"
        )

    kind = "image" if content_type in IMAGE_TYPES else "voice"
    extension = IMAGE_TYPES.get(content_type) or AUDIO_TYPES.get(content_type) or ".bin"
    stored_name = f"tickets/{ticket_id}/{uuid.uuid4().hex}{extension}"
    target = media_root() / stored_name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)

    return {
        "stored_name": stored_name,
        "original_name": _safe_name(original_name or "attachment"),
        "content_type": content_type,
        "size_bytes": len(data),
        "kind": kind,
    }


def attachment_path(stored_name: str) -> Path:
    root = media_root()
    candidate = (root / stored_name).resolve()
    if not str(candidate).startswith(str(root)):
        raise ValidationAppError("Invalid attachment path.", code="invalid_path")
    if not candidate.exists():
        raise ValidationAppError("That attachment is no longer available.", code="attachment_missing")
    return candidate


def delete_ticket_folder(ticket_id: str) -> None:
    folder = media_root() / "tickets" / ticket_id
    if folder.exists() and str(folder.resolve()).startswith(str(media_root())):
        for file in folder.glob("*"):
            if file.is_file():
                file.unlink(missing_ok=True)
        folder.rmdir()
