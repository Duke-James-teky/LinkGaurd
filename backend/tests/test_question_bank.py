"""Question bank, manual creation, duplicates, CSV import and AI guard rails."""
from __future__ import annotations

import uuid

BASE_QUESTION = {
    "category": "phishing",
    "text": "Which element of a message should you verify first when checking for phishing?",
    "options": [
        {"text": "The sender domain", "is_correct": True},
        {"text": "The logo quality", "is_correct": False},
        {"text": "The greeting", "is_correct": False},
        {"text": "The signature image", "is_correct": False},
    ],
    "question_type": "single",
    "difficulty": "beginner",
    "explanation": "The sender domain is the real identity behind an email; display names are trivial to spoof.",
    "hint": "Look after the @ symbol.",
    "status": "DRAFT",
}


def test_manual_question_creation_and_duplicate_detection(admin_client):
    payload = dict(BASE_QUESTION, text=BASE_QUESTION["text"] + f" ({uuid.uuid4().hex[:6]})")
    created = admin_client.post("/api/v1/admin/questions", json=payload)
    assert created.status_code == 201, created.text
    question = created.json()
    assert question["status"] == "DRAFT"
    assert question["origin"] == "manual"
    assert len(question["options"]) == 4

    duplicate = admin_client.post("/api/v1/admin/questions", json=payload)
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "duplicate_question"


def test_invalid_question_payloads_rejected(admin_client):
    multi_with_one_correct = dict(
        BASE_QUESTION,
        question_type="multi",
        text="Select the safe behaviours when you receive an unexpected link.",
        options=[
            {"text": "Scan before opening", "is_correct": True},
            {"text": "Open immediately", "is_correct": False},
            {"text": "Forward to friends", "is_correct": False},
            {"text": "Ignore urgency", "is_correct": False},
        ],
    )
    response = admin_client.post("/api/v1/admin/questions", json=multi_with_one_correct)
    assert response.status_code == 422

    true_false_wrong = dict(
        BASE_QUESTION,
        question_type="true_false",
        text="True or false: reused passwords are safe when long enough.",
        options=[
            {"text": "True", "is_correct": False},
            {"text": "False", "is_correct": False},
        ],
    )
    assert admin_client.post("/api/v1/admin/questions", json=true_false_wrong).status_code == 422


def test_review_workflow(admin_client):
    payload = dict(BASE_QUESTION, text="Review workflow test: " + uuid.uuid4().hex)
    created = admin_client.post("/api/v1/admin/questions", json=payload).json()

    submitted = admin_client.post(
        f"/api/v1/admin/questions/{created['id']}/review",
        params={"action": "submit"},
        json={"note": "Ready for review"},
    )
    assert submitted.status_code == 200
    assert submitted.json()["status"] == "PENDING_REVIEW"

    approved = admin_client.post(
        f"/api/v1/admin/questions/{created['id']}/review",
        params={"action": "approve"},
        json={"note": "Looks accurate"},
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "PUBLISHED"

    archived = admin_client.post(
        f"/api/v1/admin/questions/{created['id']}/review",
        params={"action": "archive"},
        json={},
    )
    assert archived.json()["status"] == "ARCHIVED"


def test_question_analytics_and_template(admin_client):
    analytics = admin_client.get("/api/v1/admin/questions/analytics")
    assert analytics.status_code == 200
    body = analytics.json()
    assert "overall_accuracy" in body
    assert "most_missed" in body

    template = admin_client.get("/api/v1/admin/questions/import/template")
    assert template.status_code == 200
    assert "text/csv" in template.headers["content-type"]
    assert "category,question" in template.text


def test_csv_import_preview_and_commit(admin_client):
    csv_data = (
        "category,question,option_a,option_b,option_c,option_d,correct,explanation,hint,difficulty,type\n"
        f"phishing,Import test {uuid.uuid4().hex[:8]}? ,Open the link,Verify the domain,Forward it,Ignore it,B,"
        "Verifying the domain is the reliable check.,,beginner,single\n"
        "phishing,Broken row without correct answer?,A,B,C,D,,Explanation here.,,beginner,single\n"
    )
    preview = admin_client.post(
        "/api/v1/admin/questions/import/preview",
        files={"file": ("questions.csv", csv_data.encode(), "text/csv")},
    )
    assert preview.status_code == 200, preview.text
    body = preview.json()
    assert body["total_rows"] == 2
    assert len(body["valid_rows"]) == 1
    assert body["errors"]

    commit = admin_client.post(
        "/api/v1/admin/questions/import",
        json={"rows": body["valid_rows"], "status": "PENDING_REVIEW"},
    )
    assert commit.status_code == 200
    assert commit.json()["imported"] == 1


def test_ai_generation_reports_missing_configuration(admin_client):
    response = admin_client.post(
        "/api/v1/admin/questions/generate",
        json={"category": "phishing", "count": 3, "difficulty": "beginner", "question_type": "single"},
    )
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "ai_not_configured"


def test_question_bank_requires_admin(user_client):
    assert user_client.get("/api/v1/admin/questions").status_code == 403
