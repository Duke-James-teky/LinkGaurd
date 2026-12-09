"""Premium plans, Paystack checkout and verified subscription status."""
from __future__ import annotations

import json

from fastapi import APIRouter, HTTPException, Query, Request, status

from app.api.pagination import page_meta
from app.core.config import settings
from app.core.deps import CurrentUser, DbSession
from app.schemas.common import Page
from app.schemas.subscription import (
    CheckoutConfigOut,
    PaymentCreateRequest,
    PaymentOut,
    PlanOut,
    SubscriptionOut,
)
from app.services import payment_service, subscription_service

router = APIRouter(prefix="/subscriptions", tags=["Premium & Payments"])


def _checkout_config() -> dict:
    return {
        "premium_enabled": settings.premium_enabled,
        "payment_provider": "paystack",
        "whatsapp_number": settings.whatsapp_support_number,
        "whatsapp_link": settings.whatsapp_link,
        "support_message_template": (
            "Hello LinkGuard, I need assistance with my Premium subscription payment."
        ),
        "plans": subscription_service.public_plans(),
    }


@router.get("/plans", response_model=list[PlanOut])
def plans() -> list[dict]:
    return subscription_service.public_plans()


@router.get("/me", response_model=SubscriptionOut)
def my_subscription(db: DbSession, user: CurrentUser) -> dict:
    return subscription_service.state_payload(db, user.id)


@router.get("/checkout", response_model=CheckoutConfigOut)
def checkout() -> dict:
    return _checkout_config()


@router.post("/payments", response_model=PaymentOut, status_code=status.HTTP_201_CREATED)
async def create_payment(
    payload: PaymentCreateRequest, request: Request, db: DbSession, user: CurrentUser
) -> dict:
    payment = await payment_service.create_payment(
        db,
        user=user,
        plan_code=payload.plan,
        request=request,
    )
    return payment_service.payment_payload(payment)


@router.get("/payments/verify", response_model=PaymentOut)
async def verify_payment(
    reference: str = Query(..., min_length=4, max_length=120),
    request: Request = None,
    db: DbSession = None,
    user: CurrentUser = None,
) -> dict:
    payment = await payment_service.verify_user_payment(db, user.id, reference, request=request)
    return payment_service.payment_payload(payment)


@router.post("/paystack/webhook", include_in_schema=False)
async def paystack_webhook(request: Request, db: DbSession) -> dict:
    raw_body = await request.body()
    signature = request.headers.get("x-paystack-signature", "")
    if not payment_service.verify_webhook_signature(raw_body, signature):
        raise HTTPException(status_code=401, detail="Invalid payment webhook signature.")

    try:
        event = json.loads(raw_body)
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=400, detail="Invalid webhook payload.") from exc

    if event.get("event") == "charge.success":
        data = event.get("data") if isinstance(event.get("data"), dict) else {}
        reference = data.get("reference")
        if not reference:
            raise HTTPException(status_code=400, detail="Webhook is missing its transaction reference.")
        await payment_service.verify_payment_by_reference(db, str(reference), request=request)

    return {"received": True}


@router.get("/payments", response_model=Page[PaymentOut])
def my_payments(
    db: DbSession,
    user: CurrentUser,
    page: int = Query(1, ge=1, le=200),
    page_size: int = Query(10, ge=1, le=50),
) -> dict:
    items, total = payment_service.list_user_payments(db, user.id, page=page, page_size=page_size)
    return {"items": items, "pagination": page_meta(total, page, page_size)}


@router.get("/payments/{payment_id}", response_model=PaymentOut)
def payment_detail(payment_id: str, db: DbSession, user: CurrentUser) -> dict:
    payment = payment_service.get_user_payment(db, user.id, payment_id)
    return payment_service.payment_payload(payment)
