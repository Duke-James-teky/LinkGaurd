# Production deployment runbook

## Render API Web Service (native Python)

Create a new **Python Web Service**, not a Docker service.

- Repository: `Duke-James-teky/LinkGaurd`
- Branch: `main`
- Root directory: leave blank (repository root)
- Build command: `pip install -r backend/requirements.txt`
- Start command: `cd backend && alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Health check: `/health`
- Region: Frankfurt (closest available Render region to the Supabase eu-west-1 database)
- Plan: select the intended plan in Render; do not upgrade to a paid plan without reviewing cost.

The Render service must have the required environment variables configured before the first deployment. Do not commit secrets to GitHub or paste them into chat.

## Required environment variables

```env
APP_NAME=LinkGuard
ENVIRONMENT=production
DEBUG=false
VERSION=1.0.0

SECRET_KEY=<generate a unique random value of at least 32 characters>
JWT_ALGORITHM=HS256
ACCESS_TOKEN_MINUTES=30
REFRESH_TOKEN_DAYS=14
COOKIE_SECURE=true
COOKIE_SAMESITE=lax
COOKIE_DOMAIN=
PASSWORD_MIN_LENGTH=10

FRONTEND_URL=https://<your-frontend-host>
CORS_ORIGINS=https://<your-frontend-host>
TRUST_PROXY_HEADERS=true

DATABASE_URL=postgresql+psycopg://<supabase-pooler-user>:<password>@<supabase-pooler-host>:5432/postgres?sslmode=require
AUTO_CREATE_TABLES=false
SEED_ON_STARTUP=false

BREVO_API_KEY=<set privately in Render>
BREVO_SENDER_EMAIL=<verified-sender-address>
BREVO_SENDER_NAME=LinkGuard
BREVO_REPLY_TO_EMAIL=<reply-address>

PREMIUM_ENABLED=false
TRIAL_DAYS=4
WHATSAPP_SUPPORT_NUMBER=<support-number>

GOOGLE_SAFE_BROWSING_API_KEY=
VIRUSTOTAL_API_KEY=
OPENAI_API_KEY=
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4o-mini

METRICS_ENABLED=true
MEDIA_ROOT=./media
MAX_UPLOAD_BYTES=5242880
```

The database URL must be the LinkGuard Supabase project's pooler URL, not the GateTix database. Keep the `postgresql+psycopg://` driver prefix and require TLS. Enter the value directly in Render's Environment page; never commit it.

## Frontend static site

Build command: `cd frontend && npm ci && npm run build`  
Publish directory: `frontend/dist`

Set `VITE_API_BASE_URL=https://<your-render-api-host>/api/v1` in the frontend build environment. This URL is public; no API secret belongs in the frontend.

The current LinkGuard auth uses secure HttpOnly cookies plus a CSRF token. Confirm that the selected frontend/API host arrangement supports credentialed requests, exact CORS origins and cookie SameSite settings in all target browsers before launch. If using different registrable domains, test cross-site cookie behaviour carefully.

## Before opening the service to users

1. Confirm the Render API starts and `/health` returns 200.
2. Confirm `/health/ready` reports the database as healthy.
3. Test registration, login, email verification, logout and password reset with Brevo.
4. Test URL scanning, redirect checks, QR image upload, scan history, PDF reports and support attachments.
5. Resolve persistent storage for feedback attachments; local Render disk is not durable across restarts/redeploys.
6. Keep Premium disabled until Paystack checkout, server-side verification, webhook signature checks and idempotent subscription activation have been implemented and tested.
7. Review Supabase RLS policies before exposing the Supabase Data API to public roles.
8. Keep the GitHub Actions checks green before merging deployment changes.
