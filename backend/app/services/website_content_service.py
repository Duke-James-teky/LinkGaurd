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

_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def clean_text(value: str, limit: int) -> str:
    """Flatten untrusted page text for display. Never used as HTML."""
    text = _CONTROL_CHARS.sub(" ", value or "")
    text = re.sub(r"\s+", " ", text).strip()
    return text[:limit]


def safe_link(url: str, base: str) -> dict | None:
    """Absolute http(s) link with query and fragment removed.

    Query strings can carry tokens or tracking identifiers, so the preview keeps
    only scheme, host and path.
    """
    candidate = urljoin(base, (url or "").strip())
    try:
        parts = urlsplit(candidate)
    except ValueError:
        return None
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return None
    display = f"{parts.scheme}://{parts.hostname}{parts.path or '/'}"
    return {
        "url": display[:500],
        "host": parts.hostname[:200],
        "domain": registrable_domain(parts.hostname) or parts.hostname,
    }


def build_preview(target: Target, fetch: FetchResult, soup, text: str, forms: list[dict]) -> dict:
    """Structured, sanitised preview of the HTML LinkGuard already fetched."""
    headings: list[dict] = []
    for tag in soup.find_all(["h1", "h2", "h3", "h4"]):
        label = clean_text(tag.get_text(" "), 160)
        if label:
            headings.append({"level": int(tag.name[1]), "text": label})
        if len(headings) >= 12:
            break

    links: list[dict] = []
    seen: set[str] = set()
    for anchor in soup.find_all("a", href=True):
        link = safe_link(anchor.get("href"), fetch.final_url)
        if link is None or link["url"] in seen:
            continue
        seen.add(link["url"])
        link["text"] = clean_text(anchor.get_text(" "), 120)
        links.append(link)
        if len(links) >= 40:
            break

    resource_hosts: list[str] = []
    for node, attribute in (("script", "src"), ("iframe", "src"), ("img", "src"), ("link", "href")):
        for tag in soup.find_all(node):
            link = safe_link(tag.get(attribute) or "", fetch.final_url)
            if (
                link
                and link["domain"] != (registrable_domain(target.host) or target.host)
                and link["domain"] not in resource_hosts
            ):
                resource_hosts.append(link["domain"])
            if len(resource_hosts) >= 10:
                break

    canonical = soup.find("link", attrs={"rel": lambda value: value and "canonical" in value})
    favicon = soup.find("link", attrs={"rel": lambda value: value and any("icon" in item for item in value)})
    canonical_link = safe_link(canonical.get("href") or "", fetch.final_url) if canonical else None
    favicon_link = safe_link(favicon.get("href") or "", fetch.final_url) if favicon else None

    safe_forms = [
        {
            "action": clean_text(form.get("action") or "", 300),
            "method": form.get("method") or "get",
            "action_host": form.get("action_host") or "",
            "has_password": bool(form.get("has_password")),
            "external_action": bool(form.get("external_action")),
        }
        for form in forms[:10]
    ]

    title = clean_text(soup.title.get_text() if soup.title else "", 200)
    description_tag = soup.find("meta", attrs={"name": "description"})
    description = clean_text(description_tag.get("content", "") if description_tag else "", 400)
    language = (soup.html.get("lang") if soup.html else "") or ""
    visible_text = clean_text(text, 8000)

    observations: list[str] = []
    if title:
        observations.append(f'The page title is "{title}".')
    if description:
        observations.append(f"The page describes itself as: {description}")
    observations.append(f"LinkGuard read {len(visible_text)} characters of visible text and found {len(headings)} heading(s).")
    if safe_forms:
        password_forms = sum(1 for form in safe_forms if form["has_password"])
        if password_forms:
            observations.append(
                f"The page contains {len(safe_forms)} form(s); {password_forms} of them ask for a password. "
                "A login form is normal on many real websites, so this alone does not decide the verdict."
            )
        else:
            observations.append(f"The page contains {len(safe_forms)} form(s) and none asks for a password.")
    if resource_hosts:
        observations.append(f"The page loads resources from {len(resource_hosts)} other domain(s).")
    if not safe_forms and not headings:
        observations.append("The retrieved content is thin or mostly script-driven. This is not proof of safety or danger.")

    return {
        "title": title,
        "description": description,
        "language": language[:20],
        "headings": headings,
        "text": visible_text,
        "links": links,
        "resource_domains": resource_hosts[:10],
        "forms": safe_forms,
        "canonical_url": canonical_link["url"] if canonical_link else None,
        "favicon_url": favicon_link["url"] if favicon_link else None,
        "http_status": fetch.status_code,
        "final_url": fetch.final_url,
        "observations": observations,
    }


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

    preview = build_preview(target, fetch, soup, text, forms)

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
        "preview": preview,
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
