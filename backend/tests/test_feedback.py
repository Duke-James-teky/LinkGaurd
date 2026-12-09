"""Feedback tickets, attachments and the admin inbox."""
from __future__ import annotations

from app.main import app
from tests.conftest import CSRFClient


def _create_ticket(client):
    response = client.post(
        "/api/v1/feedback",
        json={
            "category": "false_positive",
            "subject": "This site looked suspicious but is legitimate",
            "message": "The report flagged our own company website. Please review the finding.",
            "scan_url": "https://example.com/",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_ticket_lifecycle_and_staff_reply(user_client, admin_client):
    ticket = _create_ticket(user_client)
    assert ticket["ticket_number"].startswith("LG-")
    assert len(ticket["messages"]) == 1
    assert ticket["priority"] == "high"

    reply = user_client.post(
        f"/api/v1/feedback/{ticket['id']}/messages",
        json={"message": "Adding context: the domain is ours and has been for years."},
    )
    assert reply.status_code == 200

    detail = user_client.get(f"/api/v1/feedback/{ticket['id']}").json()
    assert len(detail["messages"]) == 2

    inbox = admin_client.get("/api/v1/admin/feedback")
    assert inbox.status_code == 200
    assert inbox.json()["pagination"]["total"] >= 1

    staff = admin_client.post(
        f"/api/v1/admin/feedback/{ticket['id']}/messages",
        json={"message": "Thanks, we reviewed the finding and adjusted the rule.", "status": "RESOLVED"},
    )
    assert staff.status_code == 200, staff.text
    assert staff.json()["is_staff"] is True

    updated = user_client.get(f"/api/v1/feedback/{ticket['id']}").json()
    assert updated["status"] == "RESOLVED"
    assert len(updated["messages"]) == 3


def test_attachment_validation_and_download(user_client):
    ticket = _create_ticket(user_client)

    text_upload = user_client.post(
        f"/api/v1/feedback/{ticket['id']}/attachments",
        files={"file": ("notes.txt", b"plain text", "text/plain")},
    )
    assert text_upload.status_code == 201, text_upload.text
    assert text_upload.json()["kind"] == "document"
    text_download = user_client.get(
        f"/api/v1/feedback/attachments/{text_upload.json()['id']}"
    )
    assert text_download.status_code == 200
    assert text_download.content == b"plain text"

    spoofed = user_client.post(
        f"/api/v1/feedback/{ticket['id']}/attachments",
        files={"file": ("fake.png", b"not a real image", "image/png")},
    )
    assert spoofed.status_code == 422
    assert spoofed.json()["error"]["code"] == "file_signature_mismatch"

    png_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
    uploaded = user_client.post(
        f"/api/v1/feedback/{ticket['id']}/attachments",
        files={"file": ("screenshot.png", png_bytes, "image/png")},
    )
    assert uploaded.status_code == 201, uploaded.text
    attachment = uploaded.json()
    assert attachment["kind"] == "image"

    download = user_client.get(f"/api/v1/feedback/attachments/{attachment['id']}")
    assert download.status_code == 200
    assert download.content == png_bytes

    with CSRFClient(app) as other:
        other.post(
            "/api/v1/auth/register",
            json={
                "email": "attachment-outsider@linkguard.app",
                "password": "CorrectHorse42Battery",
                "full_name": "Outsider",
                "accept_terms": True,
            },
        )
        assert other.get(f"/api/v1/feedback/attachments/{attachment['id']}").status_code in (403, 404)
        assert other.get(f"/api/v1/feedback/{ticket['id']}").status_code == 404


def test_feedback_categories_endpoint(user_client):
    response = user_client.get("/api/v1/feedback/categories")
    assert response.status_code == 200
    values = {item["value"] for item in response.json()}
    assert {"bug_report", "feature_request", "false_positive", "false_negative"} <= values


def test_closed_ticket_rejects_new_messages(user_client, admin_client):
    ticket = _create_ticket(user_client)
    closed = admin_client.patch(
        f"/api/v1/admin/feedback/{ticket['id']}", json={"status": "CLOSED"}
    )
    assert closed.status_code == 200
    response = user_client.post(
        f"/api/v1/feedback/{ticket['id']}/messages", json={"message": "One more question"}
    )
    assert response.status_code == 422
