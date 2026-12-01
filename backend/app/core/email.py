"""Transactional email delivery.

Email is optional. When SMTP is not configured, tokens are surfaced only in
non-production environments for local development; production responses never
contain secrets.
"""
from __future__ import annotations

import asyncio
import smtplib
from email.message import EmailMessage

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


def email_configured() -> bool:
    return bool(settings.smtp_host and settings.smtp_from)


def _send_sync(to: str, subject: str, body: str) -> bool:
    message = EmailMessage()
    message["From"] = (
        f"{settings.smtp_from_name} <{settings.smtp_from}>"
        if settings.smtp_from_name
        else settings.smtp_from
    )
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)
    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=settings.smtp_timeout) as smtp:
            smtp.ehlo()
            if settings.smtp_use_tls:
                smtp.starttls()
                smtp.ehlo()
            if settings.smtp_username:
                smtp.login(settings.smtp_username, settings.smtp_password)
            smtp.send_message(message)
        return True
    except Exception as exc:  # pragma: no cover - environment dependent
        logger.warning("Email delivery failed to %s: %s", to, exc)
        return False


async def send_email(to: str, subject: str, body: str) -> bool:
    if not email_configured():
        logger.info("Email not configured; skipping '%s' for %s", subject, to)
        return False
    return await asyncio.to_thread(_send_sync, to, subject, body)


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
