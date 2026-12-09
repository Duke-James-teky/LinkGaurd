"""Transactional email delivery through the Brevo HTTP API."""
from __future__ import annotations

import httpx

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)
BREVO_EMAIL_ENDPOINT = "https://api.brevo.com/v3/smtp/email"


def email_configured() -> bool:
    return bool(settings.brevo_api_key and settings.brevo_sender_email)


async def send_email(to: str, subject: str, body: str) -> bool:
    """Send a plain-text transactional email through Brevo."""
    if not email_configured():
        logger.warning("Brevo email is not configured; transactional message was not sent.")
        return False

    payload: dict = {
        "sender": {
            "name": settings.brevo_sender_name,
            "email": settings.brevo_sender_email,
        },
        "to": [{"email": to}],
        "subject": subject,
        "textContent": body,
    }
    if settings.brevo_reply_to_email:
        payload["replyTo"] = {
            "email": settings.brevo_reply_to_email,
            "name": settings.brevo_sender_name,
        }

    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(20.0)) as client:
            response = await client.post(
                BREVO_EMAIL_ENDPOINT,
                headers={
                    "api-key": settings.brevo_api_key,
                    "accept": "application/json",
                    "content-type": "application/json",
                },
                json=payload,
            )
            response.raise_for_status()
        return True
    except httpx.HTTPStatusError as exc:
        logger.error("Brevo rejected a transactional email (HTTP %s).", exc.response.status_code)
        return False
    except httpx.HTTPError:
        logger.exception("Brevo transactional email request failed.")
        return False


def verification_email(name: str, token: str) -> str:
    link = f"{settings.frontend_url.rstrip('/')}/verify-email?token={token}"
    return (
        f"Hi {name},\n\n"
        "Confirm your LinkGuard email address to secure your account:\n"
        f"{link}\n\n"
        "This link expires in 24 hours. If you did not create an account, ignore this email.\n\n"
        "— LinkGuard"
    )


def reset_email(name: str, token: str) -> str:
    link = f"{settings.frontend_url.rstrip('/')}/reset-password?token={token}"
    return (
        f"Hi {name},\n\n"
        "Use the link below to choose a new LinkGuard password:\n"
        f"{link}\n\n"
        "The link expires in 60 minutes. If you did not request a reset, you can ignore this email; "
        "your password will not change.\n\n"
        "— LinkGuard"
    )
