"""Production configuration guard regression tests."""
from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_production_rejects_automatic_startup_seeding():
    with pytest.raises(ValidationError, match="SEED_ON_STARTUP must be false"):
        Settings(environment="production", seed_on_startup=True)


def test_production_requires_seed_to_be_explicitly_disabled():
    # The later production checks still validate secrets, database, mail and
    # storage configuration. Reaching one of those checks proves the seed
    # guard itself accepted the safe setting.
    with pytest.raises(ValidationError) as exc:
        Settings(environment="production", seed_on_startup=False)
    assert "SEED_ON_STARTUP must be false" not in str(exc.value)


def test_public_metrics_are_disabled_by_default():
    assert Settings().metrics_enabled is False


def test_assistant_defaults_to_gemini_but_provider_gate_stays_closed():
    # Inspect declared model defaults so CI-provided environment overrides do
    # not change what this regression test is asserting.
    defaults = Settings.model_fields
    assert defaults["ai_provider"].default == "gemini"
    assert defaults["gemini_model"].default == "gemini-3.5-flash-lite"
    assert defaults["ai_provider_allowed"].default is False
    assert defaults["ai_image_generation_enabled"].default is False
    assert defaults["ai_live_voice_enabled"].default is False
