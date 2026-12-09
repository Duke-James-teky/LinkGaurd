"""Premium plans, subscription status and Paystack checkout."""
from __future__ import annotations

from fastapi import APIRouter, Query, Request, status

from app.api.pagination import page_meta
from app.core.config import settings
from app.core.deps import CurrentUser, DbSession
from app.core.errors import ServiceUnavailableError
from app.core.rate_limit import check_rate_limit
from app.schemas.common import Page
from app.schemas.subscription import (
    CheckoutConfigOut,
    CheckoutInitializeOut,
    CheckoutInitializeRequest,
    PaymentCreateRequest,
    PaymentOut,
    PaymentVerifyRequest,
    PlanOut,
    SubscriptionOut,
)
from app.services import payment_service, paystack_payment_service, subscription_service

router = APIRouter(prefix="/subscriptions", tags=["Premium & Payments"])


def _checkout_config() -> dict:
    return {
        "premium_enabled": settings.premium_enabled,
        "payment_provider": "paystack",
        "account_number": "",
        "account_name": "",
        "bank_name": "Paystack",
        "whatsapp_number": settings.whatsapp_support_number,
        "whatsapp_link": settings.whatsapp_link,
        "support_message_template": (
            "Hello LinkGuard, I need assistance with my Premium subscription payment."
        ),
        "instructions": [
            "Choose a plan and confirm the exact amount before continuing.",
            "LinkGuard creates a secure hosted checkout session with Paystack.",
            "Complete payment on Paystack; LinkGuard never collects card details, passwords or OTPs.",
            "LinkGuard verifies the transaction directly with Paystack before activating Premium.",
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
def checkout(user: CurrentUser) -> dict:
    return _checkout_config()


@router.post(
    "/checkout/initialize",
    response_model=CheckoutInitializeOut,
    status_code=status.HTTP_201_CREATED,
)
def initialize_checkout(
    payload: CheckoutInitializeRequest, request: Request, db: DbSession, user: CurrentUser
) -> dict:
    check_rate_limit("payment:initialize", user.id, 5, 3600)
    payment = paystack_payment_service.initialize_checkout(
        db, user=user, plan_code=payload.plan, request=request
    )
    return {
        "payment_id": payment["id"],
        "reference": payment["reference"],
        "authorization_url": payment["authorization_url"],
        "access_code": payment["access_code"],
        "amount_kobo": payment["amount_kobo"],
        "amount_naira": payment["amount_naira"],
        "currency": payment["currency"],
        "status": payment["status"],
    }


@router.post("/payments/verify", response_model=PaymentOut)
def verify_checkout_payment(
    payload: PaymentVerifyRequest, request: Request, db: DbSession, user: CurrentUser
) -> dict:
    check_rate_limit("payment:verify", user.id, 20, 900)
    return paystack_payment_service.verify_user_payment(
        db, user=user, reference=payload.reference, request=request
    )


@router.post("/payments", response_model=PaymentOut, status_code=status.HTTP_201_CREATED)
def submit_payment(
    payload: PaymentCreateRequest, request: Request, db: DbSession, user: CurrentUser
) -> dict:
    if not settings.premium_enabled:
        raise ServiceUnavailableError(
            "Premium checkout is not open yet. No payment should be made at this time.",
            code="premium_not_launched",
        )
    if settings.payment_provider != "opay_manual":
        raise ServiceUnavailableError(
            "Manual payment references are disabled. Use the secure Paystack checkout.",
            code="manual_payments_disabled",
        )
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
