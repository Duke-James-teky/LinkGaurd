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
- Premium plans and a manual OPay payment flow (see below).

### Administration
- Platform overview with real database counts and charts (no fabricated statistics).
- User management (role, activation, verification).
- Question bank CRUD, review workflow, analytics, CSV/Excel import preview and optional AI-generated drafts.
- Lesson, category, daily-tip and Threat Watch management.
- Feedback inbox with status/priority handling and staff replies.
- Manual payment verification and rejection; every privileged action is audit-logged.
- Audit log viewer and database-backed settings with deployment information.

---

## Technology

| Layer | Stack |
| --- | --- |
| Frontend | React 18, Vite 6, Tailwind CSS 3, React Router 6, TanStack Query 5, Recharts, Lucide |
| Backend | Python 3.13, FastAPI, Pydantic 2, SQLAlchemy 2 (sync), Alembic |
| Auth | Argon2id password hashing, JWT access/refresh tokens in httpOnly cookies, CSRF double submit |
| Data | SQLite for simple local development; PostgreSQL and Redis are optional in the Docker Compose backend stack and production |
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
  Dockerfile          API image used by the current Render web service
frontend/
  src/
    components/     UI primitives, layouts, scan report, tour, notification bell
    context/        auth, public config, toasts
    pages/          public, signed-in workspace and admin pages
    lib/            API client with CSRF, formatting, query client, constants
  vite.config.js     local Vite server and /api development proxy
docker-compose.yml  optional local PostgreSQL, Redis, API, Celery worker/beat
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
| `PREMIUM_ENABLED` | Gates checkout and trial activation |
| `OPAY_ACCOUNT_NUMBER`, `OPAY_ACCOUNT_NAME` | Required before enabling Premium; never commit real values |
| `WHATSAPP_SUPPORT_NUMBER` | Support number; defaults to `+2349112305039` |
| `SMTP_*` | Email delivery; without it, verification/reset tokens are returned only outside production |
| `SENTRY_DSN` | Optional error reporting |

Production guardrails are enforced by the settings validator: a weak/default `SECRET_KEY`, `COOKIE_SECURE=false`, or wildcard CORS causes startup to fail.

---

## Premium and manual payments

Published prices, exactly as configured:

| Plan | Price |
| --- | --- |
| Monthly | **₦2,000** |
| Six months | **₦10,000** |
| Annual | **₦20,000** |

- Payment is **manual OPay transfer only**. There is no Paystack integration and no card storage.
- Account details are supplied by `OPAY_ACCOUNT_NUMBER` / `OPAY_ACCOUNT_NAME`; they are returned only inside authenticated checkout and only when `PREMIUM_ENABLED=true`. They are never included in public pages or source defaults.
- The user submits the transaction reference. An administrator compares it with the transfer and explicitly verifies or rejects it. **Nothing is auto-approved.**
- A four-day trial (`TRIAL_DAYS=4`) is modelled server-side but is not activated before Premium is ready; trial use is recorded once.
- To launch Premium: set the OPay variables, set `PREMIUM_ENABLED=true`, restart the API, then verify the checkout page and account details as an administrator.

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

## Optional Docker Compose backend stack

Docker is **not required to develop or serve the React frontend**. The frontend runs with Vite on your computer. Compose is only an optional way to run the backend with local PostgreSQL, Redis and Celery services.

```bash
cp backend/.env.example backend/.env
# Edit backend/.env and set a unique SECRET_KEY.
docker compose up --build
```

Compose starts:

- `db` — PostgreSQL 16 with a persistent volume
- `redis` — cache, rate limiting and Celery broker
- `backend` — migrations on entrypoint, then Uvicorn on port 8000
- `celery-worker` / `celery-beat` — optional maintenance tasks

In a second terminal, run the frontend normally:

```bash
cd frontend
npm install
npm run dev
```

Open <http://127.0.0.1:5173>. The API is exposed at <http://localhost:8000/docs>. The Compose backend allows the local Vite origin by default. Stop the containers with `docker compose down`; add `-v` only when you intentionally want to delete the local database/cache volumes.

The Compose defaults are for development only. Do not use its sample passwords or development settings for a public deployment.

---

## Deploying for real users

The product is one React SPA plus one FastAPI API. The current Render setup separates them: the API is built from `backend/Dockerfile`, while the frontend is built by Render as a **static site** from `frontend/`. The frontend is not served by Docker or Nginx in this deployment.

The repository includes a `render.yaml` Blueprint for both Render services. The API uses the Docker runtime because its image installs the backend's system libraries and runs the migration entrypoint. The frontend uses Render's static runtime with `npm ci && npm run build` and publishes `dist/`. Values marked `sync: false` are supplied in the Render dashboard; do not put secrets in the Blueprint.

### Free-tier (zero-cost) deployment

This project is configured to deploy on **free tiers only**. Do not move any service to a paid plan without the owner's explicit approval.

- **Backend (FastAPI):** Render free web service (`plan: free` in `render.yaml`). 512 MB RAM, 0.1 vCPU, 750 instance-hours/month (enough for one service 24/7). Spins down after 15 minutes idle; wake takes ~1 minute. Keep it warm with a free uptime monitor (UptimeRobot, 5-minute checks) pinging `GET /health`.
- **Frontend (React/Vite):** Render Static Site (`linkguard-web`), built from `frontend/` with `npm ci && npm run build` and published from `dist/`. Set `VITE_API_BASE_URL` to the full API URL ending in `/api/v1`; it is embedded into the bundle at build time. The SPA fallback rewrite is configured in `render.yaml`. Cloudflare Pages remains a possible alternative host, not the current Render service.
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

For local development, keep using Vite directly:

```bash
cd frontend
npm ci
npm run dev
```

Vite serves the app at `http://127.0.0.1:5173` and proxies `/api` to the backend at `http://127.0.0.1:8000`. To create a production build, run `npm run build`; the generated static files are in `dist/`.

For the Render Static Site, set `VITE_API_BASE_URL` to the full backend URL plus `/api/v1` (for example, `https://your-linkguard-api.onrender.com/api/v1`). This is a public API base URL, not a secret. Because Vite embeds it at build time, redeploy the static site after changing it. Add the exact frontend origin to the API's `CORS_ORIGINS`.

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
