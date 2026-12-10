"""SSRF and URL validation tests."""
from __future__ import annotations

import httpx
import pytest

from app.core.errors import ScanError
from app.services.redirect_analysis_service import _stream_get
from app.services.url_utils import redact_sensitive_url
from app.services.url_validation_service import normalize_url


@pytest.mark.parametrize(
    "raw",
    [
        "http://127.0.0.1/admin",
        "http://localhost:8080/",
        "http://169.254.169.254/latest/meta-data/",
        "http://10.0.0.5/",
        "http://192.168.1.1/",
        "http://[::1]/",
        "http://metadata.google.internal/",
        "http://printer.local/",
        "http://0.0.0.0/",
        "http://100.100.100.200/",
    ],
)
def test_private_and_internal_targets_are_blocked(raw):
    with pytest.raises(ScanError):
        normalize_url(raw)


@pytest.mark.parametrize(
    "raw",
    [
        "ftp://example.com/file",
        "file:///etc/passwd",
        "javascript:alert(1)",
        "gopher://example.com",
    ],
)
def test_only_http_and_https_allowed(raw):
    with pytest.raises(ScanError):
        normalize_url(raw)


def test_credentials_in_url_blocked():
    with pytest.raises(ScanError) as exc:
        normalize_url("https://user:password@example.com/")
    assert exc.value.code == "credentials_in_url"


def test_non_standard_port_blocked():
    with pytest.raises(ScanError) as exc:
        normalize_url("http://example.com:22/")
    assert exc.value.code == "port_not_allowed"


def test_spaces_and_control_characters_rejected():
    with pytest.raises(ScanError):
        normalize_url("https://exa mple.com")
    with pytest.raises(ScanError):
        normalize_url("https://example.com/\nheader")


def test_bare_domain_gets_https_and_is_normalised():
    target = normalize_url("Example.COM/login?x=1")
    assert target.scheme == "https"
    assert target.url == "https://example.com/login?x=1"
    assert target.registrable_domain == "example.com"


def test_fragment_is_removed():
    target = normalize_url("https://example.com/page#section")
    assert "#" not in target.url


def test_public_ip_literal_is_allowed_structurally():
    target = normalize_url("http://93.184.216.34/")
    assert target.host == "93.184.216.34"


def test_internationalised_domain_is_punycoded():
    target = normalize_url("https://münchen.de/")
    assert target.host.startswith("xn--")


def test_reserved_tlds_are_blocked():
    with pytest.raises(ScanError):
        normalize_url("https://something.example/")


def test_long_url_rejected():
    with pytest.raises(ScanError):
        normalize_url("https://example.com/" + "a" * 3000)


def test_registrable_domain_handles_country_suffixes():
    target = normalize_url("https://login.gtbank.com.ng/secure")
    assert target.registrable_domain == "gtbank.com.ng"


def test_sensitive_query_values_are_redacted_for_bare_domains():
    safe = redact_sensitive_url("example.com/login?token=private&campaign=spring#access_token=fragment")
    assert safe.startswith("https://example.com/login?")
    assert "private" not in safe
    assert "fragment" not in safe
    assert "campaign=spring" in safe
    assert "%5BREDACTED%5D" in safe


@pytest.mark.asyncio
async def test_scanner_connects_to_validated_ip_but_preserves_host_and_tls_sni():
    target = normalize_url("https://example.com/path?check=1")
    target.resolved_ips = ["93.184.216.34"]

    async def handler(request):
        assert request.url.host == "93.184.216.34"
        assert request.headers["host"] == "example.com"
        assert request.extensions["sni_hostname"] == b"example.com"
        return httpx.Response(
            200,
            headers={"content-type": "text/html; charset=utf-8"},
            content=b"<html><title>Example</title></html>",
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        status, headers, body, connected_ip = await _stream_get(client, target)

    assert status == 200
    assert headers["content-type"].startswith("text/html")
    assert b"Example" in body
    assert connected_ip == "93.184.216.34"


@pytest.mark.asyncio
async def test_scanner_pins_ipv6_address_in_request_url():
    target = normalize_url("https://example.com/")
    target.resolved_ips = ["2606:4700:4700::1111"]

    async def handler(request):
        assert request.url.host == "2606:4700:4700::1111"
        assert request.headers["host"] == "example.com"
        assert request.extensions["sni_hostname"] == b"example.com"
        return httpx.Response(200, content=b"ok")

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        _, _, _, connected_ip = await _stream_get(client, target)

    assert connected_ip == "2606:4700:4700::1111"


def test_scanner_refuses_to_fetch_without_a_validated_dns_address():
    from app.services.redirect_analysis_service import _pinned_request_details

    target = normalize_url("https://example.com/")
    with pytest.raises(ScanError) as exc:
        _pinned_request_details(target)
    assert exc.value.code == "dns_unverified"
