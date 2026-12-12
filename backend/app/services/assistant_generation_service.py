"""OpenAI image generation for the LinkGuard Assistant.

Generated images use the same private, expiring media store and per-user image
quota as uploaded assistant images. Provider credentials never leave the API.
"""
from __future__ import annotations

import base64
import binascii

import httpx
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import ServiceUnavailableError, ValidationAppError
from app.core.logging import get_logger
from app.services import assistant_media_service

logger = get_logger(__name__)


def _provider_error(status_code: int) -> ServiceUnavailableError:
    if status_code == 429:
        return ServiceUnavailableError(
            "The image service has reached its current usage or rate limit. Please try again later.",
            code="ai_quota_exhausted",
        )
    if status_code in (401, 403):
        return ServiceUnavailableError(
            "The image service rejected the server credentials. An administrator must check the private provider configuration.",
            code="ai_configuration_error",
        )
    if status_code == 404:
        return ServiceUnavailableError(
            "The configured image model is not available to this project. Check model access in the provider dashboard.",
            code="ai_model_unavailable",
        )
    if status_code in (500, 502, 503, 504):
        return ServiceUnavailableError(
            "The image service is temporarily unavailable. Please try again.",
            code="ai_provider_unavailable",
        )
    return ServiceUnavailableError(
        "The image could not be generated. Please revise the prompt and try again.",
        code="ai_image_generation_failed",
    )


def _moderate_prompt(prompt: str) -> None:
    """Fail closed when the text moderation service is not reachable."""
    try:
        with httpx.Client(
            base_url=settings.openai_base_url.rstrip("/"),
            timeout=settings.ai_assistant_timeout_seconds,
            trust_env=False,
            headers={"Authorization": f"Bearer {settings.openai_api_key}"},
        ) as client:
            response = client.post(
                "/moderations",
                json={
                    "model": settings.openai_moderation_model,
                    "input": prompt,
                },
            )
    except httpx.TimeoutException as exc:
        raise ServiceUnavailableError(
            "The safety check took too long. Please try again.", code="ai_moderation_unavailable"
        ) from exc
    except httpx.HTTPError as exc:
        logger.warning("Image prompt moderation request failed: %s", type(exc).__name__)
        raise ServiceUnavailableError(
            "The safety check is temporarily unavailable. Please try again.",
            code="ai_moderation_unavailable",
        ) from exc

    if response.status_code >= 400:
        logger.warning("Image prompt moderation failed (status=%s)", response.status_code)
        raise ServiceUnavailableError(
            "The safety check is temporarily unavailable. Please try again.",
            code="ai_moderation_unavailable",
        )
    try:
        results = response.json().get("results") or []
        flagged = bool(results and results[0].get("flagged"))
    except (AttributeError, IndexError, TypeError, ValueError) as exc:
        logger.warning("Image prompt moderation response could not be parsed: %s", type(exc).__name__)
        raise ServiceUnavailableError(
            "The safety check returned an unreadable response.", code="ai_moderation_unavailable"
        ) from exc
    if flagged:
        raise ValidationAppError(
            "That image request cannot be completed. Please try a different, age-appropriate prompt.",
            code="ai_content_blocked",
        )


def generate_image(db: Session, *, user_id: str, prompt: str) -> dict:
    """Generate one moderated image, then save it privately with an expiry."""
    prompt = (prompt or "").strip()
    if len(prompt) < 3:
        raise ValidationAppError("Describe the image you want to create.", code="prompt_required")
    if len(prompt) > 3000:
        raise ValidationAppError("Please keep the image description under 3,000 characters.", code="prompt_too_long")

    if not settings.ai_assistant_enabled:
        raise ServiceUnavailableError("The LinkGuard Assistant is switched off.", code="assistant_disabled")
    if settings.ai_provider_name != "openai" or not settings.openai_api_key.strip():
        raise ServiceUnavailableError(
            "Image generation is unavailable because the approved AI provider is not configured.",
            code="ai_not_configured",
        )
    if not settings.ai_image_generation_enabled:
        raise ServiceUnavailableError(
            "Image generation is not enabled for this LinkGuard deployment yet.",
            code="ai_image_generation_disabled",
        )

    _moderate_prompt(prompt)
    assistant_media_service.consume_quota(db, user_id)
    try:
        try:
            with httpx.Client(
                base_url=settings.openai_base_url.rstrip("/"),
                timeout=max(settings.ai_assistant_timeout_seconds, 90.0),
                trust_env=False,
                headers={
                    "Authorization": f"Bearer {settings.openai_api_key}",
                    "Content-Type": "application/json",
                },
            ) as client:
                response = client.post(
                    "/images/generations",
                    json={
                        "model": settings.openai_image_model,
                        "prompt": prompt,
                        "n": 1,
                        "size": "1024x1024",
                        "quality": "medium",
                        "complexity": "medium",
                        "output_format": "png",
                        "background": "auto",
                    },
                )
        except httpx.TimeoutException as exc:
            raise ServiceUnavailableError(
                "Image generation took too long. Please try again.", code="ai_timeout"
            ) from exc
        except httpx.HTTPError as exc:
            logger.warning("OpenAI image generation request failed: %s", type(exc).__name__)
            raise ServiceUnavailableError(
                "The image service could not be reached. Please try again.", code="ai_unreachable"
            ) from exc

        if response.status_code >= 400:
            logger.warning("OpenAI image generation failed (status=%s)", response.status_code)
            raise _provider_error(response.status_code)

        try:
            images = response.json().get("data") or []
            encoded = images[0]["b64_json"]
            image_bytes = base64.b64decode(encoded, validate=True)
        except (AttributeError, IndexError, KeyError, TypeError, ValueError, binascii.Error) as exc:
            logger.warning("OpenAI image response could not be parsed: %s", type(exc).__name__)
            raise ServiceUnavailableError(
                "The image service returned an unreadable result.", code="ai_invalid_response"
            ) from exc

        if not image_bytes or len(image_bytes) > settings.assistant_image_max_bytes:
            raise ServiceUnavailableError(
                "The generated image is larger than LinkGuard's current storage limit.",
                code="ai_image_too_large",
            )

        saved = assistant_media_service.save_image(
            db,
            user_id=user_id,
            data=image_bytes,
            declared_type="image/png",
            consume_quota_slot=False,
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
            "prompt": prompt,
            "model": settings.openai_image_model,
        }
    except Exception:
        assistant_media_service.refund_quota(db, user_id)
        raise
