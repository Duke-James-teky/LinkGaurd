"""Brand impersonation detection for URLs and page text."""
from __future__ import annotations

from app.services.finding import Finding
from app.services.url_utils import domain_entropy, hostname_labels, registrable_domain

# Brand -> official registrable domains. Kept deliberately small and curated so
# impersonation checks stay accurate rather than noisy.
BRANDS: dict[str, list[str]] = {
    "paypal": ["paypal.com"],
    "apple": ["apple.com", "icloud.com"],
    "microsoft": ["microsoft.com", "live.com", "outlook.com", "office.com"],
    "google": ["google.com", "gmail.com", "youtube.com"],
    "amazon": ["amazon.com", "amazon.co.uk", "aws.amazon.com"],
    "netflix": ["netflix.com"],
    "facebook": ["facebook.com", "fb.com"],
    "instagram": ["instagram.com"],
    "whatsapp": ["whatsapp.com", "wa.me"],
    "telegram": ["telegram.org", "t.me"],
    "binance": ["binance.com"],
    "coinbase": ["coinbase.com"],
    "metamask": ["metamask.io"],
    "trustwallet": ["trustwallet.com"],
    "opay": ["opay.com", "opay.ng"],
    "palmpay": ["palmpay.com"],
    "flutterwave": ["flutterwave.com"],
    "paystack": ["paystack.com"],
    "gtbank": ["gtbank.com"],
    "accessbank": ["accessbankplc.com"],
    "zenithbank": ["zenithbank.com"],
    "firstbank": ["firstbanknigeria.com"],
    "uba": ["ubagroup.com"],
    "mtn": ["mtn.com", "mtn.ng", "mtnonline.com"],
    "airtel": ["airtel.com", "airtel.ng"],
    "jumia": ["jumia.com", "jumia.com.ng"],
    "konga": ["konga.com"],
    "dhl": ["dhl.com"],
    "fedex": ["fedex.com"],
    "ups": ["ups.com"],
    "linkedin": ["linkedin.com"],
    "twitter": ["twitter.com", "x.com"],
    "tiktok": ["tiktok.com"],
    "steam": ["steampowered.com", "steamcommunity.com"],
    "roblox": ["roblox.com"],
    "nvidia": ["nvidia.com"],
    "github": ["github.com"],
    "dropbox": ["dropbox.com"],
    "adobe": ["adobe.com"],
    "verizon": ["verizon.com"],
    "irs": ["irs.gov"],
    "hmrc": ["gov.uk"],
    "firs": ["firs.gov.ng"],
    "cbn": ["cbn.gov.ng"],
    "npc": ["nationalpopulation.gov.ng"],
}

OFFICIAL_DOMAINS = {domain for domains in BRANDS.values() for domain in domains}

# Brands whose bare name shows up in ordinary URLs, so only hyphenated or
# subdomain usage is suspicious (reduces false positives).
CONTEXTUAL_BRANDS = {"google", "apple", "amazon", "microsoft", "facebook", "instagram", "x", "ups"}

BRAND_TITLES = {brand: brand.title() for brand in BRANDS}


def _official_for_brand(brand: str, registrable: str) -> bool:
    return any(registrable == domain or registrable.endswith("." + domain) for domain in BRANDS[brand])


def detect_url_impersonation(host: str, path: str, query: str) -> list[Finding]:
    findings: list[Finding] = []
    registrable = registrable_domain(host)
    labels = hostname_labels(host)
    url_text = f"{path}?{query}".lower()
    combined_host = host.lower()

    for brand, official_domains in BRANDS.items():
        if _official_for_brand(brand, registrable):
            continue
        matched_in_host = brand in combined_host
        matched_in_path = brand in url_text
        if not (matched_in_host or matched_in_path):
            continue
        if brand in CONTEXTUAL_BRANDS and not matched_in_host:
            continue
        # Ignore brand tokens that appear only as part of a longer unrelated word
        # (e.g. "appletree"), unless the token is hyphen delimited.
        if (
            matched_in_host
            and brand not in registrable
            and brand not in "-".join(labels)
            and not any(brand in label for label in labels)
        ):
            continue

        official = official_domains[0]
        severity = "critical" if matched_in_host and registrable != official else "high"
        findings.append(
            Finding(
                category="brand",
                code=f"brand_impersonation_{brand}",
                severity=severity,
                title=f"Possible {BRAND_TITLES[brand]} impersonation",
                description=(
                    f"'{brand}' appears in this address, but the site is hosted on '{registrable}', "
                    f"not the official {official} domain. Attackers use brand names to make "
                    "phishing links look trustworthy."
                ),
                score=30 if severity == "critical" else 20,
                recommendation=(
                    f"Open {official} directly by typing the address, and do not enter credentials "
                    "or payment details on this page."
                ),
                evidence={"brand": brand, "official_domain": official, "host": host},
                source="brand_detection",
            )
        )
        break

    if not findings and domain_entropy(registrable.split(".")[0]) > 3.6:
        findings.append(
            Finding(
                category="brand",
                code="randomised_domain",
                severity="low",
                title="Unusual, randomised-looking domain name",
                description=(
                    "The domain name uses a random-looking pattern that is uncommon for "
                    "established organisations."
                ),
                score=8,
                recommendation="Confirm the address through an official channel before sharing information.",
                evidence={"domain": registrable},
                source="brand_detection",
            )
        )
    return findings


def detect_text_impersonation(host: str, title: str, text_sample: str) -> list[Finding]:
    registrable = registrable_domain(host)
    haystack = f"{title} {text_sample}".lower()
    for brand in BRANDS:
        if _official_for_brand(brand, registrable):
            continue
        if brand in haystack:
            return [
                Finding(
                    category="brand",
                    code=f"brand_text_mismatch_{brand}",
                    severity="medium",
                    title=f"Page mentions {BRAND_TITLES[brand]} on a different domain",
                    description=(
                        f"The page content references {BRAND_TITLES[brand]} but is served from "
                        f"'{registrable}'. Legitimate brands normally host their sign-in pages on "
                        "their own domain."
                    ),
                    score=14,
                    recommendation="Close the page and reach the service through its official website.",
                    evidence={"brand": brand, "domain": registrable},
                    source="brand_detection",
                )
            ]
    return []
