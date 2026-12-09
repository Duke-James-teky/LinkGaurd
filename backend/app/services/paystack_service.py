"""Paystack API integration for LinkGuard subscriptions.

All monetary amounts are NGN kobo. The browser only receives Paystack's
hosted authorization URL; the secret key stays on the API server. Browser
redirects are never treated as proof of payment.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import logging
import re
import time
from typing import Any
from urllib.parse import urlparse

import httpx

from app.core.config import settings
from app.core.errors import ServiceUnavailableError, ValidationAppError

logger = logging.getLogger(__name__)
PAYSTACK_API_BASE = "https://api.paystack.co"


class PaystackConfigurationError(ServiceUnavailableError):
    """Paystack is not configured for the current environment."""


class PaystackProviderError(ServiceUnavailableError):
    """Paystack could not complete the requested operation."""


def _validate_configuration() -> None:
    if settings.paystack_base_url.rstrip("/") != PAYSTACK_API_BASE:
        raise PaystackConfigurationError("Paystack API URL must be the official HTTPS endpoint.")
    parsed = urlparse(settings.paystack_base_url)
    if parsed.scheme != "https" or parsed.hostname != "api.paystack.co":
        raise PaystackConfigurationError("Paystack API URL must use HTTPS and api.paystack.co.")

    secret = settings.paystack_secret_key.strip()
    public = settings.paystack_public_key.strip()
    if settings.environment == "production":
        if not secret.startswith("sk_live_") or not public.startswith("pk_live_"):
            raise PaystackConfigurationError("Live Paystack keys are required in production.")
    else:
        if not (secret.startswith("sk_test_") or secret.startswith("sk_live_")):
            raise PaystackConfigurationError("A valid Paystack secret key is required.")
        if not (public.startswith("pk_test_") or public.startswith("pk_live_")):
            raise PaystackConfigurationError("A valid Paystack public key is required.")
        if secret.startswith("sk_test_") != public.startswith("pk_test_"):
            raise PaystackConfigurationError("Paystack public and secret keys must use the same mode.")


def is_configured() -> bool:
    try:
        _validate_configuration()
        return True
    except PaystackConfigurationError:
        return False


def _request(method: str, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    _validate_configuration()
    headers = {
        "Authorization": f"Bearer {settings.paystack_secret_key.strip()}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    try:
        with httpx.Client(timeout=settings.paystack_timeout, follow_redirects=False) as client:
            response = client.request(
                method,
                f"{PAYSTACK_API_BASE}{path}",
                headers=headers,
                json=payload,
            )
    except httpx.HTTPError:
        logger.exception("Paystack request failed for %s %s", method, path)
        raise PaystackProviderError("The payment provider could not be reached. Please try again.") from None

    try:
        body = response.json()
    except ValueError:
        raise PaystackProviderError("The payment provider returned an invalid response.") from None

    if response.is_error or not isinstance(body, dict) or body.get("status") is not True:
        logger.warning("Paystack rejected %s %s (HTTP %s)", method, path, response.status_code)
        raise PaystackProviderError("Paystack could not process this payment request.")

    data = body.get("data")
    if not isinstance(data, dict):
        raise PaystackProviderError("The payment provider returned an incomplete response.")
    return data


def initialize_transaction(
    *,
    email: str,
    amount_kobo: int,
    reference: str,
    callback_url: str,
    metadata: dict[str, Any],
) -> dict[str, Any]:
    if not email or amount_kobo <= 0 or not reference:
        raise ValidationAppError("The checkout details are incomplete.", code="invalid_checkout")
    callback = urlparse(callback_url)
    frontend = urlparse(settings.frontend_url)
    expected_scheme = "https" if settings.environment == "production" else frontend.scheme
    if (
        callback.scheme != expected_scheme
        or callback.netloc.lower() != frontend.netloc.lower()
        or callback.path != "/app/premium/callback"
        or callback.query
        or callback.fragment
        or frontend.path not in ("", "/")
    ):
        raise ValidationAppError(
            "The Paystack callback must be the LinkGuard Premium callback on the configured frontend origin.",
            code="invalid_callback_url",
        )
    if settings.environment == "production" and not settings.paystack_webhook_secret:
        raise PaystackConfigurationError(
            "PAYSTACK_WEBHOOK_SECRET must be configured before live payments can open."
        )

    data = _request(
        "POST",
        "/transaction/initialize",
        {
            "email": email,
            "amount": amount_kobo,
            "currency": "NGN",
            "reference": reference,
            "callback_url": callback_url,
            "metadata": metadata,
            "channels": ["card", "bank", "ussd", "bank_transfer"],
        },
    )
    required = ("authorization_url", "access_code", "reference")
    if any(not data.get(key) for key in required):
        raise PaystackProviderError("Paystack did not return a complete checkout session.")
    if data["reference"] != reference:
        raise PaystackProviderError("Paystack returned an unexpected payment reference.")
    authorization = urlparse(str(data["authorization_url"]))
    if (
        authorization.scheme != "https"
        or authorization.hostname != "checkout.paystack.com"
        or authorization.username
        or authorization.password
    ):
        raise PaystackProviderError("Paystack returned an untrusted checkout URL.")
    return data


def verify_transaction(reference: str) -> dict[str, Any]:
    if not re.fullmatch(r"[A-Za-z0-9.=\-]{4,120}", reference or ""):
        raise ValidationAppError("The payment reference is invalid.", code="invalid_reference")
    return _request("GET", f"/transaction/verify/{reference}")


def verify_webhook_signature(raw_body: bytes, signature: str | None) -> bool:
    """Verify Paystack timestamped signatures and the deprecated legacy header.

    The current header contains a Unix timestamp and one or more versioned
    HMAC-SHA512 signatures over the timestamp, a period, and the exact body.
    """
    if not signature:
        return False

    secret = settings.paystack_webhook_secret.strip()
    if signature.startswith("t="):
        if not secret:
            return False

        fields: dict[str, list[str]] = {}
        for part in signature.split(","):
            key, separator, value = part.strip().partition("=")
            if separator:
                fields.setdefault(key, []).append(value)

        timestamps = fields.get("t", [])
        signatures = fields.get("v1", [])
        if len(timestamps) != 1 or not signatures:
            return False

        try:
            timestamp = int(timestamps[0])
        except (TypeError, ValueError):
            return False

        if abs(int(time.time()) - timestamp) > 300:
            return False

        signed = str(timestamp).encode("ascii") + b"." + raw_body
        expected = hmac.new(secret.encode("utf-8"), signed, hashlib.sha512).hexdigest()
        for item in signatures:
            key_id, separator, digest = item.partition(":")
            if (
                separator
                and re.fullmatch(r"whk_[A-Za-z0-9_-]{1,64}", key_id)
                and re.fullmatch(r"[0-9a-fA-F]{128}", digest)
                and hmac.compare_digest(expected, digest.lower())
            ):
                return True
        return False

    # Compatibility for Paystack deprecated X-Paystack-Signature headers.
    legacy_secret = settings.paystack_secret_key.strip()
    if not legacy_secret:
        return False
    expected = hmac.new(legacy_secret.encode("utf-8"), raw_body, hashlib.sha512).hexdigest()
    return hmac.compare_digest(expected, signature.strip().lower())

def parse_webhook(raw_body: bytes) -> dict[str, Any]:
    try:
        payload = json.loads(raw_body.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        raise ValidationAppError("The Paystack webhook body is invalid.", code="invalid_webhook") from None
    if not isinstance(payload, dict) or not isinstance(payload.get("data"), dict):
        raise ValidationAppError("The Paystack webhook body is invalid.", code="invalid_webhook")
    return payload
