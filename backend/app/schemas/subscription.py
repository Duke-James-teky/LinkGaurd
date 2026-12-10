"""Subscription, plan and manual payment schemas."""
from __future__ import annotations

import re
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

PlanCode = Literal["monthly", "six_month", "annual"]


class PlanOut(BaseModel):
    code: str
    name: str
    duration_label: str
    months: int
    price_naira: int
    amount_kobo: int
    description: str
    features: list[str]
    popular: bool = False


class SubscriptionOut(BaseModel):
    plan: str
    status: str
    premium_enabled: bool
    trial_used: bool
    trial_started_at: datetime | None = None
    trial_ends_at: datetime | None = None
    current_period_start: datetime | None = None
    current_period_end: datetime | None = None
    trial_days: int = 7
    days_remaining: int | None = None
    is_premium: bool = False
    access_level: str = "free"
    has_full_access: bool = False
    is_trial: bool = False
    limits: dict[str, int | None] = Field(default_factory=dict)


class PaymentCreateRequest(BaseModel):
    plan: PlanCode
    reference: str = Field(min_length=4, max_length=120)
    payer_name: str = Field(min_length=2, max_length=160)
    payer_bank: str | None = Field(default=None, max_length=120)
    paid_at: datetime | None = None
    transaction_details: str | None = Field(default=None, max_length=1000)

    @field_validator("reference")
    @classmethod
    def _reference(cls, value: str) -> str:
        cleaned = "".join(value.split())
        if not cleaned:
            raise ValueError("A payment reference is required.")
        return cleaned


class PaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    plan: str
    plan_name: str
    amount_kobo: int
    amount_naira: int
    currency: str
    reference: str
    status: str
    provider: str = "opay_manual"
    provider_status: str | None = None
    provider_transaction_id: str | None = None
    gateway_response: str | None = None
    payer_name: str | None = None
    payer_bank: str | None = None
    transaction_details: str | None = None
    paid_at: datetime | None = None
    submitted_at: datetime
    verified_at: datetime | None = None
    rejection_reason: str | None = None
    admin_note: str | None = None


class AdminPaymentOut(PaymentOut):
    user_id: str | None = None
    user_email: str | None = None
    user_name: str | None = None
    verified_by_email: str | None = None


class PaymentApproveRequest(BaseModel):
    note: str | None = Field(default=None, max_length=1000)


class PaymentRejectRequest(BaseModel):
    reason: str = Field(min_length=5, max_length=1000)


class CheckoutConfigOut(BaseModel):
    premium_enabled: bool
    payment_provider: str
    account_number: str
    account_name: str
    bank_name: str
    whatsapp_number: str
    whatsapp_link: str
    support_message_template: str
    instructions: list[str]
    plans: list[PlanOut]


class CheckoutInitializeRequest(BaseModel):
    plan: PlanCode


class CheckoutInitializeOut(BaseModel):
    payment_id: str
    reference: str
    authorization_url: str
    access_code: str
    amount_kobo: int
    amount_naira: int
    currency: str = "NGN"
    status: str


class PaymentVerifyRequest(BaseModel):
    reference: str = Field(min_length=4, max_length=120)

    @field_validator("reference")
    @classmethod
    def _verify_reference(cls, value: str) -> str:
        cleaned = value.strip()
        if not re.fullmatch(r"[A-Za-z0-9.=-]{4,120}", cleaned):
            raise ValueError(
                "The Paystack reference may contain only letters, numbers, hyphens, periods and equals signs."
            )
        return cleaned
