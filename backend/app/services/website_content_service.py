"""Passive inspection of publicly served HTML.

LinkGuard never executes JavaScript, submits forms, authenticates, or downloads
files. Only the already-fetched markup is parsed.
"""
from __future__ import annotations

import re
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup

from app.services.brand_detection_service import detect_text_impersonation
from app.services.finding import Finding
from app.services.phishing_detection_service import detect_from_page
from app.services.redirect_analysis_service import FetchResult
from app.services.url_utils import registrable_domain
from app.services.url_validation_service import Target

OBFUSCATION_PATTERNS = (
    r"eval\s*\(",
    r"atob\s*\(",
    r"unescape\s*\(",
    r"fromCharCode",
    r"document\.write\s*\(",
    r"\\x[0-9a-fA-F]{2}\\x[0-9a-fA-F]{2}\\x[0-9a-fA-F]{2}",
)

EXECUTABLE_HINTS = (".exe", ".apk", ".scr", ".msi", ".bat", ".cmd", ".zip", ".rar")


def analyze_content(target: Target, fetch: FetchResult) -> tuple[dict, list[Finding], list[str]]:
    findings: list[Finding] = []
    unavailable: list[str] = []
    info: dict = {}

    if fetch.error and not fetch.status_code:
        unavailable.append("Website content analysis")
        return info, findings, unavailable

    if not fetch.body:
        unavailable.append("Website content analysis (no HTML returned)")
        return info, findings, unavailable

    try:
        soup = BeautifulSoup(fetch.body, "html.parser")
    except Exception:  # pragma: no cover - malformed markup
        unavailable.append("Website content analysis (unparseable HTML)")
        return info, findings, unavailable

    title = (soup.title.string or "").strip() if soup.title and soup.title.string else ""
    description_tag = soup.find("meta", attrs={"name": "description"})
    description = description_tag.get("content", "").strip() if description_tag else ""
    for tag in soup(["script", "style", "noscript"]):
        tag.extract()
    text = re.sub(r"\s+", " ", soup.get_text(" ")).strip()[:20_000]

    forms: list[dict] = []
    for form in soup.find_all("form"):
        action = (form.get("action") or "").strip()
        absolute = urljoin(fetch.final_url, action) if action else fetch.final_url
        try:
            action_host = urlsplit(absolute).hostname or ""
        except ValueError:
            action_host = ""
        forms.append(
            {
                "action": absolute[:500],
                "method": (form.get("method") or "get").lower(),
                "action_host": action_host,
                "has_password": bool(form.find("input", attrs={"type": "password"})),
                "external_action": bool(
                    action_host and registrable_domain(action_host) != registrable_domain(target.host)
                ),
            }
        )

    scripts = [script.get_text()[:5000] for script in BeautifulSoup(fetch.body, "html.parser").find_all("script") if script.get_text()]
    iframes = [
        (iframe.get("src") or "")[:300] for iframe in soup.find_all("iframe") if iframe.get("src")
    ]
    meta_refresh = soup.find("meta", attrs={"http-equiv": re.compile("refresh", re.IGNORECASE)})
    download_links = [
        (link.get("href") or "")[:300]
        for link in soup.find_all("a", href=True)
        if any((link.get("href") or "").lower().endswith(ext) for ext in EXECUTABLE_HINTS)
    ]

    info = {
        "title": title[:200],
        "description": description[:300],
        "form_count": len(forms),
        "password_fields": sum(1 for form in forms if form["has_password"]),
        "external_form_actions": [form["action_host"] for form in forms if form["external_action"]][:5],
        "iframe_count": len(iframes),
        "iframe_sources": iframes[:5],
        "meta_refresh": bool(meta_refresh),
        "download_links": download_links[:5],
        "text_length": len(text),
        "server": fetch.server,
    }

    findings.extend(detect_from_page(target.host, title, text, forms, scripts))
    findings.extend(detect_text_impersonation(target.host, title, text))

    if meta_refresh:
        findings.append(
            Finding(
                category="redirect",
                code="meta_refresh",
                severity="medium",
                title="Page automatically forwards to another address",
                description=(
                    "A meta refresh tag redirects visitors without interaction, a technique used "
                    "to bounce users from a clean page to a malicious one."
                ),
                score=10,
                recommendation="Check the redirect chain before continuing.",
                evidence={"destination": (meta_refresh.get("content") or "")[:200]},
                source="website_content",
            )
        )

    external_iframes = [
        src for src in iframes
        if src.startswith(("http://", "https://"))
        and registrable_domain(urlsplit(src).hostname or "") != registrable_domain(target.host)
    ]
    if external_iframes:
        findings.append(
            Finding(
                category="website",
                code="external_iframe",
                severity="low",
                title="Embedded content from another domain",
                description="The page embeds frames from a third-party domain.",
                score=5,
                recommendation="Be careful entering details inside embedded frames.",
                evidence={"sources": external_iframes[:3]},
                source="website_content",
            )
        )

    if download_links:
        findings.append(
            Finding(
                category="malware",
                code="download_link_present",
                severity="medium",
                title="Page links to downloadable files",
                description=(
                    "The page offers files that can run code or contain archives. LinkGuard will "
                    "not download them."
                ),
                score=8,
                recommendation="Only download files from sources you trust and scan them locally.",
                evidence={"links": download_links[:3]},
                source="website_content",
            )
        )

    if fetch.status_code and fetch.status_code >= 400:
        findings.append(
            Finding(
                category="website",
                code="http_error_status",
                severity="info",
                title=f"Server returned HTTP {fetch.status_code}",
                description=(
                    "The page is not currently serving normal content. Taken-down phishing pages "
                    "often return errors."
                ),
                score=3,
                recommendation="There is little to inspect; treat the link as unverified.",
                evidence={"status": fetch.status_code},
                source="website_content",
            )
        )

    return info, findings, unavailable
