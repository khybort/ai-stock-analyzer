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

# Start the application
echo "🎯 Starting FastAPI server..."
exec "$@"

