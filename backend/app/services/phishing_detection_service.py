"""Phishing patterns found in page text and forms."""
from __future__ import annotations

import re

from app.services.finding import Finding
from app.services.url_analysis_service import URGENCY_WORDS

CREDENTIAL_WORDS = (
    "password", "passcode", "pin", "card number", "cvv", "security code",
    "seed phrase", "recovery phrase", "private key", "one-time password", "otp",
)

REQUEST_WORDS = (
    "verify your account", "confirm your identity", "update your payment",
    "unlock your account", "reactivate", "re-verify", "confirm your details",
    "sign in to continue", "your account will be closed", "account suspended",
)


def detect_from_page(host: str, title: str, text: str, forms: list[dict], scripts: list[str]) -> list[Finding]:
    findings: list[Finding] = []
    haystack = f"{title} {text}".lower()

    matched_urgency = [phrase for phrase in URGENCY_WORDS if phrase in haystack]
    if matched_urgency:
        findings.append(
            Finding(
                category="phishing",
                code="urgency_pressure",
                severity="medium",
                title="Pressure or urgency language detected",
                description=(
                    "The page uses urgency to rush visitors into acting: "
                    + ", ".join(matched_urgency[:4])
                    + ". Legitimate organisations rarely threaten immediate account loss by link."
                ),
                score=12,
                recommendation="Pause. Contact the organisation through its official app or phone number.",
                evidence={"phrases": matched_urgency[:6]},
                source="phishing_detection",
            )
        )

    matched_requests = [phrase for phrase in REQUEST_WORDS if phrase in haystack]
    matched_credentials = [word for word in CREDENTIAL_WORDS if word in haystack]
    if matched_requests or (matched_credentials and forms):
        findings.append(
            Finding(
                category="phishing",
                code="credential_request",
                severity="high",
                title="Page asks for sensitive account information",
                description=(
                    "The content requests credentials or account confirmation"
                    + (": " + ", ".join((matched_requests + matched_credentials)[:5]) if matched_requests or matched_credentials else "")
                    + ". Treat unexpected credential requests as phishing."
                ),
                score=20,
                recommendation="Never enter passwords, card details, OTPs or recovery phrases on a page reached from a link.",
                evidence={"requests": matched_requests[:5], "credential_terms": matched_credentials[:5]},
                source="phishing_detection",
            )
        )

    password_forms = [form for form in forms if form.get("has_password")]
    if password_forms:
        external = [form for form in password_forms if form.get("external_action")]
        severity = "critical" if external else "medium"
        findings.append(
            Finding(
                category="phishing",
                code="password_form_external" if external else "password_form",
                severity=severity,
                title="Login form submits to a different domain" if external else "Page contains a password field",
                description=(
                    "A password field on this page sends data to another domain ("
                    + ", ".join(sorted({form.get("action_host") or "unknown" for form in external}))
                    + "). This is a strong credential-harvesting indicator."
                    if external
                    else "The page includes a password input. Confirm the address is the official sign-in page before typing."
                ),
                score=26 if external else 8,
                recommendation="Close the page and sign in through the official app or a bookmark.",
                evidence={"forms": [{"action": form.get("action"), "action_host": form.get("action_host")} for form in password_forms][:3]},
                source="phishing_detection",
            )
        )

    obfuscated = [pattern for pattern in scripts if re.search(pattern, " ".join(scripts))]
    if obfuscated:
        findings.append(
            Finding(
                category="malware",
                code="obfuscated_javascript",
                severity="medium",
                title="Obfuscated JavaScript on the page",
                description=(
                    "The page contains script patterns often used to hide malicious behaviour. "
                    "LinkGuard does not execute any scripts it finds."
                ),
                score=12,
                recommendation="Avoid interacting with the page and never enable macros or paste scripts.",
                evidence={"patterns": obfuscated[:3]},
                source="website_content",
            )
        )

    return findings
