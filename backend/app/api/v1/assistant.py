"""LinkGuard Assistant endpoints (authenticated)."""
from __future__ import annotations

from fastapi import APIRouter, File, UploadFile
from fastapi.responses import FileResponse

from app.core.config import settings
from app.core.deps import CurrentUser, DbSession
from app.core.errors import NotFoundError, RateLimitError, ServiceUnavailableError, ValidationAppError
from app.core.rate_limit import check_rate_limit
from app.schemas.assistant import (
    AssistantChatRequest,
    AssistantImageOut,
    AssistantImageGenerateRequest,
    AssistantReplyOut,
    AssistantStatusOut,
)
from app.services import assistant_generation_service, assistant_media_service, assistant_service
from app.services.assistant_knowledge import SUGGESTED_QUESTIONS
from app.services.entitlement_service import access_payload, effective_ai_daily_limit
from app.services.screenshot_service import image_root, safe_path
from app.services.storage_service import AUDIO_TYPES, MAGIC_CHECKS

router = APIRouter(prefix="/assistant", tags=["Assistant"])

VOICE_NOTE = (
    "Voice messages need an approved speech-to-text provider. LinkGuard does not send audio anywhere "
    "until that provider and its terms are approved, so transcription is not available yet."
)


@router.get("/status", response_model=AssistantStatusOut)
def status(db: DbSession, user: CurrentUser) -> dict:
    payload = assistant_service.status_payload()
    access = access_payload(db, user.id)
    payload.update(
        {
            "daily_limit": effective_ai_daily_limit(db, user.id),
            "access_level": access["access_level"],
            "suggestions": SUGGESTED_QUESTIONS,
            "image_quota": assistant_media_service.quota_status(db, user.id),
            "voice_enabled": False,
            "voice_note": (
                "Live voice is disabled until real-time transcript monitoring, child-safety "
                "controls and the required privacy review are complete."
            ),

        }
    )
    return payload


@router.post("/chat", response_model=AssistantReplyOut)
def chat(payload: AssistantChatRequest, db: DbSession, user: CurrentUser) -> dict:
    if payload.image_id:
        image = assistant_media_service.get_image(db, image_id=payload.image_id, user_id=user.id)
        if image is None:
            raise NotFoundError(
                "That image is no longer available. Upload it again to ask about it.",
                code="image_not_found",
            )
        # No approved multimodal provider exists yet. Say so instead of pretending
        # the picture was understood.
        raise ServiceUnavailableError(
            "Your image was uploaded and stored privately, but no approved AI provider can read images "
            "yet. LinkGuard will not guess what the image shows. You can still ask a text question.",
            code="image_analysis_unavailable",
        )

    daily_limit = effective_ai_daily_limit(db, user.id)
    try:
        check_rate_limit("assistant:chat", user.id, daily_limit, 86_400)
    except RateLimitError as exc:
        raise RateLimitError(
            f"You have reached today's LinkGuard Assistant limit ({daily_limit} questions). "
            "The limit resets tomorrow. The Learn Center and the rest of LinkGuard stay available.",
            retry_after=exc.retry_after,
        ) from exc
    return assistant_service.chat(
        db,
        user,
        message=payload.message,
        history=[turn.model_dump() for turn in payload.history],
        scan_id=payload.scan_id,
    )


@router.get("/images/quota")
def image_quota(db: DbSession, user: CurrentUser) -> dict:
    return assistant_media_service.quota_status(db, user.id)


@router.post("/images/generate", response_model=AssistantImageOut, status_code=201)
def generate_image(
    payload: AssistantImageGenerateRequest,
    db: DbSession,
    user: CurrentUser,
) -> dict:
    """Generate one image through the configured, gated OpenAI image provider."""
    return assistant_generation_service.generate_image(
        db,
        user_id=user.id,
        prompt=payload.prompt,
    )


@router.post("/images", response_model=AssistantImageOut, status_code=201)
def upload_image(db: DbSession, user: CurrentUser, file: UploadFile = File(...)) -> dict:
    if file.content_type and not file.content_type.lower().startswith("image/"):
        raise ValidationAppError(
            "Choose an image file (PNG, JPEG, WEBP or GIF).", code="unsupported_file_type"
        )
    data = file.file.read(settings.assistant_image_max_bytes + 1)
    check_rate_limit("assistant:image-upload", user.id, 20, 3600)
    saved = assistant_media_service.save_image(
        db, user_id=user.id, data=data, declared_type=file.content_type or ""
    )
    record = saved["image"]
    return {
        "id": record.id,
        "width": record.width,
        "height": record.height,
        "uploaded_at": record.created_at,
        "expires_at": record.expires_at,
        "image_url": f"/api/v1/assistant/images/{record.id}",
        "quota": saved["quota"],
    }


@router.get("/images/{image_id}")
def read_image(image_id: str, db: DbSession, user: CurrentUser) -> FileResponse:
    record = assistant_media_service.get_image(db, image_id=image_id, user_id=user.id)
    if record is None:
        raise NotFoundError("That image is no longer available.", code="image_not_found")
    path = safe_path(image_root(), record.stored_name)
    if not path.exists():
        raise NotFoundError("That image is no longer available.", code="image_not_found")
    return FileResponse(
        path,
        media_type=record.content_type,
        headers={
            "Cache-Control": "no-store, private",
            "Content-Disposition": "inline",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.delete("/images/{image_id}")
def delete_image(image_id: str, db: DbSession, user: CurrentUser) -> dict:
    record = assistant_media_service.get_image(db, image_id=image_id, user_id=user.id)
    if record is None:
        return {"message": "No image to remove."}
    assistant_media_service.delete_image(db, record)
    return {"message": "Image deleted."}


@router.post("/voice")
def upload_voice(user: CurrentUser, file: UploadFile = File(...)) -> dict:
    """Validate a recorded clip, then report that transcription is unavailable.

    Nothing is stored or sent: without an approved speech provider there is no
    honest way to turn the audio into a question.
    """
    content_type = (file.content_type or "").split(";")[0].strip().lower()
    if content_type not in AUDIO_TYPES:
        raise ValidationAppError(
            "Use a recorded audio clip in a supported format.", code="unsupported_file_type"
        )
    data = file.file.read(settings.max_upload_bytes + 1)
    if len(data) > settings.max_upload_bytes:
        limit_mb = max(1, settings.max_upload_bytes // (1024 * 1024))
        raise ValidationAppError(f"Voice messages must be {limit_mb} MB or smaller.", code="file_too_large")
    check = MAGIC_CHECKS.get(content_type)
    if not data or check is None or not check(data):
        raise ValidationAppError(
            "The audio content does not match its declared type.", code="file_signature_mismatch"
        )
    raise ServiceUnavailableError(VOICE_NOTE, code="transcription_unavailable")
