"""Application configuration loaded from environment variables."""
from __future__ import annotations

import ipaddress
from functools import lru_cache
from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central runtime configuration. Secrets are supplied by the host environment."""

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

    # Authentication
    secret_key: str = "dev-only-insecure-key-please-change-this-value"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 30
    refresh_token_days: int = 14
    cookie_secure: bool = False
    cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    cookie_domain: str = ""
    password_min_length: int = 10

    # Public frontend and reverse proxy
    frontend_url: str = "http://localhost:5173"
    # Comma-separated exact origins. CORS_ALLOWED_ORIGINS is the legacy name and
    # is still read when CORS_ORIGINS is empty.
    cors_origins: str = ""
    cors_allowed_origins: str = ""
    trust_proxy_headers: bool = False
    trusted_proxy_ips: str = ""
    trusted_proxy_client_ip_header: Literal["x-real-ip", "cf-connecting-ip"] = "x-real-ip"

    # Transactional email: Brevo is preferred; SMTP remains a local fallback.
    brevo_api_key: str = ""
    brevo_api_url: str = "https://api.brevo.com/v3/smtp/email"
    brevo_sender_email: str = ""
    brevo_sender_name: str = "LinkGuard"
    brevo_reply_to_email: str = ""
    brevo_sms_sender: str = "LinkGuard"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from: str = ""
    smtp_from_name: str = "LinkGuard"
    smtp_timeout: float = 10.0
    smtp_use_tls: bool = True

    # Database, cache and file storage
    database_url: str = "sqlite:///./linkguard.db"
    db_echo: bool = False
    redis_url: str = ""
    media_root: str = "./media"
    media_url_ttl_seconds: int = 300
    max_upload_bytes: int = 5 * 1024 * 1024
    allowed_upload_types: str = (
        "image/jpeg,image/png,image/webp,image/gif,"
        "video/mp4,video/webm,video/quicktime,"
        "audio/webm,audio/mpeg,audio/mp3,audio/ogg,audio/wav,audio/x-wav,audio/mp4,audio/x-m4a,"
        "application/pdf,text/plain"
    )

    # Cloudinary media storage (authenticated delivery for private support attachments).
    cloudinary_cloud_name: str = ""
    cloudinary_api_key: str = ""
    cloudinary_api_secret: str = ""
    cloudinary_folder: str = "linkguard"

    # Rate limiting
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

    # Scanning engine
    scan_timeout_seconds: float = 8.0
    scan_max_response_bytes: int = 512_000
    scan_max_redirects: int = 5
    scan_user_agent: str = "LinkGuardBot/1.0"
    scan_allowed_ports: str = "80,443"
    scan_cache_ttl_seconds: int = 3600
    domain_cache_ttl_seconds: int = 86_400
    rdap_timeout_seconds: float = 5.0
    rdap_base_url: str = "https://rdap.org/domain/"

    # Threat intelligence
    google_safe_browsing_api_key: str = ""
    virustotal_api_key: str = ""
    threat_intel_timeout_seconds: float = 5.0
    threat_intel_cache_ttl_seconds: int = 21_600

    # Optional AI support (admin question generation).
    ai_question_generation_enabled: bool = True
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-4o-mini"

    # LinkGuard Assistant. Provider-independent; Gemini free tier by default.
    # "auto" picks Gemini when GEMINI_API_KEY is set, then OpenAI.
    # gemini-3.5-flash-lite is free of charge on the Gemini API free tier and has
    # the highest free daily request allowance. gemini-2.5-flash returns 404 for
    # new projects, so it must not be the default.
    ai_assistant_enabled: bool = True
    # Provider eligibility gate. The Gemini API Additional Terms (effective
    # 23 March 2026) require API users to be 18 or older, forbid API clients that
    # are directed at or likely to be accessed by under-18s, and describe the API
    # as being for professional or business use. LinkGuard is a consumer service
    # that explicitly serves students, so Gemini must stay unused until the owner
    # confirms eligibility or chooses a provider whose terms fit.
    ai_provider_allowed: bool = False
    # Live web research uses Gemini's Google Search grounding, which is billed per
    # search query after the free monthly allowance. It stays off until both cost
    # and provider eligibility are approved. When off, the assistant must not
    # claim to have searched the web.
    ai_grounding_enabled: bool = False
    ai_provider: Literal["auto", "gemini", "openai", "none"] = "gemini"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"
    gemini_base_url: str = "https://generativelanguage.googleapis.com/v1beta"
    ai_assistant_timeout_seconds: float = 30.0
    ai_assistant_max_input_chars: int = 2000
    ai_assistant_max_history: int = 8
    ai_assistant_rate_limit: int = 30
    ai_assistant_rate_window_seconds: int = 3600
    free_ai_daily_limit: int = 5

    # Assistant image attachments. Free-plan allowance per user per UTC day.
    # The limit is enforced in the database, never by the browser counter.
    free_ai_image_daily_limit: int = 5
    assistant_image_max_bytes: int = 5 * 1024 * 1024
    assistant_image_max_pixels: int = 20_000_000
    assistant_image_max_side: int = 8_000
    assistant_image_ttl_hours: int = 24

    # Isolated page screenshot capture. LinkGuard sends the destination to a
    # separate disposable renderer with its own network policy. Until that
    # renderer is configured the API answers with an honest unavailable state;
    # the user's local browser is never used.
    screenshot_enabled: bool = False
    screenshot_provider_url: str = ""
    screenshot_provider_token: str = ""
    screenshot_ttl_seconds: int = 300
    screenshot_max_bytes: int = 5 * 1024 * 1024
    screenshot_timeout_seconds: float = 20.0

    # Google Sign-In (Google Identity Services ID-token flow). Only the client ID
    # is needed: the browser receives an ID token and this server verifies it
    # against this audience. No client secret exists for this flow.
    google_client_id: str = ""
    google_login_rate_limit: int = 20
    google_login_rate_window_seconds: int = 300

    # Legal document versions. Bump a version when the published text changes so
    # accounts can be asked to accept the new version.
    terms_version: str = "2026-12-10"
    privacy_version: str = "2026-12-10"

    # Paystack subscriptions. Only the backend receives the secret and webhook keys.
    premium_enabled: bool = False
    # TRIAL_DURATION_DAYS is the supported setting. TRIAL_DAYS is kept as a
    # deprecated override so older deployments keep working.
    trial_duration_days: int = 7
    trial_days: int | None = None
    payment_provider: str = "paystack"
    paystack_secret_key: str = ""
    paystack_public_key: str = ""
    paystack_webhook_secret: str = ""
    paystack_base_url: str = "https://api.paystack.co"
    paystack_timeout: float = 20.0
    paystack_callback_url: str = ""
    # Legacy OPay settings are retained only to read historic records; new checkout never uses them.
    opay_account_number: str = ""
    opay_account_name: str = ""
    whatsapp_support_number: str = ""

    # Observability
    sentry_dsn: str = ""
    sentry_traces_sample_rate: float = 0.0
    metrics_enabled: bool = False

    # Schema and seed control
    auto_create_tables: bool = True
    seed_on_startup: bool = True
    seed_admin_email: str = ""
    seed_admin_password: str = ""

    @property
    def cors_origin_list(self) -> list[str]:
        raw = self.cors_origins or self.cors_allowed_origins
        if not raw.strip():
            # The dev server binds both names on port 5173; accept both so the
            # browser's Origin header matches whichever URL the developer opened.
            return ["http://localhost:5173", "http://127.0.0.1:5173"]
        return [origin.strip() for origin in raw.split(",") if origin.strip()]

    @property
    def trusted_proxy_networks(self) -> list[ipaddress.IPv4Network | ipaddress.IPv6Network]:
        networks = []
        for raw in self.trusted_proxy_ips.split(","):
            value = raw.strip()
            if not value:
                continue
            try:
                networks.append(ipaddress.ip_network(value, strict=False))
            except ValueError:
                continue
        return networks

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
        return f"https://wa.me/{digits}" if digits else ""

    @property
    def trial_length_days(self) -> int:
        value = self.trial_days if self.trial_days is not None else self.trial_duration_days
        return max(1, min(int(value), 90))

    @property
    def ai_provider_name(self) -> str:
        """Concrete provider, or "none" when the assistant has no usable key.

        The eligibility gate is checked first: a configured key is not enough.
        """
        if not self.ai_assistant_enabled or self.ai_provider == "none":
            return "none"
        if not self.ai_provider_allowed:
            return "none"
        if self.ai_provider == "gemini":
            return "gemini" if self.gemini_api_key.strip() else "none"
        if self.ai_provider == "openai":
            return "openai" if self.openai_api_key.strip() else "none"
        if self.gemini_api_key.strip():
            return "gemini"
        if self.openai_api_key.strip():
            return "openai"
        return "none"

    @property
    def ai_assistant_available(self) -> bool:
        return self.ai_provider_name != "none"

    @property
    def screenshots_configured(self) -> bool:
        return bool(self.screenshot_enabled and self.screenshot_provider_url.strip())

    @property
    def google_oauth_configured(self) -> bool:
        return bool(self.google_client_id.strip())

    @property
    def brevo_email_configured(self) -> bool:
        return bool(self.brevo_api_key.strip() and self.brevo_sender_email.strip())

    @property
    def cloudinary_configured(self) -> bool:
        return bool(
            self.cloudinary_cloud_name.strip()
            and self.cloudinary_api_key.strip()
            and self.cloudinary_api_secret.strip()
        )

    @model_validator(mode="after")
    def _guard_production_defaults(self) -> Settings:
        if self.environment == "production":
            if self.seed_on_startup:
                raise ValueError(
                    "SEED_ON_STARTUP must be false in production. Apply migrations and run any required seed command explicitly."
                )
            if len(self.secret_key) < 32 or "insecure" in self.secret_key or "change-me" in self.secret_key:
                raise ValueError("SECRET_KEY must be a unique value of at least 32 characters in production.")
            if not self.cookie_secure:
                raise ValueError("COOKIE_SECURE must be true in production.")
            configured_origins = self.cors_origins or self.cors_allowed_origins
            if not configured_origins.strip():
                raise ValueError("CORS_ORIGINS must be explicitly configured in production.")
            origins = self.cors_origin_list
            if not origins or "*" in origins or any(not origin.startswith("https://") for origin in origins):
                raise ValueError("Production CORS_ORIGINS must contain exact HTTPS frontend origins, never a wildcard.")
            if self.auto_create_tables:
                raise ValueError("AUTO_CREATE_TABLES must be false in production. Apply Alembic migrations explicitly.")
            if not self.database_url.startswith("postgresql+psycopg://"):
                raise ValueError(
                    "Production DATABASE_URL must use the psycopg 3 driver prefix: "
                    "postgresql+psycopg://."
                )
            if not self.frontend_url.startswith("https://"):
                raise ValueError("FRONTEND_URL must use HTTPS in production.")
            if self.payment_provider != "paystack":
                raise ValueError("Production payment provider must be Paystack.")
            if not self.brevo_email_configured:
                raise ValueError("BREVO_API_KEY and BREVO_SENDER_EMAIL are required in production so account verification and password recovery emails can be delivered.")
            if not self.cloudinary_configured:
                raise ValueError(
                    "CLOUDINARY_CLOUD_NAME, CLOUDINARY_API_KEY and CLOUDINARY_API_SECRET "
                    "are required in production for private support media storage."
                )
            if self.brevo_api_url.rstrip("/") != "https://api.brevo.com/v3/smtp/email":
                raise ValueError("BREVO_API_URL must use the official Brevo transactional email endpoint.")
            if self.brevo_sms_sender and len(self.brevo_sms_sender) > 11:
                raise ValueError("BREVO_SMS_SENDER must be 11 characters or fewer.")
            if self.premium_enabled:
                if not self.paystack_secret_key.startswith("sk_live_"):
                    raise ValueError("Live Paystack secret key is required when Premium is enabled.")
                if not self.paystack_public_key.startswith("pk_live_"):
                    raise ValueError("Live Paystack public key is required when Premium is enabled.")
                if not self.paystack_webhook_secret.startswith("whsec_"):
                    raise ValueError(
                        "PAYSTACK_WEBHOOK_SECRET must be a Paystack webhook signing secret beginning with whsec_."
                    )
                if self.paystack_base_url.rstrip("/") != "https://api.paystack.co":
                    raise ValueError("PAYSTACK_BASE_URL must be the official HTTPS Paystack endpoint.")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
