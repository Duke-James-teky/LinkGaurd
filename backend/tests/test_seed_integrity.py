"""Guards against invalid seed content reaching the bank."""
from __future__ import annotations

from sqlalchemy import select

from app.db.session import SessionLocal
from app.models.quiz import Question, QuestionOption


def test_every_published_question_has_valid_answers():
    with SessionLocal() as db:
        questions = list(db.execute(select(Question)).scalars())
        assert questions, "seed data should include questions"
        for question in questions:
            options = list(
                db.execute(
                    select(QuestionOption).where(QuestionOption.question_id == question.id)
                ).scalars()
            )
            correct = [option for option in options if option.is_correct]
            assert len(options) >= 2, question.text
            assert correct, f"no correct answer: {question.text}"
            if question.question_type == "multi":
                assert len(correct) >= 2, question.text
            else:
                assert len(correct) == 1, question.text
            assert len({option.text.strip().lower() for option in options}) == len(options)


def test_seed_content_covers_the_curriculum():
    from app.models.education import EducationArticle, EducationCategory

    with SessionLocal() as db:
        categories = list(db.execute(select(EducationCategory)).scalars())
        articles = list(db.execute(select(EducationArticle)).scalars())
        assert len(categories) == 23
        assert len(articles) >= 23
        category_slugs = {category.slug for category in categories}
        assert {article.slug for article in articles} >= category_slugs
        curriculum = [article for article in articles if article.slug in category_slugs]
        assert len(curriculum) == 23
        assert all(article.is_published for article in curriculum)
        assert all(len(article.content) > 300 for article in curriculum)
        assert all(article.warning_signs for article in curriculum)
