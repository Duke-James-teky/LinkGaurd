"""Password recovery token lifecycle tests."""

from datetime import timedelta
import secrets

from sqlalchemy import select

from app.core.security import hash_token
from app.db.base import utcnow
from app.db.session import SessionLocal
from app.models.user import PasswordResetToken


def test_requesting_a_new_password_link_invalidates_the_previous_one(user_client):
    first = user_client.post(
        "/api/v1/auth/forgot-password",
        json={"email": user_client.user_email},
    )
    assert first.status_code == 200
    previous_token = first.json()["reset_token"]
    assert previous_token

    second = user_client.post(
        "/api/v1/auth/forgot-password",
        json={"email": user_client.user_email},
    )
    assert second.status_code == 200
    latest_token = second.json()["reset_token"]
    assert latest_token and latest_token != previous_token

    stale = user_client.post(
        "/api/v1/auth/reset-password",
        json={"token": previous_token, "password": "NewPassword12345"},
    )
    assert stale.status_code == 422
    assert stale.json()["error"]["code"] == "token_invalid"

    accepted = user_client.post(
        "/api/v1/auth/reset-password",
        json={"token": latest_token, "password": "NewPassword12345"},
    )
    assert accepted.status_code == 200


def test_successful_reset_invalidates_every_other_active_link(user_client):
    first_token = secrets.token_urlsafe(40)
    second_token = secrets.token_urlsafe(40)
    expiry = utcnow() + timedelta(minutes=60)

    with SessionLocal() as db:
        db.add_all(
            [
                PasswordResetToken(
                    user_id=user_client.user_id,
                    token_hash=hash_token(first_token),
                    expires_at=expiry,
                ),
                PasswordResetToken(
                    user_id=user_client.user_id,
                    token_hash=hash_token(second_token),
                    expires_at=expiry,
                ),
            ]
        )
        db.commit()

    accepted = user_client.post(
        "/api/v1/auth/reset-password",
        json={"token": first_token, "password": "NewPassword12345"},
    )
    assert accepted.status_code == 200

    stale = user_client.post(
        "/api/v1/auth/reset-password",
        json={"token": second_token, "password": "DifferentPassword567"},
    )
    assert stale.status_code == 422
    assert stale.json()["error"]["code"] == "token_invalid"

    with SessionLocal() as db:
        tokens = list(
            db.scalars(
                select(PasswordResetToken).where(
                    PasswordResetToken.user_id == user_client.user_id
                )
            )
        )
        assert len(tokens) == 2
        assert all(token.used_at is not None for token in tokens)
