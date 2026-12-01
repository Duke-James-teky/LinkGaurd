"""Notification delivery, preferences and read state."""
from __future__ import annotations


def _unread(client) -> int:
    response = client.get("/api/v1/notifications")
    assert response.status_code == 200
    return response.json()["unread_count"]


def _ticket(client) -> dict:
    response = client.post(
        "/api/v1/feedback",
        json={
            "category": "bug_report",
            "subject": "Notification test ticket",
            "message": "Creating a ticket so that support replies generate notifications.",
        },
    )
    assert response.status_code == 201
    return response.json()


def test_welcome_notification_and_read_state(user_client):
    listing = user_client.get("/api/v1/notifications").json()
    assert listing["total"] >= 1
    notification = listing["items"][0]

    read = user_client.post(f"/api/v1/notifications/{notification['id']}/read")
    assert read.status_code == 200
    after = user_client.get("/api/v1/notifications").json()
    assert after["unread_count"] == listing["unread_count"] - 1

    deleted = user_client.delete(f"/api/v1/notifications/{notification['id']}")
    assert deleted.status_code == 200


def test_staff_reply_notifies_user_and_preferences_respected(user_client, admin_client):
    ticket = _ticket(user_client)
    before = _unread(user_client)

    reply = admin_client.post(
        f"/api/v1/admin/feedback/{ticket['id']}/messages",
        json={"message": "We have reproduced the bug and are fixing it.", "status": "IN_REVIEW"},
    )
    assert reply.status_code == 200
    assert _unread(user_client) == before + 1

    preferences = user_client.patch(
        "/api/v1/users/me/notification-preferences", json={"feedback_updates": False}
    )
    assert preferences.status_code == 200
    assert preferences.json()["feedback_updates"] is False

    second_reply = admin_client.post(
        f"/api/v1/admin/feedback/{ticket['id']}/messages",
        json={"message": "A fix has been deployed.", "status": "WAITING_FOR_USER"},
    )
    assert second_reply.status_code == 200
    assert _unread(user_client) == before + 1, "preferences must suppress feedback notifications"


def test_mark_all_read(user_client, admin_client):
    ticket = _ticket(user_client)
    admin_client.post(
        f"/api/v1/admin/feedback/{ticket['id']}/messages",
        json={"message": "Update for you.", "status": "IN_REVIEW"},
    )
    response = user_client.post("/api/v1/notifications/read-all")
    assert response.status_code == 200
    assert _unread(user_client) == 0
