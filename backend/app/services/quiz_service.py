"""Quiz selection, answering, scoring and learner analytics."""
from __future__ import annotations

import random
from datetime import timedelta

from sqlalchemy import Integer, func, select
from sqlalchemy.orm import Session, selectinload

from app.core.errors import NotFoundError, ValidationAppError
from app.db.base import utcnow
from app.models.quiz import (
    Question,
    QuizAttempt,
    QuizCategory,
    QuizSession,
    UserQuestionHistory,
)
from app.services.progress_service import record_activity


def list_categories(db: Session, user_id: str) -> list[dict]:
    categories = list(
        db.execute(select(QuizCategory).order_by(QuizCategory.order_index, QuizCategory.name)).scalars()
    )
    counts = dict(
        db.execute(
            select(Question.category_id, func.count(Question.id))
            .where(Question.status == "PUBLISHED")
            .group_by(Question.category_id)
        ).all()
    )
    stats = db.execute(
        select(
            Question.category_id,
            func.count(QuizAttempt.id),
            func.coalesce(func.sum(func.cast(QuizAttempt.is_correct, Integer)), 0),
        )
        .join(QuizAttempt, QuizAttempt.question_id == Question.id)
        .where(Question.category_id.in_([category.id for category in categories]), QuizAttempt.is_correct.isnot(None))
        .group_by(Question.category_id)
    ).all()
    by_category = {row[0]: (row[1], row[2]) for row in stats}
    output = []
    for category in categories:
        attempted, correct = by_category.get(category.id, (0, 0))
        output.append(
            {
                "slug": category.slug,
                "name": category.name,
                "description": category.description,
                "question_count": int(counts.get(category.id, 0)),
                "attempted": int(attempted),
                "accuracy": round(correct / attempted * 100, 1) if attempted else 0.0,
            }
        )
    return output


def _shuffled_options(question: Question, seed: str) -> list[dict]:
    rng = random.Random(f"{seed}:{question.id}")
    options = [{"id": option.id, "text": option.text} for option in question.options]
    rng.shuffle(options)
    return options


def _existing_daily(db: Session, user_id: str, mode: str) -> QuizSession | None:
    start = utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    if mode == "weekly":
        start = start - timedelta(days=start.weekday())
    stmt = (
        select(QuizSession)
        .options(selectinload(QuizSession.attempts))
        .where(
            QuizSession.user_id == user_id,
            QuizSession.is_daily.is_(True) if mode == "daily" else QuizSession.is_weekly_challenge.is_(True),
            QuizSession.started_at >= start,
        )
        .order_by(QuizSession.started_at.desc())
    )
    return db.execute(stmt).scalars().first()


def start_quiz(
    db: Session,
    user_id: str,
    *,
    category: str | None,
    difficulty: str,
    count: int,
    mode: str = "standard",
) -> QuizSession:
    if mode in ("daily", "weekly"):
        existing = _existing_daily(db, user_id, mode)
        if existing:
            return existing
        count = 5 if mode == "daily" else 10
        difficulty = "mixed"

    conditions = [Question.status == "PUBLISHED"]
    category_obj = None
    if category:
        category_obj = db.scalar(select(QuizCategory).where(QuizCategory.slug == category))
        if not category_obj:
            raise NotFoundError("That quiz category could not be found.")
        conditions.append(Question.category_id == category_obj.id)
    if difficulty in ("beginner", "intermediate", "advanced"):
        conditions.append(Question.difficulty == difficulty)

    history = (
        select(UserQuestionHistory.question_id, UserQuestionHistory.times_seen)
        .where(UserQuestionHistory.user_id == user_id)
        .subquery()
    )
    stmt = (
        select(Question)
        .options(selectinload(Question.options), selectinload(Question.category))
        .outerjoin(history, history.c.question_id == Question.id)
        .where(*conditions)
        .order_by(func.coalesce(history.c.times_seen, 0).asc(), func.random())
        .limit(count)
    )
    questions = list(db.execute(stmt).scalars())
    if not questions:
        raise ValidationAppError(
            "There are not enough published questions for that selection yet. Try another category or difficulty.",
            code="not_enough_questions",
        )

    quiz = QuizSession(
        user_id=user_id,
        category_id=category_obj.id if category_obj else None,
        difficulty=difficulty,
        question_count=len(questions),
        status="in_progress",
        is_daily=mode == "daily",
        is_weekly_challenge=mode == "weekly",
    )
    db.add(quiz)
    db.flush()

    for index, question in enumerate(questions):
        db.add(
            QuizAttempt(
                quiz_id=quiz.id,
                question_id=question.id,
                order_index=index,
                selected_option_ids=[],
            )
        )
        question.times_served = (question.times_served or 0) + 1
        hist = db.scalar(
            select(UserQuestionHistory).where(
                UserQuestionHistory.user_id == user_id,
                UserQuestionHistory.question_id == question.id,
            )
        )
        if hist:
            hist.times_seen = (hist.times_seen or 0) + 1
            hist.last_seen_at = utcnow()
        else:
            db.add(UserQuestionHistory(user_id=user_id, question_id=question.id, times_seen=1))

    db.commit()
    db.refresh(quiz)
    return quiz


def get_quiz(db: Session, user_id: str, quiz_id: str) -> QuizSession:
    quiz = db.scalar(
        select(QuizSession)
        .options(
            selectinload(QuizSession.attempts)
            .selectinload(QuizAttempt.question)
            .selectinload(Question.options)
        )
        .where(QuizSession.id == quiz_id, QuizSession.user_id == user_id)
    )
    if not quiz:
        raise NotFoundError("That quiz could not be found.")
    return quiz


def quiz_state(quiz: QuizSession) -> dict:
    questions = []
    for attempt in sorted(quiz.attempts, key=lambda item: item.order_index):
        question = attempt.question
        if question is None:
            continue
        questions.append(
            {
                "id": question.id,
                "order_index": attempt.order_index,
                "text": question.text,
                "question_type": question.question_type,
                "difficulty": question.difficulty,
                "category": question.category.name if question.category else "",
                "hint": question.hint,
                "options": _shuffled_options(question, quiz.id),
            }
        )
    answered = sum(1 for attempt in quiz.attempts if attempt.answered_at is not None)
    return {
        "id": quiz.id,
        "status": quiz.status,
        "category": quiz.category.name if quiz.category else "Mixed",
        "difficulty": quiz.difficulty,
        "question_count": quiz.question_count,
        "answered_count": answered,
        "started_at": quiz.started_at,
        "completed_at": quiz.completed_at,
        "questions": questions,
    }


def answer_question(
    db: Session,
    user_id: str,
    quiz_id: str,
    *,
    question_id: str,
    option_ids: list[str],
    time_spent_ms: int,
) -> dict:
    quiz = get_quiz(db, user_id, quiz_id)
    if quiz.status != "in_progress":
        raise ValidationAppError("This quiz has already been completed.", code="quiz_completed")

    attempt = next((item for item in quiz.attempts if item.question_id == question_id), None)
    if attempt is None:
        raise NotFoundError("That question is not part of this quiz.")
    question = attempt.question
    valid_ids = {option.id for option in question.options}
    selected = [option_id for option_id in dict.fromkeys(option_ids) if option_id in valid_ids]
    if not selected:
        raise ValidationAppError("Select at least one answer.", code="answer_required")
    if question.question_type != "multi" and len(selected) > 1:
        raise ValidationAppError("Choose a single answer for this question.", code="answer_invalid")
    if question.question_type == "multi" and len(selected) < 2:
        raise ValidationAppError("Select all correct answers for this question.", code="answer_incomplete")

    correct_ids = {option.id for option in question.options if option.is_correct}
    is_correct = set(selected) == correct_ids
    first_answer = attempt.answered_at is None

    attempt.selected_option_ids = selected
    attempt.is_correct = is_correct
    attempt.time_spent_ms = min(time_spent_ms, 3_600_000)
    attempt.answered_at = utcnow()

    if first_answer:
        question.times_answered = (question.times_answered or 0) + 1
        if is_correct:
            question.times_correct = (question.times_correct or 0) + 1
        history = db.scalar(
            select(UserQuestionHistory).where(
                UserQuestionHistory.user_id == user_id,
                UserQuestionHistory.question_id == question.id,
            )
        )
        if history:
            if is_correct:
                history.times_correct = (history.times_correct or 0) + 1
            history.last_correct = is_correct
            history.last_seen_at = utcnow()
        record_activity(
            db,
            user_id,
            questions_answered=1,
            questions_correct=1 if is_correct else 0,
            seconds=max(int(time_spent_ms / 1000), 0),
        )
        answered_attempts = [item for item in quiz.attempts if item.answered_at is not None]
        quiz.correct_count = sum(1 for item in answered_attempts if item.is_correct)
        quiz.score = round(quiz.correct_count / quiz.question_count * 100, 1) if quiz.question_count else 0.0

    db.commit()
    return {
        "question_id": question.id,
        "is_correct": is_correct,
        "correct_option_ids": sorted(correct_ids),
        "explanation": question.explanation,
        "hint": question.hint,
    }


def complete_quiz(db: Session, user_id: str, quiz_id: str) -> dict:
    quiz = get_quiz(db, user_id, quiz_id)
    if quiz.status == "completed":
        return _result_payload(quiz)

    unanswered = [attempt for attempt in quiz.attempts if attempt.answered_at is None]
    if unanswered:
        raise ValidationAppError(
            f"Answer all questions first ({len(unanswered)} remaining).", code="quiz_incomplete"
        )

    quiz.status = "completed"
    quiz.completed_at = utcnow()
    quiz.duration_seconds = max(int((quiz.completed_at - quiz.started_at).total_seconds()), 0)
    quiz.correct_count = sum(1 for attempt in quiz.attempts if attempt.is_correct)
    quiz.score = round(quiz.correct_count / quiz.question_count * 100, 1) if quiz.question_count else 0.0
    record_activity(
        db,
        user_id,
        quizzes_completed=1,
        seconds=min(quiz.duration_seconds, 3600),
    )
    db.commit()
    db.refresh(quiz)
    return _result_payload(quiz)


def _result_payload(quiz: QuizSession) -> dict:
    questions = []
    for attempt in sorted(quiz.attempts, key=lambda item: item.order_index):
        question = attempt.question
        if question is None:
            continue
        questions.append(
            {
                "question_id": question.id,
                "text": question.text,
                "question_type": question.question_type,
                "options": [
                    {"id": option.id, "text": option.text, "is_correct": option.is_correct}
                    for option in question.options
                ],
                "selected_option_ids": attempt.selected_option_ids or [],
                "is_correct": attempt.is_correct,
                "explanation": question.explanation,
            }
        )

    score = quiz.score or 0.0
    if score >= 90:
        recommendation = "Excellent. Review the explanations anyway, then try the advanced question set."
    elif score >= 70:
        recommendation = "Solid work. Revisit the lessons for the questions you missed and retake a mixed quiz."
    elif score >= 40:
        recommendation = "Keep going. Focus on the Learn Center topics linked to your incorrect answers."
    else:
        recommendation = (
            "Start with the beginner lessons in the Learn Center, especially phishing and passwords, "
            "then retry a beginner quiz."
        )
    return {
        "id": quiz.id,
        "score": score,
        "correct_count": quiz.correct_count,
        "question_count": quiz.question_count,
        "duration_seconds": quiz.duration_seconds,
        "completed_at": quiz.completed_at,
        "recommendation": recommendation,
        "questions": questions,
    }


def history(db: Session, user_id: str, *, page: int = 1, page_size: int = 10) -> tuple[list[dict], int]:
    total = db.scalar(select(func.count(QuizSession.id)).where(QuizSession.user_id == user_id)) or 0
    rows = db.execute(
        select(QuizSession, QuizCategory.name)
        .outerjoin(QuizCategory, QuizCategory.id == QuizSession.category_id)
        .where(QuizSession.user_id == user_id)
        .order_by(QuizSession.started_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return [
        {
            "id": session.id,
            "category": category_name or "Mixed",
            "difficulty": session.difficulty,
            "score": session.score,
            "correct_count": session.correct_count,
            "question_count": session.question_count,
            "status": session.status,
            "completed_at": session.completed_at,
            "started_at": session.started_at,
        }
        for session, category_name in rows
    ], total


def category_accuracy(db: Session, user_id: str) -> list[dict]:
    rows = db.execute(
        select(
            QuizCategory.name,
            func.count(QuizAttempt.id),
            func.sum(func.cast(QuizAttempt.is_correct, Integer)),
        )
        .join(Question, Question.category_id == QuizCategory.id)
        .join(QuizAttempt, QuizAttempt.question_id == Question.id)
        .join(QuizSession, QuizSession.id == QuizAttempt.quiz_id)
        .where(QuizSession.user_id == user_id, QuizAttempt.is_correct.isnot(None))
        .group_by(QuizCategory.name)
        .order_by(func.count(QuizAttempt.id).desc())
    ).all()
    return [
        {
            "category": name,
            "attempted": int(attempted),
            "correct": int(correct or 0),
            "accuracy": round((correct or 0) / attempted * 100, 1) if attempted else 0.0,
        }
        for name, attempted, correct in rows
    ]
