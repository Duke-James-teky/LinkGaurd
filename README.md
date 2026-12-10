# LinkGuard

**Check Before You Click. Stay Ahead of Online Threats.**

LinkGuard is a link and QR inspection platform with an online-safety education workspace. It analyses URL structure, domain information, redirect chains and website content, then explains the indicators behind a risk assessment. It also provides scan history, QR inspection, security lessons, quizzes, threat advisories, support tickets and an administration console.

> Automated checks are point-in-time indicators, not a guarantee that a website is safe. LinkGuard never opens a scanned URL automatically.

## Features

### Link and QR protection
- URL normalisation and validation with SSRF protections.
- DNS, RDAP and domain-age intelligence where records are available.
- Redirect tracing with per-hop destination validation.
- URL structure, punycode, typosquatting and brand-impersonation signals.
- Optional Google Safe Browsing and VirusTotal checks.
- Website-content signals for credential harvesting and impersonation patterns.
- Risk score, verdict, recommendations and PDF scan reports.
- QR image upload, camera scan where supported, and pasted payload inspection.

### Learning and account workspace
- Private scan history, dashboard and scan details.
- Security lessons, daily tips, reviewed quizzes and threat advisories.
- Notifications, onboarding, profile and privacy controls.
- Support tickets with user/staff replies and private attachments.

### Integrations
- **Brevo:** transactional email for verification/password recovery and optional transactional SMS for phone verification and opted-in security alerts. Production uses the Brevo HTTPS API; SMTP is only a local-development fallback.
- **Paystack:** hosted NGN checkout, server-side transaction verification, signed webhook processing, amount/currency/customer reconciliation, and duplicate-event protection. Premium is disabled by default.
- **Cloudinary:** authenticated private storage for support-ticket images, videos, audio, PDFs and plain-text attachments. The API checks ownership before generating short-lived signed download URLs.
- **Optional threat intelligence and AI:** Google Safe Browsing, VirusTotal and OpenAI-compatible question drafting.

**Media scope:** Cloudinary currently powers private support-ticket attachments. The repository does not yet contain a public media library or a content-management workflow for uploading lesson videos or public site imagery.

## Technology

| Area | Stack |
| --- | --- |
| Frontend | React 18, Vite 6, JavaScript/JSX, Tailwind CSS |
| Backend | Python 3.13, FastAPI, Pydantic 2, SQLAlchemy 2, Alembic |
| Database | SQLite for local development; PostgreSQL for hosted deployments |
| Email and SMS | Brevo transactional API |
| Payments | Paystack hosted checkout and webhooks |
| Private media | Cloudinary authenticated assets |
| Scanning | HTTPX, dnspython, BeautifulSoup, OpenCV QR decoding |
| Reports/imports | ReportLab PDF, openpyxl |
| Quality | Ruff, pytest, ESLint, Vitest, GitHub Actions |

The frontend is JavaScript/JSX. No TypeScript is required. The production deployment does not require Docker, Docker Compose, Nginx or a Render Blueprint. Redis/Celery are optional components for shared cache/rate limits and scheduled maintenance workers.

## Repository layout

```text
backend/
  app/
    api/v1/                 FastAPI routes
    core/                   Settings, auth, email, middleware and rate limits
    db/                     Database sessions and seed content
    models/                 SQLAlchemy models
    schemas/                Pydantic request/response models
    services/               Scanning, Paystack, Brevo, Cloudinary and business logic
    celery_app.py           Optional worker/beat schedule
    tasks.py                Expired scan and token maintenance tasks
    main.py                 FastAPI application and health checks
  alembic/                  Database migrations
  tests/                    Backend tests
  requirements.txt
  requirements-dev.txt
frontend/
  src/                      React routes, pages, components and API client
  public/                   Static assets and SPA fallback
  package.json
  package-lock.json
  vite.config.js
.github/workflows/ci.yml
.python-version
README.md
DEPLOYMENT.md
```

## Local development

Requirements: Python 3.13, Node.js 20 or newer, and npm.

### Backend

PowerShell:

```powershell
cd backend
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
```

Set a unique local `SECRET_KEY` in `backend/.env`. The default database is SQLite. Then run:

```powershell
python -m alembic upgrade head
python -m app.cli seed
uvicorn app.main:app --reload --port 8000
```

API docs: http://127.0.0.1:8000/docs  
Health: http://127.0.0.1:8000/health  
Readiness: http://127.0.0.1:8000/health/ready

### Frontend

In a second terminal:

```powershell
cd frontend
npm ci
Copy-Item .env.example .env
npm run dev
```

Open http://127.0.0.1:5173. The Vite dev server proxies `/api` to `http://127.0.0.1:8000`.

### Local integrations

For basic local development, you can leave Brevo, Cloudinary and Paystack keys blank. Email uses the SMTP fallback only when configured. Support attachments use local disk in development; the backend still verifies their content types and signatures. Keep `PREMIUM_ENABLED=false` until checkout is configured and verified.

## Production deployment: native Render services

The intended Render layout is:

**FastAPI API — Render Web Service**
- Repository: `Duke-James-teky/LinkGaurd`
- Branch: `main` only after the pre-production review pull request is approved and merged. The API and frontend must use the same release commit.
- Root directory: repository root
- Runtime: Python
- Build command: `pip install -r backend/requirements.txt`
- Start command: `cd backend && alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Health check: `/health/ready` (database readiness)
- Python version: pinned by the repository root `.python-version` file.

**React frontend — Render Static Site**
- Root directory: `frontend`
- Build command: `npm ci && npm run build`
- Publish directory: `dist`
- Set `VITE_API_BASE_URL=https://<api-host>/api/v1` in the static site's build environment.

Set exact production frontend origins in `CORS_ORIGINS` and `FRONTEND_URL`. Keep the API's database URL and all provider credentials on the backend only. Never put a secret in a `VITE_*` variable.

The backend startup command runs Alembic migrations before Uvicorn. Production must use `AUTO_CREATE_TABLES=false`; migrations own the schema.

See [DEPLOYMENT.md](DEPLOYMENT.md) for the full Render environment and go-live checklist.

## Environment files

- Backend local variables: `backend/.env`, copied from `backend/.env.example`.
- Frontend local variables: `frontend/.env`, copied from `frontend/.env.example`.
- The complete backend variable-name list is maintained in `backend/.env.example`.
- The frontend has two variables: `VITE_API_BASE_URL` and `VITE_DEV_API_TARGET`.

Never commit real `.env` files. Rotate any credential that has been exposed, and enter new production credentials directly in Render's environment settings.

## Payment safety

Configured plan prices are ₦2,000 monthly, ₦10,000 for six months and ₦20,000 annually. Paystack is the only provider for new checkouts; historic OPay payment records remain readable but cannot be used to start new manual payments.

The API initializes checkout, verifies transactions with Paystack, compares the reference, NGN currency, exact amount and customer email, and processes signed webhook events idempotently. A browser redirect alone never activates Premium.

Keep `PREMIUM_ENABLED=false` until:
1. Paystack test keys have been configured privately.
2. The frontend callback and backend verify endpoint pass a complete test transaction.
3. Webhook signature validation and duplicate-event handling pass tests.
4. Live credentials and the Paystack webhook signing secret are configured after owner approval.

There is no automatic recurring charge in the current implementation.

## Media safety

The support upload endpoint accepts only configured MIME types with matching file signatures. It enforces a 5 MB size limit, upload rate limiting and ticket ownership. Production requires Cloudinary credentials and stores uploaded assets as authenticated resources:
- images use Cloudinary's `image` resource type;
- videos and audio use `video`;
- PDFs and plain text use `raw`.

The API returns a short-lived signed URL only after verifying that the current user owns the ticket or has administrator access. Never make support attachments publicly accessible.

## Optional Redis and scheduled maintenance

The API can run with the in-process cache for a single-instance setup. If `REDIS_URL` is configured, the cache can use Redis and the Celery worker/beat can process expired-scan and one-time-token cleanup tasks. Those tasks require a separate worker and beat process configured with the same `REDIS_URL`; they are not started by the FastAPI web process.

## Checks

```powershell
# Backend
cd backend
python -m ruff check app tests
python -m pytest

# Frontend
cd ..\frontend
npm run lint
npm test
npm run build
```

The repository CI runs backend Ruff/pytest and frontend ESLint/build on pull requests and pushes. Vitest runs through `npm test`; Playwright is included in the frontend toolchain for browser testing.

## Known launch gates

- Use a production-suitable PostgreSQL plan with backups. Render Free PostgreSQL expires after 30 days and is not suitable for real user records.
- Rotate all production secrets before deploying.
- Configure Brevo's verified sender identity and Cloudinary authenticated-media credentials.
- Configure a dedicated LinkGuard Render database; do not reuse GateTix's database or the existing Supabase project.
- Verify cross-origin cookie and CSRF behaviour using the actual frontend/API hostnames.
- Run the Paystack test-mode checkout and webhook cycle before enabling Premium.
- Configure Redis/Celery only if scheduled cleanup is to run as a separate worker.
