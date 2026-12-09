# LinkGuard

**Check Before You Click. Stay Ahead of Online Threats.**

LinkGuard is a link and QR inspection platform with a security-education workspace. It analyses URL structure, domain information, redirect chains and website content, then explains the indicators behind a risk assessment. It also includes saved scan history, QR scanning, security lessons, quizzes, threat advisories, support and administration tools.

> Automated checks are point-in-time indicators, not a guarantee that a website is safe. LinkGuard never opens scanned URLs automatically.

## Technology

| Area | Stack |
| --- | --- |
| Frontend | React 18, Vite 6, JavaScript/JSX, Tailwind CSS |
| Backend | Python 3.13, FastAPI, Pydantic 2, SQLAlchemy 2, Alembic |
| Database | SQLite (local development), Render-managed PostgreSQL (production) |
| Email | Brevo transactional email API |
| Scanning | HTTPX, dnspython, BeautifulSoup, OpenCV QR decoding |
| Reports / imports | ReportLab PDF, openpyxl Excel import |
| Quality | GitHub Actions, Ruff, pytest, ESLint, Vite production build |

The frontend is a standard Vite app. The backend is a standard Python web service. **There is no Docker, Nginx, Redis or Celery requirement.**

## Repository layout

```
backend/
  app/
    api/v1/             FastAPI routes
    core/               Configuration, security, email, middleware and cache
    db/                 SQLAlchemy sessions and seed data
    models/             Database models
    schemas/             Pydantic request/response schemas
    services/            Scanning, risk scoring, payments and business logic
    main.py              FastAPI application
  alembic/               Database migrations
  tests/                 Backend tests
  requirements.txt
  requirements-dev.txt
frontend/
  src/                   React pages, layouts, components and API client
  public/                Static assets and SPA fallback
  package.json
  package-lock.json
  vite.config.js
.github/workflows/ci.yml
.python-version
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

Set a unique local `SECRET_KEY` and a local SQLite `DATABASE_URL` in `backend/.env`. Then run:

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

Open http://127.0.0.1:5173. Vite proxies `/api` requests to the local FastAPI service at port 8000.

## Production deployment

The API is designed for a **Render native Python Web Service**, not a Docker service.

- Repository: `Duke-James-teky/LinkGaurd`
- Branch: `main`
- Root directory: repository root
- Runtime: Python
- Build command: `pip install -r backend/requirements.txt`
- Start command: `cd backend && alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Health check path: `/health`
- Python version: pinned by the root `.python-version` file

The frontend is built as a static Vite site with `npm ci && npm run build`; publish the `frontend/dist` directory. Set `VITE_API_BASE_URL` to the deployed API origin ending in `/api/v1`. This value is public and is embedded into the browser bundle at build time.

Set production secrets in the hosting provider's environment settings only. Do not commit `.env` files, and do not put backend secrets in any `VITE_*` variable.

### Required production settings

`ENVIRONMENT=production`, a generated `SECRET_KEY` of at least 32 characters, a Render PostgreSQL internal `DATABASE_URL` using the `postgresql+psycopg://` driver, the exact HTTPS frontend origin in `CORS_ORIGINS`, `FRONTEND_URL`, `COOKIE_SECURE=true`, `AUTO_CREATE_TABLES=false`, and `SEED_ON_STARTUP=false`.

Brevo is configured with `BREVO_API_KEY`, `BREVO_SENDER_EMAIL`, `BREVO_SENDER_NAME` and optional `BREVO_REPLY_TO_EMAIL`. The sender address/domain must be verified in Brevo before production email is enabled.

Keep Premium disabled until the Paystack integration has replaced the current manual payment flow and its live webhook/verification tests have passed. Never expose a Paystack secret key in the frontend.

## Production limitations to resolve before public launch

- Feedback attachments currently use local filesystem storage. Render Free web services have ephemeral filesystems, so attachments need durable object storage before relying on them in production.
- Paystack checkout, server-side transaction verification, webhook signature validation and idempotent subscription activation are implemented and covered by backend tests. Keep Premium disabled until rotated Paystack credentials are configured and a complete test-mode checkout/webhook cycle has been verified; enable live Premium only with live credentials.
- Render Free Postgres is for evaluation, not production: it is limited to 1 GB, expires after 30 days and has no managed backups. Use a paid database before storing real user accounts or scan history.
- The free Render instance uses a single-process in-memory cache. Rate limits and cache entries are not shared across multiple instances.

## Tests and checks

```powershell
cd backend
python -m pytest
python -m ruff check app tests
cd ..\frontend
npm run lint
npm run build
```

The repository CI runs backend tests/lint and frontend lint/build on pushes and pull requests.
