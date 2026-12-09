"""Application configuration loaded from environment variables."""
from __future__ import annotations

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
    cors_origins: str = "http://localhost:5173"
    trust_proxy_headers: bool = False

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
    scan_user_agent: str = "LinkGuardBot/1.0 (+https://linkguard.example/bot)"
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

    # Optional AI support
    ai_question_generation_enabled: bool = True
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-4o-mini"

    # Paystack subscriptions. Only the backend receives the secret and webhook keys.
    premium_enabled: bool = False
    trial_days: int = 4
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
    whatsapp_support_number: str = "+2349112305039"

    # Observability
    sentry_dsn: str = ""
    sentry_traces_sample_rate: float = 0.0
    metrics_enabled: bool = True

    # Schema and seed control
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
            if len(self.secret_key) < 32 or "insecure" in self.secret_key or "change-me" in self.secret_key:
                raise ValueError("SECRET_KEY must be a unique value of at least 32 characters in production.")
            if not self.cookie_secure:
                raise ValueError("COOKIE_SECURE must be true in production.")
            if not self.cors_origin_list or "*" in self.cors_origin_list:
                raise ValueError("CORS_ORIGINS must contain exact frontend origins, never a wildcard.")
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
