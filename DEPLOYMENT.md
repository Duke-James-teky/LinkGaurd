# Production deployment runbook

This repository is prepared for a native Render deployment. It does not require Docker, Docker Compose, Redis, Celery or a Render Blueprint.

## Service layout

Create two independent Render services from `Duke-James-teky/LinkGaurd`:

### 1. FastAPI API — Render Web Service

- Branch: `main` after the production-readiness PR is reviewed and merged.
- Root directory: leave blank (repository root).
- Runtime: **Python** (not Docker).
- Region: Frankfurt.
- Build command: `pip install -r backend/requirements.txt`
- Start command: `cd backend && alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Health check path: `/health`
- Python version: pinned by the root `.python-version` file.

The start command applies Alembic migrations before starting Uvicorn. Keep `AUTO_CREATE_TABLES=false`; the application must not create production tables outside the migration history.

### 2. React frontend — Render Static Site

- Branch: `main` after review and merge.
- Root directory: `frontend`.
- Build command: `npm ci && npm run build`
- Publish directory: `dist`
- Add the SPA fallback rewrite to `/index.html`.
- Set `VITE_API_BASE_URL=https://<api-host>/api/v1` at build time.

The Vite API URL is public and is embedded in the browser bundle. Never put API keys, database credentials, Paystack secrets or other private values in a `VITE_*` variable.

### 3. LinkGuard PostgreSQL database

Create a separate Render PostgreSQL database named `linkguard-db` in Frankfurt. Do not reuse or modify the GateTix database or the existing Supabase project.

For the API service in the same Render region, use the database's **Internal Database URL** from its Render Connect page. SQLAlchemy expects the driver-qualified prefix:

```text
postgresql+psycopg://<user>:<password>@<internal-host>:5432/<database>
```

Keep this value only in the API service's Render environment as `DATABASE_URL`. Do not commit it or paste it into source control. Use the external connection URL with `sslmode=require` only for clients outside Render, such as a local admin tool; prefer the internal URL for the hosted API.

**Database plan warning:** Render Free Postgres is not suitable for production. It has a 1 GB storage limit, expires 30 days after creation, and does not include managed backups. Use a paid Render Postgres plan before storing real user data. Render also allows only one active Free Postgres database per workspace, so do not repurpose another project's database to work around that limit.

## Production environment variables

Set the following on the **API Web Service** in Render. Values in angle brackets are placeholders, not literal values.

```env
APP_NAME=LinkGuard
ENVIRONMENT=production
DEBUG=false
VERSION=1.0.0

SECRET_KEY=<new unique random value of at least 32 characters>
JWT_ALGORITHM=HS256
ACCESS_TOKEN_MINUTES=30
REFRESH_TOKEN_DAYS=14
COOKIE_SECURE=true
COOKIE_SAMESITE=lax
COOKIE_DOMAIN=
PASSWORD_MIN_LENGTH=10

FRONTEND_URL=https://<frontend-host>
CORS_ORIGINS=https://<frontend-host>
TRUST_PROXY_HEADERS=true

DATABASE_URL=postgresql+psycopg://<user>:<password>@<internal-host>:5432/<database>
AUTO_CREATE_TABLES=false
SEED_ON_STARTUP=false
SEED_ADMIN_EMAIL=
SEED_ADMIN_PASSWORD=

BREVO_API_KEY=<rotated Brevo API key>
BREVO_SENDER_EMAIL=<verified sender address>
BREVO_SENDER_NAME=LinkGuard
BREVO_REPLY_TO_EMAIL=<reply address>

PREMIUM_ENABLED=false
PAYMENT_PROVIDER=paystack
PAYMENT_MODE=test
PAYSTACK_SECRET_KEY=<rotated Paystack test secret key>
PAYSTACK_BASE_URL=https://api.paystack.co
PAYSTACK_CALLBACK_URL=https://<frontend-host>/app/premium/pending
TRIAL_DAYS=4
WHATSAPP_SUPPORT_NUMBER=<support number>

GOOGLE_SAFE_BROWSING_API_KEY=<optional>
VIRUSTOTAL_API_KEY=<optional>
OPENAI_API_KEY=<optional>
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4o-mini

METRICS_ENABLED=true
MEDIA_ROOT=./media
MAX_UPLOAD_BYTES=5242880
```

Generate a new `SECRET_KEY`; do not reuse a key previously exposed in chat or source control. Rotate any previously exposed provider credentials before entering them into Render. Keep Premium disabled while validating Paystack in test mode. The production config validator requires a live Paystack key and `PAYMENT_MODE=live` before Premium can be enabled.

Brevo email is sent through its HTTPS API. Verify the sender address/domain in Brevo before testing account verification and password-reset messages.

## Security and go-live gates

Do not deploy or expose the app to users until all of these are satisfied:

1. Rotate every production secret that was previously shared or exposed. Set the new values directly in Render; never send them through chat or commit them.
2. Provision the separate LinkGuard database on a production-suitable paid plan, then set its internal URL in the API environment.
3. Configure exact HTTPS frontend origins, secure cookies and CSRF handling. Test login and authenticated requests from the actual frontend host.
4. Replace local feedback-attachment storage with durable object storage. The current implementation writes files to the API filesystem; Render Free web services have ephemeral filesystems.
5. Verify Brevo sender identity and test registration, email verification, password reset and support notifications.
6. Run the full CI checks and confirm all backend and frontend tests pass.
7. Apply migrations and verify `/health` and `/health/ready` after a deployment is explicitly approved.
8. Test URL scanning, redirect checks, QR image upload, saved scan history, PDF reports and attachment downloads.
9. Test Paystack test-mode initialization, transaction verification, exact amount/currency/email matching, webhook signature validation and duplicate-webhook idempotency. Keep `PREMIUM_ENABLED=false` until the test cycle is complete.
10. Review logs for secrets or personal data, configure operational alerts, and prepare a database backup/restore procedure before launch.

## Deployment hold

No deployment should be triggered until the owner confirms that production secrets have been rotated and the go-live gates above have been addressed. A repository push or PR update is not authorization to deploy.
