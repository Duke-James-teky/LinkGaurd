"""Curated YouTube videos for Learn Center lessons.

Each record was checked on 2026-12-09 against YouTube's public oEmbed endpoint,
which returned the same title and channel. Videos stay on YouTube; LinkGuard
embeds them with the official player and stores only the public video ID.

To add a video: verify the URL in a browser, then add a record here. Never add
an ID that has not been opened.
"""
from __future__ import annotations

VIDEOS: list[dict] = [
    {
        "article_slug": "phishing",
        "youtube_id": "JlQovysQBn0",
        "title": "Recognize and Report Phishing",
        "channel": "CISA",
        "topic": "Phishing awareness",
        "duration_label": "Short",
        "description": (
            "The US Cybersecurity and Infrastructure Security Agency explains how to spot a "
            "phishing message and how to report one. Watch this after the lesson if you want the "
            "official government guidance in a few minutes."
        ),
    },
    {
        "article_slug": "suspicious-links",
        "youtube_id": "86L4uzdXQIA",
        "title": "How Can I Tell If a Web Address Is Safe?",
        "channel": "Ask Leo!",
        "topic": "Reading a URL",
        "duration_label": "Short",
        "description": (
            "A practical walk through URL structure: the real domain, deceptive sub-domains and "
            "the tricks that hide the destination. Pairs with the Link Guard link-scanner lesson."
        ),
    },
    {
        "article_slug": "fake-websites",
        "youtube_id": "V3CTJJAgD2w",
        "title": "Don't Rely on the Padlock: What the Lock Icon in Your Browser Really Means",
        "channel": "Ask Leo!",
        "topic": "HTTPS and look-alike sites",
        "duration_label": "Short",
        "description": (
            "Explains what the browser padlock does and does not prove. Use it together with the "
            "fake-websites lesson to understand why a cloned site can still show HTTPS."
        ),
    },
    {
        "article_slug": "passwords",
        "youtube_id": "0Wd3JoUHXno",
        "title": "Security Awareness Episode 1: Passwords",
        "channel": "StaySafeOnline.org",
        "topic": "Password security",
        "duration_label": "Short",
        "description": (
            "The National Cybersecurity Alliance covers passphrases, reuse and password managers "
            "in a short awareness episode."
        ),
    },
    {
        "article_slug": "mfa",
        "youtube_id": "fSIM_Zrlv70",
        "title": "Get started with phishing resistant multifactor authentication",
        "channel": "Microsoft Security",
        "topic": "Multi-factor authentication",
        "duration_label": "Medium",
        "description": (
            "Microsoft Security explains why some second factors resist phishing better than "
            "others. It is aimed at administrators, so read the lesson first for the user-level "
            "steps."
        ),
    },
    {
        "article_slug": "social-engineering",
        "youtube_id": "hZbgnFeXlr0",
        "title": "Social Engineering | Cyber Security Crash Course",
        "channel": "WithSecure",
        "topic": "Social engineering",
        "duration_label": "Medium",
        "description": (
            "A crash course on manipulation tactics: authority, urgency, familiarity and "
            "helpfulness. Useful for recognising the script before it reaches a link."
        ),
    },
    {
        "article_slug": "malware",
        "youtube_id": "h85G7dBqBKU",
        "title": "The Evolution of Malware: Past, Present, and the AI-Driven Future",
        "channel": "IBM Technology",
        "topic": "Malware awareness",
        "duration_label": "Medium",
        "description": (
            "IBM Technology gives a high-level history of malware families and how delivery has "
            "changed. It is an overview, not a step-by-step removal guide."
        ),
    },
    {
        "article_slug": "privacy",
        "youtube_id": "JO55V34EnK8",
        "title": "How to protect your privacy online",
        "channel": "Kaspersky",
        "topic": "Online privacy",
        "duration_label": "Short",
        "description": (
            "A short vendor explainer on limiting what strangers and trackers can learn about "
            "you. Treat product mentions as advertising, not as requirements."
        ),
    },
    {
        "article_slug": "qr-phishing",
        "youtube_id": "RVF6NVnJvd8",
        "title": "What Is Quishing? How Hackers Use QR Codes to Steal Your Data",
        "channel": "IBM Technology",
        "topic": "QR code phishing",
        "duration_label": "Short",
        "description": (
            "Explains why a QR code is unreadable before you scan it, and how attackers replace "
            "or imitate codes. Pair it with LinkGuard's QR Scanner preview step."
        ),
    },
    {
        "article_slug": "account-takeover",
        "youtube_id": "hCQH_ST5k7Q",
        "title": "When Identity Criminals Move In: Taking Back Your Account",
        "channel": "StaySafeOnline.org",
        "topic": "Account recovery",
        "duration_label": "Medium",
        "description": (
            "Covers what to do after an account is taken over, including recovery steps and "
            "protecting the accounts connected to it."
        ),
    },
]
