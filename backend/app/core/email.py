"""Transactional email delivery through Brevo, with a development-only SMTP fallback."""
from __future__ import annotations

import asyncio
import smtplib
from email.message import EmailMessage

from app.core.config import settings
from app.core.logging import get_logger
from app.services.brevo_service import send_transactional_email

logger = get_logger(__name__)


def _smtp_configured() -> bool:
    return bool(settings.smtp_host.strip() and settings.smtp_from.strip())


def email_configured() -> bool:
    if settings.brevo_email_configured:
        return True
    return settings.environment != "production" and _smtp_configured()


def _send_smtp_sync(to: str, subject: str, body: str) -> bool:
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
        with smtplib.SMTP(
            settings.smtp_host,
            settings.smtp_port,
            timeout=settings.smtp_timeout,
        ) as smtp:
            smtp.ehlo()
            if settings.smtp_use_tls:
                smtp.starttls()
                smtp.ehlo()
            if settings.smtp_username:
                smtp.login(settings.smtp_username, settings.smtp_password)
            smtp.send_message(message)
        return True
    except (OSError, smtplib.SMTPException):
        logger.exception("Development SMTP email delivery failed.")
        return False


async def send_email(to: str, subject: str, body: str) -> bool:
    if settings.brevo_email_configured:
        return await asyncio.to_thread(send_transactional_email, to, subject, body)

    # SMTP is intentionally restricted to local development. Production email
    # must use the configured transactional provider and verified sender.
    if settings.environment != "production" and _smtp_configured():
        return await asyncio.to_thread(_send_smtp_sync, to, subject, body)

    logger.warning("Email is not configured; the message '%s' was not delivered.", subject)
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
