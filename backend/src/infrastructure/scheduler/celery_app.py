"""Celery application setup with built-in market scanners"""
import os

from celery import Celery
from celery.schedules import crontab
from celery.signals import worker_init, worker_process_init, worker_shutdown

from src.config import settings


# Prometheus multiprocess mode — each fork worker writes its counters to
# shared mmap files in PROMETHEUS_MULTIPROC_DIR; the master serves the
# aggregated /metrics on port 9100. Stale process files are filtered out via
# multiprocess.mark_process_dead() in worker_shutdown.
def _ensure_multiproc_dir():
    mp_dir = os.environ.get("PROMETHEUS_MULTIPROC_DIR")
    if mp_dir:
        os.makedirs(mp_dir, exist_ok=True)


_ensure_multiproc_dir()

celery_app = Celery(
    "stock_analyzer",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["src.infrastructure.scheduler.tasks"],
)


@worker_init.connect
def _start_metrics_server(sender=None, **kwargs):
    """Expose aggregated Prometheus metrics on the celery worker master."""
    port = int(os.environ.get("PROMETHEUS_PORT", "9100"))
    if not os.environ.get("PROMETHEUS_MULTIPROC_DIR"):
        return
    try:
        from prometheus_client import CollectorRegistry, multiprocess, start_http_server

        # Ensure the metric module is imported once so collectors register
        # in every fork via copy-on-write.
        from src.infrastructure.observability import llm_metrics  # noqa: F401

        registry = CollectorRegistry()
        multiprocess.MultiProcessCollector(registry)
        start_http_server(port, registry=registry)
    except Exception as e:  # pragma: no cover
        import logging

        logging.getLogger(__name__).warning(f"Failed to start metrics HTTP server: {e}")


@worker_process_init.connect
def _import_metrics_in_fork(sender=None, **kwargs):
    """Force import so fork workers register their metric collectors too."""
    try:
        from src.infrastructure.observability import llm_metrics  # noqa: F401
    except Exception:
        pass


@worker_shutdown.connect
def _mark_dead_processes(sender=None, **kwargs):
    """Tell prometheus_client which dead forks to ignore on next scrape.

    DO NOT wipe the multiproc dir — watchmedo restarts the worker frequently
    in dev, and removing files would zero the counters every reload. The
    next worker_init cleans stale files instead.
    """
    try:
        from prometheus_client import multiprocess

        multiprocess.mark_process_dead(os.getpid())
    except Exception:
        pass


celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,
    task_soft_time_limit=25 * 60,
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,
    broker_connection_retry_on_startup=True,
    beat_schedule={
        # ============================================================
        # OBSERVABILITY
        # ============================================================
        # Push LLM token / cost metrics to Grafana Cloud every minute.
        # No-op when GRAFANA_CLOUD_* settings are unset.
        "push-llm-metrics-to-grafana-cloud": {
            "task": "push_llm_metrics_to_grafana_cloud",
            "schedule": crontab(minute="*"),
        },
        # ============================================================
        # USER SCHEDULES
        # ============================================================
        "check-scheduled-analyses": {
            "task": "check_and_execute_schedules",
            "schedule": crontab(minute="*/10"),
        },
        # ============================================================
        # BUILT-IN MARKET SCANNERS
        # ============================================================
        # 1. Market Open Scanner - Runs at market open (9:30 AM EST = 14:30 UTC)
        "market-open-scan": {
            "task": "scan_market_open",
            "schedule": crontab(hour=14, minute=30, day_of_week="1-5"),
        },
        # 2. Market Close Scanner - Runs at market close (4:00 PM EST = 21:00 UTC)
        "market-close-scan": {
            "task": "scan_market_close",
            "schedule": crontab(hour=21, minute=0, day_of_week="1-5"),
        },
        # 3. Top Movers Scanner - Every 2 hours during market hours
        "top-movers-scan": {
            "task": "scan_top_movers",
            "schedule": crontab(minute=0, hour="15,17,19", day_of_week="1-5"),
        },
        # 4. Portfolio Watchdog - Check user positions every 30 min
        "portfolio-watchdog": {
            "task": "portfolio_watchdog",
            "schedule": crontab(minute="*/30"),
        },
        # 5. Trending Stocks Analysis - Every 4 hours
        "trending-analysis": {
            "task": "analyze_trending_stocks",
            "schedule": crontab(minute=0, hour="*/4"),
        },
        # 6. Daily Market Summary - End of day (5 PM EST = 22:00 UTC)
        "daily-market-summary": {
            "task": "generate_daily_summary",
            "schedule": crontab(hour=22, minute=0, day_of_week="1-5"),
        },
        # 7. Weekly Portfolio Report - Sunday 8 PM UTC
        "weekly-portfolio-report": {
            "task": "generate_weekly_report",
            "schedule": crontab(hour=20, minute=0, day_of_week=0),
        },
        # 8. Price Alerts Check - Every 5 minutes
        "price-alerts-check": {
            "task": "check_price_alerts",
            "schedule": crontab(minute="*/5"),
        },
        # ============================================================
        # DATA REFRESH
        # ============================================================
        "fetch-watched-stock-prices": {
            "task": "fetch_watched_stock_prices",
            "schedule": crontab(minute="*/15"),
        },
        # ============================================================
        # NEWS INGESTION
        # ============================================================
        # Hourly news fetch for watched/positioned stocks. Marketaux only
        # (Brave reserved for on-demand to stay under free-tier limits).
        "fetch-news-hourly": {
            "task": "fetch_news_for_watched_stocks",
            "schedule": crontab(minute=15),
        },
        # ============================================================
        # LIVE SIGNAL DISCOVERY
        # ============================================================
        # Market hours (Mon-Fri 14:00-21:00 UTC == 9:30 EDT - 16:00 EDT):
        # every 20 minutes. Tight cadence to catch intraday setups quickly.
        "discover-signals-market-hours": {
            "task": "discover_market_signals",
            "schedule": crontab(minute="*/20", hour="14-21", day_of_week="1-5"),
        },
        # Off-hours (overnight + weekends): every 60 minutes. News-catalyst
        # driven signals (price indicators stable while market is closed).
        "discover-signals-off-hours": {
            "task": "discover_market_signals",
            "schedule": crontab(minute=30, hour="0-13,22-23", day_of_week="*"),
        },
        # LLM enrichment runs 2 minutes after discovery to narrate top-5
        # fresh signals.
        "enrich-top-signals": {
            "task": "enrich_top_signals_with_llm",
            "schedule": crontab(minute="2,22,42", hour="14-21", day_of_week="1-5"),
        },
    },
)
