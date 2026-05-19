# syntax=docker/dockerfile:1.7
# Multi-stage build for Next.js
#
# Targets:
#   - dev      → next dev with hot reload (used by docker-compose.override.yml)
#   - runner   → production standalone server (used by docker-compose.yml)
#
# BuildKit cache mounts:
#   - /root/.npm — npm download cache. Lockfile changes only re-download
#     new/upgraded packages instead of the entire dependency tree.

FROM node:20.18-alpine AS base

# ---------------------------------------------------------------------------
# deps — install node_modules once, reuse across dev/builder
# ---------------------------------------------------------------------------
FROM base AS deps
RUN apk add --no-cache libc6-compat
WORKDIR /app

COPY package.json package-lock.json* ./
RUN --mount=type=cache,id=npm-cache,target=/root/.npm \
    npm ci --prefer-offline --no-audit --no-fund

# ---------------------------------------------------------------------------
# dev — `next dev` with the source tree bind-mounted from the host.
# ---------------------------------------------------------------------------
FROM deps AS dev
WORKDIR /app
ENV NEXT_TELEMETRY_DISABLED=1 \
    NODE_ENV=development
EXPOSE 3000
CMD ["npm", "run", "dev"]

# ---------------------------------------------------------------------------
# builder — compile production bundle
# ---------------------------------------------------------------------------
FROM base AS builder
WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY . .

# NEXT_PUBLIC_* values are inlined into the client bundle at build time.
ARG NEXT_PUBLIC_API_URL
ARG NEXT_PUBLIC_WS_URL
ENV NEXT_PUBLIC_API_URL=${NEXT_PUBLIC_API_URL} \
    NEXT_PUBLIC_WS_URL=${NEXT_PUBLIC_WS_URL} \
    NEXT_TELEMETRY_DISABLED=1

RUN --mount=type=cache,id=next-cache,target=/app/.next/cache \
    npm run build

# ---------------------------------------------------------------------------
# runner — production image
# ---------------------------------------------------------------------------
FROM base AS runner
WORKDIR /app

ENV NODE_ENV=production \
    NEXT_TELEMETRY_DISABLED=1

RUN addgroup --system --gid 1001 nodejs && \
    adduser --system --uid 1001 nextjs

COPY --from=builder --chown=nextjs:nodejs /app/.next/standalone ./
COPY --from=builder --chown=nextjs:nodejs /app/.next/static ./.next/static
RUN mkdir -p ./public

USER nextjs

EXPOSE 3000
ENV PORT=3000 \
    HOSTNAME="0.0.0.0"

CMD ["node", "server.js"]
