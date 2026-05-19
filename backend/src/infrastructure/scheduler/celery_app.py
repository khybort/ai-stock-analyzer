"""Celery application setup with built-in market scanners"""
from celery import Celery
from celery.schedules import crontab
from src.config import settings

celery_app = Celery(
    "stock_analyzer",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=['src.infrastructure.scheduler.tasks'],
)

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
        # USER SCHEDULES
        # ============================================================
        'check-scheduled-analyses': {
            'task': 'check_and_execute_schedules',
            'schedule': crontab(minute='*/10'),
        },
        
        # ============================================================
        # BUILT-IN MARKET SCANNERS
        # ============================================================
        
        # 1. Market Open Scanner - Runs at market open (9:30 AM EST = 14:30 UTC)
        'market-open-scan': {
            'task': 'scan_market_open',
            'schedule': crontab(hour=14, minute=30, day_of_week='1-5'),
        },
        
        # 2. Market Close Scanner - Runs at market close (4:00 PM EST = 21:00 UTC)
        'market-close-scan': {
            'task': 'scan_market_close',
            'schedule': crontab(hour=21, minute=0, day_of_week='1-5'),
        },
        
        # 3. Top Movers Scanner - Every 2 hours during market hours
        'top-movers-scan': {
            'task': 'scan_top_movers',
            'schedule': crontab(minute=0, hour='15,17,19', day_of_week='1-5'),
        },
        
        # 4. Portfolio Watchdog - Check user positions every 30 min
        'portfolio-watchdog': {
            'task': 'portfolio_watchdog',
            'schedule': crontab(minute='*/30'),
        },
        
        # 5. Trending Stocks Analysis - Every 4 hours
        'trending-analysis': {
            'task': 'analyze_trending_stocks',
            'schedule': crontab(minute=0, hour='*/4'),
        },
        
        # 6. Daily Market Summary - End of day (5 PM EST = 22:00 UTC)
        'daily-market-summary': {
            'task': 'generate_daily_summary',
            'schedule': crontab(hour=22, minute=0, day_of_week='1-5'),
        },
        
        # 7. Weekly Portfolio Report - Sunday 8 PM UTC
        'weekly-portfolio-report': {
            'task': 'generate_weekly_report',
            'schedule': crontab(hour=20, minute=0, day_of_week=0),
        },
        
        # 8. Price Alerts Check - Every 5 minutes
        'price-alerts-check': {
            'task': 'check_price_alerts',
            'schedule': crontab(minute='*/5'),
        },
        
        # ============================================================
        # DATA REFRESH
        # ============================================================
        'fetch-watched-stock-prices': {
            'task': 'fetch_watched_stock_prices',
            'schedule': crontab(minute='*/15'),
        },

        # ============================================================
        # NEWS INGESTION
        # ============================================================
        # Hourly news fetch for watched/positioned stocks. Marketaux only
        # (Brave reserved for on-demand to stay under free-tier limits).
        'fetch-news-hourly': {
            'task': 'fetch_news_for_watched_stocks',
            'schedule': crontab(minute=15),
        },
    },
)
