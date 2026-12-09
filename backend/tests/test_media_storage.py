"""Private image, video, audio and document upload tests."""
from __future__ import annotations

import pytest

from app.core.config import settings
from app.core.errors import ValidationAppError
from app.services import media_service, storage_service


def _png() -> bytes:
    return b"\x89PNG\r\n\x1a\n" + b"\x00" * 24


def _mp4() -> bytes:
    return b"\x00\x00\x00\x18ftypisom" + b"\x00" * 24


def test_local_video_upload_is_classified_and_stored_safely(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "media_root", str(tmp_path))
    monkeypatch.setattr(settings, "environment", "testing")
    monkeypatch.setattr(settings, "cloudinary_cloud_name", "")
    monkeypatch.setattr(settings, "cloudinary_api_key", "")
    monkeypatch.setattr(settings, "cloudinary_api_secret", "")

    stored = storage_service.save_attachment(
        data=_mp4(),
        content_type="video/mp4",
        original_name="../../recording.mp4",
        ticket_id="ticket-123",
    )

    assert stored["kind"] == "video"
    assert stored["storage_provider"] == "local"
    assert stored["storage_resource_type"] == "video"
    assert stored["original_name"] == "recording.mp4"
    assert storage_service.attachment_path(stored["stored_name"]).read_bytes() == _mp4()


def test_local_pdf_upload_uses_raw_storage_metadata(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "media_root", str(tmp_path))
    monkeypatch.setattr(settings, "environment", "testing")
    monkeypatch.setattr(settings, "cloudinary_cloud_name", "")
    monkeypatch.setattr(settings, "cloudinary_api_key", "")
    monkeypatch.setattr(settings, "cloudinary_api_secret", "")

    payload = b"%PDF-1.4\n% LinkGuard test attachment"
    stored = storage_service.save_attachment(
        data=payload,
        content_type="application/pdf",
        original_name="report.pdf",
        ticket_id="ticket-456",
    )

    assert stored["kind"] == "document"
    assert stored["storage_resource_type"] == "raw"
    assert stored["storage_format"] == "pdf"
    assert storage_service.attachment_path(stored["stored_name"]).read_bytes() == payload


def test_plain_text_upload_rejects_binary_payload(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "media_root", str(tmp_path))
    monkeypatch.setattr(settings, "environment", "testing")
    with pytest.raises(ValidationAppError) as error:
        storage_service.save_attachment(
            data=b"plain text\x00with binary byte",
            content_type="text/plain",
            original_name="note.txt",
            ticket_id="ticket-789",
        )
    assert error.value.code == "file_signature_mismatch"


def test_mime_type_must_match_file_signature(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "media_root", str(tmp_path))
    monkeypatch.setattr(settings, "environment", "testing")
    with pytest.raises(ValidationAppError) as error:
        storage_service.save_attachment(
            data=_png(),
            content_type="application/pdf",
            original_name="image.pdf",
            ticket_id="ticket-789",
        )
    assert error.value.code == "file_signature_mismatch"


def test_cloudinary_storage_returns_private_resource_metadata(monkeypatch):
    monkeypatch.setattr(settings, "cloudinary_cloud_name", "test-cloud")
    monkeypatch.setattr(settings, "cloudinary_api_key", "test-key")
    monkeypatch.setattr(settings, "cloudinary_api_secret", "test-secret")

    def fake_upload(data, *, content_type, original_name, ticket_id):
        resource_type = (
            "video" if content_type.startswith(("audio/", "video/"))
            else "raw" if content_type in {"application/pdf", "text/plain"}
            else "image"
        )
        return {
            "stored_name": f"linkguard/support/{ticket_id}/asset",
            "storage_provider": "cloudinary",
            "storage_resource_type": resource_type,
            "storage_format": "mp4" if resource_type == "video" else "pdf",
        }

    monkeypatch.setattr(media_service, "upload_private_attachment", fake_upload)

    stored = storage_service.save_attachment(
        data=_mp4(),
        content_type="video/mp4",
        original_name="clip.mp4",
        ticket_id="ticket-media",
    )

    assert stored["storage_provider"] == "cloudinary"
    assert stored["storage_resource_type"] == "video"
    assert stored["kind"] == "video"
    assert stored["content_type"] == "video/mp4"


def test_support_upload_is_linked_to_the_ticket_conversation(user_client, tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "media_root", str(tmp_path))
    monkeypatch.setattr(settings, "environment", "testing")
    monkeypatch.setattr(settings, "cloudinary_cloud_name", "")
    monkeypatch.setattr(settings, "cloudinary_api_key", "")
    monkeypatch.setattr(settings, "cloudinary_api_secret", "")

    created = user_client.post(
        "/api/v1/feedback",
        json={
            "category": "general_feedback",
            "subject": "Attachment upload test",
            "message": "Please review this private support attachment.",
        },
    )
    assert created.status_code == 201, created.text
    ticket_id = created.json()["id"]

    uploaded = user_client.post(
        f"/api/v1/feedback/{ticket_id}/attachments",
        files={"file": ("report.pdf", b"%PDF-1.4\nLinkGuard test", "application/pdf")},
    )
    assert uploaded.status_code == 201, uploaded.text

    detail = user_client.get(f"/api/v1/feedback/{ticket_id}")
    assert detail.status_code == 200, detail.text
    attachments = [
        item
        for message in detail.json()["messages"]
        for item in message["attachments"]
    ]
    assert len(attachments) == 1
    assert attachments[0]["id"] == uploaded.json()["id"]
    assert attachments[0]["original_name"] == "report.pdf"

def test_cloudinary_sdk_uses_private_resource_types_for_video_and_raw(monkeypatch):
    import sys
    import types

    from app.services import media_service

    calls = {"uploads": [], "downloads": []}

    fake_cloudinary = types.ModuleType("cloudinary")
    fake_cloudinary.config = lambda **kwargs: None

    fake_uploader = types.ModuleType("cloudinary.uploader")

    def fake_upload(data, **kwargs):
        calls["uploads"].append(kwargs)
        return {
            "public_id": f"linkguard/support/{kwargs['folder'].split('/')[-1]}/{kwargs['public_id']}",
            "format": "pdf" if kwargs["resource_type"] == "raw" else "mp4",
        }

    fake_uploader.upload = fake_upload
    fake_uploader.destroy = lambda *args, **kwargs: {"result": "ok"}

    fake_utils = types.ModuleType("cloudinary.utils")

    def fake_private_download_url(public_id, file_format, **kwargs):
        calls["downloads"].append(
            {"public_id": public_id, "file_format": file_format, **kwargs}
        )
        return "https://api.cloudinary.test/private-download"

    fake_utils.private_download_url = fake_private_download_url
    fake_cloudinary.uploader = fake_uploader
    fake_cloudinary.utils = fake_utils

    monkeypatch.setitem(sys.modules, "cloudinary", fake_cloudinary)
    monkeypatch.setitem(sys.modules, "cloudinary.uploader", fake_uploader)
    monkeypatch.setitem(sys.modules, "cloudinary.utils", fake_utils)
    monkeypatch.setattr(settings, "cloudinary_cloud_name", "test-cloud")
    monkeypatch.setattr(settings, "cloudinary_api_key", "test-key")
    monkeypatch.setattr(settings, "cloudinary_api_secret", "test-secret")

    video = media_service.upload_private_attachment(
        _mp4(),
        content_type="video/mp4",
        original_name="clip.mp4",
        ticket_id="ticket-video",
    )
    document = media_service.upload_private_attachment(
        b"%PDF-1.4\\nprivate document",
        content_type="application/pdf",
        original_name="report.pdf",
        ticket_id="ticket-document",
    )

    assert video["storage_resource_type"] == "video"
    assert document["storage_resource_type"] == "raw"
    assert calls["uploads"][0]["type"] == "authenticated"
    assert calls["uploads"][0]["resource_type"] == "video"
    assert calls["uploads"][1]["type"] == "authenticated"
    assert calls["uploads"][1]["resource_type"] == "raw"
    assert calls["uploads"][1]["public_id"].endswith(".pdf")

    url = media_service.private_download_url(
        public_id=document["stored_name"],
        resource_type="raw",
        file_format="pdf",
    )
    assert url == "https://api.cloudinary.test/private-download"
    assert calls["downloads"][0]["type"] == "authenticated"
    assert calls["downloads"][0]["resource_type"] == "raw"
    assert calls["downloads"][0]["attachment"] is True
