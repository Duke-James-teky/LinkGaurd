"""URL and hostname helper functions shared by the scanning engine."""
from __future__ import annotations

import ipaddress
import math
import re
from collections import Counter
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

# Public suffixes that consist of two labels. This covers the registries most
# relevant to LinkGuard's audience without shipping a full PSL database.
MULTI_LABEL_SUFFIXES = {
    "co.uk", "org.uk", "ac.uk", "gov.uk", "me.uk", "ltd.uk", "plc.uk",
    "com.ng", "co.ng", "org.ng", "net.ng", "edu.ng", "gov.ng", "sch.ng",
    "com.au", "net.au", "org.au", "edu.au", "gov.au", "co.nz", "org.nz",
    "co.za", "org.za", "net.za", "com.br", "com.mx", "com.ar", "com.tr",
    "co.in", "net.in", "org.in", "co.jp", "or.jp", "ne.jp", "com.sg",
    "com.hk", "com.my", "com.pk", "com.eg", "com.gh", "com.ke", "co.ke",
    "com.ua", "com.pl", "com.ru", "co.il", "com.sa", "com.qa", "com.kw",
}


SENSITIVE_QUERY_PARAMETER = re.compile(
    r"^(?:access[_-]?token|refresh[_-]?token|id[_-]?token|oauth[_-]?token|csrf[_-]?token|"
    r"session[_-]?token|token|auth|authorization|credential|password|passwd|"
    r"password[_-]?reset|client[_-]?secret|secret|api[_-]?key|private[_-]?key|"
    r"access[_-]?key|key|session(?:[_-]?id)?|sid|jwt|signature|sig|otp|"
    r"verification[_-]?code|code|state|relaystate|samlresponse|email)$",
    re.IGNORECASE,
)


def redact_sensitive_url(value: str) -> str:
    """Redact credential-like query values before URLs are persisted or displayed.

    Non-sensitive query parameters are retained for useful scan context. URL
    fragments are removed because OAuth and client-side tokens may be placed there.
    """
    if not isinstance(value, str) or not value:
        return value
    try:
        candidate = value
        if not candidate.lstrip().lower().startswith(("http://", "https://")):
            candidate = f"https://{candidate.lstrip('/')}" if not candidate.startswith("//") else f"https:{candidate}"
        parts = urlsplit(candidate)
        if parts.scheme.lower() not in {"http", "https"} or not parts.netloc:
            return value
        query = [
            (key, "[REDACTED]" if SENSITIVE_QUERY_PARAMETER.fullmatch(key.strip()) else item)
            for key, item in parse_qsl(parts.query, keep_blank_values=True)
        ]
        redacted = urlunsplit(
            (parts.scheme, parts.netloc, parts.path, urlencode(query, doseq=True), "")
        )
        return redacted if value.lstrip().lower().startswith(("http://", "https://")) else redacted
    except (TypeError, ValueError):
        return value


def redact_urls_in_payload(value):
    """Recursively redact credential-bearing URLs, including URLs inside text."""
    if isinstance(value, dict):
        return {key: redact_urls_in_payload(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [redact_urls_in_payload(item) for item in value]
    if not isinstance(value, str):
        return value

    url_pattern = re.compile(r"https?://[^\\s<>\\x22'\\x60]+", re.IGNORECASE)

    def replace_match(match):
        candidate = match.group(0)
        suffix = ""
        while candidate and candidate[-1] in ".,);]}":
            suffix = candidate[-1] + suffix
            candidate = candidate[:-1]
        return redact_sensitive_url(candidate) + suffix

    return url_pattern.sub(replace_match, value)


def is_ip_address(host: str) -> bool:
    try:
        ipaddress.ip_address(host.strip("[]"))
        return True
    except ValueError:
        return False


def hostname_labels(host: str) -> list[str]:
    return [label for label in host.lower().strip(".").split(".") if label]


def registrable_domain(host: str) -> str:
    """Return the eTLD+1 for a hostname (best effort without a PSL download)."""
    host = (host or "").lower().strip().rstrip(".")
    if not host or is_ip_address(host):
        return host
    labels = hostname_labels(host)
    if len(labels) <= 2:
        return ".".join(labels)
    last_two = ".".join(labels[-2:])
    if last_two in MULTI_LABEL_SUFFIXES and len(labels) >= 3:
        return ".".join(labels[-3:])
    return last_two


def tld_of(host: str) -> str:
    labels = hostname_labels(host)
    return labels[-1] if labels else ""


def domain_entropy(value: str) -> float:
    if not value:
        return 0.0
    counts = Counter(value)
    length = len(value)
    return -sum((count / length) * math.log2(count / length) for count in counts.values())


def levenshtein(a: str, b: str, max_distance: int = 3) -> int:
    """Bounded Levenshtein distance."""
    if a == b:
        return 0
    if abs(len(a) - len(b)) > max_distance:
        return max_distance + 1
    previous = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        current = [i]
        best = i
        for j, cb in enumerate(b, start=1):
            cost = 0 if ca == cb else 1
            value = min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + cost)
            current.append(value)
            best = min(best, value)
        if best > max_distance:
            return max_distance + 1
        previous = current
    return previous[-1]


HOMOGLYPHS = {
    "0": "o", "1": "l", "3": "e", "4": "a", "5": "s", "7": "t", "8": "b",
    "rn": "m", "vv": "w", "cl": "d", "ii": "u", "l1": "h",
}


def homoglyph_normalize(value: str) -> str:
    normalised = value.lower()
    for source, target in HOMOGLYPHS.items():
        normalised = normalised.replace(source, target)
    return normalised


def url_matches_host(url: str, host: str) -> bool:
    try:
        parsed = urlsplit(url)
    except ValueError:
        return False
    return (parsed.hostname or "").lower().rstrip(".") == host.lower().rstrip(".")


EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
