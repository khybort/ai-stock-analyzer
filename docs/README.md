# Documentation

AI Stock Analyzer için teknik dokümantasyon.

## Architecture
- [Frontend Architecture](./architecture/frontend.md) — Clean Architecture katmanları, klasör yapısı, state yönetimi
- [Stock Detail Page](./architecture/stock-detail-page.md) — Stock detay sayfası tasarımı ve bileşen mimarisi

## Deployment
- [Deployment Guide](./deployment/deployment.md) — Vercel + Neon + Railway üzerinde production deploy
- [CI/CD Pipeline](./deployment/ci-cd.md) — GitHub Actions iş akışları, test/lint/build adımları

## Features
- [LLM Setup](./features/llm-setup.md) — OpenAI, Anthropic, Gemini ve Ollama (local) entegrasyonu
- [Real-time Features](./features/realtime.md) — WebSocket / Kafka tabanlı canlı fiyat ve analiz akışı
- [Rate Limiting & RBAC](./features/rate-limiting-rbac.md) — Provider başına rate limit ve rol bazlı erişim
- [Monitoring & Logging](./features/monitoring.md) — Loki, Promtail ve admin monitoring dashboard

## API
- [GraphQL API](./api/graphql.md) — Query, mutation ve subscription referansı

## Internal Plans
`docs/superpowers/plans/` altında geliştirme planları ve tasarım notları bulunur.
