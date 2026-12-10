"""Learn Center, daily security tips and Threat Watch queries."""
from __future__ import annotations

import hashlib

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from app.core.errors import NotFoundError
from app.db.base import utcnow
from app.models.education import (
    EducationArticle,
    EducationCategory,
    LessonVideo,
    SecurityTip,
    ThreatUpdate,
    UserTipState,
)
from app.models.user import UserArticleRead
from app.services.progress_service import record_activity


def list_categories(db: Session) -> list[dict]:
    rows = db.execute(
        select(EducationCategory, func.count(EducationArticle.id))
        .outerjoin(
            EducationArticle,
            and_(
                EducationArticle.category_id == EducationCategory.id,
                EducationArticle.is_published.is_(True),
            ),
        )
        .group_by(EducationCategory.id)
        .order_by(EducationCategory.order_index, EducationCategory.name)
    ).all()
    return [
        {
            "id": category.id,
            "slug": category.slug,
            "name": category.name,
            "description": category.description,
            "icon": category.icon,
            "article_count": count,
        }
        for category, count in rows
    ]


def _read_article_ids(db: Session, user_id: str | None) -> set[str]:
    if not user_id:
        return set()
    return set(
        db.execute(select(UserArticleRead.article_id).where(UserArticleRead.user_id == user_id)).scalars()
    )


def _article_summary(
    article: EducationArticle,
    read_ids: set[str],
    video_ids: set[str] | None = None,
) -> dict:
    return {
        "id": article.id,
        "slug": article.slug,
        "title": article.title,
        "summary": article.summary,
        "difficulty": article.difficulty,
        "reading_minutes": article.reading_minutes,
        "category_slug": article.category.slug if article.category else "",
        "category_name": article.category.name if article.category else "",
        "is_read": article.id in read_ids,
        "has_video": bool(video_ids and article.id in video_ids),
    }


def _video_article_ids(db: Session, article_ids: list[str]) -> set[str]:
    if not article_ids:
        return set()
    return set(
        db.execute(
            select(LessonVideo.article_id).where(
                LessonVideo.article_id.in_(article_ids),
                LessonVideo.is_published.is_(True),
            )
        ).scalars()
    )


def _video_payload(video: LessonVideo) -> dict:
    return {
        "id": video.id,
        "title": video.title,
        "channel": video.channel,
        "youtube_id": video.youtube_id,
        "description": video.description,
        "topic": video.topic,
        "duration_label": video.duration_label,
        "watch_url": f"https://www.youtube.com/watch?v={video.youtube_id}",
        "embed_url": f"https://www.youtube-nocookie.com/embed/{video.youtube_id}",
    }


def list_articles(
    db: Session,
    *,
    user_id: str | None = None,
    category: str | None = None,
    difficulty: str | None = None,
    search: str | None = None,
    page: int = 1,
    page_size: int = 12,
) -> tuple[list[dict], int]:
    conditions = [EducationArticle.is_published.is_(True)]
    stmt = select(EducationArticle).join(EducationCategory)
    if category:
        conditions.append(EducationCategory.slug == category)
    if difficulty:
        conditions.append(EducationArticle.difficulty == difficulty)
    if search:
        needle = f"%{search.strip().lower()}%"
        conditions.append(
            or_(
                func.lower(EducationArticle.title).like(needle),
                func.lower(EducationArticle.summary).like(needle),
                func.lower(EducationArticle.content).like(needle),
            )
        )
    total = db.scalar(select(func.count(EducationArticle.id)).join(EducationCategory).where(*conditions)) or 0
    stmt = (
        stmt.where(*conditions)
        .order_by(EducationCategory.order_index, EducationArticle.title)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    articles = list(db.execute(stmt).scalars())
    read_ids = _read_article_ids(db, user_id)
    video_ids = _video_article_ids(db, [article.id for article in articles])
    return [_article_summary(article, read_ids, video_ids) for article in articles], total


def get_article(db: Session, slug: str, user_id: str | None = None) -> dict:
    article = db.scalar(select(EducationArticle).where(EducationArticle.slug == slug))
    if not article or not article.is_published:
        raise NotFoundError("That lesson could not be found.")
    read_ids = _read_article_ids(db, user_id)
    videos = [
        video
        for video in (article.videos or [])
        if video.is_published
    ]
    data = _article_summary(article, read_ids, {article.id} if videos else set())
    data.update(
        {
            "content": article.content,
            "warning_signs": article.warning_signs or [],
            "prevention_tips": article.prevention_tips or [],
            "key_takeaways": article.key_takeaways or [],
            "examples": article.examples or [],
            "published_at": article.published_at,
            "videos": [_video_payload(video) for video in videos],
        }
    )
    related = list(
        db.execute(
            select(EducationArticle)
            .where(
                EducationArticle.category_id == article.category_id,
                EducationArticle.id != article.id,
                EducationArticle.is_published.is_(True),
            )
            .order_by(EducationArticle.title)
            .limit(3)
        ).scalars()
    )
    related_video_ids = _video_article_ids(db, [item.id for item in related])
    data["related"] = [
        _article_summary(item, read_ids, related_video_ids) for item in related
    ]
    article.views = (article.views or 0) + 1
    db.commit()
    return data


def mark_article_read(db: Session, user_id: str, slug: str) -> dict:
    article = db.scalar(select(EducationArticle).where(EducationArticle.slug == slug))
    if not article or not article.is_published:
        raise NotFoundError("That lesson could not be found.")
    existing = db.scalar(
        select(UserArticleRead).where(
            UserArticleRead.user_id == user_id, UserArticleRead.article_id == article.id
        )
    )
    if not existing:
        db.add(UserArticleRead(user_id=user_id, article_id=article.id))
        record_activity(db, user_id, articles_read=1)
        db.commit()
    return {"message": "Lesson marked as complete.", "slug": slug}


def _tip_state_map(db: Session, user_id: str | None, tip_ids: list[str]) -> dict[str, UserTipState]:
    if not user_id or not tip_ids:
        return {}
    states = db.execute(
        select(UserTipState).where(
            UserTipState.user_id == user_id, UserTipState.tip_id.in_(tip_ids)
        )
    ).scalars()
    return {state.tip_id: state for state in states}


def daily_tip(db: Session, user_id: str | None = None) -> dict | None:
    tips = list(
        db.execute(
            select(SecurityTip)
            .where(SecurityTip.is_active.is_(True), SecurityTip.publish_date <= utcnow().date())
            .order_by(SecurityTip.publish_date.desc(), SecurityTip.created_at.desc())
            .limit(60)
        ).scalars()
    )
    if not tips:
        return None
    states = _tip_state_map(db, user_id, [tip.id for tip in tips])
    active = [tip for tip in tips if not getattr(states.get(tip.id), "dismissed", False)]
    if not active:
        active = tips
    index = int(hashlib.sha256(utcnow().date().isoformat().encode()).hexdigest(), 16) % len(active)
    tip = active[index]
    state = states.get(tip.id)
    return {
        "id": tip.id,
        "text": tip.text,
        "category": tip.category,
        "source": tip.source,
        "publish_date": tip.publish_date,
        "saved": bool(getattr(state, "saved", False)),
    }


def set_tip_state(db: Session, user_id: str, tip_id: str, *, saved: bool | None, dismissed: bool | None) -> dict:
    tip = db.get(SecurityTip, tip_id)
    if not tip:
        raise NotFoundError("That tip could not be found.")
    state = db.scalar(
        select(UserTipState).where(UserTipState.user_id == user_id, UserTipState.tip_id == tip_id)
    )
    if state is None:
        state = UserTipState(user_id=user_id, tip_id=tip_id)
        db.add(state)
    if saved is not None:
        state.saved = saved
    if dismissed is not None:
        state.dismissed = dismissed
    db.commit()
    return {"saved": state.saved, "dismissed": state.dismissed}


def list_saved_tips(db: Session, user_id: str) -> list[dict]:
    rows = db.execute(
        select(SecurityTip)
        .join(UserTipState, UserTipState.tip_id == SecurityTip.id)
        .where(UserTipState.user_id == user_id, UserTipState.saved.is_(True))
        .order_by(SecurityTip.publish_date.desc())
    ).scalars()
    return [
        {
            "id": tip.id,
            "text": tip.text,
            "category": tip.category,
            "source": tip.source,
            "publish_date": tip.publish_date,
            "saved": True,
        }
        for tip in rows
    ]


def list_threats(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 12,
    severity: str | None = None,
    category: str | None = None,
    search: str | None = None,
) -> tuple[list[ThreatUpdate], int]:
    conditions = [ThreatUpdate.is_published.is_(True)]
    if severity:
        conditions.append(ThreatUpdate.severity == severity)
    if category:
        conditions.append(ThreatUpdate.category == category)
    if search:
        needle = f"%{search.strip().lower()}%"
        conditions.append(
            or_(
                func.lower(ThreatUpdate.title).like(needle),
                func.lower(ThreatUpdate.summary).like(needle),
            )
        )
    total = db.scalar(select(func.count(ThreatUpdate.id)).where(*conditions)) or 0
    items = list(
        db.execute(
            select(ThreatUpdate)
            .where(*conditions)
            .order_by(ThreatUpdate.published_at.desc().nullslast(), ThreatUpdate.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).scalars()
    )
    return items, total


def list_paths(db: Session, user_id: str) -> list[dict]:
    """Curated learning paths built from the published Learn Center lessons."""
    from app.services.learning_paths import LEARNING_PATHS, PATH_OBJECTIVES, all_category_slugs

    read_ids = _read_article_ids(db, user_id)
    articles = list(
        db.execute(
            select(EducationArticle)
            .join(EducationCategory)
            .where(
                EducationArticle.is_published.is_(True),
                EducationCategory.slug.in_(all_category_slugs()),
            )
            .order_by(EducationCategory.order_index, EducationArticle.title)
        ).scalars()
    )
    by_category: dict[str, list[EducationArticle]] = {}
    for article in articles:
        slug = article.category.slug if article.category else ""
        by_category.setdefault(slug, []).append(article)
    video_ids = _video_article_ids(db, [article.id for article in articles])

    payload: list[dict] = []
    for path in LEARNING_PATHS:
        lessons = [
            article
            for category_slug in path["categories"]
            for article in by_category.get(category_slug, [])
        ]
        items = [
            {
                "slug": article.slug,
                "title": article.title,
                "summary": article.summary,
                "difficulty": article.difficulty,
                "reading_minutes": article.reading_minutes,
                "category_name": article.category.name if article.category else "",
                "is_read": article.id in read_ids,
                "has_video": article.id in video_ids,
            }
            for article in lessons
        ]
        completed = sum(1 for article in lessons if article.id in read_ids)
        next_lesson = next(
            (item for item, article in zip(items, lessons, strict=False) if article.id not in read_ids),
            None,
        )
        payload.append(
            {
                "slug": path["slug"],
                "title": path["title"],
                "description": path["description"],
                "level": path["level"],
                "icon": path["icon"],
                "objectives": PATH_OBJECTIVES.get(path["slug"], []),
                "lesson_count": len(lessons),
                "completed_count": completed,
                "percent": round(completed / len(lessons) * 100) if lessons else 0,
                "next_lesson": next_lesson,
                "lessons": items,
            }
        )
    return payload


def get_threat(db: Session, threat_id: str) -> ThreatUpdate:
    threat = db.get(ThreatUpdate, threat_id)
    if not threat or not threat.is_published:
        raise NotFoundError("That update could not be found.")
    return threat
