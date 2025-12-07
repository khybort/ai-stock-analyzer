#!/bin/bash
set -e

echo "🚀 Starting AI Stock Analyzer Backend..."

# Wait for PostgreSQL to be ready (simple sleep approach)
echo "⏳ Waiting for PostgreSQL to be ready..."
sleep 5
echo "✅ Proceeding with startup..."

# Run database migrations
echo "📦 Running database migrations..."
alembic upgrade head || echo "⚠️  Migration failed or already up to date"

# Start the application
echo "🎯 Starting FastAPI server..."
exec "$@"

