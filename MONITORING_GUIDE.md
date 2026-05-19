# Monitoring & Logging Guide

Bu dokümantasyon, Loki log aggregation sistemi ve monitoring dashboard kullanımını açıklar.

## 📋 İçindekiler

1. [Loki Setup](#loki-setup)
2. [Promtail Configuration](#promtail-configuration)
3. [Backend Integration](#backend-integration)
4. [Frontend Monitoring Dashboard](#frontend-monitoring-dashboard)
5. [LogQL Queries](#logql-queries)
6. [Alert Configuration](#alert-configuration)

## 🚀 Loki Setup

### Docker Compose

Loki ve Promtail servisleri `docker-compose.yml` dosyasında tanımlanmıştır:

```yaml
loki:
  image: grafana/loki:latest
  container_name: stock-analyzer-loki
  ports:
    - "3100:3100"
  command: -config.file=/etc/loki/local-config.yaml
  volumes:
    - ./loki:/etc/loki
    - loki_data:/loki

promtail:
  image: grafana/promtail:latest
  container_name: stock-analyzer-promtail
  volumes:
    - ./promtail:/etc/promtail
    - /var/log:/var/log:ro
    - /var/lib/docker/containers:/var/lib/docker/containers:ro
  command: -config.file=/etc/promtail/config.yml
  depends_on:
    - loki
```

### Configuration Files

#### Loki Config (`loki/local-config.yaml`)

```yaml
auth_enabled: false
server:
  http_listen_port: 3100
  grpc_listen_port: 9096
common:
  path_prefix: /loki
  storage:
    filesystem:
      chunks_directory: /loki/chunks
      rules_directory: /loki/rules
  replication_factor: 1
```

#### Promtail Config (`promtail/config.yml`)

Promtail, Docker container loglarını otomatik olarak Loki'ye gönderir:

- Backend logs
- Celery worker logs
- Tüm container logs

## 🔧 Backend Integration

### Loki Client

Backend'de `LokiClient` sınıfı Loki API'si ile iletişim kurar:

```python
from src.infrastructure.logging.loki_client import loki_client

# Query logs
logs = await loki_client.query_logs(
    query='{service="backend", level="ERROR"}',
    limit=100,
    start_time=datetime.utcnow() - timedelta(hours=24),
)

# Get error logs
error_logs = await loki_client.get_error_logs(
    service="backend",
    limit=100,
    hours=24,
)

# Get alert logs
alert_logs = await loki_client.get_alert_logs(
    alert_name="high_error_rate",
    limit=100,
    hours=24,
)
```

### Monitoring API Endpoints

Tüm monitoring endpoint'leri admin-only'dur:

- `GET /api/v1/monitoring/logs` - Get logs with filters
- `GET /api/v1/monitoring/logs/errors` - Get error logs
- `GET /api/v1/monitoring/logs/alerts` - Get alert logs
- `GET /api/v1/monitoring/logs/query` - Execute custom LogQL query
- `GET /api/v1/monitoring/services` - Get list of services
- `GET /api/v1/monitoring/stats` - Get log statistics

## 🎨 Frontend Monitoring Dashboard

### Features

1. **Real-time Statistics**
   - Total errors, warnings, info logs, alerts
   - Time range selection (1h, 6h, 24h, 48h, 7 days)

2. **Log Viewer**
   - Tabbed interface (Logs, Errors, Alerts, Query)
   - Service filtering
   - Level filtering (INFO, WARNING, ERROR, DEBUG)
   - Auto-refresh functionality
   - Custom refresh interval

3. **Custom LogQL Queries**
   - Advanced query interface
   - Real-time query execution
   - Query examples and help

4. **Alert Logs**
   - Alert name filtering
   - Alert-specific log viewing
   - Alert statistics

### Access

Monitoring dashboard sadece admin kullanıcılar tarafından erişilebilir:

- URL: `/monitoring`
- Navigation: Admin menüsünden "Monitoring" linki

### Usage

1. **Viewing Logs:**
   - Select time range
   - Filter by service and/or level
   - Click "Refresh" or enable auto-refresh

2. **Viewing Errors:**
   - Switch to "Errors" tab
   - Filter by service if needed
   - View error details and stack traces

3. **Viewing Alerts:**
   - Switch to "Alerts" tab
   - Filter by alert name
   - View alert triggers and resolutions

4. **Custom Queries:**
   - Switch to "Query" tab
   - Enter LogQL query
   - Example: `{service="backend", level="ERROR"} | json`

## 📊 LogQL Queries

### Basic Queries

```logql
# All logs from backend service
{service="backend"}

# Error logs only
{level="ERROR"}

# Backend errors
{service="backend", level="ERROR"}

# Alerts
{type="alert"}

# Specific alert
{type="alert", alert_name="high_error_rate"}
```

### Advanced Queries

```logql
# Error rate over time
rate({level="ERROR"}[5m])

# Logs with JSON parsing
{service="backend"} | json | level="ERROR"

# Filter by message content
{service="backend"} |= "database"

# Multiple conditions
{service="backend"} | json | level="ERROR" | message=~"timeout|connection"
```

## 🚨 Alert Configuration

### Alert Labels

Logs'a alert bilgisi eklemek için structured logging kullanın:

```python
import logging

logger = logging.getLogger(__name__)

# Alert log
logger.error(
    "High error rate detected",
    extra={
        "type": "alert",
        "alert_name": "high_error_rate",
        "service": "backend",
        "severity": "critical",
    }
)
```

### Alert Examples

1. **High Error Rate:**
   ```logql
   {type="alert", alert_name="high_error_rate"}
   ```

2. **Database Connection Issues:**
   ```logql
   {service="backend"} |= "database connection" | level="ERROR"
   ```

3. **Rate Limit Exceeded:**
   ```logql
   {service="backend"} |= "rate limit" | level="WARNING"
   ```

## 🔍 Best Practices

1. **Structured Logging:**
   - Always use structured logging with labels
   - Include service name, level, and context
   - Use consistent label names

2. **Log Levels:**
   - DEBUG: Detailed debugging information
   - INFO: General informational messages
   - WARNING: Warning messages (non-critical)
   - ERROR: Error messages (requires attention)

3. **Alert Logging:**
   - Use `type="alert"` label for alerts
   - Include `alert_name` for filtering
   - Add severity and context information

4. **Performance:**
   - Use appropriate time ranges
   - Limit query results (default: 100)
   - Enable auto-refresh only when needed

## 📝 Environment Variables

```bash
# Backend .env
LOKI_URL=http://loki:3100  # Default, can be overridden

# Docker Compose automatically sets this for backend, celery-worker, and celery-beat services
```

## 🚀 Quick Start

### 1. Start Services

```bash
docker-compose up -d
```

This will start:
- Loki (port 3100)
- Promtail (log shipper)
- Backend (with LOKI_URL configured)
- All other services

### 2. Access Monitoring Dashboard

1. Login as admin user
2. Navigate to `/monitoring` in the frontend
3. View logs, errors, and alerts

### 3. Verify Loki is Working

```bash
# Check Loki health
curl http://localhost:3100/ready

# Check Promtail logs
docker logs stock-analyzer-promtail
```

## 🐛 Troubleshooting

### Loki Not Accessible

1. Check if Loki container is running:
   ```bash
   docker ps | grep loki
   ```

2. Check Loki health:
   ```bash
   curl http://localhost:3100/ready
   ```

3. Check logs:
   ```bash
   docker logs stock-analyzer-loki
   ```

### Promtail Not Shipping Logs

1. Check Promtail container:
   ```bash
   docker logs stock-analyzer-promtail
   ```

2. Verify Docker socket access:
   - Promtail needs access to `/var/run/docker.sock`
   - Check volume mounts in docker-compose.yml

### No Logs in Dashboard

1. Verify Loki client configuration:
   - Check `LOKI_URL` in backend config
   - Verify network connectivity

2. Check query syntax:
   - Use LogQL syntax correctly
   - Verify label names match log labels

3. Check time range:
   - Ensure logs exist in selected time range
   - Try expanding time range

## 📚 Resources

- [Loki Documentation](https://grafana.com/docs/loki/latest/)
- [LogQL Documentation](https://grafana.com/docs/loki/latest/logql/)
- [Promtail Documentation](https://grafana.com/docs/loki/latest/clients/promtail/)


---

## 🔍 Production LLM Metrics

LLM token consumption + cost is recorded by
`backend/src/infrastructure/observability/llm_metrics.py` on every
Anthropic / OpenAI / Gemini call and exposed as Prometheus counters
(`llm_tokens_total`, `llm_calls_total`, `llm_cost_usd_total`,
`llm_call_duration_seconds`).

### Make-based snapshot (zero extra infra)

`/api/v1/admin/llm-metrics` on the backend merges the web service's own
Prometheus output with the Celery worker's `/metrics` (fetched over
Railway's internal network). The Make targets curl that endpoint and
print a parsed summary:

```bash
# One-time: copy the template, fill in admin creds
cat > .env.production <<'INNER'
PROD_API_URL=https://ai-stock-analyzer-production.up.railway.app
ADMIN_EMAIL=admin@stockanalyzer.com
ADMIN_PASSWORD=*****
INNER

make llm-summary        # totals + per (provider, model)
make llm-cost           # cost breakdown
make llm-by-operation   # tokens per operation × token_type
make llm-watch          # refresh every 30s
```

`.env.production` is gitignored (`.env*` rule). `make llm-tokens-local`
hits the unauthenticated local backend for sanity-checking before pushing.

### Live dashboard — Grafana Cloud Free

The local dashboard at `grafana/dashboards/llm-token-consumption.json`
can be mirrored in Grafana Cloud's free tier (10k active series, 14-day
retention) at zero monthly cost.

1. Sign up at https://grafana.com/auth/sign-up/create-user
2. Connections → Add new connection → Hosted Prometheus metrics → Send metrics.
   Copy the **remote_write URL**, **username** (numeric), and create an
   **API token** with Editor scope.
3. Set the three Railway env vars on `ai-stock-analyzer`, `celery-worker`,
   and `celery-beat` (Shared Variables is the cleanest place):
   ```
   GRAFANA_CLOUD_REMOTE_WRITE_URL=https://prometheus-prod-xx.grafana.net/api/prom/push
   GRAFANA_CLOUD_USERNAME=123456
   GRAFANA_CLOUD_API_KEY=glc_eyJ…
   ```
4. Install the optional push library — append to `backend/requirements.txt`:
   ```
   prometheus-remote-write==0.0.4
   ```
   Then rebuild the backend image (CD auto-rebuilds on push).
5. Celery beat runs `push_llm_metrics_to_grafana_cloud` every minute.
   Watch the worker logs: `Grafana Cloud push: sent N series`.
6. In Grafana Cloud → Dashboards → Import → paste the contents of
   `grafana/dashboards/llm-token-consumption.json`. No JSON edits needed
   (the dashboard queries unprefixed metric names which Grafana Cloud
   preserves).

If any of the three env vars is unset, the push task is a no-op — leaving
it enabled in dev / staging is safe.
