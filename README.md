# LinkGuard

**Check Before You Click. Stay Ahead of Online Threats.**

LinkGuard is a full-stack link and QR inspection workspace with a practical security-education layer. It checks a destination, explains the indicators behind a 0–100 risk score, keeps a private scan history, and helps users build safer habits through short lessons and reviewed quizzes.

> LinkGuard reports automated indicators at a point in time. **No scan guarantees that a website is safe.** It never opens the scanned link in the browser, never asks for credentials to run a scan, and never approves a Premium payment automatically.

---

## What is included

### Scanning and intelligence
- URL validation and normalisation with SSRF protection (private, loopback, link-local, reserved and cloud-metadata ranges blocked; HTTP/HTTPS on ports 80/443 only).
- Domain intelligence from RDAP and DNS: registrar, registration age, nameservers and address records where available.
- Redirect-chain tracing with per-hop revalidation.
- Structural analysis: punycode, suspicious hosts, obfuscated destinations, credentials in URLs, risky TLDs.
- Brand-impersonation and typosquatting checks.
- Optional Google Safe Browsing and VirusTotal results. Unconfigured or unavailable providers are reported as unavailable, not silently skipped.
- Website content signals for credential-harvesting and impersonation patterns.
- Weighted risk bands: low, moderate, suspicious, high, critical; verdicts and recommendations.
- PDF report generation for saved scans.

### Workspace
- Cookie-based sessions (httpOnly access/refresh cookies) with a double-submit CSRF token.
- Dashboard with real counts, risk distribution, streak and quiz accuracy.
- Saved scan history with search, verdict filtering, sorting, pagination, per-scan deletion and clear-all.
- QR scanning by image upload, camera (`BarcodeDetector` where supported) or pasted payload. The destination is shown before it is scanned; it is never opened automatically.
- Learn Center with seeded categories, lessons, warning signs, prevention tips and key takeaways; progress, streaks and reading state.
- Quizzes with a reviewed question bank, explanations, daily/weekly modes, history and per-question review.
- Threat Watch advisories with severity, source, verification status and precautions.
- In-app notifications with per-category preferences.
- Feedback and support tickets with replies and private attachments.
- Guided onboarding tour that can be restarted; account deletion and privacy controls.
- Premium plans with Paystack-hosted checkout and server-verified settlement (see below).

### Administration
- Platform overview with real database counts and charts (no fabricated statistics).
- User management (role, activation, verification).
- Question bank CRUD, review workflow, analytics, CSV/Excel import preview and optional AI-generated drafts.
- Lesson, category, daily-tip and Threat Watch management.
- Feedback inbox with status/priority handling and staff replies.
- Payment history and Paystack settlement monitoring; every privileged action is audit-logged.
- Audit log viewer and database-backed settings with deployment information.

---

## Technology

| Layer | Stack |
| --- | --- |
| Frontend | React 18, Vite 6, Tailwind CSS 3, React Router 7, TanStack Query 5, Recharts, Lucide |
| Backend | Python 3.13, FastAPI, Pydantic 2, SQLAlchemy 2 (sync), Alembic |
| Auth | Argon2id password hashing, JWT access/refresh tokens in httpOnly cookies, CSRF double submit |
| Data | SQLite for local development, PostgreSQL for Docker/production; Redis for cache and rate limiting |
| Background | Celery worker and beat (expired scans and one-time tokens) |
| Observability | Prometheus metrics at `/metrics`, Sentry (optional), structured logs |
| Tests / quality | pytest, Ruff, ESLint, Vite production build, GitHub Actions |

All frontend code is JavaScript/JSX. There are no TypeScript files or configurations.

---

## Repository layout

```
backend/
  app/
    api/v1/         auth, users, scans, qr, education, quizzes, threats,
                    feedback, notifications, subscriptions, admin, public
    core/           settings, security, middleware, rate limiting, metrics
    db/             models metadata, sessions, seed content
    models/         SQLAlchemy models
    schemas/        Pydantic request/response models
    services/       scanning, domain intel, risk scoring, email, payments, PDF…
    celery_app.py   Celery instance and beat schedule
    tasks.py        maintenance tasks
    main.py         application factory, middleware, health, startup seed
  alembic/          migrations
  tests/            pytest suite
  Dockerfile
frontend/
  src/
    components/     UI primitives, layouts, scan report, tour, notification bell
    context/        auth, public config, toasts
    pages/          public, signed-in workspace and admin pages
    lib/            API client with CSRF, formatting, query client, constants
  Dockerfile
docker-compose.yml  PostgreSQL, Redis, API, Celery worker/beat, nginx frontend
.github/workflows/ci.yml
```

---

## Local development

### Prerequisites
- Python **3.13**
- Node.js **20+** and npm
- Optional: Redis (cache/rate limits), PostgreSQL (production-like setup)

### 1. Backend

```bash
cd backend
python -m venv .venv

# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt -r requirements-dev.txt
cp .env.example .env
```

Generate a secret and set it in `.env`:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

The default `.env.example` uses SQLite (`sqlite:///./linkguard.db`); the PostgreSQL driver is already installed with the base requirements. For PostgreSQL or Supabase, set:

```
DATABASE_URL=postgresql+psycopg://user:password@host:5432/linkguard?sslmode=require
```

Apply migrations and seed content:

```bash
alembic upgrade head
python -m app.cli seed
python -m app.cli create-admin --email you@example.com --password 'a-strong-password'
```

Run the API:

```bash
uvicorn app.main:app --reload --port 8000
```

- OpenAPI docs: <http://localhost:8000/docs>
- Liveness: <http://localhost:8000/health>
- Readiness: <http://localhost:8000/health/ready>
- Metrics: <http://localhost:8000/metrics>

### 2. Frontend

```bash
cd frontend
npm install
cp .env.example .env       # optional; defaults work with the Vite proxy
npm run dev
```

Open <http://127.0.0.1:5173>. Vite proxies `/api` to `http://127.0.0.1:8000`.

### Development credentials

The repository does **not** contain a default administrator password. If you created a local database with the development seed used during initial setup, the account is:

```
admin@linkguard.app
LinkGuardDev!2026
```

Change it immediately from **Profile → Security**, or create your own administrator with `python -m app.cli create-admin` and remove any development account. Production deployments must use `SEED_ADMIN_EMAIL` / `SEED_ADMIN_PASSWORD` only for the first bootstrap, then unset them.

### Seeded content

`python -m app.cli seed` loads 23 Learn Center categories and articles, 20 daily security tips, 5 reviewed advisories, 11 quiz categories and 55 questions. The seed is idempotent and contains real, reviewed educational content — no invented breach statistics or testimonials.

---

## Configuration

Configuration is read from environment variables (and `backend/.env`). See `backend/.env.example` for the full list. Key values:

| Variable | Purpose |
| --- | --- |
| `SECRET_KEY` | JWT signing key; must be unique and ≥32 characters in production |
| `DATABASE_URL` | SQLite locally, PostgreSQL (`postgresql+psycopg://…`) in Docker |
| `REDIS_URL` | Cache, rate limiting and Celery broker (empty uses in-memory cache) |
| `CORS_ORIGINS` | Comma-separated allowed frontend origins |
| `FRONTEND_URL` | Used in links and redirects |
| `COOKIE_SECURE` | Must be `true` behind HTTPS in production |
| `GOOGLE_SAFE_BROWSING_API_KEY` | Optional threat feed |
| `VIRUSTOTAL_API_KEY` | Optional threat feed |
| `OPENAI_API_KEY` | Optional AI question drafting (admin only) |
| `PREMIUM_ENABLED` | Gates checkout and trial activation; default is `false` |
| `PAYSTACK_SECRET_KEY` | Server-side Paystack test/live API key; never commit it |
| `PAYSTACK_PUBLIC_KEY` | Matching Paystack test/live public key |
| `PAYSTACK_WEBHOOK_SECRET` | Paystack `whsec_` signing secret for webhook verification |
| `PAYSTACK_CALLBACK_URL` | Optional frontend callback URL; must match the configured frontend origin and callback route |
| `BREVO_API_KEY` | Server-side Brevo transactional email API key |
| `BREVO_SENDER_EMAIL` | Verified sender address configured in Brevo |
| `BREVO_SENDER_NAME`, `BREVO_REPLY_TO_EMAIL` | Optional sender display name and reply-to address |
| `SMTP_*` | Local-development email fallback when Brevo is not configured |
| `WHATSAPP_SUPPORT_NUMBER` | Support number; defaults to `+2349112305039` |
| `SENTRY_DSN` | Optional error reporting |

Production guardrails are enforced by the settings validator: a weak/default `SECRET_KEY`, `COOKIE_SECURE=false`, or wildcard CORS causes startup to fail.

---

## Premium and Paystack payments

Published prices, exactly as configured:

| Plan | Price |
| --- | --- |
| Monthly | **₦2,000** |
| Six months | **₦10,000** |
| Annual | **₦20,000** |

- New Premium checkouts use Paystack's hosted checkout page. LinkGuard never handles or stores card numbers, CVVs, PINs or OTPs.
- The backend creates a unique payment reference and initializes a NGN transaction with the expected amount and the signed-in user's email.
- The browser is redirected to the Paystack authorization URL. Returning to the frontend is not proof of payment: the backend verifies the reference directly with Paystack before activating Premium.
- The webhook endpoint `POST /api/v1/webhooks/paystack` verifies the exact raw request body using the Paystack signing secret. It supports the timestamped `Paystack-Signature` header, five-minute replay protection, rotating `v1` signatures and the deprecated `X-Paystack-Signature` while the legacy key remains active.
- Settlement reconciles the provider reference, amount in kobo, NGN currency and customer email against the original LinkGuard payment. Duplicate webhook events are idempotent.
- Premium is disabled by default. Keep `PREMIUM_ENABLED=false` until the frontend callback route is implemented and test-mode initialize, callback verification and webhook flows have passed. Live Premium requires matching live Paystack keys and a webhook signing secret.
- There is no automatic recurring charge in this implementation. Each selected plan is a one-time NGN checkout and LinkGuard activates the purchased access period after verified settlement.
- The previous OPay manual-payment flow is not used for new Paystack checkouts. Legacy OPay columns remain only so historic records can still be read.

### Brevo transactional email

Brevo sends account-verification and password-recovery messages from the backend through the official transactional email endpoint. The API key and sender details are server-side environment variables only. The sender address/domain must be verified in Brevo before delivery will succeed. SMTP remains a local-development fallback; production startup requires Brevo to be configured.

For local development, leave the Paystack keys blank and keep `PREMIUM_ENABLED=false`. Brevo is optional locally when the SMTP fallback is configured. Never put Brevo or Paystack secret values in the frontend environment or commit them to Git.


WhatsApp support: **+234 911 230 5039** — <https://wa.me/2349112305039>.

---

## Security model

- Argon2id password hashes; password strength and common-password checks.
- Short-lived access JWT and rotating refresh JWT in httpOnly, SameSite cookies; token version invalidation on password change.
- CSRF double-submit cookie for every cookie-authenticated mutation; login/register/reset/verification and public scan endpoints are explicitly exempted.
- Security headers: CSP, frame denial, nosniff, referrer policy, permissions policy, COOP/CORP; HSTS in production.
- SSRF protections before every request, including each redirect hop. Response size and redirect limits apply.
- Per-IP and per-user rate limits for auth, scans, feedback and AI; trust-proxy handling is configurable.
- Role-checked admin routes; audit logging for privileged actions.
- Feedback attachments are validated by type and size and served only to the owner or an administrator.
- Reports and API responses use `Cache-Control: no-store`.
- No secrets in the frontend bundle. Payment details are server-configured.

If you deploy behind a proxy, set `TRUST_PROXY_HEADERS=true` only when the proxy strips client-supplied forwarding headers.

---

## Tests and quality checks

```bash
# Backend
cd backend
.venv/Scripts/python.exe -m pytest          # Windows
.venv/Scripts/python.exe -m ruff check app tests
# macOS/Linux: .venv/bin/python -m pytest && .venv/bin/ruff check app tests

# Frontend
cd frontend
npm run lint
npm run build
```

The backend suite covers authentication, CSRF, scanning/validation, risk scoring, quizzes, payments, admin permissions and seed integrity. Playwright and Vitest scripts exist in `frontend/package.json`, but no browser E2E suite is checked in; the build and ESLint are the enforced frontend gates in CI.

---

## Docker Compose

```bash
cp backend/.env.example backend/.env
# edit backend/.env: SECRET_KEY, SEED_ADMIN_EMAIL/PASSWORD, optional feeds
docker compose up --build
```

Services:

- `db` — PostgreSQL 16 with a persistent volume
- `redis` — cache, rate limiting and Celery broker
- `backend` — migrations on entrypoint, then Uvicorn on port 8000
- `celery-worker` / `celery-beat` — maintenance tasks
- `frontend` — nginx serving the built SPA and proxying `/api` to the backend on port 8080

Open <http://localhost:8080>. The API is also exposed at <http://localhost:8000/docs>.

For a real deployment, set `ENVIRONMENT=production`, `COOKIE_SECURE=true`, a strong `SECRET_KEY`, exact `CORS_ORIGINS`, and terminate TLS at your proxy. The Compose defaults are development-oriented.

> Docker was not available in the environment where this project was assembled, so the Compose stack was not executed here. The Dockerfiles and nginx configuration are provided for deployment and should be smoke-tested on the target host.

---

## Deploying for real users

The product is one React SPA plus one FastAPI service, both already containerised. Host them on one origin behind nginx (simplest, and cookies work unchanged) or split them between a static host and an API host.

The repository includes a `render.yaml` Blueprint that creates both services on Render: a Docker web service for the API and a static site for the SPA, with the SPA fallback route already configured. Values marked `sync: false` are filled in from the Render dashboard so no secret is committed.

### Free-tier (zero-cost) deployment

This project is configured to deploy on **free tiers only**. Do not move any service to a paid plan without the owner's explicit approval.

- **Backend (FastAPI):** Render free web service (`plan: free` in `render.yaml`). 512 MB RAM, 0.1 vCPU, 750 instance-hours/month (enough for one service 24/7). Spins down after 15 minutes idle; wake takes ~1 minute. Keep it warm with a free uptime monitor (UptimeRobot, 5-minute checks) pinging `GET /health`.
- **Frontend (React/Vite):** Cloudflare Pages free tier (unlimited bandwidth, 500 builds/month, 100 custom domains, automatic HTTPS, no card). SPA fallback is provided by `frontend/public/_redirects`. Build command `npm run build`, output directory `dist`, env var `VITE_API_BASE_URL`.
- **Database:** Supabase free tier (already provisioned). Note: free projects pause after 7 days of inactivity; resume in the Supabase dashboard before demos.
- **Cache / rate limiting:** leave `REDIS_URL` empty → in-memory. **Celery worker/beat are not run on the free tier** (no second process / hours budget); expired-scan cleanup and one-time-token sweeping are skipped. Token expiry is still enforced at use time.
- **Media / uploads:** local disk on Render free is ephemeral and is wiped on restart/redeploy. Feedback attachments and generated PDFs will not persist. Migrating these to Supabase Storage is a follow-up if persistence is required.
- **Free domain:** each host provides a free subdomain — frontend `*.pages.dev`, backend `*.onrender.com`. A custom apex domain (e.g. `linkguard.app`) is a registrar cost (~US$10–15/yr) and is not required to run the app.

If an always-on backend (no sleep) is needed without paying, the alternatives are Northflank Sandbox (2 services, always on, no card, card verification only) or an Oracle Cloud Always Free VM (card verification required, capacity varies by region). Both require more setup than Render.

### 1. Production settings

Generate a key, then set these on the API host:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

| Variable | Value |
| --- | --- |
| `ENVIRONMENT` | `production` |
| `SECRET_KEY` | the generated value (32+ characters) |
| `COOKIE_SECURE` | `true` (HTTPS is required) |
| `COOKIE_SAMESITE` | `lax` when one origin serves both; `none` when the SPA is on another domain |
| `CORS_ORIGINS` | the exact public origin, e.g. `https://linkguard.example` |
| `FRONTEND_URL` | the same public origin |
| `DATABASE_URL` | your Supabase **pooler** URL, keep the driver prefix: `postgresql+psycopg://user:pass@host:5432/postgres?sslmode=require` |
| `AUTO_CREATE_TABLES` | `false` — migrations own the schema |
| `SEED_ON_STARTUP` | `false` once the content is seeded |
| `TRUST_PROXY_HEADERS` | `true` only when your proxy strips client-supplied forwarding headers |

The app refuses to start in production with a default or short `SECRET_KEY`, `COOKIE_SECURE=false`, or a wildcard CORS origin.

### 2. Database

```bash
cd backend
.venv/Scripts/python.exe -m alembic upgrade head   # macOS/Linux: .venv/bin/alembic upgrade head
```

The API image runs this on start (`RUN_MIGRATIONS=false` on extra containers to skip it).

Supabase's session pooler (`:5432`) allows only **15 client connections for the whole project** and refuses new ones with `EMAXCONNSESSION` when they are used up. The app therefore caps its pool at `3 + 2` connections per process, and severed sessions free themselves a few minutes after a crash. Two consequences worth knowing:

- Keep `SEED_ON_STARTUP=false` in steady state; a boot that has to seed holds a connection for ~30 seconds and doubles the load during a zero-downtime deploy.
- If you need more concurrency than one process provides, switch `DATABASE_URL` to the transaction pooler (`:6543`) and set `prepare_threshold=None` in `connect_args`, since transaction mode cannot hold session-level prepared statements.

### 3. API container

```bash
docker build -t linkguard-api ./backend
docker run --env-file backend/.env -p 8000:8000 linkguard-api
```

The image honours the platform `PORT` and falls back to `8000`. `GET /health` is a liveness check; `GET /health/ready` also verifies the database connection, so point your host's health check at one of them.

### 4. Frontend

```bash
cd frontend
npm ci
VITE_API_BASE_URL=/api/v1 npm run build
```

Serve `dist/` with `nginx.conf` so `/api` is proxied to the API container (that keeps one origin, so no CORS or cross-site cookie handling is needed). For a split deploy, build with `VITE_API_BASE_URL=https://api.example.com/api/v1`, add that origin to `CORS_ORIGINS`, and set `COOKIE_SAMESITE=none`.

### 5. After the first deploy

- Sign in with `SEED_ADMIN_EMAIL` / `SEED_ADMIN_PASSWORD` and change that password immediately.
- Set `SEED_ON_STARTUP=false` so restarts do not re-scan the question bank.
- Register a throwaway account to confirm SMTP delivery, then delete it.

---

## API overview

All routes are under `/api/v1` (interactive docs at `/docs`). Main groups:

- `/auth` — register, login, refresh, logout, verification, password reset, change password
- `/users` — profile, statistics, onboarding, learning progress, notification preferences
- `/scans` — analyse, history, detail, delete, PDF report, scan feedback
- `/qr` — image/payload decode and destination scan
- `/education` — categories, lessons, read state, daily tip, progress
- `/quizzes` — categories, start, answer, complete, history
- `/threats` — advisories
- `/feedback` — tickets, replies, attachments
- `/notifications` — list, read, preferences
- `/subscriptions` — plans, status, checkout config, manual payment submission
- `/admin` — overview, users, questions, content, feedback, payments, audit, settings
- `/public` — config, anonymous scan, public lessons and advisories

---

## Known limitations

- Automated checks cannot see everything. A site can change after a scan, hide content from automated requests, or use techniques outside the engine's coverage. Results are time-stamped indicators, not a safety guarantee.
- Domain records are unavailable for some TLDs and registries. Optional threat feeds require API keys; without them, the report states that those checks were unavailable.
- Website content analysis can be blocked by bot protection or non-HTML responses.
- Camera QR detection depends on `BarcodeDetector` support and a secure context (HTTPS or localhost). Image upload and pasted payloads work independently.
- Email delivery is optional locally; without SMTP, verification and reset tokens are surfaced only outside production for development.
- AI question generation requires an OpenAI-compatible key and produces drafts for review, never auto-published questions.
- Premium is intentionally gated until the owner enables it and configures payment details.
- No frontend E2E suite or load test is included.

---

## License / ownership

This project was built for the LinkGuard specification. Payment account details and support contact belong to the platform owner; keep deployment secrets out of version control.
