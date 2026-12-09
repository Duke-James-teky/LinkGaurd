"""Administrator API: statistics, users, content, question bank, payments, audit."""
from __future__ import annotations

import re

from fastapi import APIRouter, File, Query, Request, Response, UploadFile
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from app.api.pagination import page_meta
from app.core.deps import AdminUser, DbSession
from app.core.errors import NotFoundError, ValidationAppError
from app.core.rate_limit import enforce_ai_limit
from app.db.base import utcnow
from app.models.education import (
    EducationArticle,
    EducationCategory,
    SecurityTip,
    ThreatUpdate,
)
from app.models.scan import Scan
from app.models.subscription import Subscription
from app.schemas.admin import (
    AdminOverviewOut,
    AdminUserUpdate,
    AuditLogOut,
    SystemSettingOut,
    SystemSettingUpdate,
)
from app.schemas.common import MessageResponse, Page
from app.schemas.education import (
    ArticleUpsertRequest,
    CategoryCreateRequest,
    EducationCategoryOut,
    ThreatOut,
    ThreatUpsertRequest,
    TipCreateRequest,
    TipOut,
)
from app.schemas.feedback import (
    AdminReplyRequest,
    AdminTicketUpdate,
    FeedbackMessageOut,
    TicketDetailOut,
    TicketOut,
)
from app.schemas.quiz import (
    GenerateQuestionsRequest,
    GenerateQuestionsResponse,
    ImportCommitRequest,
    ImportCommitResponse,
    ImportPreviewResponse,
    QuestionAdminOut,
    QuestionCreateRequest,
    QuestionReviewRequest,
    QuestionUpdateRequest,
)
from app.schemas.subscription import AdminPaymentOut
from app.schemas.user import AdminUserOut
from app.services import (
    admin_service,
    ai_question_service,
    education_service,
    feedback_service,
    payment_service,
    question_bank_service,
)

router = APIRouter(prefix="/admin", tags=["Administration"])


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug[:140] or "lesson"


def _unique_slug(db: DbSession, base: str) -> str:
    candidate = base
    index = 2
    while db.scalar(select(EducationArticle.id).where(EducationArticle.slug == candidate)):
        candidate = f"{base}-{index}"
        index += 1
    return candidate


# --------------------------------------------------------------------------
# Overview, users, audit, settings
# --------------------------------------------------------------------------


@router.get("/overview", response_model=AdminOverviewOut)
def overview(db: DbSession, admin: AdminUser) -> dict:
    return admin_service.overview(db)


@router.get("/users", response_model=Page[AdminUserOut])
def users(
    db: DbSession,
    admin: AdminUser,
    page: int = Query(1, ge=1, le=1000),
    page_size: int = Query(20, ge=1, le=100),
    search: str | None = Query(default=None, max_length=160),
    role: str | None = Query(default=None, pattern="^(user|admin)$"),
) -> dict:
    items, total = admin_service.list_users(
        db, page=page, page_size=page_size, search=search, role=role
    )
    return {"items": items, "pagination": page_meta(total, page, page_size)}


@router.patch("/users/{user_id}", response_model=AdminUserOut)
def update_user(user_id: str, payload: AdminUserUpdate, request: Request, db: DbSession, admin: AdminUser) -> dict:
    target = admin_service.update_user(
        db, actor=admin, target_id=user_id, payload=payload.model_dump(exclude_unset=True), request=request
    )
    scan_count = db.scalar(select(func.count(Scan.id)).where(Scan.user_id == target.id)) or 0
    plan = db.scalar(select(Subscription.plan).where(Subscription.user_id == target.id)) or "free"
    return {
        "id": target.id,
        "email": target.email,
        "full_name": target.full_name,
        "role": target.role,
        "is_active": target.is_active,
        "is_email_verified": target.is_email_verified,
        "created_at": target.created_at,
        "last_login_at": target.last_login_at,
        "scan_count": int(scan_count),
        "plan": plan,
    }


@router.get("/audit-logs", response_model=Page[AuditLogOut])
def audit_logs(
    db: DbSession,
    admin: AdminUser,
    page: int = Query(1, ge=1, le=1000),
    page_size: int = Query(30, ge=1, le=100),
    action: str | None = Query(default=None, max_length=80),
    search: str | None = Query(default=None, max_length=160),
) -> dict:
    items, total = admin_service.list_audit_logs(
        db, page=page, page_size=page_size, action=action, search=search
    )
    return {"items": items, "pagination": page_meta(total, page, page_size)}


@router.get("/settings", response_model=list[SystemSettingOut])
def settings_list(db: DbSession, admin: AdminUser) -> list[dict]:
    return [
        {"key": item.key, "value": item.value, "updated_at": item.updated_at}
        for item in admin_service.list_settings(db)
    ]


@router.patch("/settings/{key}", response_model=SystemSettingOut)
def setting_update(key: str, payload: SystemSettingUpdate, request: Request, db: DbSession, admin: AdminUser) -> dict:
    setting = admin_service.set_setting(db, actor=admin, key=key, value=payload.value, request=request)
    return {"key": setting.key, "value": setting.value, "updated_at": setting.updated_at}


# --------------------------------------------------------------------------
# Question bank
# --------------------------------------------------------------------------


@router.get("/questions", response_model=Page[QuestionAdminOut])
def questions(
    db: DbSession,
    admin: AdminUser,
    page: int = Query(1, ge=1, le=2000),
    page_size: int = Query(20, ge=1, le=100),
    status_filter: str | None = Query(default=None, alias="status"),
    category: str | None = Query(default=None, max_length=80),
    difficulty: str | None = Query(default=None, max_length=20),
    origin: str | None = Query(default=None, max_length=20),
    search: str | None = Query(default=None, max_length=160),
    sort: str = Query(default="newest", pattern="^(newest|oldest|difficulty|accuracy)$"),
) -> dict:
    items, total = question_bank_service.list_questions(
        db,
        page=page,
        page_size=page_size,
        status=status_filter,
        category=category,
        difficulty=difficulty,
        origin=origin,
        search=search,
        sort=sort,
    )
    return {
        "items": [question_bank_service.question_payload(item) for item in items],
        "pagination": page_meta(total, page, page_size),
    }


@router.post("/questions", response_model=QuestionAdminOut, status_code=201)
def create_question(payload: QuestionCreateRequest, db: DbSession, admin: AdminUser) -> dict:
    question = question_bank_service.create_question(
        db,
        actor=admin,
        category_slug=payload.category,
        text=payload.text,
        options=[option.model_dump() for option in payload.options],
        question_type=payload.question_type,
        difficulty=payload.difficulty,
        explanation=payload.explanation,
        hint=payload.hint,
        tags=payload.tags,
        source=payload.source,
        subcategory=payload.subcategory,
        topic=payload.topic,
        status=payload.status,
        origin="manual",
    )
    return question_bank_service.question_payload(question)


@router.get("/questions/analytics")
def question_analytics(db: DbSession, admin: AdminUser) -> dict:
    return question_bank_service.analytics(db)


@router.get("/questions/import/template")
def import_template(admin: AdminUser) -> Response:
    return Response(
        content=question_bank_service.template_csv(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="linkguard-question-import-template.csv"'},
    )


@router.post("/questions/import/preview", response_model=ImportPreviewResponse)
async def import_preview(
    db: DbSession, admin: AdminUser, file: UploadFile = File(...)
) -> dict:
    content = await file.read(2 * 1024 * 1024 + 1)
    if len(content) > 2 * 1024 * 1024:
        raise ValidationAppError("Import files must be 2 MB or smaller.", code="file_too_large")
    return question_bank_service.import_preview(db, content, file.filename or "upload.csv")


@router.post("/questions/import", response_model=ImportCommitResponse)
def import_commit(payload: ImportCommitRequest, db: DbSession, admin: AdminUser) -> dict:
    rows = []
    for row in payload.rows:
        data = row.model_dump()
        data["options"] = [
            option if isinstance(option, dict) else option.model_dump()
            for option in data["options"]
        ]
        rows.append(data)
    return question_bank_service.import_commit(db, actor=admin, rows=rows, status=payload.status)


@router.post("/questions/generate", response_model=GenerateQuestionsResponse)
async def generate_questions(
    payload: GenerateQuestionsRequest, db: DbSession, admin: AdminUser
) -> dict:
    enforce_ai_limit(admin.id)
    return await ai_question_service.generate_questions(
        db,
        actor=admin,
        category=payload.category,
        difficulty=payload.difficulty,
        question_type=payload.question_type,
        count=payload.count,
        require_explanation=payload.require_explanation,
        require_hint=payload.require_hint,
        topic=payload.topic,
        subcategory=payload.subcategory,
    )


@router.get("/questions/{question_id}", response_model=QuestionAdminOut)
def get_question(question_id: str, db: DbSession, admin: AdminUser) -> dict:
    return question_bank_service.question_payload(question_bank_service.get_question(db, question_id))


@router.patch("/questions/{question_id}", response_model=QuestionAdminOut)
def update_question(
    question_id: str, payload: QuestionUpdateRequest, db: DbSession, admin: AdminUser
) -> dict:
    question = question_bank_service.get_question(db, question_id)
    updates = payload.model_dump(exclude_unset=True)
    if updates.get("options") is not None:
        updates["options"] = [
            option if isinstance(option, dict) else option.model_dump() for option in updates["options"]
        ]
    updated = question_bank_service.update_question(db, actor=admin, question=question, payload=updates)
    return question_bank_service.question_payload(updated)


@router.delete("/questions/{question_id}", response_model=MessageResponse)
def delete_question(question_id: str, db: DbSession, admin: AdminUser) -> dict:
    question = question_bank_service.get_question(db, question_id)
    question_bank_service.delete_question(db, actor=admin, question=question)
    return {"message": "Question deleted."}


@router.post("/questions/{question_id}/review", response_model=QuestionAdminOut)
def review_question(
    question_id: str, payload: QuestionReviewRequest, action: str, db: DbSession, admin: AdminUser
) -> dict:
    question = question_bank_service.get_question(db, question_id)
    updated = question_bank_service.review_question(
        db, actor=admin, question=question, action=action, note=payload.note
    )
    return question_bank_service.question_payload(updated)


# --------------------------------------------------------------------------
# Education content, tips and Threat Watch
# --------------------------------------------------------------------------


@router.get("/education/categories", response_model=list[EducationCategoryOut])
def education_categories(db: DbSession, admin: AdminUser) -> list[dict]:
    return education_service.list_categories(db)


@router.post("/education/categories", response_model=EducationCategoryOut, status_code=201)
def create_category(payload: CategoryCreateRequest, db: DbSession, admin: AdminUser) -> dict:
    existing = db.scalar(select(EducationCategory).where(EducationCategory.slug == payload.slug))
    if existing:
        raise ValidationAppError("That category slug is already in use.", code="slug_in_use")
    category = EducationCategory(**payload.model_dump())
    db.add(category)
    db.commit()
    db.refresh(category)
    return {
        "id": category.id,
        "slug": category.slug,
        "name": category.name,
        "description": category.description,
        "icon": category.icon,
        "article_count": 0,
    }


def _article_admin_payload(article: EducationArticle) -> dict:
    return {
        "id": article.id,
        "slug": article.slug,
        "title": article.title,
        "summary": article.summary,
        "content": article.content,
        "difficulty": article.difficulty,
        "reading_minutes": article.reading_minutes,
        "category_slug": article.category.slug if article.category else "",
        "category_name": article.category.name if article.category else "",
        "warning_signs": article.warning_signs or [],
        "prevention_tips": article.prevention_tips or [],
        "key_takeaways": article.key_takeaways or [],
        "examples": article.examples or [],
        "is_published": article.is_published,
        "views": article.views,
        "published_at": article.published_at,
        "updated_at": article.updated_at,
    }


@router.get("/education/articles")
def admin_articles(
    db: DbSession,
    admin: AdminUser,
    page: int = Query(1, ge=1, le=500),
    page_size: int = Query(20, ge=1, le=100),
    search: str | None = Query(default=None, max_length=160),
) -> dict:
    stmt = select(EducationArticle).options(selectinload(EducationArticle.category))
    conditions = []
    if search:
        needle = f"%{search.lower()}%"
        conditions.append(func.lower(EducationArticle.title).like(needle))
    if conditions:
        stmt = stmt.where(*conditions)
    total = db.scalar(select(func.count(EducationArticle.id)).where(*conditions)) or 0
    items = list(
        db.execute(
            stmt.order_by(EducationArticle.updated_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).scalars()
    )
    return {
        "items": [_article_admin_payload(item) for item in items],
        "pagination": page_meta(total, page, page_size),
    }


@router.post("/education/articles", status_code=201)
def create_article(payload: ArticleUpsertRequest, db: DbSession, admin: AdminUser) -> dict:
    category = db.scalar(select(EducationCategory).where(EducationCategory.slug == payload.category_slug))
    if not category:
        raise ValidationAppError("Choose a valid education category.", code="invalid_category")
    article = EducationArticle(
        category_id=category.id,
        slug=_unique_slug(db, payload.slug or slugify(payload.title)),
        title=payload.title,
        summary=payload.summary,
        content=payload.content,
        difficulty=payload.difficulty,
        reading_minutes=payload.reading_minutes,
        warning_signs=payload.warning_signs,
        prevention_tips=payload.prevention_tips,
        key_takeaways=payload.key_takeaways,
        examples=payload.examples,
        is_published=payload.is_published,
        published_at=utcnow() if payload.is_published else None,
        created_by=admin.id,
    )
    db.add(article)
    db.commit()
    db.refresh(article)
    return _article_admin_payload(article)


@router.patch("/education/articles/{article_id}")
def update_article(
    article_id: str, payload: ArticleUpsertRequest, db: DbSession, admin: AdminUser
) -> dict:
    article = db.get(EducationArticle, article_id)
    if not article:
        raise NotFoundError("That lesson could not be found.")
    category = db.scalar(select(EducationCategory).where(EducationCategory.slug == payload.category_slug))
    if not category:
        raise ValidationAppError("Choose a valid education category.", code="invalid_category")
    was_published = article.is_published
    article.category_id = category.id
    article.title = payload.title
    article.summary = payload.summary
    article.content = payload.content
    article.difficulty = payload.difficulty
    article.reading_minutes = payload.reading_minutes
    article.warning_signs = payload.warning_signs
    article.prevention_tips = payload.prevention_tips
    article.key_takeaways = payload.key_takeaways
    article.examples = payload.examples
    article.is_published = payload.is_published
    if payload.is_published and not was_published:
        article.published_at = utcnow()
    db.commit()
    db.refresh(article)
    return _article_admin_payload(article)


@router.get("/tips")
def admin_tips(db: DbSession, admin: AdminUser, limit: int = Query(50, ge=1, le=200)) -> list[dict]:
    items = list(
        db.execute(
            select(SecurityTip).order_by(SecurityTip.publish_date.desc()).limit(limit)
        ).scalars()
    )
    return [
        {
            "id": tip.id,
            "text": tip.text,
            "category": tip.category,
            "source": tip.source,
            "publish_date": tip.publish_date,
            "is_active": tip.is_active,
        }
        for tip in items
    ]


@router.post("/tips", response_model=TipOut, status_code=201)
def create_tip(payload: TipCreateRequest, db: DbSession, admin: AdminUser) -> dict:
    tip = SecurityTip(
        text=payload.text,
        category=payload.category,
        source=payload.source,
        publish_date=payload.publish_date or utcnow().date(),
        created_by=admin.id,
    )
    db.add(tip)
    db.commit()
    db.refresh(tip)
    return {
        "id": tip.id,
        "text": tip.text,
        "category": tip.category,
        "source": tip.source,
        "publish_date": tip.publish_date,
        "saved": False,
    }


@router.get("/threats")
def admin_threats(
    db: DbSession,
    admin: AdminUser,
    page: int = Query(1, ge=1, le=500),
    page_size: int = Query(20, ge=1, le=100),
) -> dict:
    total = db.scalar(select(func.count(ThreatUpdate.id))) or 0
    items = list(
        db.execute(
            select(ThreatUpdate)
            .order_by(ThreatUpdate.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).scalars()
    )
    payload = []
    for item in items:
        data = ThreatOut.model_validate(item).model_dump()
        data["is_published"] = item.is_published
        payload.append(data)
    return {"items": payload, "pagination": page_meta(total, page, page_size)}


@router.post("/threats", response_model=ThreatOut, status_code=201)
def create_threat(payload: ThreatUpsertRequest, db: DbSession, admin: AdminUser) -> dict:
    threat = ThreatUpdate(
        **payload.model_dump(),
        published_at=utcnow() if payload.is_published else None,
        created_by=admin.id,
    )
    db.add(threat)
    db.commit()
    db.refresh(threat)
    return threat


@router.patch("/threats/{threat_id}", response_model=ThreatOut)
def update_threat(
    threat_id: str, payload: ThreatUpsertRequest, db: DbSession, admin: AdminUser
) -> dict:
    threat = db.get(ThreatUpdate, threat_id)
    if not threat:
        raise NotFoundError("That update could not be found.")
    was_published = threat.is_published
    for key, value in payload.model_dump().items():
        setattr(threat, key, value)
    if payload.is_published and not was_published:
        threat.published_at = utcnow()
    db.commit()
    db.refresh(threat)
    return threat


# --------------------------------------------------------------------------
# Feedback inbox
# --------------------------------------------------------------------------


@router.get("/feedback", response_model=Page[TicketOut])
def feedback_inbox(
    db: DbSession,
    admin: AdminUser,
    page: int = Query(1, ge=1, le=1000),
    page_size: int = Query(20, ge=1, le=100),
    status_filter: str | None = Query(default=None, alias="status"),
    category: str | None = Query(default=None, max_length=40),
    priority: str | None = Query(default=None, max_length=20),
    search: str | None = Query(default=None, max_length=160),
    archived: bool | None = Query(default=False),
) -> dict:
    items, total = feedback_service.admin_list_tickets(
        db,
        page=page,
        page_size=page_size,
        status=status_filter,
        category=category,
        priority=priority,
        search=search,
        archived=archived,
    )
    return {
        "items": [feedback_service.ticket_payload(item) for item in items],
        "pagination": page_meta(total, page, page_size),
    }


@router.get("/feedback/{ticket_id}", response_model=TicketDetailOut)
def feedback_detail(ticket_id: str, db: DbSession, admin: AdminUser) -> dict:
    ticket = feedback_service.get_ticket(db, ticket_id, admin, admin=True)
    return feedback_service.ticket_payload(ticket, include_messages=True)


@router.patch("/feedback/{ticket_id}", response_model=TicketOut)
def feedback_update(
    ticket_id: str, payload: AdminTicketUpdate, db: DbSession, admin: AdminUser
) -> dict:
    ticket = feedback_service.get_ticket(db, ticket_id, admin, admin=True)
    updated = feedback_service.update_ticket(
        db,
        ticket,
        status=payload.status,
        priority=payload.priority,
        assigned_to=payload.assigned_to,
        archived=payload.archived,
    )
    return feedback_service.ticket_payload(updated)


@router.post("/feedback/{ticket_id}/messages", response_model=FeedbackMessageOut)
def feedback_reply(
    ticket_id: str, payload: AdminReplyRequest, db: DbSession, admin: AdminUser
) -> dict:
    ticket = feedback_service.get_ticket(db, ticket_id, admin, admin=True)
    message = feedback_service.add_staff_message(
        db, ticket, admin, payload.message, status=payload.status
    )
    return {
        "id": message.id,
        "body": message.body,
        "author_name": message.author_name,
        "is_staff": message.is_staff,
        "created_at": message.created_at,
        "attachments": [],
    }


# --------------------------------------------------------------------------
# Payment ledger (Paystack verifies automatically)
# --------------------------------------------------------------------------


@router.get("/payments", response_model=Page[AdminPaymentOut])
def payments(
    db: DbSession,
    admin: AdminUser,
    page: int = Query(1, ge=1, le=1000),
    page_size: int = Query(20, ge=1, le=100),
    status_filter: str | None = Query(default=None, alias="status"),
    search: str | None = Query(default=None, max_length=160),
) -> dict:
    items, total = payment_service.admin_list_payments(
        db, page=page, page_size=page_size, status=status_filter, search=search
    )
    return {"items": items, "pagination": page_meta(total, page, page_size)}

# --------------------------------------------------------------------------


@router.get("/payments", response_model=Page[AdminPaymentOut])
def payments(
    db: DbSession,
    admin: AdminUser,
    page: int = Query(1, ge=1, le=1000),
    page_size: int = Query(20, ge=1, le=100),
    status_filter: str | None = Query(default=None, alias="status"),
    search: str | None = Query(default=None, max_length=160),
) -> dict:
    items, total = payment_service.admin_list_payments(
        db, page=page, page_size=page_size, status=status_filter, search=search
    )
    return {"items": items, "pagination": page_meta(total, page, page_size)}


@router.post("/payments/{payment_id}/approve", response_model=AdminPaymentOut)
def approve_payment(
    payment_id: str, payload: PaymentVerifyRequest, request: Request, db: DbSession, admin: AdminUser
) -> dict:
    data = payment_service.approve_payment(
        db, admin=admin, payment_id=payment_id, note=payload.note, request=request
    )
    data.update({"user_id": None, "user_email": None, "user_name": None, "verified_by_email": admin.email})
    return data


@router.post("/payments/{payment_id}/reject", response_model=AdminPaymentOut)
def reject_payment(
    payment_id: str, payload: PaymentRejectRequest, request: Request, db: DbSession, admin: AdminUser
) -> dict:
    data = payment_service.reject_payment(
        db, admin=admin, payment_id=payment_id, reason=payload.reason, request=request
    )
    data.update({"user_id": None, "user_email": None, "user_name": None, "verified_by_email": admin.email})
    return data
