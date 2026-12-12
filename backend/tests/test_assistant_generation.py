"""Tests for the gated OpenAI image-generation service."""
from __future__ import annotations

import base64
from types import SimpleNamespace

import pytest

from app.core.config import settings
from app.core.errors import ServiceUnavailableError, ValidationAppError
from app.services import assistant_generation_service, assistant_media_service

STUB_KEY = "test-image-provider-key"


class _Response:
    def __init__(self, status_code: int, payload):
        self.status_code = status_code
        self.payload = payload

    def json(self):
        return self.payload


def _configure_provider(monkeypatch):
    monkeypatch.setattr(settings, "ai_provider", "openai")
    monkeypatch.setattr(settings, "ai_provider_allowed", True)
    monkeypatch.setattr(settings, "openai_api_key", STUB_KEY)
    monkeypatch.setattr(settings, "ai_image_generation_enabled", True)


def test_generate_image_moderates_prompt_and_saves_privately(monkeypatch):
    _configure_provider(monkeypatch)
    requests = []
    image_bytes = b"small-test-png"

    class Client:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def post(self, path, json=None):
            requests.append((path, json))
            if path == "/moderations":
                return _Response(200, {"results": [{"flagged": False}]})
            return _Response(200, {"data": [{"b64_json": base64.b64encode(image_bytes).decode()}]})

    monkeypatch.setattr(assistant_generation_service.httpx, "Client", Client)
    monkeypatch.setattr(assistant_media_service, "consume_quota", lambda db, user_id: None)
    monkeypatch.setattr(assistant_media_service, "refund_quota", lambda db, user_id: None)

    stored = SimpleNamespace(
        id="image-test-id",
        width=512,
        height=512,
        created_at="created",
        expires_at="expires",
    )
    monkeypatch.setattr(
        assistant_media_service,
        "save_image",
        lambda db, **kwargs: {
            "image": stored,
            "quota": {"used": 1, "limit": 5, "remaining": 4, "resets_at": "midnight", "rule": "test"},
        },
    )

    result = assistant_generation_service.generate_image(
        None,
        user_id="test-user",
        prompt="A friendly lighthouse beside a calm sea at sunrise.",
    )

    assert [item[0] for item in requests] == ["/moderations", "/images/generations"]
    assert requests[0][1]["model"] == settings.openai_moderation_model
    assert requests[1][1]["model"] == settings.openai_image_model
    assert result["id"] == "image-test-id"
    assert result["image_url"] == "/api/v1/assistant/images/image-test-id"
    assert result["model"] == settings.openai_image_model


def test_generate_image_stays_disabled_by_default(monkeypatch):
    _configure_provider(monkeypatch)
    monkeypatch.setattr(settings, "ai_image_generation_enabled", False)

    with pytest.raises(ServiceUnavailableError) as caught:
        assistant_generation_service.generate_image(
            None,
            user_id="test-user",
            prompt="A friendly lighthouse beside a calm sea at sunrise.",
        )
    assert caught.value.code == "ai_image_generation_disabled"


def test_flagged_image_prompt_is_not_sent_to_image_generation(monkeypatch):
    _configure_provider(monkeypatch)
    requests = []

    class Client:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def post(self, path, json=None):
            requests.append(path)
            return _Response(200, {"results": [{"flagged": True}]})

    monkeypatch.setattr(assistant_generation_service.httpx, "Client", Client)

    with pytest.raises(ValidationAppError) as caught:
        assistant_generation_service.generate_image(
            None,
            user_id="test-user",
            prompt="This image request should be blocked by moderation.",
        )
    assert caught.value.code == "ai_content_blocked"
    assert requests == ["/moderations"]
