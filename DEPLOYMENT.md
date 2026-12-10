# LinkGuard production deployment runbook

This repository is prepared for a native Render deployment. It does not use Docker, Docker Compose, Nginx, Cloudflare Pages Functions or a Render Blueprint.

## 1. Render service layout

Do not create or change production services until the owner explicitly approves deployment. This is a single monorepo: the API and frontend must deploy from the same release branch and commit. The current `pre-production-review-2026-12-10` branch is for review only. After the review pull request is approved and merged, use `main` for both production services.

### API — native Python Web Service

- Repository: `Duke-James-teky/LinkGaurd`
- Branch: `main` after the pre-production review pull request is approved and merged
- Root directory: repository root (leave blank)
- Runtime: **Python**
- Build command: `pip install -r backend/requirements.txt`
- Start command: `cd backend && alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Health check: `/health/ready` (checks database readiness)
- Python version: repository root `.python-version` (3.13)

Do not choose Docker. The root directory is intentionally left blank so Render can see the repository-level `.python-version`, while the build and start commands enter the backend folder as required.

### Frontend — Render Static Site

- Repository: `Duke-James-teky/LinkGaurd`
- Branch: `main` after the pre-production review pull request is approved and merged
- Root directory: `frontend`
- Build command: `npm ci && npm run build`
- Publish directory: `dist`
- Set `VITE_API_BASE_URL=https://<api-host>/api/v1` in the static-site build environment.

The frontend API URL is public and baked into the browser bundle. Never set private keys, passwords or service credentials using a `VITE_*` variable.

### PostgreSQL

Use a separate LinkGuard Render PostgreSQL database in Frankfurt. Do not use the GateTix database or the existing Supabase project.

For the hosted API, use Render's **Internal Database URL** and change the driver prefix to match the installed Psycopg 3 driver:

```text
postgresql+psycopg://<user>:<password>@<internal-host>:5432/<database>
```

Set it as `DATABASE_URL` on the API Web Service only. Do not add credentials to GitHub or frontend variables.

Render Free PostgreSQL is temporary and is not suitable for real user data: it expires after 30 days, has a 1 GB storage limit and does not include managed backups. Use a production-suitable paid database with backups before real users rely on LinkGuard. Do not change or delete another project's database to get around workspace Free-plan limits.

## 2. Backend environment variables

The authoritative complete list of backend variable names and local defaults is `backend/.env.example`. Copy it to `backend/.env` for local use. For the production API, set the following categories in Render's environment settings.

### Required application and security settings

- `APP_NAME`
- `ENVIRONMENT=production`
- `DEBUG=false`
- `API_V1_PREFIX=/api/v1`
- `VERSION`
- `SECRET_KEY` — generate a new unique random value of at least 32 characters.
- `JWT_ALGORITHM`
- `ACCESS_TOKEN_MINUTES`
- `REFRESH_TOKEN_DAYS`
- `COOKIE_SECURE=true`
- `COOKIE_SAMESITE` — usually `lax` for the Render subdomains on the same site; use `none` only when the frontend and API are genuinely cross-site, with secure cookies.
- `COOKIE_DOMAIN` — leave blank for host-only cookies unless using an explicitly configured shared custom domain.
- `PASSWORD_MIN_LENGTH`
- `FRONTEND_URL=https://<frontend-host>`
- `CORS_ORIGINS=https://<frontend-host>` — exact origins, comma-separated only when needed; never use `*`.
- `TRUST_PROXY_HEADERS=true` — only when the API is behind a proxy whose source IP ranges are explicitly listed in `TRUSTED_PROXY_IPS`.
- `TRUSTED_PROXY_IPS` — comma-separated exact proxy IPs/CIDRs. Forwarded IP headers are ignored unless the immediate peer matches this allowlist.
- `TRUSTED_PROXY_CLIENT_IP_HEADER=x-real-ip` — use only a single-valued header that the trusted proxy overwrites; use `cf-connecting-ip` when the immediate trusted proxy is Cloudflare. Leave the allowlist empty until the proxy source ranges are confirmed; the API will then use the direct peer address.

### Database and migrations

- `DATABASE_URL=postgresql+psycopg://...`
- `DB_ECHO=false`
- `AUTO_CREATE_TABLES=false`
- `SEED_ON_STARTUP=false` after the initial controlled seed.
- `SEED_ADMIN_EMAIL` and `SEED_ADMIN_PASSWORD` — leave unset in steady state; use a controlled admin bootstrap process.

### Brevo email and SMS

- `BREVO_API_KEY`
- `BREVO_API_URL=https://api.brevo.com/v3/smtp/email`
- `BREVO_SENDER_EMAIL` — a sender address/domain verified in Brevo.
- `BREVO_SENDER_NAME`
- `BREVO_REPLY_TO_EMAIL`
- `BREVO_SMS_SENDER` — short sender name accepted by Brevo, if SMS is enabled.

Production email delivery uses Brevo's HTTPS API. The SMTP variables (`SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM`, `SMTP_FROM_NAME`, `SMTP_TIMEOUT`, `SMTP_USE_TLS`) are for local-development fallback only; do not rely on SMTP delivery from a Render-hosted production service.

Phone verification and security-alert SMS require a Brevo account that has transactional SMS enabled, an accepted sender name, and recipient-country support. SMS security alerts are opt-in after phone verification.

### Cloudinary private media

- `CLOUDINARY_CLOUD_NAME`
- `CLOUDINARY_API_KEY`
- `CLOUDINARY_API_SECRET`
- `CLOUDINARY_FOLDER=linkguard`
- `MEDIA_URL_TTL_SECONDS=300`
- `MAX_UPLOAD_BYTES=5242880`
- `ALLOWED_UPLOAD_TYPES` — keep aligned with the supported image/video/audio/PDF/plain-text types in `backend/.env.example`.
- `MEDIA_ROOT` — local-only fallback; Render production uses Cloudinary.

All three Cloudinary credentials are required for production startup. Support uploads are validated by MIME type and file signature, limited to 5 MB, and stored as authenticated assets. The API authorizes the ticket owner or an administrator before issuing a short-lived signed URL. Images use the Cloudinary `image` resource type, video/audio use `video`, and PDF/text use `raw`.

Cloudinary is currently integrated for private support attachments. A public lesson/content media library is not part of this repository's current feature set.

### Paystack

- `PAYMENT_PROVIDER=paystack`
- `PREMIUM_ENABLED=false` until test-mode checkout, callback verification and signed webhook handling have passed.
- `TRIAL_DAYS`
- `PAYSTACK_SECRET_KEY` — test key during testing; live key only after explicit production approval.
- `PAYSTACK_PUBLIC_KEY` — matching public key for the same mode.
- `PAYSTACK_WEBHOOK_SECRET` — Paystack webhook signing secret beginning with `whsec_`; keep it private.
- `PAYSTACK_BASE_URL=https://api.paystack.co`
- `PAYSTACK_TIMEOUT=20`
- `PAYSTACK_CALLBACK_URL=https://<frontend-host>/app/premium/callback`
- `WHATSAPP_SUPPORT_NUMBER`

The API initializes checkout server-side, verifies the transaction directly with Paystack, compares the reference, expected amount, NGN currency and customer email, and handles duplicate webhook events idempotently. The browser's return redirect is not proof of payment. Never put `PAYSTACK_SECRET_KEY` or `PAYSTACK_WEBHOOK_SECRET` in the frontend.

Production settings require live key prefixes and the `whsec_` secret before Premium can be enabled. No automatic recurring charge is implemented; checkout is a one-time payment for the selected access period.

### Optional integrations and operations

- Threat intelligence: `GOOGLE_SAFE_BROWSING_API_KEY`, `VIRUSTOTAL_API_KEY`, `THREAT_INTEL_TIMEOUT_SECONDS`, `THREAT_INTEL_CACHE_TTL_SECONDS`.
- AI question drafting: `AI_QUESTION_GENERATION_ENABLED`, `OPENAI_API_KEY`, `OPENAI_BASE_URL`, `OPENAI_MODEL`.
- Rate limits: `RATE_LIMIT_ENABLED`, `LOGIN_RATE_LIMIT`, `LOGIN_RATE_WINDOW_SECONDS`, `REGISTER_RATE_LIMIT`, `REGISTER_RATE_WINDOW_SECONDS`, `SCAN_RATE_LIMIT`, `SCAN_RATE_WINDOW_SECONDS`, `ANONYMOUS_SCAN_RATE_LIMIT`, `AI_RATE_LIMIT`, `AI_RATE_WINDOW_SECONDS`.
- Scanning: `SCAN_TIMEOUT_SECONDS`, `SCAN_MAX_RESPONSE_BYTES`, `SCAN_MAX_REDIRECTS`, `SCAN_USER_AGENT`, `SCAN_ALLOWED_PORTS`, `SCAN_CACHE_TTL_SECONDS`, `DOMAIN_CACHE_TTL_SECONDS`, `RDAP_TIMEOUT_SECONDS`, `RDAP_BASE_URL`.
- Optional cache/worker: `REDIS_URL`. The API can fall back to in-process caching, but the Celery worker/beat tasks need a working Redis-compatible broker/result backend and must be configured as separate native worker processes.
- Observability: `SENTRY_DSN`, `SENTRY_TRACES_SAMPLE_RATE`, `METRICS_ENABLED`. Metrics are disabled by default; `/metrics` is unauthenticated, so only enable it when access is restricted by the hosting network or an authenticated edge proxy.

## 3. Frontend environment variables

The complete frontend environment example is `frontend/.env.example`.

- `VITE_API_BASE_URL`: local default `/api/v1`; Render production value `https://<api-host>/api/v1`.
- `VITE_DEV_API_TARGET`: local-only Vite proxy target, usually `http://127.0.0.1:8000`. It is not needed by the production static site.

No API provider credentials belong in frontend environment variables.

## 4. Required local checks

Run these before approving and merging the pre-production review pull request:

```powershell
# Backend
cd backend
python -m pip install -r requirements-dev.txt
python -m ruff check app tests
python -m pytest

# Frontend
cd ..\frontend
npm ci
npm run lint
npm test
npm run build
```

The frontend package includes Vitest and Playwright dependencies. Run `npm test` for unit tests and `npm run test:e2e` for the browser suite after Chromium is installed. CI also performs a fresh SQLite Alembic migration smoke test.

## 5. Production go-live gates

Do not deploy until all items are completed and the owner approves it:

1. Rotate any production credential previously exposed or shared. Generate a new application secret. Do not reuse previous keys.
2. Create a separate LinkGuard PostgreSQL database on a production-suitable plan; set its internal URL on the API.
3. Verify the Brevo sender identity and perform an email verification, password-reset and SMS test with an opted-in test account.
4. Configure Cloudinary and test private upload/download/deletion for image, video, audio, PDF and text files.
5. Test registration, login, cookie refresh, CSRF-protected requests, logout and password recovery on the actual frontend/API hostnames.
6. Test URL scanning, redirect validation, QR upload, scan history, PDF export and support attachments.
7. Run Paystack test checkout, callback verification, signature validation, exact transaction matching and duplicate-webhook tests. Keep Premium disabled until complete.
8. Run migrations against the dedicated database, verify `/health` and `/health/ready`, and check database backups/restore.
9. Configure operational logging, error monitoring and alerting.
10. Review all environment variables for missing values before the first production deploy.

A successful repository CI run is not a substitute for local browser verification, provider test transactions or the final deployment approval.

## Deployment hold

Repository branches and pull requests are for review and local verification. Do not merge to `main`, resume old Render services or deploy the API/frontend unless the owner explicitly authorizes that specific step.
