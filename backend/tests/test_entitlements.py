"""Access levels, the configurable trial window and its expiry."""
from __future__ import annotations

from datetime import timedelta

from sqlalchemy import select

from app.core.config import settings
from app.db.base import utcnow
from app.db.session import SessionLocal
from app.models.subscription import Subscription


def _subscription_for(user_id: str) -> Subscription:
    with SessionLocal() as db:
        subscription = db.scalar(select(Subscription).where(Subscription.user_id == user_id))
        assert subscription is not None
        db.expunge(subscription)
        return subscription


def test_new_account_receives_full_access_trial(user_client):
    response = user_client.get("/api/v1/subscriptions/me")
    assert response.status_code == 200
    data = response.json()
    assert data["access_level"] == "trial"
    assert data["is_trial"] is True
    assert data["has_full_access"] is True
    assert data["is_premium"] is False
    assert data["trial_used"] is True
    assert data["trial_days"] == settings.trial_length_days
    assert data["days_remaining"] in (settings.trial_length_days, settings.trial_length_days - 1)

    subscription = _subscription_for(user_client.user_id)
    window = subscription.trial_ends_at - subscription.trial_started_at
    assert window.days == settings.trial_length_days


def test_trial_length_comes_from_configuration(register_user, monkeypatch):
    monkeypatch.setattr(settings, "trial_duration_days", 3)
    monkeypatch.setattr(settings, "trial_days", None)
    from app.main import app
    from tests.conftest import CSRFClient

    with CSRFClient(app) as client:
        data = register_user(client)
        response = client.get("/api/v1/subscriptions/me")
        assert response.status_code == 200
        payload = response.json()
        assert payload["trial_days"] == 3
        assert payload["days_remaining"] == 3

    subscription = _subscription_for(data["user"]["id"])
    assert (subscription.trial_ends_at - subscription.trial_started_at).days == 3


def test_expired_trial_falls_back_to_free_without_losing_data(user_client):
    with SessionLocal() as db:
        subscription = db.scalar(
            select(Subscription).where(Subscription.user_id == user_client.user_id)
        )
        assert subscription is not None
        subscription.trial_ends_at = utcnow() - timedelta(minutes=1)
        subscription.trial_started_at = utcnow() - timedelta(days=8)
        db.commit()

    response = user_client.get("/api/v1/subscriptions/me")
    data = response.json()
    assert data["access_level"] == "free"
    assert data["has_full_access"] is False
    assert data["is_trial"] is False
    assert data["trial_used"] is True
    assert data["limits"]["ai_questions_per_day"] >= 0

    # The account still works: the user can read their own profile and history.
    assert user_client.get("/api/v1/users/me").status_code == 200
    assert user_client.get("/api/v1/scans").status_code == 200


def test_trial_is_never_granted_twice(user_client):
    original = _subscription_for(user_client.user_id).trial_ends_at
    from app.db.session import SessionLocal as Local
    from app.services.entitlement_service import trial_window_started

    with Local() as db:
        trial_window_started(db, user_client.user_id)
        db.commit()
    assert _subscription_for(user_client.user_id).trial_ends_at == original


def test_admin_account_is_not_marked_paid(user_client, admin_client):
    response = admin_client.get("/api/v1/subscriptions/me")
    assert response.status_code == 200
    assert response.json()["is_premium"] is False
