"""Public provider webhook endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Request
from starlette.concurrency import run_in_threadpool

from app.core.deps import DbSession
from app.services.paystack_payment_service import process_webhook

router = APIRouter(prefix="/webhooks", tags=["Payment webhooks"])


@router.post("/paystack")
async def paystack_webhook(request: Request, db: DbSession) -> dict[str, str]:
    raw_body = await request.body()
    signature = request.headers.get("paystack-signature") or request.headers.get("x-paystack-signature")
    return await run_in_threadpool(process_webhook, db, raw_body, signature)
