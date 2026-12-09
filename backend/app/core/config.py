"""Application configuration loaded from environment variables."""
from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central runtime configuration.

    Every secret or environment-specific value is read from the environment so
    that no credential is embedded in source control. Development defaults exist
    only for local use and are rejected in production.
    """

    model_config = SettingsConfigDict(
        env_file=(".env",),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "LinkGuard"
    environment: Literal["development", "testing", "production"] = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"
    version: str = "1.0.0"

    # --- Authentication -----------------------------------------------------
    secret_key: str = "dev-only-insecure-key-please-change-this-value"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 30
    refresh_token_days: int = 14
    cookie_secure: bool = False
    cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    cookie_domain: str = ""
    password_min_length: int = 10

    # --- URLs / CORS --------------------------------------------------------
    frontend_url: str = "http://localhost:5173"
    cors_origins: str = "http://localhost:5173"
    trust_proxy_headers: bool = True

    # --- Transactional email (Brevo) ---------------------------------------
    brevo_api_key: str = ""
    brevo_sender_email: str = ""
    brevo_sender_name: str = "LinkGuard"
    brevo_reply_to_email: str = ""

    # --- Storage ------------------------------------------------------------
    database_url: str = "sqlite:///./linkguard.db"
    db_echo: bool = False
    media_root: str = "./media"
    max_upload_bytes: int = 5 * 1024 * 1024
    allowed_upload_types: str = (
        "image/jpeg,image/png,image/webp,"
        "audio/webm,audio/mpeg,audio/ogg,audio/wav,audio/mp4"
    )

    # --- Rate limiting ------------------------------------------------------
    rate_limit_enabled: bool = True
    login_rate_limit: int = 10
    login_rate_window_seconds: int = 300
    register_rate_limit: int = 5
    register_rate_window_seconds: int = 3600
    scan_rate_limit: int = 40
    scan_rate_window_seconds: int = 3600
    anonymous_scan_rate_limit: int = 5
    ai_rate_limit: int = 8
    ai_rate_window_seconds: int = 3600

    # --- Scanning engine ----------------------------------------------------
    scan_timeout_seconds: float = 8.0
    scan_max_response_bytes: int = 512_000
    scan_max_redirects: int = 5
    scan_user_agent: str = "LinkGuardBot/1.0 (+https://linkguard.example/bot)"
    scan_allowed_ports: str = "80,443"
    scan_cache_ttl_seconds: int = 3600
    domain_cache_ttl_seconds: int = 86_400
    rdap_timeout_seconds: float = 5.0
    rdap_base_url: str = "https://rdap.org/domain/"

    # --- Threat intelligence ------------------------------------------------
    google_safe_browsing_api_key: str = ""
    virustotal_api_key: str = ""
    threat_intel_timeout_seconds: float = 5.0
    threat_intel_cache_ttl_seconds: int = 21_600

    # --- AI question generation --------------------------------------------
    ai_question_generation_enabled: bool = True
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-4o-mini"

    # --- Premium / Paystack payments ---------------------------------------
    premium_enabled: bool = False
    trial_days: int = 4
    payment_provider: str = "paystack"
    payment_mode: Literal["test", "live"] = "test"
    paystack_secret_key: str = ""
    paystack_base_url: str = "https://api.paystack.co"
    paystack_callback_url: str = ""
    whatsapp_support_number: str = ""

    # --- Observability ------------------------------------------------------
    metrics_enabled: bool = True

    # --- Seed / bootstrap ---------------------------------------------------
    auto_create_tables: bool = True
    seed_on_startup: bool = True
    seed_admin_email: str = ""
    seed_admin_password: str = ""

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def allowed_ports(self) -> set[int]:
        ports: set[int] = set()
        for raw in self.scan_allowed_ports.split(","):
            raw = raw.strip()
            if raw.isdigit():
                ports.add(int(raw))
        return ports or {80, 443}

    @property
    def upload_content_types(self) -> set[str]:
        return {item.strip().lower() for item in self.allowed_upload_types.split(",") if item.strip()}

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @property
    def cookie_samesite_value(self) -> str:
        return self.cookie_samesite

    @property
    def whatsapp_link(self) -> str:
        digits = "".join(ch for ch in self.whatsapp_support_number if ch.isdigit())
        return f"https://wa.me/{digits}"

    @model_validator(mode="after")
    def _guard_production_defaults(self) -> Settings:
        if self.environment == "production":
            if len(self.secret_key) < 32 or "insecure" in self.secret_key or "change-me" in self.secret_key:
                raise ValueError("SECRET_KEY must be a unique value of at least 32 characters in production.")
            if not self.cookie_secure:
                raise ValueError("COOKIE_SECURE must be true in production.")
            if "*" in self.cors_origin_list or not self.cors_origin_list:
                raise ValueError("CORS_ORIGINS must contain explicit production origins.")
            if not self.database_url.startswith("postgresql+psycopg://"):
                raise ValueError("DATABASE_URL must use the Supabase PostgreSQL psycopg connection in production.")
            if not self.frontend_url.startswith("https://"):
                raise ValueError("FRONTEND_URL must use HTTPS in production.")
            if self.auto_create_tables:
                raise ValueError("AUTO_CREATE_TABLES must be false in production; use Alembic migrations.")
            if self.seed_on_startup:
                raise ValueError("SEED_ON_STARTUP must be false in production after the initial seed.")
            if not self.brevo_api_key or not self.brevo_sender_email:
                raise ValueError("BREVO_API_KEY and BREVO_SENDER_EMAIL are required in production.")
            if self.premium_enabled:
                if not self.paystack_secret_key or not self.paystack_callback_url:
                    raise ValueError("PAYSTACK_SECRET_KEY and PAYSTACK_CALLBACK_URL are required when Premium is enabled.")
                if self.payment_mode != "live" or not self.paystack_secret_key.startswith("sk_live_"):
                    raise ValueError("Live Premium requires a Paystack live secret key and PAYMENT_MODE=live.")
                if not self.paystack_callback_url.startswith("https://"):
                    raise ValueError("PAYSTACK_CALLBACK_URL must use HTTPS in production.")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
