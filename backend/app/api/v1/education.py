"""Learn Center endpoints for signed-in users."""
from __future__ import annotations

from fastapi import APIRouter, Query

from app.api.pagination import page_meta
from app.core.deps import CurrentUser, DbSession
from app.schemas.common import MessageResponse, Page
from app.schemas.education import (
    ArticleDetailOut,
    ArticleSummaryOut,
    EducationCategoryOut,
    LearningPathOut,
    TipOut,
    TipStateRequest,
)
from app.schemas.user import LearningProgressOut
from app.services import education_service, user_service

router = APIRouter(prefix="/education", tags=["Education"])


@router.get("/categories", response_model=list[EducationCategoryOut])
def categories(db: DbSession, _: CurrentUser) -> list[dict]:
    return education_service.list_categories(db)


@router.get("/paths", response_model=list[LearningPathOut])
def paths(db: DbSession, user: CurrentUser) -> list[dict]:
    return education_service.list_paths(db, user.id)


@router.get("/articles", response_model=Page[ArticleSummaryOut])
def articles(
    db: DbSession,
    user: CurrentUser,
    category: str | None = Query(default=None, max_length=80),
    difficulty: str | None = Query(default=None, pattern="^(beginner|intermediate|advanced)$"),
    search: str | None = Query(default=None, max_length=120),
    page: int = Query(1, ge=1, le=500),
    page_size: int = Query(9, ge=1, le=50),
) -> dict:
    items, total = education_service.list_articles(
        db,
        user_id=user.id,
        category=category,
        difficulty=difficulty,
        search=search,
        page=page,
        page_size=page_size,
    )
    return {"items": items, "pagination": page_meta(total, page, page_size)}


@router.get("/articles/{slug}", response_model=ArticleDetailOut)
def article(slug: str, db: DbSession, user: CurrentUser) -> dict:
    return education_service.get_article(db, slug, user.id)


@router.post("/articles/{slug}/read", response_model=MessageResponse)
def mark_read(slug: str, db: DbSession, user: CurrentUser) -> dict:
    return education_service.mark_article_read(db, user.id, slug)


@router.get("/tips/daily", response_model=TipOut | None)
def daily_tip(db: DbSession, user: CurrentUser) -> dict | None:
    return education_service.daily_tip(db, user.id)


@router.post("/tips/{tip_id}/state")
def tip_state(tip_id: str, payload: TipStateRequest, db: DbSession, user: CurrentUser) -> dict:
    return education_service.set_tip_state(
        db, user.id, tip_id, saved=payload.saved, dismissed=payload.dismissed
    )


@router.get("/progress", response_model=LearningProgressOut)
def progress(db: DbSession, user: CurrentUser) -> dict:
    return user_service.learning_payload(db, user.id)
