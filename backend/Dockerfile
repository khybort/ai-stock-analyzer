# syntax=docker/dockerfile:1.7
# Multi-stage build for optimization.
# Build context is the REPO ROOT so the same Dockerfile works from
# docker-compose (context: .) and from Railway (root project deploy with
# dockerfilePath = backend/Dockerfile). Hence every COPY uses backend/ prefix.
#
# BuildKit cache mounts:
#   - /var/cache/apt + /var/lib/apt — apt-get update + install cached across
#     builds, so repeated rebuilds skip re-downloading gcc/curl/etc.
#   - /root/.cache/pip — pip wheel cache. requirements.txt changes only
#     re-download new/upgraded packages.

# ---------------------------------------------------------------------------
# Stage 1 — builder: compile/install Python deps into /root/.local (--user)
# ---------------------------------------------------------------------------
FROM python:3.11.11-slim AS builder

WORKDIR /app

RUN --mount=type=cache,id=apt-cache,target=/var/cache/apt,sharing=locked \
    --mount=type=cache,id=apt-lib,target=/var/lib/apt,sharing=locked \
    rm -f /etc/apt/apt.conf.d/docker-clean && \
    apt-get update && \
    apt-get install -y --no-install-recommends gcc g++

COPY backend/requirements.txt .

RUN --mount=type=cache,id=pip-cache,target=/root/.cache/pip \
    pip install --user -r requirements.txt

# ---------------------------------------------------------------------------
# Stage 2 — runtime: slim image, only what's needed at runtime
# ---------------------------------------------------------------------------
FROM python:3.11.11-slim AS runtime

WORKDIR /app

RUN --mount=type=cache,id=apt-cache-runtime,target=/var/cache/apt,sharing=locked \
    --mount=type=cache,id=apt-lib-runtime,target=/var/lib/apt,sharing=locked \
    rm -f /etc/apt/apt.conf.d/docker-clean && \
    apt-get update && \
    apt-get install -y --no-install-recommends postgresql-client curl

# Python packages from builder
COPY --from=builder /root/.local /root/.local
ENV PATH=/root/.local/bin:$PATH

# Application code (last layer — changes most often, invalidates only itself)
COPY backend/ .
COPY backend/docker-entrypoint.sh /usr/local/bin/
RUN chmod +x /usr/local/bin/docker-entrypoint.sh

# Create non-root user for security (but keep root for celery access)
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

ENTRYPOINT ["/usr/local/bin/docker-entrypoint.sh"]

# Default command — shell form so ${PORT} expands at runtime (Railway/Render
# assign a dynamic port; locally PORT is unset and we fall back to 8000).
CMD uvicorn src.main:app --host 0.0.0.0 --port ${PORT:-8000}

# ---------------------------------------------------------------------------
# Stage 3 — dev: same as runtime but with --reload-friendly defaults.
# Use `target: dev` from docker-compose.override.yml for hot reload.
# (Currently identical to runtime — separate stage exists so we can diverge
# later, e.g. install debugpy or ipython without bloating prod.)
# ---------------------------------------------------------------------------
FROM runtime AS dev
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
