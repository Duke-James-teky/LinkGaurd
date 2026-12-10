"""Public website endpoints: config, education preview and anonymous scanning."""
from __future__ import annotations

from fastapi import APIRouter, Query, Request

from app.api.pagination import page_meta
from app.core.config import settings
from app.core.deps import DbSession, OptionalUser
from app.core.rate_limit import enforce_anonymous_scan_limit
from app.schemas.admin import PublicConfigOut
from app.schemas.common import Page
from app.schemas.education import (
    ArticleDetailOut,
    ArticleSummaryOut,
    EducationCategoryOut,
    ThreatOut,
)
from app.schemas.scan import PublicScanResult, ScanRequest
from app.services import education_service
from app.services.scan_service import analyze_url, public_scan_payload
from app.services.subscription_service import public_plans

router = APIRouter(prefix="/public", tags=["Public"])

SUPPORT_TEMPLATE = "Hello LinkGuard, I need assistance with my Premium subscription payment."


@router.get("/config", response_model=PublicConfigOut)
def public_config() -> dict:
    providers = []
    if settings.google_safe_browsing_api_key:
        providers.append("google_safe_browsing")
    if settings.virustotal_api_key:
        providers.append("virustotal")
    return {
        "app_name": settings.app_name,
        "environment": settings.environment,
        "password_min_length": settings.password_min_length,
        "premium_enabled": settings.premium_enabled,
        "trial_days": settings.trial_length_days,
        "ai_assistant_enabled": settings.ai_assistant_enabled,
        "screenshot_available": settings.screenshots_configured,
        "whatsapp_number": settings.whatsapp_support_number,
        "whatsapp_link": settings.whatsapp_link,
        "support_message_template": SUPPORT_TEMPLATE,
        "opay_account_number": settings.opay_account_number if settings.premium_enabled else None,
        "opay_account_name": settings.opay_account_name if settings.premium_enabled else None,
        "plans": public_plans(),
        "ai_enabled": bool(settings.openai_api_key) and settings.ai_question_generation_enabled,
        "threat_intel_providers": providers,
        "version": settings.version,
    }


@router.get("/education/categories", response_model=list[EducationCategoryOut])
def categories(db: DbSession) -> list[dict]:
    return education_service.list_categories(db)


@router.get("/education/articles", response_model=Page[ArticleSummaryOut])
def articles(
    db: DbSession,
    category: str | None = Query(default=None, max_length=80),
    difficulty: str | None = Query(default=None, pattern="^(beginner|intermediate|advanced)$"),
    search: str | None = Query(default=None, max_length=120),
    page: int = Query(1, ge=1, le=500),
    page_size: int = Query(9, ge=1, le=50),
) -> dict:
    items, total = education_service.list_articles(
        db, category=category, difficulty=difficulty, search=search, page=page, page_size=page_size
    )
    return {"items": items, "pagination": page_meta(total, page, page_size)}


@router.get("/education/articles/{slug}", response_model=ArticleDetailOut)
def article(slug: str, db: DbSession) -> dict:
    return education_service.get_article(db, slug)


@router.get("/threats", response_model=Page[ThreatOut])
def threats(
    db: DbSession,
    page: int = Query(1, ge=1, le=500),
    page_size: int = Query(9, ge=1, le=50),
    severity: str | None = Query(default=None, pattern="^(low|medium|high|critical)$"),
    category: str | None = Query(default=None, max_length=60),
    search: str | None = Query(default=None, max_length=120),
) -> dict:
    items, total = education_service.list_threats(
        db, page=page, page_size=page_size, severity=severity, category=category, search=search
    )
    return {"items": items, "pagination": page_meta(total, page, page_size)}


@router.post("/scan", response_model=PublicScanResult)
async def public_scan(payload: ScanRequest, request: Request, db: DbSession, user: OptionalUser) -> dict:
    enforce_anonymous_scan_limit(request)
    result = await analyze_url(payload.url)
    return public_scan_payload(result)
