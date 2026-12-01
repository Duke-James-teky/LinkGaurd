"""Administrator statistics, user management, audit logs and settings."""
from __future__ import annotations


def test_overview_reports_real_counts(admin_client):
    response = admin_client.get("/api/v1/admin/overview")
    assert response.status_code == 200
    body = response.json()
    assert body["users"]["total"] >= 1
    assert body["content"]["published_questions"] > 0
    assert body["content"]["published_articles"] == 23
    assert "premium_enabled" in body["premium"]
    assert isinstance(body["feature_usage"], list)
    assert body["generated_at"]


def test_user_management_and_self_protection(admin_client):
    listing = admin_client.get("/api/v1/admin/users")
    assert listing.status_code == 200
    assert listing.json()["pagination"]["total"] >= 1

    self_id = admin_client.user_id
    demote = admin_client.patch(f"/api/v1/admin/users/{self_id}", json={"role": "user"})
    assert demote.status_code == 422
    assert demote.json()["error"]["code"] == "self_demotion"

    target = next(
        item for item in listing.json()["items"] if item["id"] != self_id
    )
    updated = admin_client.patch(f"/api/v1/admin/users/{target['id']}", json={"is_active": False})
    assert updated.status_code == 200
    assert updated.json()["is_active"] is False


def test_audit_log_contains_security_events(admin_client):
    response = admin_client.get("/api/v1/admin/audit-logs")
    assert response.status_code == 200
    actions = {item["action"] for item in response.json()["items"]}
    assert "auth.register" in actions


def test_settings_are_whitelisted(admin_client):
    listing = admin_client.get("/api/v1/admin/settings")
    assert listing.status_code == 200

    updated = admin_client.patch(
        "/api/v1/admin/settings/support_hours", json={"value": "Mon-Fri, 09:00-17:00 WAT"}
    )
    assert updated.status_code == 200
    assert updated.json()["value"].startswith("Mon-Fri")

    blocked = admin_client.patch("/api/v1/admin/settings/secret_key", json={"value": "hacked"})
    assert blocked.status_code == 422
    assert blocked.json()["error"]["code"] == "setting_not_allowed"


def test_admin_endpoints_reject_regular_users(user_client):
    for path in ("/api/v1/admin/overview", "/api/v1/admin/users", "/api/v1/admin/payments"):
        assert user_client.get(path).status_code == 403


def test_education_content_management(admin_client):
    created = admin_client.post(
        "/api/v1/admin/education/articles",
        json={
            "category_slug": "phishing",
            "title": "Test lesson title",
            "summary": "A short summary for an administrator-created lesson.",
            "content": "## Section\n\nThis is a body long enough to satisfy validation rules for a lesson.",
            "difficulty": "beginner",
            "reading_minutes": 3,
            "warning_signs": ["One"],
            "prevention_tips": ["Two"],
            "key_takeaways": ["Three"],
            "examples": ["Four"],
            "is_published": True,
        },
    )
    assert created.status_code == 201, created.text
    assert created.json()["is_published"] is True

    tip = admin_client.post(
        "/api/v1/admin/tips", json={"text": "Verify the sender domain before replying to any email."}
    )
    assert tip.status_code == 201

    threat = admin_client.post(
        "/api/v1/admin/threats",
        json={
            "title": "Administrator-created advisory",
            "category": "General",
            "summary": "A short advisory summary written by the LinkGuard team for testing.",
            "content": "Advisory body.",
            "severity": "medium",
            "source_name": "LinkGuard Education Team",
            "precautions": ["Check the domain"],
            "is_published": True,
            "is_verified": True,
        },
    )
    assert threat.status_code == 201, threat.text
    assert threat.json()["source_name"] == "LinkGuard Education Team"
