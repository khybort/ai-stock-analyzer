#!/bin/bash
set -e

echo "🚀 Starting AI Stock Analyzer Backend..."

# Wait for PostgreSQL to be ready (simple sleep approach)
echo "⏳ Waiting for PostgreSQL to be ready..."
sleep 5
echo "✅ Proceeding with startup..."

# Run database migrations + seed. Default on so local dev still works.
# In Railway (or any multi-service deploy) keep RUN_MIGRATIONS=true ONLY on
# the web service and set it to false on celery-worker / celery-beat to
# avoid every container racing each other to migrate.
if [ "${RUN_MIGRATIONS:-true}" = "true" ]; then
    echo "📦 Running database migrations..."
    alembic upgrade head || echo "⚠️  Migration failed or already up to date"

    echo "🌱 Running database seed..."
    python3 -m src.infrastructure.database.seed || echo "⚠️  Seed failed or skipped"
else
    echo "⏭️  RUN_MIGRATIONS=false — skipping migrations and seed."
fi

# Pick what to run based on SERVICE_TYPE so the same image deploys as
# web (FastAPI), worker (Celery worker), or beat (Celery beat scheduler).
# Without SERVICE_TYPE we fall through to whatever CMD/args Docker passed —
# that keeps local docker-compose (and `docker run`) working unchanged.
case "${SERVICE_TYPE:-}" in
    web)
        echo "🎯 Starting FastAPI server..."
        exec uvicorn src.main:app --host 0.0.0.0 --port "${PORT:-8000}"
        ;;
    worker)
        # Default concurrency=4 — Celery otherwise picks CPU count which on
        # Railway's shared hosts reports ~48 and OOMs the container.
        # Override via CELERY_CONCURRENCY env var if needed.
        echo "🎯 Starting Celery worker (concurrency=${CELERY_CONCURRENCY:-4})..."
        exec celery -A src.infrastructure.scheduler.celery_app worker \
            --loglevel=info --concurrency="${CELERY_CONCURRENCY:-4}"
        ;;
    beat)
        echo "🎯 Starting Celery beat scheduler..."
        exec celery -A src.infrastructure.scheduler.celery_app beat --loglevel=info
        ;;
    *)
        echo "🎯 Starting: $*"
        exec "$@"
        ;;
esac

