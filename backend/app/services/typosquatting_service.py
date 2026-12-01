"""Typosquatting and look-alike domain detection."""
from __future__ import annotations

from app.services.brand_detection_service import BRANDS, OFFICIAL_DOMAINS
from app.services.finding import Finding
from app.services.url_utils import homoglyph_normalize, levenshtein, registrable_domain


def _split_domain(domain: str) -> tuple[str, str]:
    parts = domain.split(".")
    if len(parts) < 2:
        return domain, ""
    return ".".join(parts[:-1]), parts[-1]


def detect_typosquatting(host: str) -> list[Finding]:
    findings: list[Finding] = []
    registrable = registrable_domain(host)
    if not registrable or registrable in OFFICIAL_DOMAINS:
        return findings
    if any(registrable.endswith("." + official) for official in OFFICIAL_DOMAINS):
        return findings

    sld, tld = _split_domain(registrable)
    sld = sld.split(".")[-1] if "." in sld else sld
    normalised = homoglyph_normalize(sld)

    best: tuple[int, str] | None = None
    for official in OFFICIAL_DOMAINS:
        official_sld, _official_tld = _split_domain(official)
        official_sld = official_sld.split(".")[-1]
        if normalised == homoglyph_normalize(official_sld):
            findings.append(
                Finding(
                    category="typosquatting",
                    code=f"homoglyph_{official_sld}",
                    severity="high",
                    title=f"Look-alike spelling of {official}",
                    description=(
                        f"The domain '{registrable}' uses characters that resemble the official "
                        f"'{official}'. This is a common impersonation technique."
                    ),
                    score=26,
                    recommendation=f"Only use the official address {official}.",
                    evidence={"domain": registrable, "looks_like": official},
                    source="typosquatting",
                )
            )
            break
        distance = levenshtein(sld, official_sld, max_distance=2)
        if 0 < distance <= 2 and best is None:
            best = (distance, official)

    if not findings and best:
        distance, official = best
        findings.append(
            Finding(
                category="typosquatting",
                code=f"typosquat_{official.replace('.', '_')}",
                severity="high" if distance == 1 else "medium",
                title=f"Domain closely resembles {official}",
                description=(
                    f"'{registrable}' differs from the official '{official}' by only "
                    f"{distance} character{'s' if distance > 1 else ''}. Misspellings like this are "
                    "often registered to catch typing errors."
                ),
                score=22 if distance == 1 else 14,
                recommendation=f"Check the spelling carefully and use {official} directly.",
                evidence={"domain": registrable, "similar_to": official, "distance": distance},
                source="typosquatting",
            )
        )

    # Same brand name under an unrelated TLD (paypal.xyz vs paypal.com).
    for brand, domains in BRANDS.items():
        official_slds = {_split_domain(domain)[0].split(".")[-1] for domain in domains}
        if sld in official_slds and registrable not in domains:
            findings.append(
                Finding(
                    category="typosquatting",
                    code=f"tld_swap_{brand}",
                    severity="medium",
                    title=f"Official brand name on an unexpected TLD (.{tld})",
                    description=(
                        f"'{registrable}' uses the name of {brand.title()} but is not one of its "
                        f"official domains ({', '.join(domains)})."
                    ),
                    score=16,
                    recommendation=f"Use the official domain {domains[0]} instead.",
                    evidence={"domain": registrable, "official": domains},
                    source="typosquatting",
                )
            )
            break

    return findings
