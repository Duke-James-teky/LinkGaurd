"""Subscription, plan and Paystack checkout schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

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
    days_remaining: int | None = None
    is_premium: bool = False


class PaymentCreateRequest(BaseModel):
    plan: PlanCode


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
    payer_name: str | None = None
    payer_bank: str | None = None
    paid_at: datetime | None = None
    submitted_at: datetime
    verified_at: datetime | None = None
    rejection_reason: str | None = None
    admin_note: str | None = None
    authorization_url: str | None = None


class AdminPaymentOut(PaymentOut):
    user_id: str | None = None
    user_email: str | None = None
    user_name: str | None = None
    verified_by_email: str | None = None


class CheckoutConfigOut(BaseModel):
    premium_enabled: bool
    payment_provider: str
    whatsapp_number: str
    whatsapp_link: str
    support_message_template: str
    plans: list[PlanOut]
