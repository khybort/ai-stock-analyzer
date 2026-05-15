# Deploy Infrastructure Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Deploy the AI Stock Analyzer to a fully free cloud stack (Fly.io backend + Vercel frontend + Upstash Redis/Kafka) with GitHub Actions CI/CD replacing the existing Kubernetes pipeline.

**Architecture:** The FastAPI backend and Celery worker each run as separate Fly.io Machines (256MB RAM, shared CPU). The Next.js frontend deploys to Vercel. Redis and Kafka migrate to Upstash free-tier managed services. GitHub Actions runs tests on every push and deploys to Fly.io + Vercel on merge to main.

**Tech Stack:** Fly.io (flyctl), Vercel CLI, Upstash (REST API for Kafka), GitHub Actions, Alembic migrations, Docker multi-stage builds.

---

## File Map

### New Files
| File | Responsibility |
|------|---------------|
| `fly.toml` | Fly.io config for FastAPI web service |
| `fly.worker.toml` | Fly.io config for Celery worker (separate Machine) |
| `.github/workflows/deploy.yml` | CI/CD: test → deploy backend → deploy frontend |

### Modified Files
| File | Change |
|------|--------|
| `backend/src/config.py` | Add `UPSTASH_KAFKA_REST_URL`, `UPSTASH_KAFKA_REST_TOKEN` |
| `backend/src/infrastructure/messaging/kafka_producer.py` | Upstash Kafka REST adapter — keep same public API, swap transport |
| `backend/Dockerfile` | Add `--platform linux/amd64` target, trim to 256MB |
| `backend/docker-entrypoint.sh` | Replace sleep-based pg wait with `pg_isready` loop |
| `.github/workflows/ci.yml` | Remove Docker Hub build step (moved to deploy.yml) |
| `.github/workflows/cd.yml` | Replace Kubernetes deploy with Fly.io deploy |

---

## Task 1: Add Upstash Kafka config vars

**Files:**
- Modify: `backend/src/config.py`

The existing Kafka config uses `KAFKA_BOOTSTRAP_SERVERS` (confluent-kafka style). Upstash Kafka uses a REST API instead. We add the new vars alongside the old ones so local dev still works with a real Kafka instance.

- [ ] **Step 1: Read current config**

```bash
grep -n "KAFKA" backend/src/config.py
```

Expected output shows `KAFKA_BOOTSTRAP_SERVERS` and `KAFKA_GROUP_ID` lines.

- [ ] **Step 2: Add Upstash Kafka vars to config.py**

In `backend/src/config.py`, after the existing `KAFKA_GROUP_ID` line, add:

```python
    # Upstash Kafka (used in production; falls back to local Kafka when not set)
    UPSTASH_KAFKA_REST_URL: Optional[str] = None
    UPSTASH_KAFKA_REST_TOKEN: Optional[str] = None
```

- [ ] **Step 3: Verify config loads**

```bash
cd backend && python3 -c "from src.config import settings; print(settings.UPSTASH_KAFKA_REST_URL)"
```

Expected: `None`

- [ ] **Step 4: Commit**

```bash
git add backend/src/config.py
git commit -m "feat: add Upstash Kafka REST config vars"
```

---

## Task 2: Upstash Kafka REST adapter

**Files:**
- Modify: `backend/src/infrastructure/messaging/kafka_producer.py`

The existing `KafkaProducerService` uses the `kafka-python` library which requires a TCP connection to a Kafka broker. In production (Fly.io), we use Upstash Kafka's REST API instead. The strategy: if `UPSTASH_KAFKA_REST_URL` is set in config, use HTTP REST publish; otherwise fall back to the existing `kafka-python` path. The public API (`publish`, `publish_stock_update`, etc.) stays identical.

- [ ] **Step 1: Write the test**

Create `backend/tests/unit/test_kafka_producer.py`:

```python
"""Tests for KafkaProducerService Upstash REST adapter"""
import pytest
from unittest.mock import patch, MagicMock
from src.infrastructure.messaging.kafka_producer import KafkaProducerService


@pytest.mark.asyncio
async def test_publish_uses_upstash_rest_when_url_configured():
    producer = KafkaProducerService()

    with (
        patch("src.infrastructure.messaging.kafka_producer.settings") as mock_settings,
        patch("src.infrastructure.messaging.kafka_producer.httpx") as mock_httpx,
    ):
        mock_settings.UPSTASH_KAFKA_REST_URL = "https://test.upstash.io"
        mock_settings.UPSTASH_KAFKA_REST_TOKEN = "test-token"

        mock_response = MagicMock()
        mock_response.raise_for_status.return_value = None
        mock_httpx.post.return_value = mock_response

        result = producer.publish("stock-updates", {"symbol": "AAPL"}, key="AAPL")

        assert result is True
        mock_httpx.post.assert_called_once()
        call_kwargs = mock_httpx.post.call_args
        assert "stock-updates" in call_kwargs[0][0]


def test_publish_uses_kafka_python_when_no_upstash_url():
    producer = KafkaProducerService()

    with (
        patch("src.infrastructure.messaging.kafka_producer.settings") as mock_settings,
        patch.object(producer, "_publish_via_kafka", return_value=True) as mock_kafka,
    ):
        mock_settings.UPSTASH_KAFKA_REST_URL = None

        result = producer.publish("stock-updates", {"symbol": "AAPL"})

        assert result is True
        mock_kafka.assert_called_once()
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd backend && python3 -m pytest tests/unit/test_kafka_producer.py -v
```

Expected: `ImportError` or `AttributeError` — `httpx` not imported and `_publish_via_kafka` doesn't exist yet.

- [ ] **Step 3: Implement the adapter**

Replace `backend/src/infrastructure/messaging/kafka_producer.py` entirely:

```python
"""Kafka producer — uses Upstash Kafka REST in production, kafka-python locally"""
from typing import Dict, Any, Optional
import json
from datetime import datetime
from src.config import settings
import logging

logger = logging.getLogger(__name__)

try:
    import httpx
except ImportError:
    httpx = None  # type: ignore

try:
    from kafka import KafkaProducer
    from kafka.errors import KafkaError
except ImportError:
    KafkaProducer = None  # type: ignore
    KafkaError = Exception  # type: ignore


def _json_default(obj):
    if isinstance(obj, datetime):
        return obj.isoformat()
    raise TypeError(f"Object of type {type(obj)} is not JSON serializable")


class KafkaProducerService:
    """Kafka producer service.

    Uses Upstash Kafka REST API when UPSTASH_KAFKA_REST_URL is set,
    otherwise connects to a local/managed Kafka broker via kafka-python.
    """

    def __init__(self):
        self._producer = None

    def connect(self):
        """Connect to local Kafka broker (no-op for Upstash REST path)."""
        if settings.UPSTASH_KAFKA_REST_URL:
            return
        if KafkaProducer is None:
            logger.warning("kafka-python not installed; skipping Kafka connection")
            return
        if not self._producer:
            try:
                self._producer = KafkaProducer(
                    bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS.split(","),
                    value_serializer=lambda v: json.dumps(v, default=_json_default).encode("utf-8"),
                    key_serializer=lambda k: k.encode("utf-8") if k else None,
                    acks="all",
                    retries=3,
                    max_in_flight_requests_per_connection=1,
                )
            except Exception as e:
                logger.warning("Could not connect to Kafka broker: %s", e)

    def disconnect(self):
        """Disconnect from local Kafka broker."""
        if self._producer:
            self._producer.close()
            self._producer = None

    def publish(
        self,
        topic: str,
        message: Dict[str, Any],
        key: Optional[str] = None,
    ) -> bool:
        """Publish message to topic."""
        if settings.UPSTASH_KAFKA_REST_URL:
            return self._publish_via_upstash(topic, message, key)
        return self._publish_via_kafka(topic, message, key)

    def _publish_via_upstash(
        self,
        topic: str,
        message: Dict[str, Any],
        key: Optional[str] = None,
    ) -> bool:
        if httpx is None:
            logger.error("httpx not installed; cannot publish to Upstash Kafka")
            return False
        url = f"{settings.UPSTASH_KAFKA_REST_URL}/produce/{topic}"
        headers = {
            "Authorization": f"Bearer {settings.UPSTASH_KAFKA_REST_TOKEN}",
            "Content-Type": "application/json",
        }
        payload: Dict[str, Any] = {"value": json.dumps(message, default=_json_default)}
        if key:
            payload["key"] = key
        try:
            response = httpx.post(url, headers=headers, json=payload, timeout=5)
            response.raise_for_status()
            logger.debug("Published to Upstash Kafka topic %s", topic)
            return True
        except Exception as e:
            logger.error("Upstash Kafka publish failed: %s", e)
            return False

    def _publish_via_kafka(
        self,
        topic: str,
        message: Dict[str, Any],
        key: Optional[str] = None,
    ) -> bool:
        if not self._producer:
            self.connect()
        if not self._producer:
            logger.warning("No Kafka producer available; dropping message to %s", topic)
            return False
        try:
            future = self._producer.send(topic, value=message, key=key)
            record = future.get(timeout=10)
            logger.info("Published to %s partition %s offset %s", record.topic, record.partition, record.offset)
            return True
        except KafkaError as e:
            logger.error("kafka-python publish failed: %s", e)
            return False

    def publish_stock_update(self, symbol: str, price_data: Dict[str, Any]):
        return self.publish(
            topic="stock-updates",
            message={"symbol": symbol, "price_data": price_data, "timestamp": price_data.get("timestamp")},
            key=symbol,
        )

    def publish_analysis_completed(self, analysis_id: int, stock_id: int, user_id: int, result: Dict[str, Any]):
        return self.publish(
            topic="analysis-completed",
            message={"analysis_id": analysis_id, "stock_id": stock_id, "user_id": user_id, "result": result},
            key=str(analysis_id),
        )

    def publish_schedule_trigger(self, schedule_id: int, stock_id: int):
        return self.publish(
            topic="schedule-triggers",
            message={"schedule_id": schedule_id, "stock_id": stock_id},
            key=str(schedule_id),
        )

    def publish_notification(self, user_id: int, notification_type: str, message: str):
        return self.publish(
            topic="notifications",
            message={"user_id": user_id, "type": notification_type, "message": message},
            key=str(user_id),
        )


kafka_producer = KafkaProducerService()
```

Also add `httpx` to `backend/requirements.txt` if not present:

```bash
grep -q "^httpx" backend/requirements.txt || echo "httpx>=0.27.0" >> backend/requirements.txt
```

- [ ] **Step 4: Run tests**

```bash
cd backend && python3 -m pytest tests/unit/test_kafka_producer.py -v
```

Expected: 2 tests PASS

- [ ] **Step 5: Run all unit tests to check no regressions**

```bash
cd backend && python3 -m pytest tests/unit/ -v 2>&1 | tail -5
```

Expected: All tests pass.

- [ ] **Step 6: Commit**

```bash
git add backend/src/infrastructure/messaging/kafka_producer.py backend/tests/unit/test_kafka_producer.py backend/requirements.txt backend/src/config.py
git commit -m "feat: Upstash Kafka REST adapter with local kafka-python fallback"
```

---

## Task 3: Optimise Dockerfile for Fly.io 256MB

**Files:**
- Modify: `backend/Dockerfile`
- Modify: `backend/docker-entrypoint.sh`

Fly.io free tier gives 256MB RAM. The current Dockerfile works but doesn't specify `--platform`, which causes silent failures on Apple Silicon build machines pushing to amd64 Fly Machines. The entrypoint uses `sleep 5` to wait for Postgres — replace with a `pg_isready` loop so migrations don't race.

- [ ] **Step 1: Read current Dockerfile**

```bash
cat backend/Dockerfile
```

- [ ] **Step 2: Replace Dockerfile**

```dockerfile
# syntax=docker/dockerfile:1
FROM --platform=linux/amd64 python:3.11-slim AS builder

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc g++ \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

# ── runtime ──────────────────────────────────────────────────────────────────
FROM --platform=linux/amd64 python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    postgresql-client curl \
    && rm -rf /var/lib/apt/lists/*

COPY --from=builder /root/.local /root/.local
ENV PATH=/root/.local/bin:$PATH

COPY . .

COPY docker-entrypoint.sh /usr/local/bin/
RUN chmod +x /usr/local/bin/docker-entrypoint.sh

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=15s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

ENTRYPOINT ["/usr/local/bin/docker-entrypoint.sh"]
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
```

- [ ] **Step 3: Replace docker-entrypoint.sh**

```bash
#!/bin/bash
set -e

echo "Starting AI Stock Analyzer Backend..."

# Wait for PostgreSQL using pg_isready (up to 30s)
if [ -n "$DATABASE_URL" ]; then
  echo "Waiting for PostgreSQL..."
  DB_HOST=$(echo "$DATABASE_URL" | sed -E 's|.*@([^:/]+).*|\1|')
  for i in $(seq 1 30); do
    if pg_isready -h "$DB_HOST" -q; then
      echo "PostgreSQL ready."
      break
    fi
    echo "  attempt $i/30..."
    sleep 1
  done
fi

# Run migrations
echo "Running database migrations..."
alembic upgrade head || echo "Migration failed or already up to date"

exec "$@"
```

- [ ] **Step 4: Verify Docker build locally (optional but recommended)**

```bash
cd backend && docker build --platform linux/amd64 -t ai-stock-analyzer-test . 2>&1 | tail -5
```

Expected: `Successfully built ...` or similar success message. If Docker is not available, skip.

- [ ] **Step 5: Commit**

```bash
git add backend/Dockerfile backend/docker-entrypoint.sh
git commit -m "feat: optimise Dockerfile for Fly.io amd64 256MB"
```

---

## Task 4: fly.toml for web service

**Files:**
- Create: `fly.toml`

This file lives at the repo root (not inside `backend/`). `flyctl deploy` reads it and deploys the FastAPI web service. The `[build]` section tells fly to use `backend/Dockerfile`. IMPORTANT: Do NOT run `fly launch` or `fly deploy` — just create the config file.

- [ ] **Step 1: Create fly.toml at repo root**

```toml
# Fly.io config for FastAPI web service
# Deploy: flyctl deploy --config fly.toml
app = "ai-stock-analyzer-api"
primary_region = "iad"

[build]
  dockerfile = "backend/Dockerfile"
  build_target = ""

[build.args]
  BUILDPLATFORM = "linux/amd64"

[env]
  PORT = "8000"
  ENVIRONMENT = "production"
  PYTHONUNBUFFERED = "1"

[http_service]
  internal_port = 8000
  force_https = true
  auto_stop_machines = true
  auto_start_machines = true
  min_machines_running = 0

  [http_service.concurrency]
    type = "connections"
    hard_limit = 25
    soft_limit = 20

[[vm]]
  memory = "256mb"
  cpu_kind = "shared"
  cpus = 1

[[mounts]]
  source = "app_data"
  destination = "/app/data"
  initial_size = "1gb"
```

- [ ] **Step 2: Verify TOML is valid**

```bash
python3 -c "import tomllib; tomllib.load(open('fly.toml','rb')); print('TOML valid')" 2>/dev/null \
  || python3 -c "
import sys
try:
    import tomllib
except ImportError:
    import tomli as tomllib
with open('fly.toml', 'rb') as f:
    tomllib.load(f)
print('TOML valid')
"
```

Expected: `TOML valid`

- [ ] **Step 3: Commit**

```bash
git add fly.toml
git commit -m "feat: add fly.toml for FastAPI web service"
```

---

## Task 5: fly.worker.toml for Celery worker

**Files:**
- Create: `fly.worker.toml`

Separate Fly Machine for the Celery worker. Same Docker image, different `CMD`. No HTTP service (workers don't serve HTTP). `auto_stop_machines = true` keeps it free when idle.

- [ ] **Step 1: Create fly.worker.toml at repo root**

```toml
# Fly.io config for Celery worker
# Deploy: flyctl deploy --config fly.worker.toml
app = "ai-stock-analyzer-worker"
primary_region = "iad"

[build]
  dockerfile = "backend/Dockerfile"

[env]
  ENVIRONMENT = "production"
  PYTHONUNBUFFERED = "1"

[processes]
  worker = "celery -A src.infrastructure.scheduler.celery_app worker --loglevel=info --concurrency=2"
  beat = "celery -A src.infrastructure.scheduler.celery_app beat --loglevel=info"

[[vm]]
  memory = "256mb"
  cpu_kind = "shared"
  cpus = 1
```

- [ ] **Step 2: Verify TOML is valid**

```bash
python3 -c "
try:
    import tomllib
except ImportError:
    import tomli as tomllib
with open('fly.worker.toml', 'rb') as f:
    tomllib.load(f)
print('TOML valid')
"
```

Expected: `TOML valid`

- [ ] **Step 3: Commit**

```bash
git add fly.worker.toml
git commit -m "feat: add fly.worker.toml for Celery worker"
```

---

## Task 6: GitHub Actions deploy workflow

**Files:**
- Create: `.github/workflows/deploy.yml`
- Modify: `.github/workflows/ci.yml` — remove Docker Hub build step
- Modify: `.github/workflows/cd.yml` — replace Kubernetes deploy with Fly.io

The new `deploy.yml` runs on push to `main` only. It has 4 jobs in sequence: `test` → `deploy-backend` → `deploy-worker` → `deploy-frontend`. The existing `ci.yml` keeps lint/test but we remove the Docker Hub push step (since `deploy.yml` now handles deploys). The existing `cd.yml` is replaced with a stub that just calls the reusable deploy workflow.

- [ ] **Step 1: Create .github/workflows/deploy.yml**

```yaml
name: Deploy

on:
  push:
    branches: [main]
  workflow_dispatch:

jobs:
  test:
    name: Test
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:15
        env:
          POSTGRES_USER: test_user
          POSTGRES_PASSWORD: test_password
          POSTGRES_DB: test_db
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
        ports:
          - 5432:5432
      redis:
        image: redis:7-alpine
        options: >-
          --health-cmd "redis-cli ping"
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
        ports:
          - 6379:6379
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v4
        with:
          python-version: "3.11"
          cache: pip
      - name: Install dependencies
        working-directory: backend
        run: pip install -r requirements.txt
      - name: Run unit tests
        working-directory: backend
        run: pytest tests/unit/ -v
        env:
          DATABASE_URL: postgresql+asyncpg://test_user:test_password@localhost:5432/test_db
          REDIS_URL: redis://localhost:6379/0
          JWT_SECRET_KEY: test-secret-key-for-ci
          ENCRYPTION_KEY: test-encryption-key-for-ci-32-chars!

  deploy-backend:
    name: Deploy Backend (Fly.io)
    runs-on: ubuntu-latest
    needs: test
    steps:
      - uses: actions/checkout@v4
      - uses: superfly/flyctl-actions/setup-flyctl@master
      - name: Run migrations + deploy web
        run: flyctl deploy --config fly.toml --remote-only
        env:
          FLY_API_TOKEN: ${{ secrets.FLY_API_TOKEN }}

  deploy-worker:
    name: Deploy Worker (Fly.io)
    runs-on: ubuntu-latest
    needs: deploy-backend
    steps:
      - uses: actions/checkout@v4
      - uses: superfly/flyctl-actions/setup-flyctl@master
      - name: Deploy Celery worker
        run: flyctl deploy --config fly.worker.toml --remote-only
        env:
          FLY_API_TOKEN: ${{ secrets.FLY_API_TOKEN }}

  deploy-frontend:
    name: Deploy Frontend (Vercel)
    runs-on: ubuntu-latest
    needs: test
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: "20"
          cache: npm
          cache-dependency-path: frontend/package-lock.json
      - name: Install Vercel CLI
        run: npm install -g vercel@latest
      - name: Deploy to Vercel
        working-directory: frontend
        run: vercel deploy --prod --token=${{ secrets.VERCEL_TOKEN }}
        env:
          VERCEL_ORG_ID: ${{ secrets.VERCEL_ORG_ID }}
          VERCEL_PROJECT_ID: ${{ secrets.VERCEL_PROJECT_ID }}
```

- [ ] **Step 2: Remove Docker Hub build step from ci.yml**

In `.github/workflows/ci.yml`, delete the entire `build` job (from `build:` through the end of the file). The deploy pipeline handles image building now.

After editing, verify the file still has `lint`, `test`, and `security` jobs but NOT a `build` job:

```bash
grep "^  [a-z].*:$" .github/workflows/ci.yml
```

Expected output:
```
  lint:
  test:
  security:
```

- [ ] **Step 3: Replace cd.yml**

Replace `.github/workflows/cd.yml` entirely:

```yaml
name: CD Pipeline (legacy — superseded by deploy.yml)
# This workflow is kept for reference. Active deploys are in deploy.yml.
on:
  workflow_dispatch:
jobs:
  info:
    runs-on: ubuntu-latest
    steps:
      - run: echo "Active CD pipeline is .github/workflows/deploy.yml"
```

- [ ] **Step 4: Validate YAML syntax**

```bash
python3 -c "
import yaml, sys
files = [
    '.github/workflows/deploy.yml',
    '.github/workflows/ci.yml',
    '.github/workflows/cd.yml',
]
for f in files:
    try:
        yaml.safe_load(open(f))
        print(f'OK: {f}')
    except Exception as e:
        print(f'ERROR: {f}: {e}')
        sys.exit(1)
"
```

Expected: `OK` for all three files.

- [ ] **Step 5: Commit**

```bash
git add .github/workflows/deploy.yml .github/workflows/ci.yml .github/workflows/cd.yml
git commit -m "feat: add Fly.io + Vercel deploy workflow, retire Kubernetes CD"
```

---

## Task 7: Document required secrets and verify end-to-end

**Files:**
- Modify: `README.md` (add deploy section) — only if a deploy/setup section doesn't already exist

This task documents the one-time setup steps a human must perform (creating Fly.io apps, setting GitHub secrets) and verifies the local build is clean before pushing.

- [ ] **Step 1: Run all backend unit tests one final time**

```bash
cd backend && python3 -m pytest tests/unit/ -v 2>&1 | tail -5
```

Expected: All tests pass (at minimum 23 — 21 sentiment + 2 kafka).

- [ ] **Step 2: Verify YAML and TOML files are valid**

```bash
python3 -c "
import yaml, sys
try:
    import tomllib
except ImportError:
    import tomli as tomllib

for f in ['.github/workflows/deploy.yml', '.github/workflows/ci.yml']:
    yaml.safe_load(open(f))
    print(f'YAML OK: {f}')

for f in ['fly.toml', 'fly.worker.toml']:
    tomllib.load(open(f, 'rb'))
    print(f'TOML OK: {f}')
print('All valid.')
"
```

Expected: All `OK` lines then `All valid.`

- [ ] **Step 3: Add deploy docs to README.md**

Find the `README.md` at repo root. Add this section after the existing content (or replace a placeholder deploy section if one exists):

```markdown
## Deployment

### Required GitHub Secrets

| Secret | Where to get it |
|--------|----------------|
| `FLY_API_TOKEN` | `flyctl auth token` after `flyctl auth login` |
| `VERCEL_TOKEN` | Vercel dashboard → Settings → Tokens |
| `VERCEL_ORG_ID` | `vercel whoami` or project settings |
| `VERCEL_PROJECT_ID` | Vercel project settings |
| `UPSTASH_KAFKA_REST_URL` | Upstash console → Kafka → REST API |
| `UPSTASH_KAFKA_REST_TOKEN` | Upstash console → Kafka → REST API |

### One-Time Setup

```bash
# 1. Create Fly apps (run once)
flyctl apps create ai-stock-analyzer-api
flyctl apps create ai-stock-analyzer-worker

# 2. Create Fly Postgres (run once, note connection string)
flyctl postgres create --name ai-stock-analyzer-db --region iad --initial-cluster-size 1 --vm-size shared-cpu-1x --volume-size 1

# 3. Attach DB to web app
flyctl postgres attach ai-stock-analyzer-db --app ai-stock-analyzer-api

# 4. Set secrets on web app
flyctl secrets set \
  JWT_SECRET_KEY="<generate-32-char-random>" \
  ENCRYPTION_KEY="<generate-32-char-random>" \
  REDIS_URL="<upstash-redis-url>" \
  UPSTASH_KAFKA_REST_URL="<upstash-kafka-rest-url>" \
  UPSTASH_KAFKA_REST_TOKEN="<upstash-kafka-rest-token>" \
  --app ai-stock-analyzer-api

# 5. Set same secrets on worker app
flyctl secrets set \
  DATABASE_URL="<same-as-web>" \
  JWT_SECRET_KEY="<same-as-web>" \
  ENCRYPTION_KEY="<same-as-web>" \
  REDIS_URL="<same-as-web>" \
  UPSTASH_KAFKA_REST_URL="<same-as-web>" \
  UPSTASH_KAFKA_REST_TOKEN="<same-as-web>" \
  --app ai-stock-analyzer-worker

# 6. Link Vercel project (run once in frontend/)
cd frontend && vercel link
```

### Deploy

Push to `main` → GitHub Actions runs tests → deploys backend to Fly.io → deploys frontend to Vercel automatically.
```

- [ ] **Step 4: Final commit**

```bash
git add README.md
git commit -m "docs: add Fly.io + Vercel deployment setup guide"
```

---

## Self-Review

### Spec coverage check

| Spec requirement | Task |
|-----------------|------|
| `fly.toml` FastAPI web service | Task 4 |
| `fly.worker.toml` Celery worker | Task 5 |
| Dockerfile multi-stage, 256MB RAM optimised | Task 3 |
| Upstash Kafka REST adapter (`UPSTASH_KAFKA_REST_URL`) | Tasks 1+2 |
| GitHub Actions CI/CD: test → deploy backend → deploy worker → deploy frontend | Task 6 |
| Alembic migration runs before app start | Task 3 (entrypoint) |
| `FLY_API_TOKEN`, `VERCEL_TOKEN`, Upstash secrets documented | Task 7 |
| Redis config — already reads from `REDIS_URL` env var (no change needed) | n/a |

All spec requirements covered. No TBDs or placeholders found.
