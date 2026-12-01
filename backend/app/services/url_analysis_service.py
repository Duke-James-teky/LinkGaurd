"""Structural URL analysis and phishing heuristics."""
from __future__ import annotations

import re

from app.services.brand_detection_service import detect_url_impersonation
from app.services.finding import Finding
from app.services.typosquatting_service import detect_typosquatting
from app.services.url_utils import (
    domain_entropy,
    hostname_labels,
    is_ip_address,
    registrable_domain,
    tld_of,
)
from app.services.url_validation_service import Target

SUSPICIOUS_TLDS = {
    "zip", "mov", "xyz", "top", "tokyo", "cam", "surf", "rest", "fit", "cp",
    "cyou", "buzz", "click", "link", "icu", "monster", "quest", "sbs", "lol",
    "makeup", "skin", "hair", "beauty", "mom", "bond", "boo", "work",
}

URL_SHORTENERS = {
    "bit.ly", "tinyurl.com", "t.co", "goo.gl", "ow.ly", "is.gd", "buff.ly",
    "cutt.ly", "rb.gy", "shorturl.at", "tiny.cc", "rebrand.ly", "trib.al",
    "short.io", "lnkd.in", "t.ly", "s.id", "v.gd", "clck.ru",
}

FREE_HOSTING = {
    "000webhostapp.com", "weebly.com", "wixsite.com", "blogspot.com",
    "github.io", "netlify.app", "vercel.app", "glitch.me", "repl.co",
    "web.app", "firebaseapp.com", "pages.dev", "surge.sh", "herokuapp.com",
    "wordpress.com", "godaddysites.com", "webflow.io", "carrd.co",
}

DANGEROUS_EXTENSIONS = {
    ".exe", ".scr", ".bat", ".cmd", ".com", ".pif", ".msi", ".vbs", ".js",
    ".jse", ".wsf", ".hta", ".jar", ".apk", ".dmg", ".iso", ".img", ".lnk",
    ".ps1", ".sh", ".zip", ".rar", ".7z", ".docm", ".xlsm", ".pptm",
}

ARCHIVE_EXTENSIONS = {".zip", ".rar", ".7z", ".tar", ".gz"}

PHISHING_WORDS = {
    "login", "signin", "sign-in", "verify", "verification", "secure", "security",
    "account", "update", "confirm", "recover", "unlock", "wallet", "billing",
    "invoice", "payment", "support", "helpdesk", "password", "reset", "validate",
    "banking", "alert", "suspended", "claim", "bonus", "giveaway", "prize",
    "airdrop", "seed", "kyc", "refund", "delivery", "customs",
}

URGENCY_WORDS = {
    "urgent", "immediately", "act now", "within 24 hours", "limited time",
    "expires today", "final warning", "suspend", "suspended", "verify now",
    "confirm now", "last chance", "your account will be", "unusual activity",
    "click here", "claim now", "winner", "congratulations",
}


def analyze_structure(target: Target) -> list[Finding]:
    findings: list[Finding] = []
    host = target.host
    labels = hostname_labels(host)
    registrable = registrable_domain(host)
    path_lower = target.path.lower()
    query_lower = target.query.lower()

    if target.scheme == "http":
        findings.append(
            Finding(
                category="transport",
                code="no_https",
                severity="medium",
                title="Connection is not encrypted (HTTP)",
                description=(
                    "This address uses plain HTTP, so anything entered on the site can be read "
                    "or modified in transit. Legitimate services use HTTPS."
                ),
                score=14,
                recommendation="Do not enter personal information. Only proceed over HTTPS.",
                evidence={"scheme": "http"},
                source="url_analysis",
            )
        )

    if is_ip_address(host.strip("[]")):
        findings.append(
            Finding(
                category="structure",
                code="ip_literal_host",
                severity="high",
                title="URL uses a raw IP address instead of a domain",
                description=(
                    "Legitimate consumer services rarely publish links to a bare IP address. "
                    "This pattern is common in phishing and malware delivery."
                ),
                score=18,
                recommendation="Avoid the link unless you know exactly why an IP address is being used.",
                evidence={"host": host},
                source="url_analysis",
            )
        )

    if "xn--" in host:
        findings.append(
            Finding(
                category="structure",
                code="punycode_host",
                severity="high",
                title="Internationalised (punycode) domain name",
                description=(
                    "The domain uses punycode characters that can visually imitate well-known "
                    "brands. Always check the decoded address before trusting it."
                ),
                score=16,
                recommendation="Verify the domain with someone you trust before interacting.",
                evidence={"host": host},
                source="url_analysis",
            )
        )

    if registrable in URL_SHORTENERS:
        findings.append(
            Finding(
                category="redirect",
                code="url_shortener",
                severity="medium",
                title="Shortened link hides its destination",
                description=(
                    "Link shorteners disguise the final destination. The redirect chain below "
                    "shows where this link actually leads."
                ),
                score=10,
                recommendation="Review the final destination before entering any information.",
                evidence={"shortener": registrable},
                source="url_analysis",
            )
        )

    if registrable in FREE_HOSTING:
        findings.append(
            Finding(
                category="structure",
                code="free_hosting",
                severity="low",
                title="Hosted on a free website platform",
                description=(
                    "This page is hosted on a free site builder or developer platform. Phishing "
                    "kits are frequently deployed on such services."
                ),
                score=9,
                recommendation="Treat unexpected login or payment pages on free hosting with suspicion.",
                evidence={"host": host},
                source="url_analysis",
            )
        )

    if tld_of(host) in SUSPICIOUS_TLDS:
        findings.append(
            Finding(
                category="structure",
                code="suspicious_tld",
                severity="medium",
                title=f"High-abuse top-level domain (.{tld_of(host)})",
                description=(
                    "This TLD is frequently used for short-lived phishing campaigns because "
                    "registrations are cheap and lightly policed."
                ),
                score=12,
                recommendation="Confirm the organisation independently before proceeding.",
                evidence={"tld": tld_of(host)},
                source="url_analysis",
            )
        )

    if len(host) > 40:
        findings.append(
            Finding(
                category="structure",
                code="long_hostname",
                severity="low",
                title="Unusually long hostname",
                description="Very long hostnames are used to push the real domain out of view.",
                score=6,
                recommendation="Read the domain from right to left, immediately before the first single slash.",
                evidence={"length": len(host)},
                source="url_analysis",
            )
        )

    if len(labels) >= 5:
        findings.append(
            Finding(
                category="structure",
                code="excessive_subdomains",
                severity="medium",
                title="Many subdomains",
                description=(
                    "This address stacks several subdomains. Attackers do this to place a "
                    "trusted-looking brand name at the start of the URL."
                ),
                score=10,
                recommendation=f"The real domain here is {registrable}.",
                evidence={"labels": labels},
                source="url_analysis",
            )
        )

    hyphenated_labels = [label for label in labels[:-2] if "-" in label]
    if len(hyphenated_labels) >= 1 or host.count("-") >= 3:
        findings.append(
            Finding(
                category="structure",
                code="hyphenated_host",
                severity="low",
                title="Hyphenated hostname",
                description="Hyphenated domains are often used to imitate official services.",
                score=6,
                recommendation="Check the exact spelling against the official website.",
                evidence={"hyphens": host.count("-")},
                source="url_analysis",
            )
        )

    sld = registrable.split(".")[0] if "." in registrable else registrable
    if len(sld) >= 12 and domain_entropy(sld) > 3.5:
        findings.append(
            Finding(
                category="structure",
                code="high_entropy_domain",
                severity="low",
                title="Random-looking domain label",
                description="The domain label looks machine-generated rather than human-chosen.",
                score=7,
                recommendation="Be cautious when a link you did not request uses a random-looking domain.",
                evidence={"label": sld},
                source="url_analysis",
            )
        )

    found_keywords = sorted({word for word in PHISHING_WORDS if word in f"{host} {path_lower} {query_lower}"})
    if found_keywords:
        score = min(6 + 3 * (len(found_keywords) - 1), 18)
        findings.append(
            Finding(
                category="phishing",
                code="phishing_keywords",
                severity="medium" if len(found_keywords) >= 2 else "low",
                title="Sensitive words in the link",
                description=(
                    "The URL contains terms commonly used in credential-phishing campaigns: "
                    + ", ".join(found_keywords[:6])
                    + "."
                ),
                score=score,
                recommendation="Navigate to the official service instead of following this link.",
                evidence={"keywords": found_keywords},
                source="url_analysis",
            )
        )

    urls_in_query = re.findall(r"https?%3a%2f%2f|https?://", query_lower)
    if urls_in_query or {"url", "redirect", "next", "continue", "return", "dest", "goto"} & {
        pair.split("=")[0] for pair in query_lower.split("&") if "=" in pair
    }:
        findings.append(
            Finding(
                category="redirect",
                code="redirect_parameter",
                severity="medium",
                title="Link passes another address as a parameter",
                description=(
                    "The URL includes a redirect-style parameter. Attackers abuse trusted "
                    "domains that forward users to arbitrary destinations."
                ),
                score=10,
                recommendation="Check the final destination carefully before continuing.",
                evidence={"query": target.query[:300]},
                source="url_analysis",
            )
        )

    extension = ""
    for candidate in DANGEROUS_EXTENSIONS:
        if path_lower.endswith(candidate):
            extension = candidate
            break
    if extension:
        severe = extension not in ARCHIVE_EXTENSIONS
        findings.append(
            Finding(
                category="malware",
                code="dangerous_file_download",
                severity="high" if severe else "medium",
                title=f"Link points directly to a downloadable {extension} file",
                description=(
                    "The URL ends in a file type that can install software or deliver malware. "
                    "LinkGuard never opens or executes downloads."
                ),
                score=22 if severe else 14,
                recommendation="Do not download the file unless you requested it and trust the sender.",
                evidence={"extension": extension},
                source="url_analysis",
            )
        )
    if re.search(r"\.[a-z0-9]{2,5}\.[a-z0-9]{2,5}$", path_lower) and any(
        path_lower.endswith(ext) for ext in DANGEROUS_EXTENSIONS
    ):
        findings.append(
            Finding(
                category="malware",
                code="double_extension",
                severity="high",
                title="File name uses a double extension",
                description=(
                    "Double extensions such as invoice.pdf.exe are a classic trick to disguise "
                    "executables as documents."
                ),
                score=18,
                recommendation="Delete the file and verify the sender through another channel.",
                evidence={"path": target.path[:300]},
                source="url_analysis",
            )
        )

    findings.extend(detect_url_impersonation(host, target.path, target.query))
    findings.extend(detect_typosquatting(host))
    return findings
