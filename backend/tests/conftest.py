"""Test configuration: isolated SQLite database and helper clients."""
from __future__ import annotations

import os
import pathlib
import uuid

TEST_DB = pathlib.Path(__file__).parent / "test_linkguard.db"

os.environ.update(
    {
        "ENVIRONMENT": "testing",
        "SECRET_KEY": "test-secret-key-that-is-long-enough-for-hs256-0001",
        "DATABASE_URL": f"sqlite:///{TEST_DB.as_posix()}",
        "RATE_LIMIT_ENABLED": "false",
        "AUTO_CREATE_TABLES": "true",
        "SEED_ON_STARTUP": "false",
        "SEED_ADMIN_EMAIL": "",
        "SEED_ADMIN_PASSWORD": "",
        "PREMIUM_ENABLED": "false",
        "COOKIE_SECURE": "false",
        "TRUST_PROXY_HEADERS": "false",
        "REDIS_URL": "",
        "CORS_ORIGINS": "http://localhost:5173",
        "FRONTEND_URL": "http://localhost:5173",
        # Tests must never reach a real third-party service. The developer .env
        # may hold live keys; blank them here so a test can never send email,
        # SMS, media or AI requests, or spend a free-tier quota.
        "BREVO_API_KEY": "",
        "BREVO_SENDER_EMAIL": "",
        "CLOUDINARY_CLOUD_NAME": "",
        "CLOUDINARY_API_KEY": "",
        "CLOUDINARY_API_SECRET": "",
        "GEMINI_API_KEY": "",
        "OPENAI_API_KEY": "",
        "SENTRY_DSN": "",
        "AI_PROVIDER": "none",
        # A fake audience: signature verification is mocked in the tests, so no
        # real Google request is ever made.
        "GOOGLE_CLIENT_ID": "test-client-id.apps.googleusercontent.com",
    }
)

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.config import settings
from app.db.base import Base
from app.db.seed import seed_education, seed_quiz
from app.db.session import SessionLocal, engine
from app.main import app
from app.models.user import User

SAFE_PASSWORD = "CorrectHorse42Battery"


class CSRFClient(TestClient):
    """TestClient that mirrors the browser's CSRF double-submit behaviour."""

    def request(self, method, url, **kwargs):  # type: ignore[override]
        if method.upper() in {"POST", "PUT", "PATCH", "DELETE"}:
            token = self.cookies.get("lg_csrf")
            if token:
                headers = dict(kwargs.get("headers") or {})
                headers.setdefault("X-CSRF-Token", token)
                kwargs["headers"] = headers
        return super().request(method, url, **kwargs)


@pytest.fixture(scope="session", autouse=True)
def prepare_database():
    if TEST_DB.exists():
        TEST_DB.unlink()
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_education(db)
        seed_quiz(db)
    yield
    engine.dispose()
    if TEST_DB.exists():
        TEST_DB.unlink()


@pytest.fixture
def client():
    with CSRFClient(app) as test_client:
        yield test_client


@pytest.fixture
def register_user():
    created: list[str] = []

    def _register(test_client, email: str | None = None, password: str = SAFE_PASSWORD, name: str = "Test User"):
        address = email or f"user-{uuid.uuid4().hex[:10]}@linkguard.app"
        response = test_client.post(
            "/api/v1/auth/register",
            json={"email": address, "password": password, "full_name": name, "accept_terms": True},
        )
        assert response.status_code == 201, response.text
        created.append(address)
        return response.json()

    return _register


@pytest.fixture
def user_client(register_user):
    with CSRFClient(app) as test_client:
        data = register_user(test_client)
        test_client.user_email = data["user"]["email"]  # type: ignore[attr-defined]
        test_client.user_id = data["user"]["id"]  # type: ignore[attr-defined]
        yield test_client


@pytest.fixture
def admin_client(register_user):
    with CSRFClient(app) as test_client:
        data = register_user(test_client, name="Admin Tester")
        with SessionLocal() as db:
            user = db.scalar(select(User).where(User.id == data["user"]["id"]))
            assert user is not None
            user.role = "admin"
            user.is_email_verified = True
            db.commit()
        test_client.user_id = data["user"]["id"]  # type: ignore[attr-defined]
        yield test_client


@pytest.fixture
def premium_enabled(monkeypatch):
    original_enabled = settings.premium_enabled
    original_provider = settings.payment_provider
    monkeypatch.setattr(settings, "premium_enabled", True)
    monkeypatch.setattr(settings, "payment_provider", "opay_manual")
    yield
    monkeypatch.setattr(settings, "premium_enabled", original_enabled)
    monkeypatch.setattr(settings, "payment_provider", original_provider)
