"""Curated learning paths over the Learn Center categories.

Paths are code-defined so they can be reviewed with the content. They reference
real category slugs; a path with no matching published lesson is still returned
with zero lessons so a broken path is visible, never hidden.
"""
from __future__ import annotations

LEARNING_PATHS: list[dict] = [
    {
        "slug": "cybersecurity-fundamentals",
        "title": "Cybersecurity fundamentals",
        "description": (
            "Start here. Build the daily habits that stop most attacks: strong passwords, "
            "a second factor, email checks and calmer browsing."
        ),
        "level": "beginner",
        "icon": "shield",
        "categories": ["passwords", "mfa", "email-security", "safe-browsing"],
    },
    {
        "slug": "phishing-and-scams",
        "title": "Phishing and online scams",
        "description": (
            "Learn how fraudulent messages are written, why they work, and how to check one "
            "without clicking."
        ),
        "level": "beginner",
        "icon": "mail",
        "categories": ["phishing", "scam-messages", "delivery-scams"],
    },
    {
        "slug": "suspicious-urls",
        "title": "Understanding suspicious URLs",
        "description": (
            "Read an address like an analyst: the real domain, deceptive paths, look-alike "
            "sites and codes that hide the destination."
        ),
        "level": "intermediate",
        "icon": "link",
        "categories": ["suspicious-links", "fake-websites", "qr-phishing"],
    },
    {
        "slug": "social-engineering",
        "title": "Social engineering and manipulation",
        "description": (
            "Recognise the scripts that borrow authority, urgency and friendship, including "
            "fake jobs and investment groups."
        ),
        "level": "intermediate",
        "icon": "users",
        "categories": ["social-engineering", "fake-jobs", "investment-scams"],
    },
    {
        "slug": "money-and-payments",
        "title": "Payments, banking and online fraud",
        "description": (
            "Protect money and card details when you pay, bank or buy through social media."
        ),
        "level": "intermediate",
        "icon": "credit-card",
        "categories": ["payments", "banking-scams", "social-media-scams"],
    },
    {
        "slug": "devices-and-privacy",
        "title": "Devices, malware and privacy",
        "description": (
            "Understand malicious software, protect a phone, and limit what strangers can learn "
            "about you on shared networks."
        ),
        "level": "advanced",
        "icon": "smartphone",
        "categories": ["malware", "mobile-security", "privacy", "public-wifi"],
    },
    {
        "slug": "identity-and-trust",
        "title": "Digital identity and online trust",
        "description": (
            "Recover a hijacked account, respond to impersonation, and decide when an online "
            "identity can be trusted."
        ),
        "level": "advanced",
        "icon": "fingerprint",
        "categories": ["account-takeover", "identity-protection", "online-impersonation"],
    },
]


def path_by_slug(slug: str) -> dict | None:
    return next((item for item in LEARNING_PATHS if item["slug"] == slug), None)


def all_category_slugs() -> list[str]:
    seen: list[str] = []
    for path in LEARNING_PATHS:
        for slug in path["categories"]:
            if slug not in seen:
                seen.append(slug)
    return seen


# What a learner can do after finishing each path. Kept next to the path
# definitions so a content change and its promise stay together.
PATH_OBJECTIVES: dict[str, list[str]] = {
    "cybersecurity-fundamentals": [
        "Set a unique passphrase and a second factor on your most important accounts.",
        "Spot a suspicious sender, subject line and link in everyday email.",
        "Explain why a padlock alone does not make a site trustworthy.",
    ],
    "phishing-and-scams": [
        "Name the four signs of a fraudulent message.",
        "Check a link without opening it.",
        "Report a scam and recover an account that was targeted.",
    ],
    "suspicious-urls": [
        "Find the real domain in a long or deceptive address.",
        "Recognise typosquatting, look-alike characters and URL shorteners.",
        "Decide when a QR code needs extra care.",
    ],
    "social-engineering": [
        "Describe how authority, urgency and trust are used against people.",
        "Recognise fake job and investment offers.",
        "Verify a request through a channel you chose.",
    ],
    "money-and-payments": [
        "Spot a payment request that changed bank details.",
        "Protect card details when shopping on social media.",
        "Respond quickly when a transfer or card is used without permission.",
    ],
    "devices-and-privacy": [
        "Explain the difference between a virus, a trojan and ransomware.",
        "Harden a phone and a home network.",
        "Limit what strangers learn about you on public Wi-Fi.",
    ],
    "identity-and-trust": [
        "Recover a hijacked account through the official recovery route.",
        "Respond to impersonation of your name or business.",
        "Judge when an online identity deserves trust.",
    ],
}
