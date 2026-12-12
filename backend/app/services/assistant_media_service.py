"""Validated, private assistant images and the daily upload allowance.

The allowance is enforced here, on the server, with a conditional database
update, so a browser refresh, a second tab or a parallel request cannot exceed
it. The day is the UTC calendar day and the counter resets at 00:00 UTC.
"""
from __future__ import annotations

import io
import secrets
from datetime import timedelta

from PIL import Image, ImageOps, UnidentifiedImageError
from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import RateLimitError, ValidationAppError
from app.db.base import utcnow
from app.models.media import AssistantImage, AssistantImageQuota
from app.services.screenshot_service import image_root, purge_expired, safe_path

ALLOWED_FORMATS = {"PNG": "image/png", "JPEG": "image/jpeg", "WEBP": "image/webp", "GIF": "image/png"}


def day_start():
    now = utcnow()
    return now.replace(hour=0, minute=0, second=0, microsecond=0)


def reset_at():
    return day_start() + timedelta(days=1)


def daily_limit() -> int:
    """One central number. The owner can raise it in the environment."""
    return max(1, int(settings.free_ai_image_daily_limit))


def quota_status(db: Session, user_id: str) -> dict:
    row = db.scalar(
        select(AssistantImageQuota).where(
            AssistantImageQuota.user_id == user_id, AssistantImageQuota.day == day_start().date()
        )
    )
    used = int(row.used) if row else 0
    limit = daily_limit()
    return {
        "used": used,
        "limit": limit,
        "remaining": max(0, limit - used),
        "resets_at": reset_at(),
        "rule": "Accepted image uploads per user per UTC day.",
    }


def consume_quota(db: Session, user_id: str) -> dict:
    """Reserve one upload slot atomically, or raise a clear limit error."""
    limit = daily_limit()
    day = day_start().date()
    row = db.scalar(
        select(AssistantImageQuota).where(
            AssistantImageQuota.user_id == user_id, AssistantImageQuota.day == day
        )
    )
    if row is None:
        values = {"user_id": user_id, "day": day, "used": 0}
        dialect = db.get_bind().dialect.name
        if dialect == "postgresql":
            statement = pg_insert(AssistantImageQuota).values(**values).on_conflict_do_nothing(
                index_elements=["user_id", "day"]
            )
        elif dialect == "sqlite":
            statement = sqlite_insert(AssistantImageQuota).values(**values).on_conflict_do_nothing(
                index_elements=["user_id", "day"]
            )
        else:
            # A savepoint keeps the session usable if another request creates
            # the unique user/day row at the same time on another SQL backend.
            from sqlalchemy.exc import IntegrityError

            try:
                with db.begin_nested():
                    db.add(AssistantImageQuota(**values))
                    db.flush()
            except IntegrityError:
                pass
            statement = None
        if statement is not None:
            db.execute(statement)
        row = db.scalar(
            select(AssistantImageQuota).where(
                AssistantImageQuota.user_id == user_id, AssistantImageQuota.day == day
            )
        )
    result = db.execute(
        update(AssistantImageQuota)
        .where(AssistantImageQuota.id == row.id, AssistantImageQuota.used < limit)
        .values(used=AssistantImageQuota.used + 1)
    )
    if result.rowcount != 1:
        db.rollback()
        raise RateLimitError(
            f"You have used all {limit} image uploads for today. The allowance resets at 00:00 UTC.",
            retry_after=max(1, int((reset_at() - utcnow()).total_seconds())),
        )
    db.commit()
    db.refresh(row)
    return quota_status(db, user_id)


def process_image(data: bytes, declared_type: str) -> tuple[bytes, str, int, int]:
    """Validate the real bytes, strip metadata, and re-encode to a safe image."""
    if not data:
        raise ValidationAppError("The image file is empty.", code="empty_file")
    if len(data) > settings.assistant_image_max_bytes:
        limit_mb = max(1, settings.assistant_image_max_bytes // (1024 * 1024))
        raise ValidationAppError(f"Images must be {limit_mb} MB or smaller.", code="file_too_large")

    Image.MAX_IMAGE_PIXELS = settings.assistant_image_max_pixels
    try:
        with Image.open(io.BytesIO(data)) as probe:
            image_format = (probe.format or "").upper()
            if image_format not in ALLOWED_FORMATS:
                raise ValidationAppError(
                    "Use a PNG, JPEG, WEBP or GIF image.", code="unsupported_file_type"
                )
            if probe.width * probe.height > settings.assistant_image_max_pixels:
                raise ValidationAppError(
                    "That image has too many pixels. Use a smaller image.", code="image_too_large"
                )
            if max(probe.width, probe.height) > settings.assistant_image_max_side:
                raise ValidationAppError(
                    "That image is too wide or too tall. Use a smaller image.", code="image_too_large"
                )
            working = ImageOps.exif_transpose(probe)
            if working.mode not in ("RGB", "RGBA"):
                working = working.convert("RGBA" if "A" in working.getbands() else "RGB")
            if image_format == "GIF":
                working = working.convert("RGBA")
            cleaned = io.BytesIO()
            # Saving a fresh PNG drops EXIF, ICC and any embedded payload.
            working.save(cleaned, format="PNG", optimize=True)
    except UnidentifiedImageError:
        raise ValidationAppError(
            "The file content is not a supported image, whatever its name says.",
            code="file_signature_mismatch",
        ) from None
    except Image.DecompressionBombError:
        raise ValidationAppError(
            "That image is too large to process safely.", code="image_too_large"
        ) from None
    except ValidationAppError:
        raise
    except Exception:
        raise ValidationAppError("The image could not be read.", code="image_invalid") from None

    output = cleaned.getvalue()
    if len(output) > settings.assistant_image_max_bytes:
        raise ValidationAppError(
            "The cleaned image is still too large. Use a smaller image.", code="file_too_large"
        )
    return output, "image/png", working.width, working.height


def save_image(
    db: Session,
    *,
    user_id: str,
    data: bytes,
    declared_type: str,
    consume_quota_slot: bool = True,
) -> dict:
    if consume_quota_slot:
        consume_quota(db, user_id)
    try:
        cleaned, content_type, width, height = process_image(data, declared_type)
    except Exception:
        # A rejected upload must not silently consume the day's allowance.
        if consume_quota_slot:
            refund_quota(db, user_id)
        raise

    purge_expired(db, user_id=user_id)
    stored_name = f"{user_id[:8]}/{secrets.token_hex(16)}.png"
    target = safe_path(image_root(), stored_name)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(cleaned)

    record = AssistantImage(
        user_id=user_id,
        stored_name=stored_name,
        content_type=content_type,
        size_bytes=len(cleaned),
        width=width,
        height=height,
        expires_at=utcnow() + timedelta(hours=max(1, settings.assistant_image_ttl_hours)),
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return {"image": record, "quota": quota_status(db, user_id)}


def refund_quota(db: Session, user_id: str) -> None:
    row = db.scalar(
        select(AssistantImageQuota).where(
            AssistantImageQuota.user_id == user_id, AssistantImageQuota.day == day_start().date()
        )
    )
    if row is not None and row.used > 0:
        db.execute(
            update(AssistantImageQuota)
            .where(AssistantImageQuota.id == row.id, AssistantImageQuota.used > 0)
            .values(used=AssistantImageQuota.used - 1)
        )
        db.commit()


def get_image(db: Session, *, image_id: str, user_id: str) -> AssistantImage | None:
    image = db.scalar(
        select(AssistantImage).where(AssistantImage.id == image_id, AssistantImage.user_id == user_id)
    )
    if image is None:
        return None
    if image.expires_at <= utcnow():
        safe_path(image_root(), image.stored_name).unlink(missing_ok=True)
        db.delete(image)
        db.commit()
        return None
    return image


def delete_image(db: Session, image: AssistantImage) -> None:
    safe_path(image_root(), image.stored_name).unlink(missing_ok=True)
    db.delete(image)
    db.commit()
