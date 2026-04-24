# AI Resume Upload & Analysis System

Internal HR tool: upload PDF/DOCX resumes, parse with **Google Gemini**, and view job fit, salary, stability, and a composite **candidate credit score**.

## Stack

- **Backend:** Python FastAPI, SQLAlchemy, MySQL
- **Frontend:** Nuxt 3 (Vue 3) + Pinia + Tailwind CSS
- **Infra:** Docker Compose (MySQL + API + Nuxt)

## Quick start (Docker)

1. Set `GEMINI_API_KEY` (required for parse/analysis).

```bash
export GEMINI_API_KEY=your_key
cp .env.example .env
# Optional: set JWT_SECRET in .env; compose reads GEMINI from environment
```

2. Build and run:

```bash
docker compose up --build
```

- App UI: <http://localhost:3000>
- API: <http://localhost:8000> · OpenAPI: <http://localhost:8000/docs>
- MySQL: `localhost:3306` (user `root`, password `resumeroot`, DB `resume_ai`)

3. **Optional default login** (for local dev): with MySQL up and `DATABASE_URL` set, from `backend/` run `python scripts/seed_default_user.py`. Default is `admin@example.com` / `qweqwe11` (change via `DEFAULT_USER_EMAIL` / `DEFAULT_USER_PASSWORD`).

4. Register an account (or use the seed user), upload resumes, add jobs, run **Run full analysis** on a candidate.

The API container runs **`alembic upgrade head`** on startup so the database schema is always up to date (see `backend/alembic/versions/`).

## Database migrations (Alembic)

Migrations live under `backend/alembic/`. The initial revision is `6d3ab1bff120` (`initial_schema`).

**Apply** (from `backend/`, with `DATABASE_URL` or a `.env` the app can read):

```bash
alembic upgrade head
```

**Add a new migration** after you change models (DB must be reachable; compare uses the live database):

```bash
alembic revision --autogenerate -m "describe_change"
# Review the new file in alembic/versions/ before committing
alembic upgrade head
```

**If you had tables created only by the old `create_all()` and no `alembic_version` table**, either drop the database and `alembic upgrade head`, or (if the schema already matches the migration) mark the current revision as applied without running it:

```bash
alembic stamp 6d3ab1bff120
```

## Local development (no Docker for frontend)

**Backend** (MySQL must be available and `DATABASE_URL` set, or use the `db` service from compose only):

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export DATABASE_URL=mysql+pymysql://root:resumeroot@127.0.0.1:3306/resume_ai
export GEMINI_API_KEY=...
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Use the same venv for `uvicorn` and `pip install`. If you see `No module named 'google.generativeai'`, you are on a different Python: run `which python` / `which uvicorn` and retry after `source .venv/bin/activate` in `backend/`.

To verify **GEMINI_API_KEY** (reads repo `.env`, does not print the key): `python scripts/check_gemini.py`

If the script says OK but the app still returns **503** or “Gemini not configured” on upload, the **API process** is probably using a stale or empty key: **restart `uvicorn`**, then open <http://localhost:8000/api/health/config> and confirm `gemini_configured` is `true` (this reflects what the server actually loaded, not the script).

**Frontend:**

```bash
cd frontend
npm install
export NUXT_PUBLIC_API_BASE=http://localhost:8000
npm run dev
```

## License

Proprietary / internal use.
