# Deployment Guide — Clinical Documentation & ICD-10 Coding Assistant

> Clinical decision-support platform. Development and functional testing use
> synthetic patient data only. NOT a diagnostic system, NOT certified billing
> software, NOT HIPAA/DPDP compliant. All AI outputs require mandatory
> clinician verification.

## Architecture

- **Frontend**: React 19 + Vite (`frontend/`) → static build in `frontend/dist/`
- **Backend**: Flask (`backend/`) → `backend/run.py`
- **Database**: PostgreSQL 16 primary; SQLite (`clinical_doc_dev.db`) automatic dev fallback
- **ML**: scikit-learn champion model `ml/models/baseline_model.joblib` (loaded once at runtime)

## 1. Local full-stack (development)

```powershell
# Terminal 1 — PostgreSQL (optional; SQLite fallback works without it)
docker compose up -d database

# Terminal 2 — Backend (auto-selects PostgreSQL if reachable, else SQLite)
cd backend
.\venv\Scripts\python.exe run.py

# Terminal 3 — Frontend dev server
cd frontend
npm run dev
```

Open http://localhost:5173. Sign in with the seeded account emails (`dr.chen@hospital.org` or
`admin@hospital.org`) and the passwords configured in your `.env` (`SEED_CLINICIAN_PASSWORD` / `SEED_ADMIN_PASSWORD`).

Health check: `GET http://127.0.0.1:5000/api/health` → reports `database_engine`
(`postgresql` or `sqlite`) and `database` (`connected`/`unreachable`).

## 2. Environment variables

See `.env.example`. Required in production (`FLASK_ENV=production`):

| Variable | Required | Notes |
|---|---|---|
| `SECRET_KEY` | yes | strong random hex, e.g. `python -c "import secrets;print(secrets.token_hex(32))"` |
| `CORS_ORIGINS` | yes | explicit origins, e.g. `https://app.example.com` (no `*`) |
| `DB_HOST/DB_PORT/DB_NAME/DB_USER/DB_PASSWORD` | yes (for PG) | |
| `TOKEN_EXPIRY_SECONDS` | optional | default 604800 (7 days) |
| `LOGIN_RATE_LIMIT` / `LOGIN_RATE_WINDOW` | optional | default 10 attempts / 300 s per IP |
| `BACKEND_HOST/PORT`, `FRONTEND_PORT` | optional | defaults 127.0.0.1:5000 / 5173 |
| `MODEL_PATH` | optional | default `ml/models/baseline_model.joblib` |

The app refuses to start in production with a default/missing `SECRET_KEY`,
`CORS_ORIGINS=*`, or debug enabled.

## 3. Production deployment (single process, free-tier friendly)

Works on any host that can run Python + Node build (Render free tier, Railway,
a VPS, or a local machine). PostgreSQL can be a free-tier instance or the
bundled Docker container.

```bash
# 1. Build frontend
cd frontend && npm ci && npm run build

# 2. Install backend deps
cd ../backend && python -m venv venv && venv/Scripts/pip install -r requirements.txt   # Linux: venv/bin/pip

# 3. Configure env (production)
export FLASK_ENV=production
export SECRET_KEY=<strong-random>
export CORS_ORIGINS=https://<your-frontend-origin>
export DB_HOST=... DB_PORT=... DB_NAME=... DB_USER=... DB_PASSWORD=...

# 4. Run (Flask also serves frontend/dist with SPA fallback)
venv/Scripts/python backend/run.py   # or: gunicorn -w 2 "backend.app:create_app()" --factory
```

Health check endpoint: `GET /api/health` (use for uptime monitors / readiness probes).

### Split deployment (frontend on static host)

- Host `frontend/dist/` on any static host (Netlify, Vercel, GitHub Pages, S3+CDN).
- Ensure SPA fallback rewrites all routes to `index.html`.
- Set `VITE_API_URL=https://<backend-host>/api` at **build time**
  (`VITE_API_URL=https://api.example.com npm run build`) and set `CORS_ORIGINS`
  on the backend to the frontend origin.

## 4. Database: migrations & data portability

Schema creation is **idempotent** (`CREATE TABLE IF NOT EXISTS`) — restarting
the app never drops or recreates tables. There is no destructive reset path.

### Fresh PostgreSQL
`docker compose up -d database` auto-runs `database/schema.sql` on first boot
and the app seeds users/patients/ICD directory/sample note when tables are empty.

### Migrate existing SQLite records → PostgreSQL
```powershell
cd backend
.\venv\Scripts\python.exe scripts\db_migrate.py status
.\venv\Scripts\python.exe scripts\db_migrate.py copy-sqlite-to-postgres
```
Copies all 8 tables preserving IDs. Tables that already contain rows in the
target are skipped (non-destructive). To force a full refresh, TRUNCATE the
target tables manually first.

To switch back to SQLite for local dev, just stop PostgreSQL — the app
auto-falls back and reuses `clinical_doc_dev.db` untouched.

## 5. Testing

```powershell
cd backend
.\venv\Scripts\python.exe -m pytest tests -q        # 66 tests (isolated temp DB)
cd ..\frontend && npm run build                      # production build
```

Verified in Stage 4: full API suite (40 checks) executed against **PostgreSQL**;
pytest suite runs against the active engine. SQLite fallback path unchanged.

## 6. Troubleshooting

| Symptom | Likely cause / fix |
|---|---|
| `database: unreachable` in /api/health | DB not running; app falls back to SQLite automatically |
| 429 on login | rate limit hit; wait `LOGIN_RATE_WINDOW` seconds |
| 401 after refresh | token expired (`TOKEN_EXPIRY_SECONDS`) or SECRET_KEY changed — log in again |
| Blank page on refresh (static host) | SPA fallback not configured — rewrite all routes to `index.html` |
| `CORS` errors | `CORS_ORIGINS` must include the exact frontend origin (scheme+host, no trailing slash issues) |
| `column ... must appear in GROUP BY` | fixed in Stage 4; ensure latest code |
| Port 5433 conflict | change `DB_PORT` in `.env` and `docker-compose.yml` mapping |

## 7. Security notes

- Passwords: PBKDF2-HMAC-SHA256 (100k iterations) + per-user salt.
- Tokens: HMAC-SHA256 signed bearer tokens with expiry; never stored server-side.
- RBAC: `/api/users*` admin-only; all other API routes require auth.
- Audit: logins, note CRUD, AI runs, coding reviews, feedback, user changes are
  written to `audit_logs` (immutable append-only by convention).
- Rate limiting: in-memory sliding window on `/api/auth/login` (per IP).
- No file-upload endpoints exist; no PHI is processed (synthetic data only).
