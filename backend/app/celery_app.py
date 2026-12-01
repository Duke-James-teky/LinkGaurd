"""Celery application and periodic maintenance schedule.

The web process never imports Celery. Start workers separately:

    celery -A app.celery_app.celery_app worker --loglevel=info
    celery -A app.celery_app.celery_app beat --loglevel=info
"""
from __future__ import annotations

from celery import Celery
from celery.schedules import crontab

from app.core.config import settings

broker_url = settings.redis_url or "redis://localhost:6379/0"

celery_app = Celery("linkguard", broker=broker_url, backend=broker_url)
celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=300,
    worker_max_tasks_per_child=200,
    broker_connection_retry_on_startup=True,
    beat_schedule={
        "purge-expired-scans": {
            "task": "app.tasks.purge_expired_scans",
            "schedule": crontab(hour="3", minute="15"),
        },
        "purge-expired-tokens": {
            "task": "app.tasks.purge_expired_tokens",
            "schedule": crontab(minute="*/30"),
        },
    },
)

celery_app.autodiscover_tasks(["app"])
