"""Quiz flow tests."""
from __future__ import annotations

from sqlalchemy import select

from app.db.session import SessionLocal
from app.models.quiz import Question, QuestionOption


def _correct_option_ids(question_id: str) -> list[str]:
    with SessionLocal() as db:
        options = list(
            db.execute(
                select(QuestionOption).where(
                    QuestionOption.question_id == question_id, QuestionOption.is_correct.is_(True)
                )
            ).scalars()
        )
        return [option.id for option in options]


def test_quiz_categories_available(user_client):
    response = user_client.get("/api/v1/quizzes/categories")
    assert response.status_code == 200
    categories = response.json()
    assert len(categories) >= 10
    assert any(category["question_count"] > 0 for category in categories)


def test_full_quiz_flow(user_client):
    started = user_client.post(
        "/api/v1/quizzes", json={"difficulty": "mixed", "count": 3, "mode": "standard"}
    )
    assert started.status_code == 201, started.text
    quiz = started.json()
    assert quiz["question_count"] == 3
    assert quiz["status"] == "in_progress"
    serialised = str(quiz)
    assert "is_correct" not in serialised, "correct answers must never reach the browser"

    for question in quiz["questions"]:
        assert question["options"]
        answer = user_client.post(
            f"/api/v1/quizzes/{quiz['id']}/answers",
            json={
                "question_id": question["id"],
                "option_ids": _correct_option_ids(question["id"]),
                "time_spent_ms": 1200,
            },
        )
        assert answer.status_code == 200, answer.text
        assert answer.json()["is_correct"] is True
        assert answer.json()["explanation"]

    completed = user_client.post(f"/api/v1/quizzes/{quiz['id']}/complete")
    assert completed.status_code == 200, completed.text
    result = completed.json()
    assert result["score"] == 100.0
    assert result["correct_count"] == 3
    assert len(result["questions"]) == 3
    assert result["recommendation"]

    history = user_client.get("/api/v1/quizzes/history")
    assert history.status_code == 200
    assert history.json()["pagination"]["total"] >= 1

    stats = user_client.get("/api/v1/users/me/stats").json()
    assert stats["quizzes"]["accuracy"] > 0
    assert stats["learning"]["questions_answered"] >= 3


def test_answer_requires_selection(user_client):
    quiz = user_client.post("/api/v1/quizzes", json={"count": 3}).json()
    response = user_client.post(
        f"/api/v1/quizzes/{quiz['id']}/answers",
        json={"question_id": quiz["questions"][0]["id"], "option_ids": [], "time_spent_ms": 10},
    )
    assert response.status_code == 422


def test_multi_question_requires_multiple_answers(user_client):
    with SessionLocal() as db:
        question = db.scalar(select(Question).where(Question.question_type == "multi"))
        assert question is not None
        question_id = question.id

    quiz = user_client.post("/api/v1/quizzes", json={"count": 25}).json()
    target = next(
        (item for item in quiz["questions"] if item["id"] == question_id),
        None,
    )
    if target is None:
        # The multi question was not selected for this quiz; nothing to assert.
        return
    single = target["options"][0]["id"]
    response = user_client.post(
        f"/api/v1/quizzes/{quiz['id']}/answers",
        json={"question_id": question_id, "option_ids": [single], "time_spent_ms": 10},
    )
    assert response.status_code == 422


def test_quiz_completion_requires_answers(user_client):
    quiz = user_client.post("/api/v1/quizzes", json={"count": 3}).json()
    response = user_client.post(f"/api/v1/quizzes/{quiz['id']}/complete")
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "quiz_incomplete"


def test_quiz_is_private_to_owner(user_client, register_user):
    from fastapi.testclient import TestClient

    from app.main import app

    quiz = user_client.post("/api/v1/quizzes", json={"count": 3}).json()
    with TestClient(app) as other:
        register_user(other, email="quiz-other@linkguard.app")
        response = other.get(f"/api/v1/quizzes/{quiz['id']}")
        assert response.status_code == 404
