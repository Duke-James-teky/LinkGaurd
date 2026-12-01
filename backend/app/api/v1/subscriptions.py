"""Premium plans, subscription status and manual payment submission."""
from __future__ import annotations

from fastapi import APIRouter, Query, Request, status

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

BANK_NAME = "OPay"


def _checkout_config(user) -> dict:
    return {
        "premium_enabled": settings.premium_enabled,
        "payment_provider": settings.payment_provider,
        "account_number": settings.opay_account_number if settings.premium_enabled else "",
        "account_name": settings.opay_account_name if settings.premium_enabled else "",
        "bank_name": BANK_NAME,
        "whatsapp_number": settings.whatsapp_support_number,
        "whatsapp_link": settings.whatsapp_link,
        "support_message_template": (
            "Hello LinkGuard, I need assistance with my Premium subscription payment."
        ),
        "instructions": [
            "Choose a plan and note the exact amount shown.",
            f"Transfer the exact amount to the {BANK_NAME} account shown above.",
            "Copy the transaction reference from your bank receipt.",
            "Submit the payment details here for administrator verification.",
            "Premium is activated only after an administrator confirms the transfer.",
        ],
        "plans": subscription_service.public_plans(),
    }


@router.get("/plans", response_model=list[PlanOut])
def plans() -> list[dict]:
    return subscription_service.public_plans()


@router.get("/me", response_model=SubscriptionOut)
def my_subscription(db: DbSession, user: CurrentUser) -> dict:
    return subscription_service.state_payload(db, user.id)


@router.get("/checkout", response_model=CheckoutConfigOut)
def checkout(db: DbSession, user: CurrentUser) -> dict:
    return _checkout_config(user)


@router.post("/payments", response_model=PaymentOut, status_code=status.HTTP_201_CREATED)
def submit_payment(
    payload: PaymentCreateRequest, request: Request, db: DbSession, user: CurrentUser
) -> dict:
    payment = payment_service.create_payment(
        db,
        user=user,
        plan_code=payload.plan,
        reference=payload.reference,
        payer_name=payload.payer_name,
        payer_bank=payload.payer_bank,
        paid_at=payload.paid_at,
        transaction_details=payload.transaction_details,
        request=request,
    )
    return payment_service.payment_payload(payment)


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
