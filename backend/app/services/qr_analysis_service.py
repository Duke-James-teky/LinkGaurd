"""QR code decoding and payload classification.

Images are decoded in memory and never written to disk. The destination is
returned to the user for inspection; it is scanned through the normal LinkGuard
engine and never opened automatically.
"""
from __future__ import annotations

import asyncio
import re
from urllib.parse import urlsplit

from app.core.errors import ValidationAppError

MAX_IMAGE_BYTES = 5 * 1024 * 1024
ALLOWED_IMAGE_TYPES = {"image/png", "image/jpeg", "image/jpg", "image/webp", "image/bmp"}

MAGIC_SIGNATURES = (
    (b"\x89PNG\r\n\x1a\n", "image/png"),
    (b"\xff\xd8\xff", "image/jpeg"),
    (b"BM", "image/bmp"),
)
TEXT_PAYLOAD_PREFIXES = ("wifi:", "mailto:", "tel:", "sms:", "smsto:", "bitcoin:", "ethereum:", "geo:", "mecard:")


def sniff_image_type(data: bytes) -> str | None:
    for signature, mime in MAGIC_SIGNATURES:
        if data.startswith(signature):
            return mime
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


def _decode_sync(data: bytes) -> tuple[str | None, float | None]:
    try:
        import cv2  # imported lazily: optional native dependency
        import numpy as np
    except ImportError:  # pragma: no cover - deployment dependent
        return None, None

    buffer = np.frombuffer(data, dtype=np.uint8)
    image = cv2.imdecode(buffer, cv2.IMREAD_COLOR)
    if image is None:
        return None, None

    detector = cv2.QRCodeDetector()
    try:
        value, points, _ = detector.detectAndDecode(image)
        if value:
            return str(value), 0.95 if points is not None else 0.8
    except cv2.error:  # pragma: no cover - malformed image
        pass

    try:
        success, values, _, _ = detector.detectAndDecodeMulti(image)
        if success:
            for candidate in values:
                if candidate:
                    return str(candidate), 0.9
    except (cv2.error, AttributeError):  # pragma: no cover
        pass
    return None, None


async def decode_qr_image(data: bytes, content_type: str | None) -> str:
    if not data:
        raise ValidationAppError("Upload a QR code image.", code="empty_upload")
    if len(data) > MAX_IMAGE_BYTES:
        raise ValidationAppError("Images must be 5 MB or smaller.", code="file_too_large")

    sniffed = sniff_image_type(data)
    if sniffed is None or (content_type and content_type.split(";")[0].lower() not in ALLOWED_IMAGE_TYPES):
        raise ValidationAppError("Upload a PNG, JPEG, WEBP or BMP image.", code="invalid_image_type")

    payload, _confidence = await asyncio.to_thread(_decode_sync, data)
    if not payload:
        raise ValidationAppError(
            "No QR code could be read from that image. Try a sharper photo with the code filling the frame.",
            code="qr_not_found",
        )
    return payload.strip()


def classify_payload(payload: str) -> str:
    lowered = payload.strip().lower()
    if lowered.startswith(("http://", "https://")):
        return "url"
    if lowered.startswith(TEXT_PAYLOAD_PREFIXES):
        return "action"
    if lowered.startswith(("javascript:", "data:", "file:")):
        return "dangerous"
    if re.match(r"^[a-z0-9.-]+\.[a-z]{2,}(/|$)", lowered):
        return "url"
    return "text"


def describe_payload(payload: str, payload_type: str) -> str | None:
    if payload_type == "url":
        return None
    if payload_type == "dangerous":
        return (
            "This QR code contains an executable or data payload rather than a normal web link. "
            "LinkGuard will not process it. Do not open it in any application."
        )
    if payload.startswith("WIFI:"):
        return (
            "This QR code configures a Wi-Fi connection instead of opening a website. Only join "
            "networks you trust; rogue hotspots can intercept traffic."
        )
    if payload.lower().startswith(("bitcoin:", "ethereum:")):
        return "This QR code starts a cryptocurrency payment. Verify the recipient address independently."
    if payload.lower().startswith(("tel:", "sms:", "smsto:", "mailto:")):
        return "This QR code starts a call, message or email. Check the destination number or address first."
    return "This QR code contains text rather than a link. Treat unexpected QR codes as untrusted."


def normalise_payload_url(payload: str) -> str:
    text = payload.strip()
    if not text.lower().startswith(("http://", "https://")):
        text = "https://" + text
    parsed = urlsplit(text)
    if not parsed.hostname:
        raise ValidationAppError("That QR code does not contain a valid web address.", code="qr_invalid_url")
    return text
