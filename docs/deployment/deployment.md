# Deployment Guide — Vercel + Neon + Railway

This project deploys to three managed services. Frontend lives on Vercel, the database is hosted on Neon, and the FastAPI + Celery stack runs on Railway. CI/CD is wired up in `.github/workflows/cd.yml`.

```
                ┌────────────┐                ┌──────────┐
   browser ───▶ │   Vercel   │ ── /api/* ──▶  │ Railway  │ ── SQL ──▶ Neon (Postgres)
                │  (Next.js) │                │ FastAPI  │
                └────────────┘                │ + Celery │
                                              │ + Redis  │
                                              └──────────┘
```

Production deliberately runs **without Kafka**. The backend's
`KafkaProducerService` becomes a silent no-op when `KAFKA_ENABLED=false`.

---

## 1. Neon (Postgres)

1. Sign in at [neon.tech](https://neon.tech) and create a new project (region
   close to where Railway will run).
2. Inside the project, open **Connection details** → choose the **pooled**
   connection string (it ends in `-pooler.<region>.aws.neon.tech`).
3. Replace the `postgresql://` scheme with **`postgresql+asyncpg://`** so
   SQLAlchemy's async driver picks it up. Example:

   ```
   postgresql+asyncpg://user:pass@ep-foo-bar-pooler.eu-central-1.aws.neon.tech/neondb?sslmode=require
   ```

4. Save this URL — you'll paste it into Railway as `DATABASE_URL` in step 3.

The Alembic migrations and admin seed run automatically on backend startup
(`docker-entrypoint.sh`), so the first deploy creates every table.

---

## 2. Railway (backend + worker + beat + redis)

You'll create one Railway **project** with four services:

| Service          | Type              | Start command                                                                    |
|------------------|-------------------|----------------------------------------------------------------------------------|
| `backend`        | from GitHub repo  | *(default — uses Dockerfile CMD)* `uvicorn src.main:app --host 0.0.0.0 --port $PORT` |
| `celery-worker`  | from GitHub repo  | `celery -A src.infrastructure.scheduler.celery_app worker --loglevel=info`        |
| `celery-beat`    | from GitHub repo  | `celery -A src.infrastructure.scheduler.celery_app beat --loglevel=info`          |
| `redis`          | template — Redis  | *(managed plugin, no command)*                                                    |

### 2.1 Create the project
1. Sign in at [railway.com](https://railway.com), **New project** → **Deploy from GitHub repo** → pick this repo.
2. Railway scans the repo and offers to deploy. Set **Root Directory = `backend`** so it picks up `backend/Dockerfile` and `backend/railway.json`.
3. Name this first service **`backend`**.

### 2.2 Add the worker and the beat scheduler
For each: **+ New** → **GitHub Repo** → same repo, same root dir (`backend`), then **Settings → Deploy → Custom Start Command** overrides the default `CMD`:

- `celery-worker`: `celery -A src.infrastructure.scheduler.celery_app worker --loglevel=info`
- `celery-beat`: `celery -A src.infrastructure.scheduler.celery_app beat --loglevel=info`

These services share the same image, so they redeploy together on each push.

### 2.3 Add Redis
**+ New** → **Database → Redis**. Railway provisions it and exposes `REDIS_URL` as a project-scoped variable.

### 2.4 Environment variables

**`backend` service only** — runs migrations on startup:
```
RUN_MIGRATIONS = true
```

**`celery-worker` and `celery-beat`** — skip the migration race:
```
RUN_MIGRATIONS = false
```

**All three services** — open **Variables** and set:

```
DATABASE_URL              = <Neon connection string from step 1>
REDIS_URL                 = ${{Redis.REDIS_URL}}        # reference the Redis plugin
CELERY_BROKER_URL         = ${{Redis.REDIS_URL}}/1
CELERY_RESULT_BACKEND     = ${{Redis.REDIS_URL}}/2

KAFKA_ENABLED             = false
JWT_SECRET_KEY            = <generate: openssl rand -hex 32>
ADMIN_EMAIL               = you@example.com
ADMIN_PASSWORD            = <strong password — change after first login>

CORS_ORIGINS              = https://your-app.vercel.app,https://stocks.<your-domain>
DEBUG                     = false
```

Add any provider API keys (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, …) that the
backend uses.

### 2.5 Expose the backend publicly
On the `backend` service → **Settings → Networking → Generate Domain**. Note
the URL (e.g. `https://stock-analyzer-production.up.railway.app`) — Vercel
needs it next.

### 2.6 Get the Railway API token
**Account → Tokens → New Token** (project scoped is fine). Save it as the
GitHub secret `RAILWAY_TOKEN` in step 4.

---

## 3. Vercel (frontend)

1. Sign in at [vercel.com](https://vercel.com), **Add New → Project** → import this repo.
2. Vercel reads `vercel.json` at the repo root, which already sets:
   - `framework: nextjs`
   - `installCommand: cd frontend && npm ci`
   - `buildCommand: cd frontend && npm run build`
   - `outputDirectory: frontend/.next`
3. **Environment Variables** (Production + Preview + Development):

   ```
   NEXT_PUBLIC_API_URL = https://<your-backend>.up.railway.app
   NEXT_PUBLIC_WS_URL  = wss://<your-backend>.up.railway.app
   ```

4. Click **Deploy**. First build takes a few minutes.
5. After it succeeds, copy the Vercel URL and go back to Railway →
   `backend` → Variables → add it to `CORS_ORIGINS` (comma-separated).

### 3.1 Link the project locally (for CI/CD)
```bash
cd /path/to/repo
npx vercel link        # creates .vercel/project.json
cat .vercel/project.json
```
You'll get `orgId` and `projectId` — those are the secrets `VERCEL_ORG_ID`
and `VERCEL_PROJECT_ID`.

### 3.2 Vercel API token
**Account Settings → Tokens → Create** (full account scope). Save as
`VERCEL_TOKEN`.

---

## 4. GitHub secrets

Repo → **Settings → Secrets and variables → Actions → Secrets**:

| Secret              | Value                                                |
|---------------------|------------------------------------------------------|
| `VERCEL_TOKEN`      | from §3.2                                            |
| `VERCEL_ORG_ID`     | from `.vercel/project.json`                          |
| `VERCEL_PROJECT_ID` | from `.vercel/project.json`                          |
| `RAILWAY_TOKEN`     | from §2.6                                            |

**Optional repo variables** (Variables tab, not Secrets) override the
default Railway service names if you renamed them:

| Variable                 | Default          |
|--------------------------|------------------|
| `RAILWAY_SERVICE_WEB`    | `backend`        |
| `RAILWAY_SERVICE_WORKER` | `celery-worker`  |
| `RAILWAY_SERVICE_BEAT`   | `celery-beat`    |

---

## 5. First deploy

```bash
git push origin main
```

Watch the workflow at **Actions → CD Pipeline**. It runs two jobs in parallel:

- `deploy-frontend` → Vercel CLI pulls config, builds, and deploys to
  production.
- `deploy-backend` → matrix job that runs `railway up --service <name>`
  for each of the three backend services.

The matrix uses `fail-fast: false`, so one failing service won't cancel the
others.

---

## 6. Smoke test

```bash
# Backend
curl https://<railway-domain>/health
# → {"status":"healthy"}

# Frontend
open https://<vercel-domain>
# Log in with the admin credentials you set in Railway.
```

If `/health` returns 503 with `database: false`, double-check `DATABASE_URL`
uses `postgresql+asyncpg://` and includes `?sslmode=require`.

---

## 7. Rolling back

- **Vercel** — Project → Deployments → pick a previous one → **Promote to Production**.
- **Railway** — each service has a **Deployments** tab with rollback per deploy.

---

## 8. Local development (unchanged)

Local dev still uses docker-compose and Caddy at `https://stocks.localhost:8443`:

```bash
make up        # dev profile — hot reload everywhere
make up-prod   # production profile — same images, no hot reload
```

See the local `.env` file for `PUBLIC_HOST`, `CADDY_HTTP_PORT`, etc.
