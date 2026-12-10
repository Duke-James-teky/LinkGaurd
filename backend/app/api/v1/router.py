"""API v1 router aggregation."""
from fastapi import APIRouter

from app.api.v1 import (
    admin,
    assistant,
    auth,
    education,
    feedback,
    legal,
    notifications,
    public,
    qr,
    quizzes,
    scans,
    subscriptions,
    threats,
    users,
    webhooks,
)

api_router = APIRouter()
api_router.include_router(public.router)
api_router.include_router(auth.router)
api_router.include_router(assistant.router)
api_router.include_router(legal.router)
api_router.include_router(users.router)
api_router.include_router(scans.router)
api_router.include_router(qr.router)
api_router.include_router(education.router)
api_router.include_router(quizzes.router)
api_router.include_router(threats.router)
api_router.include_router(feedback.router)
api_router.include_router(notifications.router)
api_router.include_router(subscriptions.router)
api_router.include_router(webhooks.router)
api_router.include_router(admin.router)
