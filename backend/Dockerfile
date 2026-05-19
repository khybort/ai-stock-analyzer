# Multi-stage build for optimization.
# Build context is the REPO ROOT so the same Dockerfile works from
# docker-compose (context: .) and from Railway (root project deploy with
# dockerfilePath = backend/Dockerfile). Hence every COPY uses backend/ prefix.
FROM python:3.11-slim AS builder

WORKDIR /app

# Install build dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY backend/requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir --user -r requirements.txt

# Final stage
FROM python:3.11-slim

WORKDIR /app

# Install runtime dependencies only
RUN apt-get update && apt-get install -y \
    postgresql-client \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy Python dependencies from builder
COPY --from=builder /root/.local /root/.local

# Make sure scripts in .local are usable
ENV PATH=/root/.local/bin:$PATH

# Copy application code
COPY backend/ .

# Copy entrypoint script
COPY backend/docker-entrypoint.sh /usr/local/bin/
RUN chmod +x /usr/local/bin/docker-entrypoint.sh

# Create non-root user for security (but keep root for celery access)
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
# Note: Celery needs access to /root/.local/bin, so we'll run as root for now
# In production, you should install packages system-wide or use a different approach
# USER appuser

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Use entrypoint script
ENTRYPOINT ["/usr/local/bin/docker-entrypoint.sh"]

# Default command — shell form so ${PORT} expands at runtime (Railway/Render
# assign a dynamic port; locally PORT is unset and we fall back to 8000).
CMD uvicorn src.main:app --host 0.0.0.0 --port ${PORT:-8000}

