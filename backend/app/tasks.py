"""Background maintenance tasks executed by Celery workers."""
from __future__ import annotations

from datetime import timedelta

from sqlalchemy import delete, or_

from app.celery_app import celery_app
from app.core.logging import get_logger
from app.db.base import utcnow
from app.db.session import SessionLocal
from app.models.scan import Scan
from app.models.user import EmailVerificationToken, PasswordResetToken

logger = get_logger(__name__)


@celery_app.task(name="app.tasks.purge_expired_scans")
def purge_expired_scans() -> int:
    """Remove scans whose retention window has elapsed."""
    db = SessionLocal()
    try:
        result = db.execute(
            delete(Scan).where(Scan.expires_at.is_not(None), Scan.expires_at < utcnow())
        )
        db.commit()
        removed = int(result.rowcount or 0)
        logger.info("Purged %s expired scan(s)", removed)
        return removed
    except Exception:
        db.rollback()
        logger.exception("Expired scan cleanup failed")
        raise
    finally:
        db.close()


@celery_app.task(name="app.tasks.purge_expired_tokens")
def purge_expired_tokens() -> int:
    """Remove used or long-expired email verification and password reset tokens."""
    db = SessionLocal()
    try:
        cutoff = utcnow() - timedelta(days=1)
        removed = 0
        for model in (EmailVerificationToken, PasswordResetToken):
            result = db.execute(
                delete(model).where(
                    or_(model.expires_at < cutoff, model.used_at.is_not(None))
                )
            )
            removed += int(result.rowcount or 0)
        db.commit()
        logger.info("Purged %s expired or used token(s)", removed)
        return removed
    except Exception:
        db.rollback()
        logger.exception("Token cleanup failed")
        raise
    finally:
        db.close()
