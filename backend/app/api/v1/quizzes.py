"""Quiz endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Query, status

from app.api.pagination import page_meta
from app.core.deps import CurrentUser, DbSession
from app.schemas.quiz import (
    AnswerRequest,
    AnswerResultOut,
    QuizCategoryOut,
    QuizResultOut,
    QuizStateOut,
    StartQuizRequest,
)
from app.services import quiz_service

router = APIRouter(prefix="/quizzes", tags=["Quizzes"])


@router.get("/categories", response_model=list[QuizCategoryOut])
def categories(db: DbSession, user: CurrentUser) -> list[dict]:
    return quiz_service.list_categories(db, user.id)


@router.get("/history", response_model=dict)
def history(
    db: DbSession,
    user: CurrentUser,
    page: int = Query(1, ge=1, le=500),
    page_size: int = Query(10, ge=1, le=50),
) -> dict:
    items, total = quiz_service.history(db, user.id, page=page, page_size=page_size)
    return {"items": items, "pagination": page_meta(total, page, page_size)}


@router.post("", response_model=QuizStateOut, status_code=status.HTTP_201_CREATED)
def start(payload: StartQuizRequest, db: DbSession, user: CurrentUser) -> dict:
    quiz = quiz_service.start_quiz(
        db,
        user.id,
        category=payload.category,
        difficulty=payload.difficulty,
        count=payload.count,
        mode=payload.mode,
    )
    return quiz_service.quiz_state(quiz)


@router.get("/{quiz_id}", response_model=QuizStateOut)
def get_quiz(quiz_id: str, db: DbSession, user: CurrentUser) -> dict:
    return quiz_service.quiz_state(quiz_service.get_quiz(db, user.id, quiz_id))


@router.post("/{quiz_id}/answers", response_model=AnswerResultOut)
def answer(quiz_id: str, payload: AnswerRequest, db: DbSession, user: CurrentUser) -> dict:
    return quiz_service.answer_question(
        db,
        user.id,
        quiz_id,
        question_id=payload.question_id,
        option_ids=payload.option_ids,
        time_spent_ms=payload.time_spent_ms,
    )


@router.post("/{quiz_id}/complete", response_model=QuizResultOut)
def complete(quiz_id: str, db: DbSession, user: CurrentUser) -> dict:
    return quiz_service.complete_quiz(db, user.id, quiz_id)
