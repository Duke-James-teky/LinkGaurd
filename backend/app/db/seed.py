"""Idempotent seed data for LinkGuard."""
from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.logging import get_logger
from app.core.security import hash_password
from app.db.base import utcnow
from app.db.seed_articles_1 import ARTICLES_1
from app.db.seed_articles_2 import ARTICLES_2
from app.db.seed_articles_3 import ARTICLES_3
from app.db.seed_articles_4 import ARTICLES_4
from app.db.seed_education import EDUCATION_CATEGORIES, THREATS, TIPS
from app.db.seed_quiz_1 import QUESTIONS_1, QUIZ_CATEGORIES
from app.db.seed_quiz_2 import QUESTIONS_2
from app.db.seed_videos import VIDEOS
from app.models.education import (
    EducationArticle,
    EducationCategory,
    LessonVideo,
    SecurityTip,
    ThreatUpdate,
)
from app.models.quiz import Question, QuestionOption, QuizCategory
from app.models.subscription import Subscription
from app.models.user import LearningProgress, OnboardingProgress, Profile, User

logger = get_logger(__name__)

ARTICLES = [*ARTICLES_1, *ARTICLES_2, *ARTICLES_3, *ARTICLES_4]
QUESTIONS = [*QUESTIONS_1, *QUESTIONS_2]


def seed_education(db: Session) -> None:
    categories: dict[str, EducationCategory] = {}
    for index, (slug, name, description, icon) in enumerate(EDUCATION_CATEGORIES):
        category = db.scalar(select(EducationCategory).where(EducationCategory.slug == slug))
        if category is None:
            category = EducationCategory(
                slug=slug, name=name, description=description, icon=icon, order_index=index
            )
            db.add(category)
            db.flush()
        categories[slug] = category

    for item in ARTICLES:
        category = categories.get(item["category"])
        if category is None:
            continue
        existing = db.scalar(select(EducationArticle.id).where(EducationArticle.slug == item["slug"]))
        if existing:
            continue
        db.add(
            EducationArticle(
                category_id=category.id,
                slug=item["slug"],
                title=item["title"],
                summary=item["summary"],
                content=item["content"],
                difficulty=item["difficulty"],
                reading_minutes=item["reading_minutes"],
                warning_signs=item["warning_signs"],
                prevention_tips=item["prevention_tips"],
                key_takeaways=item["key_takeaways"],
                examples=item["examples"],
                is_published=True,
                published_at=utcnow(),
            )
        )

    # Article rows are pending until flushed; the session may have autoflush
    # disabled, so make them visible before linking videos to them.
    db.flush()
    seeded_at = utcnow()
    for item in VIDEOS:
        article = db.scalar(
            select(EducationArticle).where(EducationArticle.slug == item["article_slug"])
        )
        if article is None:
            continue
        existing = db.scalar(
            select(LessonVideo.id).where(
                LessonVideo.article_id == article.id,
                LessonVideo.youtube_id == item["youtube_id"],
            )
        )
        if existing:
            continue
        db.add(
            LessonVideo(
                article_id=article.id,
                youtube_id=item["youtube_id"],
                title=item["title"],
                channel=item["channel"],
                topic=item["topic"],
                duration_label=item.get("duration_label"),
                description=item["description"],
                order_index=0,
                is_published=True,
                verified_at=seeded_at,
            )
        )

    if not db.scalar(select(func.count(SecurityTip.id))):
        for text in TIPS:
            db.add(
                SecurityTip(
                    text=text,
                    category="general",
                    source="LinkGuard Education Team",
                    publish_date=utcnow().date(),
                )
            )

    if not db.scalar(select(func.count(ThreatUpdate.id))):
        for item in THREATS:
            db.add(
                ThreatUpdate(
                    title=item["title"],
                    category=item["category"],
                    summary=item["summary"],
                    content=item["content"],
                    severity=item["severity"],
                    source_name=item["source_name"],
                    source_url=None,
                    precautions=item["precautions"],
                    is_published=True,
                    is_verified=True,
                    published_at=utcnow(),
                )
            )
    db.commit()


def _repair_answer_key(question: Question, item: dict) -> None:
    """Restore the correct-answer flags of a seeded question that lost them.

    Only applies while the stored options still match the seed text, so questions
    edited through the admin console are never overwritten.
    """
    seed_options = {option["text"].strip().lower(): option["is_correct"] for option in item["options"]}
    stored = {option.text.strip().lower() for option in question.options}
    if stored != set(seed_options):
        return
    for option in question.options:
        expected = seed_options[option.text.strip().lower()]
        if option.is_correct != expected:
            option.is_correct = expected


def seed_quiz(db: Session) -> None:
    categories: dict[str, QuizCategory] = {}
    for index, (slug, name, description) in enumerate(QUIZ_CATEGORIES):
        category = db.scalar(select(QuizCategory).where(QuizCategory.slug == slug))
        if category is None:
            category = QuizCategory(slug=slug, name=name, description=description, order_index=index)
            db.add(category)
            db.flush()
        categories[slug] = category

    for item in QUESTIONS:
        category = categories.get(item["category"])
        if category is None:
            continue
        existing = db.scalar(select(Question).where(Question.text == item["text"]))
        if existing:
            _repair_answer_key(existing, item)
            continue
        question = Question(
            category_id=category.id,
            text=item["text"],
            question_type=item["question_type"],
            difficulty=item["difficulty"],
            explanation=item["explanation"],
            hint=item["hint"],
            tags=item["tags"],
            source="LinkGuard Education Team",
            status="PUBLISHED",
            origin="manual",
            reviewed_at=utcnow(),
            fingerprint=None,
        )
        db.add(question)
        db.flush()
        for order, option in enumerate(item["options"]):
            db.add(
                QuestionOption(
                    question_id=question.id,
                    text=option["text"],
                    is_correct=option["is_correct"],
                    order_index=order,
                )
            )
    db.commit()


def seed_admin(db: Session) -> None:
    email = settings.seed_admin_email.strip().lower()
    password = settings.seed_admin_password
    if not email or not password:
        return
    existing = db.scalar(select(User).where(User.email == email))
    if existing:
        if existing.role != "admin":
            existing.role = "admin"
            db.commit()
        return
    if len(password) < 10:
        logger.warning("SEED_ADMIN_PASSWORD is too short; administrator was not created.")
        return

    user = User(
        email=email,
        password_hash=hash_password(password),
        full_name="LinkGuard Administrator",
        role="admin",
        is_active=True,
        is_email_verified=True,
        email_verified_at=utcnow(),
    )
    db.add(user)
    db.flush()
    db.add(Profile(user_id=user.id, headline="Platform administrator"))
    db.add(OnboardingProgress(user_id=user.id, completed=True, skipped=True, current_step=6))
    db.add(Subscription(user_id=user.id, plan="free", status="free", trial_used=False))
    db.add(LearningProgress(user_id=user.id))
    db.commit()
    logger.info("Administrator account created for %s", email)


def ensure_seed_data(db: Session) -> None:
    seed_education(db)
    seed_quiz(db)
    seed_admin(db)


if __name__ == "__main__":  # pragma: no cover
    from app.db.session import SessionLocal

    with SessionLocal() as session:
        ensure_seed_data(session)
    print("Seed data applied.")
