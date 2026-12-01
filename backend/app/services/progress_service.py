"""Learning progress and streak bookkeeping."""
from __future__ import annotations

from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.base import utcnow
from app.models.user import LearningProgress


def get_progress(db: Session, user_id: str) -> LearningProgress:
    progress = db.scalar(select(LearningProgress).where(LearningProgress.user_id == user_id))
    if progress is None:
        progress = LearningProgress(user_id=user_id)
        db.add(progress)
        db.flush()
    return progress


def record_activity(
    db: Session,
    user_id: str,
    *,
    questions_answered: int = 0,
    questions_correct: int = 0,
    seconds: int = 0,
    articles_read: int = 0,
    quizzes_completed: int = 0,
) -> LearningProgress:
    progress = get_progress(db, user_id)
    today = utcnow().date()

    if progress.last_activity_date != today:
        if progress.last_activity_date == today - timedelta(days=1):
            progress.streak_days = (progress.streak_days or 0) + 1
        else:
            progress.streak_days = 1
        progress.last_activity_date = today
    progress.longest_streak = max(progress.longest_streak or 0, progress.streak_days or 0)

    progress.questions_answered = (progress.questions_answered or 0) + questions_answered
    progress.questions_correct = (progress.questions_correct or 0) + questions_correct
    progress.time_spent_seconds = (progress.time_spent_seconds or 0) + max(seconds, 0)
    progress.articles_read = (progress.articles_read or 0) + articles_read
    progress.quizzes_completed = (progress.quizzes_completed or 0) + quizzes_completed
    return progress
