"""Brevo transactional email and SMS delivery.

This module is deliberately server-side: the API key is never returned to the
browser or included in client configuration.
"""
from __future__ import annotations

import html
import logging
import re

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)
SMS_ENDPOINT = "https://api.brevo.com/v3/transactionalSMS/send"


def _headers() -> dict[str, str]:
    return {
        "accept": "application/json",
        "api-key": settings.brevo_api_key.strip(),
        "content-type": "application/json",
    }


def send_transactional_email(recipient: str, subject: str, body: str) -> bool:
    if not settings.brevo_email_configured:
        return False

    escaped = html.escape(body).replace("\n", "<br>\n")
    payload: dict = {
        "sender": {
            "name": settings.brevo_sender_name.strip() or "LinkGuard",
            "email": settings.brevo_sender_email.strip(),
        },
        "to": [{"email": recipient}],
        "subject": subject,
        "textContent": body,
        "htmlContent": (
            '<div style="font-family:Arial,sans-serif;line-height:1.65;color:#172033">'
            '<div style="font-weight:700;font-size:20px;color:#0f766e">LinkGuard</div>'
            f'<div style="margin-top:20px">{escaped}</div>'
            '<p style="margin-top:24px;color:#64748b;font-size:12px">'
            "Check Before You Click. Stay Ahead of Online Threats.</p></div>"
        ),
    }
    if settings.brevo_reply_to_email.strip():
        payload["replyTo"] = {"email": settings.brevo_reply_to_email.strip()}

    try:
        with httpx.Client(timeout=12.0, follow_redirects=False) as client:
            response = client.post(settings.brevo_api_url, headers=_headers(), json=payload)
            response.raise_for_status()
        logger.info("Brevo accepted a transactional email.")
        return True
    except httpx.HTTPStatusError as exc:
        logger.error("Brevo email rejected (HTTP %s).", exc.response.status_code)
        return False
    except httpx.HTTPError:
        logger.exception("Brevo email request could not be completed.")
        return False


def send_transactional_sms(recipient: str, content: str) -> bool:
    """Send one opt-in transactional SMS to an E.164 phone number."""
    phone = recipient.strip()
    if not re.fullmatch(r"\+[1-9][0-9]{7,14}", phone):
        logger.warning("SMS was not sent because the recipient is not a valid E.164 number.")
        return False
    if not settings.brevo_api_key.strip() or not settings.brevo_sms_sender.strip():
        logger.info("Brevo SMS is not configured; skipping transactional SMS.")
        return False

    sender = settings.brevo_sms_sender.strip()
    if len(sender) > 11:
        logger.error("Brevo SMS sender name must not exceed 11 characters.")
        return False
    payload = {
        "sender": sender,
        "recipient": phone.lstrip("+"),
        "content": content[:600],
        "type": "transactional",
    }
    try:
        with httpx.Client(timeout=8.0, follow_redirects=False) as client:
            response = client.post(SMS_ENDPOINT, headers=_headers(), json=payload)
            response.raise_for_status()
        logger.info("Brevo accepted a transactional SMS.")
        return True
    except httpx.HTTPStatusError as exc:
        logger.error("Brevo SMS rejected (HTTP %s).", exc.response.status_code)
        return False
    except httpx.HTTPError:
        logger.exception("Brevo SMS request could not be completed.")
        return False
